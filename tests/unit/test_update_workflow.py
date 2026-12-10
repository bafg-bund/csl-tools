from csl.rtscan_functions.update_rtscan import UpdateRtscan
from csl.rtscan_functions.utils.rtscan_config import BASE_METHOD
import pytest
from unittest.mock import patch


@pytest.mark.parametrize("mock_methods_with_rt, mock_methods_with_exp_rt, mock_methods_with_pred_rt, mock_dupl_all, "
                         "mock_predict_bfg_rt_called, expected_predict_rt_calls", [
                         # Case 1: BfG RT is available as experimental RT
                         ([BASE_METHOD, 'method_b'],  # All available RTs
                          [BASE_METHOD],  # Experimental RTs
                          ['method_b'],   # Predicted RTs
                          [],             # Compounds with duplicate RTs
                          False,          # Function to predict BfG RT not called
                          1),             # Only method_c needs a prediction
                         # Case 2: BfG RT is available, but only as predicted RT
                         ([BASE_METHOD, 'method_b'],
                          ['method_b'],
                          [BASE_METHOD],
                          [],
                          False,          # Function to predict BfG RT not called
                          1),             # Only method_c needs a prediction
                         # Case 3: BfG RT is not available and needs to be predicted first
                         (['method_b'],
                          ['method_b'],
                          [],
                          [],
                          True,           # Function to predict BfG RT called
                          1),             # Only method_c needs a prediction (BfG RT predicted in other function)
                         # Case 4: Compound has duplicate RT entries and is skipped
                         (['method_b'],
                          ['method_b'],
                          [],
                          [1443],
                          False,
                          0)
                         ])
@patch('tqdm.tqdm', lambda x: x)  # Disable tqdm progress bar
def test_rtscan(mock_session, mock_methods_with_rt, mock_methods_with_exp_rt, mock_methods_with_pred_rt,
                mock_dupl_all, mock_predict_bfg_rt_called, expected_predict_rt_calls):
    """Tests function and query calls for rtscan update workflow."""
    with patch('csl.rtscan_functions.update_rtscan.WHITELIST_CHROM_METHOD',
               [BASE_METHOD, 'method_b', 'method_c', 'method_x_gc']), \
            patch('csl.rtscan_functions.update_rtscan.check_order_pred_bfg_rt', return_value=['method_b', 'method_c']), \
            patch('csl.rtscan_functions.update_rtscan.update_version_filename', return_value='mock_filename'), \
            patch('shutil.copy'), \
            patch('csl.rtscan_functions.update_rtscan.create_session') as mock_create_session, \
            patch('csl.rtscan_functions.update_rtscan.get_unique_non_gc_comp_ids', return_value=[1443]), \
            patch('csl.rtscan_functions.update_rtscan.get_comp_ids_duplicate_rt', return_value=mock_dupl_all), \
            patch('csl.rtscan_functions.update_rtscan.get_comp_ids_empty_predicted', return_value=[]), \
            patch('csl.rtscan_functions.update_rtscan.get_method_rt_info') as mock_get_method_rt_info, \
            patch('csl.rtscan_functions.update_rtscan.predict_bfg_rt') as mock_predict_bfg_rt, \
            patch('csl.rtscan_functions.update_rtscan.predict_rt') as mock_predict_rt, \
            patch('csl.rtscan_functions.update_rtscan.summarize_corrections_and_errors'), \
            patch('csl.rtscan_functions.update_rtscan.commit_changes_choice'), \
            patch('csl.rtscan_functions.update_rtscan.close_session_remove_file'):

        # Mock function returns
        mock_create_session.return_value = mock_session
        mock_get_method_rt_info.return_value = (mock_methods_with_rt, mock_methods_with_exp_rt, mock_methods_with_pred_rt)
        mock_predict_bfg_rt.return_value = True
        mock_predict_rt.return_value = True

        # Execute the rtscan method
        UpdateRtscan(path_csl='path/to/csl').rtscan()

        # Assert the function call to predict the main RT
        assert mock_predict_bfg_rt.called == mock_predict_bfg_rt_called
        # Assert that the number of times other RTs were predicted is as expected
        assert mock_predict_rt.call_count == expected_predict_rt_calls
