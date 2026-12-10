import sys
import pytest

from csl import main
from csl.config import WHITELIST_CHROM_METHOD, WHITELIST_DATA_SOURCE


@pytest.fixture
def run_cli(monkeypatch):
    """Run main.main() with the given command-line arguments."""
    def _run(*args):
        monkeypatch.setattr(sys, 'argv', ['main.py', *args])
        main.main()
    return _run


@pytest.fixture
def fake_export(monkeypatch):
    calls = []
    # Patch function export_data with a lambda function that records calls (what main passes to export_data)
    monkeypatch.setattr(main, 'export_data', lambda *a, **kw: calls.append((a, kw)))
    return calls


@pytest.fixture
def fake_process(monkeypatch):
    calls = []
    monkeypatch.setattr(main, 'process_data', lambda *a, **kw: calls.append((a, kw)))
    return calls


@pytest.fixture
def fake_rtscan(monkeypatch):
    calls = []
    monkeypatch.setattr(main, 'scan_rt', lambda *a, **kw: calls.append((a, kw)))
    return calls


def test_export_defaults(run_cli, fake_export):
    # Run main.main() with arguments
    run_cli('export', 'mzvault', 'csl/path', 'out/dir')  # same as typing: python main.py export mzvault csl/path out/dir
    # Assert that the correct calls were made
    assert fake_export == [(('mzvault', 'csl/path', 'out/dir', ['all'], ['all']), {})]


def test_export_multiple_chrom_methods(run_cli, fake_export):
    m1, m2 = WHITELIST_CHROM_METHOD[:2]
    run_cli('export', 'mzvault', 'csl/path', 'out/dir', '--chrom_method', m1, m2)
    assert fake_export == [(('mzvault', 'csl/path', 'out/dir', [m1, m2], ['all']), {})]


def test_export_mbank_valid(run_cli, fake_export):
    m = WHITELIST_CHROM_METHOD[0]
    ds = WHITELIST_DATA_SOURCE[0]
    run_cli('export', 'mbank', 'csl/path', 'out/dir', '--chrom_method', m, '--data_source', ds)
    assert fake_export == [(('mbank', 'csl/path', 'out/dir', [m], [ds]), {})]


@pytest.mark.parametrize('extra_args', [
    [],                                                                        # method and data source missing
    ['--chrom_method', 'all', '--data_source', WHITELIST_DATA_SOURCE[0]],      # 'all' not allowed
    ['--chrom_method', WHITELIST_CHROM_METHOD[0]],                             # data source missing
    ['--chrom_method', *WHITELIST_CHROM_METHOD[:2],
     '--data_source', WHITELIST_DATA_SOURCE[0]],                               # two methods
])
def test_export_mbank_invalid(run_cli, fake_export, capsys, extra_args):
    with pytest.raises(SystemExit) as exc:
        run_cli('export', 'mbank', 'csl/path', 'out/dir', *extra_args)
    assert exc.value.code == 2          # argparse's exit code for usage errors
    assert 'mbank' in capsys.readouterr().err
    assert fake_export == []            # the export was never called


def test_export_invalid_choice(run_cli, fake_export):
    with pytest.raises(SystemExit) as exc:
        run_cli('export', 'mzvault', 'csl/path', 'out/dir', '--data_source', 'ds_not_in_whitelist')
    assert exc.value.code == 2


def test_export_data_source_ignored_for_other_formats(run_cli, fake_export):
    run_cli('export', 'mzvault', 'csl/path', 'out/dir', '--data_source', WHITELIST_DATA_SOURCE[0])
    assert fake_export == [(('mzvault', 'csl/path', 'out/dir', ['all'], ['all']), {})]


def test_export_sqlite_multiple_data_sources(run_cli, fake_export):
    ds1, ds2 = WHITELIST_DATA_SOURCE[:2]
    run_cli('export', 'sqlite', 'csl/path', 'out/dir', '--data_source', ds1, ds2)
    assert fake_export == [(('sqlite', 'csl/path', 'out/dir', ['all'], [ds1, ds2]), {})]


def test_export_sqlite_defaults(run_cli, fake_export):
    run_cli('export', 'sqlite', 'in.csl', 'outdir')
    assert fake_export == [(('sqlite', 'in.csl', 'outdir', ['all'], ['all']), {})]


def test_export_sqlite_chrom_method_ignored(run_cli, fake_export, capsys):
    m = WHITELIST_CHROM_METHOD[0]
    ds = WHITELIST_DATA_SOURCE[0]
    run_cli('export', 'sqlite', 'csl/path', 'outdir',
            '--chrom_method', m,
            '--data_source', ds)
    assert fake_export == [(('sqlite', 'csl/path', 'outdir', ['all'], [ds]), {})]
    assert 'ignored' in capsys.readouterr().out


def test_process_opens_dialogs_when_paths_missing(run_cli, fake_process, monkeypatch):
    monkeypatch.setattr(main, 'select_data_files', lambda: ['data1.msp'])
    monkeypatch.setattr(main, 'select_one_file', lambda s: 'config.yaml')
    run_cli('process', 'mzvault', 'csl/path')
    assert fake_process == [(('mzvault', 'csl/path', ['data1.msp'], 'config.yaml', None), {})]


def test_process_with_paths_skips_dialogs(run_cli, fake_process, monkeypatch):
    monkeypatch.setattr(main, 'select_data_files', lambda: pytest.fail('dialog should not open'))
    monkeypatch.setattr(main, 'select_one_file', lambda s: pytest.fail('dialog should not open'))

    run_cli('process', 'mzvault', 'csl/path', 'data.msp', 'config.yaml')
    assert fake_process == [(('mzvault', 'csl/path', 'data.msp', 'config.yaml', None), {})]



def test_process_exits_if_no_files_selected(run_cli, monkeypatch, capsys):
    monkeypatch.setattr(main, 'process_data', lambda *a: pytest.fail('should not run'))
    monkeypatch.setattr(main, 'select_data_files', lambda: [])
    with pytest.raises(SystemExit) as exc:
        run_cli('process', 'mzvault', 'csl/path')
    assert exc.value.code == 2
    assert 'No files selected' in capsys.readouterr().err


def test_rtscan(run_cli, fake_rtscan):
    run_cli('rtscan', 'update', 'csl/path')
    assert fake_rtscan == [(('update', 'csl/path'), {})]
