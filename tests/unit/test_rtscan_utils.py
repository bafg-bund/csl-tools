from csl.rtscan_functions.utils.rtscan_utils import *
from csl.utils.sql_utils import RetentionTime
import pytest
from unittest.mock import patch, MagicMock


def test_get_dsrc_rt_info(mock_session, mock_dsrc_method_pairs):
    """ Tests that the function returns the expected data source strings."""
    # Prepare function inputs and mocks
    uq_comp_id = 1000

    mock_scalars_1 = MagicMock()
    mock_scalars_1.all.return_value = ['method_a', 'method_b']
    mock_execute_1 = MagicMock()
    mock_execute_1.scalars.return_value = mock_scalars_1

    mock_scalars_2 = MagicMock()
    mock_scalars_2.all.return_value = ['dsrc_a']
    mock_execute_2 = MagicMock()
    mock_execute_2.scalars.return_value = mock_scalars_2

    # Setup side effect to return mocks in order
    mock_session.execute.side_effect = [mock_execute_1, mock_execute_2]

    # Call the function
    dsrc_rt, dsrc_exp_rt, dsrc_pred_rt = get_dsrc_rt_info(uq_comp_id, mock_session, mock_dsrc_method_pairs)

    # Assert that the returned data source strings are in the correct groups
    assert dsrc_rt == ['dsrc_a', 'dsrc_b']
    assert dsrc_exp_rt == ['dsrc_a']
    assert dsrc_pred_rt == ['dsrc_b']


@pytest.mark.parametrize("mock_dsrc, mock_entry_count, expected_query_call_count, mock_pred_bool, expected_pred_bool, "
                         "expected_dupl, expected_pred_to_false",
                         [(['dsrc_a'], 1, 1, 'FALSE', 'FALSE', [], []),  # One data source
                          (['dsrc_a', 'dsrc_b'], 1, 2, 'FALSE', 'FALSE', [], []),  # Two data sources
                          (['dsrc_a'], 2, 0, 'FALSE', 'FALSE', [99], []),  # Duplicate entries for one data source
                          (['dsrc_a'], 1, 1, 'TRUE', 'FALSE', [], [99])  # Predicted flag is incorrect
                          ])
def test_check_experimental_data(mock_session, mock_dsrc_method_pairs, mock_dsrc,
                                 mock_entry_count, expected_query_call_count, mock_pred_bool, expected_pred_bool,
                                 expected_dupl, expected_pred_to_false):
    """Tests the function returns under different scenarios."""
    # Prepare function inputs and return values
    uq_comp_id = 99
    mock_dsrc_exp_rt = mock_dsrc
    mock_session.query(RetentionTime).filter_by().count.return_value = mock_entry_count
    mock_rt_res = MagicMock(spec=RetentionTime)
    mock_rt_res.predicted = mock_pred_bool
    mock_session.query(RetentionTime).filter_by().one_or_none.return_value = mock_rt_res

    # Call the function
    dupl, pred_to_false, no_exp_rt = check_experimental_data(
    uq_comp_id, mock_dsrc_exp_rt, mock_session, mock_dsrc_method_pairs)

    # Assert
    assert dupl == expected_dupl
    assert pred_to_false == expected_pred_to_false
    assert no_exp_rt == []
    assert mock_rt_res.predicted == 'FALSE'
    assert mock_session.query().filter_by().one_or_none.call_count == expected_query_call_count


def test_check_experimental_data_no_exp_rt(mock_session, mock_dsrc_method_pairs):
    """Tests case where no RT is found for an experimental data entry."""
    # Prepare function inputs and return values
    uq_comp_id = 99
    mock_dsrc_exp_rt = ['dsrc_a']
    mock_session.query(RetentionTime).filter_by().count.return_value = 0
    mock_session.query(RetentionTime).filter_by().one_or_none.return_value = None

    # Call the function
    dupl, pred_to_false, no_exp_rt = check_experimental_data(
    uq_comp_id, mock_dsrc_exp_rt, mock_session, mock_dsrc_method_pairs)

    # Assert
    assert dupl == []
    assert pred_to_false == []
    assert no_exp_rt == [99]
    assert mock_session.query().filter_by().one_or_none.call_count == 1


@pytest.mark.parametrize("predicted_flag, expected_pred_to_true", [('TRUE', []), ('FALSE', [99]), (None, [99])])
def test_check_predicted_flags_pred_data(mock_session, mock_dsrc_method_pairs, predicted_flag, expected_pred_to_true):
    """Tests correction of "predicted" flags."""
    # Prepare function inputs and return values
    uq_comp_id = 99
    mock_dsrc_pred_rt = ['dsrc_a']  # Data sources with predicted RTs
    mock_return = MagicMock()
    mock_return.predicted = predicted_flag
    mock_session.query().filter_by().one_or_none.return_value = mock_return

    # Call the function
    pred_to_true = check_predicted_flags_pred_data(uq_comp_id, mock_dsrc_pred_rt, mock_session, mock_dsrc_method_pairs)

    # Assert
    assert pred_to_true == expected_pred_to_true


def test_predict_bfg_rt(mock_session, mock_models_to_bfg, mock_dsrc_method_pairs):
    """Tests that the BfG retention time (RT) is predicted correctly and the expected model is used."""
    # Prepare function inputs and return values
    mock_check_order = ['dsrc_c', 'dsrc_b', 'dsrc_d']  # Order of preference
    mock_dsrc_rt = ['dsrc_b', 'dsrc_c']  # Available data sources with RTs
    mock_session.query().filter_by().one_or_none.return_value = [15.0]
    # Add 'bfg' to method pairs
    mock_dsrc_method_pairs['bfg'] = 'method_a'

    # Call the function
    predicted_rt = predict_bfg_rt(99, mock_session, mock_models_to_bfg, mock_check_order, mock_dsrc_rt,
                                  mock_dsrc_method_pairs)

    # Assert
    assert predicted_rt == 7.0
    mock_models_to_bfg['dsrc_c'].assert_called_once_with(15.0)  # Check if the correct model was called
    mock_session.add.assert_called_once()  # Check if the RT was added to the session


def test_predict_bfg_rt_none(mock_session, mock_models_to_bfg, mock_dsrc_method_pairs):
    """Tests that the BfG retention time (RT) is not predicted due to missing data sources with (positive) RT data."""
    # Prepare function inputs and return values
    mock_check_order = ['dsrc_c', 'dsrc_b', 'dsrc_d']  # Order of preference
    mock_dsrc_rt = ['dsrc_d']  # Only available data source will result in negative predicted RT

    # Call the function
    predicted_rt = predict_bfg_rt(99, mock_session, mock_models_to_bfg, mock_check_order, mock_dsrc_rt,
                                  mock_dsrc_method_pairs)

    # Assert
    assert predicted_rt is None


def test_predict_rt(mock_session, mock_models_from_bfg, mock_dsrc_method_pairs):
    """Tests that the retention time (RT) is predicted correctly and the expected model is used."""
    # Prepare function inputs and return values
    mock_dsrc_str = 'dsrc_b'  # Data source that needs prediction of an RT
    mock_session.query().filter_by().one_or_none.return_value = [7.0]
    # Add 'bfg' to method pairs
    mock_dsrc_method_pairs['bfg'] = 'method_a'

    # Call the function
    predicted_rt = predict_rt(99, mock_session, mock_models_from_bfg, mock_dsrc_str, mock_dsrc_method_pairs)

    # Assert
    assert predicted_rt == 12.5
    mock_models_from_bfg['dsrc_b'].assert_called_once_with(7.0)  # Check if the correct model was called
    mock_session.add.assert_called_once()  # Check if the RT was added to the session


def test_predict_rt_none(mock_session, mock_models_from_bfg, mock_dsrc_method_pairs):
    """Tests that the retention time (RT) is not predicted due to missing available BfG RT data."""
    # Prepare function inputs and return values
    mock_dsrc_str = 'dsrc_b'  # Data source that needs prediction of an RT
    mock_session.query().filter_by().one_or_none.return_value = None
    # Add 'bfg' to method pairs
    mock_dsrc_method_pairs['bfg'] = 'method_a'

    # Call the function
    predicted_rt = predict_rt(99, mock_session, mock_models_from_bfg, mock_dsrc_str, mock_dsrc_method_pairs)

    # Assert
    assert predicted_rt is None

def test_predict_rt_negative(mock_session, mock_models_from_bfg, mock_dsrc_method_pairs):
    """Tests that the retention time (RT) is not predicted due to predicted value below zero."""
    # Prepare function inputs and return values
    mock_dsrc_str = 'dsrc_d'  # Data source that needs prediction of an RT
    mock_session.query().filter_by().one_or_none.return_value = [7.0]
    # Add 'bfg' to method pairs
    mock_dsrc_method_pairs['bfg'] = 'method_a'

    # Call the function
    predicted_rt = predict_rt(99, mock_session, mock_models_from_bfg, mock_dsrc_str, mock_dsrc_method_pairs)

    # Assert
    assert predicted_rt is None


@patch('os.remove')  # Mock os.remove to prevent actual file deletion
def test_commit_changes_choice_commit(mock_remove, mock_session, monkeypatch):
    """Tests the scenario where session changes are committed after user confirmation."""
    # Prepare mocks
    mock_session.new = True  # Simulate a change in session
    path_csl = "path/to/csl"
    monkeypatch.setattr('builtins.input', lambda: 'yes') # Mock input to return 'yes'

    # Call the function
    commit_changes_choice(path_csl, mock_session)

    # Assert that calls were made once
    mock_session.commit.assert_called_once()
    mock_session.close.assert_called_once()
    mock_remove.assert_not_called()


@patch('os.remove')  # Mock os.remove to prevent actual file deletion
def test_commit_changes_choice_no_commit(mock_remove, mock_session, monkeypatch, caplog):
    """Tests the scenario where session changes are not committed after the user cancels the program."""
    # Prepare mocks
    mock_session.new = True  # Simulate a change in session
    path_csl = "path/to/csl"
    monkeypatch.setattr('builtins.input', lambda: '')  # Mock input to return '' (cancel)

    # Call the function
    with caplog.at_level('INFO'):
        commit_changes_choice(path_csl, mock_session)

    # Assert that the expected calls were made
    mock_session.commit.assert_not_called()
    mock_session.close.assert_called_once()
    mock_session.bind.dispose.assert_called_once()
    mock_remove.assert_called_once_with(path_csl)
    assert "Canceled by user. No changes to the CSL committed." in caplog.text


def test_get_unique_non_gc_comp_ids(db_session):
    rows = [
        (1, "bfg_nts_gc1"), (1, "retention_index_kovats"),  # GC methods only -> excluded
        (2, "bfg_nts_rp1"), (2, "bfg_nts_gc1"), (2, "retention_index_kovats"),  # mixed -> included
        (3, "bfg_nts_rp1"), (3, "uba_nts_rp1"),   # multiple non-GC methods -> listed once (unique compounds)
        (4, "xgc1"),                              # not "_gc" (test autoescape) -> included
    ]
    db_session.add_all(RetentionTime(compound_id=comp_id, chrom_method=cm) for comp_id, cm in rows)
    db_session.commit()

    res = get_unique_non_gc_comp_ids(db_session)
    assert res == [2, 3, 4]
