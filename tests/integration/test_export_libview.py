from csl.main_functions.export import export_data
from csl.config import ROOT_DIR, DEFAULT_PAIRS_DSOURCE_CHROM
import os
import shutil
import glob
from pathlib import Path


def test_export_libview():
    """
    Tests export of CSL entries as LibraryView documents with mixed data (LC and GC).

    The CSL subset CSL_v0_export_lc_gc.db contains the following experimental data:
    - Octrizole [M+H]+ (bfg)
    - Octrizole [M+H]+ (lfuby)
    - Octrizole [M]+ (bfg_gc)
    - Fluralaner [M-H]- (uba)
    - Methoxychlor [M]+ (bfg_gc)

    Assertions:
    1. Correct number of produced files (one for each chrom. method)
    2. Any LC-export-file contains exactly one entry per LC-experiment
    3. Export of LC-method bfg_nts_rp1 contains two experimental and one modeled RTs
    4. Export of LC-method icpr_nts_rp1 contains no experimental and three modeled RTs
    5. Export of GC-method bfg_nts_gc1 contains exactly 2 entries
    6. There is no entry for LC-methods for Methoxychlor (has only experimental data for GC)
    7. There is no entry for GC-methods for Fluralaner (has only experimental data for LC)
    """
    # Prepare paths
    csl_path = os.path.join(ROOT_DIR, 'tests/fixtures/export/CSL_v0_export_mzvault_libview.db')
    out_path = os.path.join(ROOT_DIR, 'tests/integration/temp')

    # Create out_path folder if necessary
    Path(out_path).mkdir(parents=False, exist_ok=True)

    # Make sure temp directory is clean
    for f in Path(out_path).iterdir():
        try:
            if f.is_file() or f.is_symlink():
                f.unlink()  # Delete file or symlink
            elif f.is_dir():
                shutil.rmtree(f)  # Delete directory and contents
        except PermissionError as e:
            print(f"Could not delete {f}: {e}")

    # Export workflow
    export_data(format='libview', path_csl=csl_path, path_out=out_path)

    # Assert that the correct number of files were produced
    all_methods = DEFAULT_PAIRS_DSOURCE_CHROM
    files = glob.glob(os.path.join(out_path, '*'))  # List all files in the output folder
    assert len(files) == len(all_methods), f"Expected {len(all_methods)} file(s), but found {len(files)}: {files}"

    # Load file content for bfg_nts_rp1
    bfg_file = next(f for f in files if "bfg_nts_rp1" in f.lower())
    with open(bfg_file, 'r') as f:
        content_bfg_lc = f.read()

    # Assert the correct number of entries
    num_entries = len(content_bfg_lc.split('$$$$')) - 1
    assert num_entries == 3, f"Expected 3 entries in {files[0]}, but found {num_entries}"  # 5 total experiment - 2 GC experiments

    # Assert that there are two experimental and 1 predicted RTs for bfg_nts_rp1
    assert content_bfg_lc.count("Predicted RT: FALSE") == 2
    assert content_bfg_lc.count("Predicted RT: TRUE") == 1
    assert content_bfg_lc.count("bfg_nts_rp1") == 3

    # Assert that there is no entry for compound 'Methoxychlor' (only GC-data)
    assert "Methoxychlor" not in content_bfg_lc

    # Load file content for icpr_nts_rp1
    ipcr_file = next(f for f in files if "icpr_nts_rp1" in f.lower())
    with open(ipcr_file, 'r') as f:
        content_icpr_lc = f.read()

    # Assert that all entries have predicted RTs
    assert content_icpr_lc.count("Predicted RT: FALSE") == 0
    assert content_icpr_lc.count("Predicted RT: TRUE") == 3
    assert content_icpr_lc.count("icpr_nts_rp1") == 3

    # Load file content for bfg_nts_gc1
    bfg_gc_file = next(f for f in files if "bfg_nts_gc1" in f.lower())
    with open(bfg_gc_file, 'r') as f:
        content_bfg_gc = f.read()

    # Assert the correct number of entries
    num_entries = len(content_bfg_gc.split('$$$$')) - 1
    assert num_entries == 2, f"Expected 2 entries in {files[0]}, but found {num_entries}"

    # Assert that there is no entry for compound 'Fluralaner' (only LC-data)
    assert "Fluralaner" not in content_bfg_gc

    # Assert only GC-data (and not also LC-data) for compound 'Octrizole' was exported
    assert content_bfg_gc.count(">  <NAME>\nOctrizole") == 1

    # Cleanup temp directory
    for f in files:
        os.remove(f)
