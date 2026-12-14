from csl.main_functions.rtscan import scan_rt
from csl.utils.sql_utils import create_session, RetentionTime
from csl.rtscan_functions.utils.rtscan_utils import get_comp_ids_empty_predicted
from csl.config import ROOT_DIR, WHITELIST_CHROM_METHOD
import os
import shutil
from pathlib import Path
from unittest import mock


def test_rtscan_update():
    """
    Tests prediction of retention times (RTs) and reporting of missing "predicted" flags.

    The CSL file at `csl_template_path` contains intentional missing data:
    - Some RTs are missing and should be predicted by RT models
    - Some "predicted" flags are missing and should be reported
    """
    # Prepare paths
    csl_template_path = os.path.join(ROOT_DIR,'tests/fixtures/rtscan/CSL_v0_rtscan_incomplete.db')
    csl_copy_path =  os.path.join(ROOT_DIR,'tests/integration/temp/CSL_v0_rtscan_incomplete.db')
    temp_path = os.path.join(ROOT_DIR,'tests/integration/temp')

    # Create temp_path folder if necessary
    Path(temp_path).mkdir(parents=False, exist_ok=True)

    # Make sure temp directory is clean
    for f in Path(temp_path).iterdir():
        try:
            if f.is_file() or f.is_symlink():
                f.unlink()  # Delete file or symlink
            elif f.is_dir():
                shutil.rmtree(f)  # Delete directory and contents
        except PermissionError as e:
            print(f"Could not delete {f}: {e}")

    # Copy the database file
    shutil.copy(csl_template_path, csl_copy_path)

    # Rtscan workflow
    with mock.patch('builtins.input', return_value='yes'):  # Mocks user input
        scan_rt(operation='update', path_csl=csl_copy_path)

    # Assert that new CSL file was created
    name, ext = os.path.splitext(os.path.basename(csl_copy_path))
    csl_new_path = os.path.join(os.path.dirname(csl_copy_path), f"{name}_minor_edit{ext}")
    assert os.path.isfile(csl_new_path), f"Did not find expected file: {csl_new_path}. Check `update_version_filename`"

    # Connect to CSL database
    session = create_session(path_csl=csl_new_path)

    # Filter for non-GC data sources
    WHITELIST_CHROM_METHOD_LC = [method for method in WHITELIST_CHROM_METHOD if "_gc" not in method]

    # Assert that there is one RT-entry for each method per compound (3 compounds in this database)
    assert len(session.query(RetentionTime).all()) == 3*len(WHITELIST_CHROM_METHOD_LC), \
        (f"Expected {3*len(WHITELIST_CHROM_METHOD_LC)} entries, but found {len(session.query(RetentionTime).all())}. "
         f"Check methods in config.py")

    # Assert that predicted field for compound IDs 1443 and 1666 were reported as empty
    assert 1443 in get_comp_ids_empty_predicted(session, WHITELIST_CHROM_METHOD_LC)
    assert 1666 in get_comp_ids_empty_predicted(session, WHITELIST_CHROM_METHOD_LC)

    # Cleanup
    session.close()
    try:
        os.remove(csl_copy_path)
        os.remove(csl_new_path)
    except PermissionError as e:
        print(f"Could not delete database file: {e}")
