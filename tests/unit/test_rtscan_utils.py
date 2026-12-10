from csl.rtscan_functions.utils.rtscan_utils import *
from csl.rtscan_functions.utils.rtscan_config import BASE_METHOD
from csl.utils.sql_utils import RetentionTime
from unittest.mock import patch


def test_get_comp_ids_empty_predicted(db_session):
    # Prepare data
    rows = [
        (1, "bfg_nts_rp1", "TRUE"), (1, "uba_nts_rp1", "FALSE"),  # Flag already set -> excluded
        (2, "bfg_nts_rp1", None),  # NULL -> included
        (3, "bfg_nts_rp1", " "),   # Blank -> included
        (4, "bfg_nts_gc1", None),  # Method not in list -> excluded
        (5, "bfg_nts_rp1", None), (5, "uba_nts_rp1", None),  # Several empty flags -> listed once
    ]
    db_session.add_all(RetentionTime(compound_id=c, chrom_method=m, predicted=p) for c, m, p in rows)
    db_session.commit()

    # Run function and assert
    res = get_comp_ids_empty_predicted(db_session, ['bfg_nts_rp1', 'uba_nts_rp1'])
    assert res == [2, 3, 5]


def test_get_comp_ids_duplicate_rt(db_session):
    # Prepare data
    rows = [
        (1, "bfg_nts_rp1"), (1, "uba_nts_rp1"),  # One entry per method -> excluded
        (2, "bfg_nts_rp1"), (2, "bfg_nts_rp1"),  # Same method twice -> included
        (3, "bfg_nts_gc1"), (3, "bfg_nts_gc1"),  # Duplicate, but method not in list -> excluded
        (4, "bfg_nts_rp1"), (4, "bfg_nts_rp1"), (4, "uba_nts_rp1"), (4, "uba_nts_rp1"),  # Listed once
    ]
    db_session.add_all(RetentionTime(compound_id=c, chrom_method=m) for c, m in rows)
    db_session.commit()

    # Run function and assert
    res = get_comp_ids_duplicate_rt(db_session, ['bfg_nts_rp1', 'uba_nts_rp1'])
    assert res == [2, 4]


def test_get_method_rt_info(mock_session):
    """Tests that the function sorts chrom. methods into any / experimental / predicted RT."""
    # Mock the query result: (chrom_method, predicted) per RT entry of the compound
    mock_session.execute.return_value.all.return_value = [
        ('method_a', 'FALSE'),
        ('method_b', 'TRUE'),
    ]

    # Call the function
    methods_with_rt, methods_with_exp_rt, methods_with_pred_rt = get_method_rt_info(
        1000, mock_session, ['method_a', 'method_b', 'method_c']
    )

    # Assert
    assert methods_with_rt == ['method_a', 'method_b']
    assert methods_with_exp_rt == ['method_a']
    assert methods_with_pred_rt == ['method_b']


def test_predict_bfg_rt(mock_session, mock_models_to_bfg):
    """Tests that the BfG retention time (RT) is predicted correctly and the expected model is used."""
    # Prepare function inputs and return values
    mock_check_order = ['method_c', 'method_b', 'method_d']  # Order of preference
    mock_methods_with_rt = ['method_b', 'method_c']  # Available methods with RTs
    mock_session.query().filter_by().one_or_none.return_value = [15.0]

    # Call the function
    predicted_rt = predict_bfg_rt(99, mock_session, mock_models_to_bfg, mock_check_order, mock_methods_with_rt)

    # Assert
    assert predicted_rt == 7.0
    mock_models_to_bfg['method_c'].assert_called_once_with(15.0)  # Check if the correct model was called
    mock_session.add.assert_called_once()  # Check if the RT was added to the session
    assert mock_session.add.call_args[0][0].chrom_method == BASE_METHOD  # Entry was added for the BfG method


def test_predict_bfg_rt_none(mock_session, mock_models_to_bfg):
    """Tests that the BfG retention time (RT) is not predicted due to missing methods with (positive) RT data."""
    # Prepare
    mock_check_order = ['method_c', 'method_b', 'method_d']  # Order of preference
    mock_methods_with_rt = ['method_d']  # Only available method will result in negative predicted RT
    # Call the function
    predicted_rt = predict_bfg_rt(99, mock_session, mock_models_to_bfg, mock_check_order, mock_methods_with_rt)
    # Assert
    assert predicted_rt is None


def test_predict_rt(mock_session, mock_models_from_bfg):
    """Tests that the retention time (RT) is predicted correctly and the expected model is used."""
    # Prepare function inputs and return values
    mock_method_str = 'method_b'  # Method that needs prediction of an RT
    mock_session.query().filter_by().one_or_none.return_value = [7.0]

    # Call the function
    predicted_rt = predict_rt(99, mock_session, mock_models_from_bfg, mock_method_str)

    # Assert
    assert predicted_rt == 12.5
    mock_models_from_bfg['method_b'].assert_called_once_with(7.0)  # Check if the correct model was called
    mock_session.add.assert_called_once()  # Check if the RT was added to the session
    assert mock_session.add.call_args[0][0].chrom_method == 'method_b'  # Entry was added for the predicted method


def test_predict_rt_none(mock_session, mock_models_from_bfg):
    """Tests that the retention time (RT) is not predicted due to missing available BfG RT data."""
    # Prepare
    mock_method_str = 'method_b'  # Method that needs prediction of an RT
    mock_session.query().filter_by().one_or_none.return_value = None
    # Call the function
    predicted_rt = predict_rt(99, mock_session, mock_models_from_bfg, mock_method_str)
    # Assert
    assert predicted_rt is None


def test_predict_rt_negative(mock_session, mock_models_from_bfg):
    """Tests that the retention time (RT) is not predicted due to predicted value below zero."""
    # Prepare
    mock_method_str = 'method_d'  # Method that needs prediction of an RT
    mock_session.query().filter_by().one_or_none.return_value = [7.0]
    # Call the function
    predicted_rt = predict_rt(99, mock_session, mock_models_from_bfg, mock_method_str)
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
