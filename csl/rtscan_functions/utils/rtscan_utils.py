from csl.utils.sql_utils import close_session_remove_file, RetentionTime, DataSource, Experiment
from csl.rtscan_functions.utils.rtscan_config import *

def load_rt_models():
    """
    Load and define retention time (RT) transformation models between chromatographic methods.

    Each chrom. method in the CSL needs a model for the RT relationship between the external method and the BfG method.
    After updating models, run `csl rtscan recalc path/to/CSL.db` to recalculate predicted RTs.

    Returns:
        models_from_bfg_to_x (dict) : Functions that predict RT values in each external data source given an RT from BfG.
        models_from_x_to_bfg (dict) : Functions that predict BfG RT values given an RT from each external data source.
    """
    import joblib

    # UBA (linear regression)
    def pred_rt_bfg_uba(rt_bfg): return round((rt_bfg - 0.75) / 1.12, 3)
    def pred_rt_uba_bfg(rt_uba): return round(1.12 * rt_uba + 0.75, 3)

    # LANUK (spline regression)
    model_bla = joblib.load(DEFAULT_MODEL_BFG_TO_LANUK_PATH)  # Model for predicting LANUK RTs from BfG RTs
    model_lab = joblib.load(DEFAULT_MODEL_LANUK_TO_BFG_PATH)  # Model for predicting BfG RTs from LANUK RTs
    def pred_rt_bfg_lanuk(rt_bfg): return round(float(model_bla(rt_bfg)), 3)
    def pred_rt_lanuk_bfg(rt_lanuk): return round(float(model_lab(rt_lanuk)), 3)

    # LfU (same method)
    def pred_rt_bfg_lfu(rt_bfg): return rt_bfg
    def pred_rt_lfu_bfg(rt_lfu): return rt_lfu

    # LUBW (spline regression)
    model_blu = joblib.load(DEFAULT_MODEL_BFG_TO_LUBW_PATH)  # Model for predicting LUBW RTs from BfG RTs
    model_lub = joblib.load(DEFAULT_MODEL_LUBW_TO_BFG_PATH)  # Model for predicting BfG RTs from LUBW RTs
    def pred_rt_bfg_lubw(rt_bfg): return round(float(model_blu(rt_bfg)), 3)
    def pred_rt_lubw_bfg(rt_lubw): return round(float(model_lub(rt_lubw)), 3)

    # ICPR (spline regression)
    model_bm = joblib.load(DEFAULT_MODEL_BFG_TO_ICPR_PATH)  # Model for predicting ICPR RTs from BfG RTs
    model_mb = joblib.load(DEFAULT_MODEL_ICPR_TO_BFG_PATH)  # Model for predicting BfG RTs from ICPR RTs
    def pred_rt_bfg_icpr(rt_bfg): return round(float(model_bm(rt_bfg)), 3)
    def pred_rt_icpr_bfg(rt_icpr): return round(float(model_mb(rt_icpr)), 3)

    models_from_bfg_to_x = {'uba_nts_rp1': pred_rt_bfg_uba, 'lfuby_nts_rp1': pred_rt_bfg_lfu,
                            'lanuk_nts_rp1': pred_rt_bfg_lanuk, 'lubw_nts_rp1': pred_rt_bfg_lubw,
                            'icpr_nts_rp1': pred_rt_bfg_icpr}
    models_from_x_to_bfg = {'uba_nts_rp1': pred_rt_uba_bfg, 'lfuby_nts_rp1': pred_rt_lfu_bfg,
                            'lanuk_nts_rp1': pred_rt_lanuk_bfg, 'lubw_nts_rp1': pred_rt_lubw_bfg,
                            'icpr_nts_rp1': pred_rt_icpr_bfg}

    return models_from_bfg_to_x, models_from_x_to_bfg


def get_unique_non_gc_comp_ids(session):
    """Get unique compound IDs from LC-based data (exclude GC-based data)."""
    import numpy as np

    # Query all compound IDs while excluding GC data
    comp_ids = (
        session.query(RetentionTime.compound_id)
        .filter(
            ~RetentionTime.chrom_method.contains("_gc", autoescape=True),
            RetentionTime.chrom_method != "retention_index_kovats"
        )
        .distinct()
        .all()
    )
    comp_ids = [comp_id[0] for comp_id in comp_ids]  # Flatten list
    uq_comp_ids = np.unique(comp_ids).tolist()  # Unique IDs

    return uq_comp_ids


def get_comp_ids_empty_predicted(session, chrom_methods):
    """
    Returns unique compound IDs that have a retention time entry with an empty "predicted" flag
    (NULL or blank) for each of the given chrom. methods.
    """
    from sqlalchemy import or_, func

    rows = (
        session.query(RetentionTime.compound_id)
        .filter(
            RetentionTime.chrom_method.in_(chrom_methods),
            or_(RetentionTime.predicted.is_(None), func.trim(RetentionTime.predicted) == '')
        )
        .distinct()
        .all()
    )
    return sorted(r[0] for r in rows)


def get_comp_ids_duplicate_rt(session, chrom_methods):
    """Returns unique compound IDs that have more than one retention time entry for the same chrom. method."""
    from sqlalchemy import func

    entries = (
        session.query(RetentionTime.compound_id)
        .filter(RetentionTime.chrom_method.in_(chrom_methods))
        .group_by(RetentionTime.compound_id, RetentionTime.chrom_method)
        .having(func.count(RetentionTime.retention_time_id) > 1)
        .all()
    )
    return sorted({row[0] for row in entries})


def get_method_rt_info(uq_comp_id, session, chrom_methods):
    """
    Returns lists of chrom. methods with any / experimental / predicted RT entry
    for the compound ID, based on the "predicted" column.
    """
    from sqlalchemy import select

    # Get chrom. method and predicted entries for the compound ID
    entries = session.execute(
        select(RetentionTime.chrom_method, RetentionTime.predicted)
        .where(RetentionTime.compound_id == uq_comp_id)
    ).all()

    # Check which chrom. methods have modeled RTs
    predicted_true_method = {method: str(pred).upper() == 'TRUE' for method, pred in entries}
    methods_with_rt = [m for m in chrom_methods if m in predicted_true_method]  # All methods for this compound
    methods_with_exp_rt = [m for m in methods_with_rt if not predicted_true_method[m]]  # All methods with experimental RT
    methods_with_pred_rt = [m for m in methods_with_rt if predicted_true_method[m]]  # All methods with modeled RT

    return methods_with_rt, methods_with_exp_rt, methods_with_pred_rt


def predict_bfg_rt(uq_comp_id, session, models_to_bfg, check_order, methods_with_rt):
    """
    Predicts missing BfG retention time (RT) for a given compound ID based on available data from other
    chromatographic methods (following an order of importance).

    Args:
        uq_comp_id (int)              : Compound ID used to query the CSL database.
        session (obj)                 : SQLAlchemy session object connected to the database.
        models_to_bfg (dict)          : Mapping of data sources to models for predicting BfG RTs.
        check_order (list of str)     : List of chrom. methods in order of importance to predict BfG RTs.
        methods_with_rt (list of str) : Chrom. methods with available RT data (both experimental and predicted).

    Returns:
        float or None: The predicted BfG RT, or None if no prediction could be made.
    """
    from sqlalchemy import func
    import logging

    logger = logging.getLogger(__name__)

    rt_bfg_pred = None  # Initialize predicted BfG RT variable

    # Predict missing BfG RT based on available data (in order of importance)
    for check_method in check_order:
        if check_method in methods_with_rt:
            rt_method = session.query(RetentionTime.rt).filter_by(
                compound_id=uq_comp_id, chrom_method=check_method).one_or_none()
            if rt_method:
                rt_bfg_pred = models_to_bfg[check_method](rt_method[0])
                logger.debug(f'Predicted BfG RT using experimental {check_method} RT for compound {uq_comp_id}')
                if rt_bfg_pred<0:
                    rt_bfg_pred = None
                else:
                    break

    # Check if BfG RT was successfully predicted
    if rt_bfg_pred:
        # Add predicted BfG RT to the session
        max_rt_id = session.query(func.max(RetentionTime.retention_time_id)).scalar()
        rt_db = RetentionTime(retention_time_id=max_rt_id + 1, rt=rt_bfg_pred, chrom_method=BASE_METHOD,
                              compound_id=uq_comp_id, predicted='TRUE')
        session.add(rt_db)
    else:
        logger.error(f'No experimental RT found to predict BfG RT for compound {uq_comp_id}')

    return rt_bfg_pred


def predict_rt(uq_comp_id, session, models_from_bfg, method_need_rt):
    """
    Predicts missing retention time (RT) for a given compound ID based on an available experimental or predicted BfG RT.

    Args:
        uq_comp_id (int)       : Compound ID used to query the CSL database.
        session (obj)          : SQLAlchemy session object connected to the database.
        models_from_bfg (dict) : Mapping of data sources to models for predicting RTs from BfG data.
        method_need_rt (str)   : Chromatographic method that needs RT prediction.

    Returns:
        float or None: The predicted RT, or None if no prediction could be made.
    """
    from sqlalchemy import func
    import logging

    logger = logging.getLogger(__name__)

    rt_pred = None

    # Predict missing RT based on BfG RT
    rt_bfg = session.query(RetentionTime.rt).filter_by(
        compound_id=uq_comp_id, chrom_method=BASE_METHOD).one_or_none()

    if rt_bfg:
        rt_pred = models_from_bfg[method_need_rt](rt_bfg[0])
        logger.debug(f'Predicted {method_need_rt} RT using {BASE_METHOD} RT for compound {uq_comp_id}')
        if rt_pred<0:
            rt_pred=None

        # Add predicted BfG RT to the session
        max_rt_id = session.query(func.max(RetentionTime.retention_time_id)).scalar()
        rt_db = RetentionTime(retention_time_id=max_rt_id + 1, rt=rt_pred, chrom_method=method_need_rt,
                              compound_id=uq_comp_id, predicted='TRUE')
        session.add(rt_db)

    return rt_pred


def recalculate_pred_rt(uq_comp_id, session, methods_with_exp_rt, methods_with_pred_rt, models_from_bfg, models_to_bfg,
                        check_order):
    """
    Predicts missing retention time (RT) for a given compound ID based on an available experimental or predicted BfG RT.

    Args:
        uq_comp_id (int)           : Compound ID used to query the CSL database.
        session (obj)              : SQLAlchemy session object connected to the database.
        methods_with_exp_rt (str)  : Data sources with experimental RT entry.
        methods_with_pred_rt (str) : Data sources with predicted RT entry.
        models_from_bfg (dict)     : Mapping of data sources to models for predicting RTs from BfG data.
        models_to_bfg (dict)       : Mapping of data sources to models for predicting BfG RTs.
        check_order (list of str)  : List of chrom. methods in order of importance to predict BfG RTs.

    Returns:
        recalc_comp_id (list of int): List of uq_comp_id that were recalculated.
    """
    from sqlalchemy import func

    rt_bfg_pred = None
    recalc_comp_id = []

    if BASE_METHOD in methods_with_pred_rt:
        # Recalculate bfg RT first based on available data; then predict all other non-experimental RTs.
        # Prefer experimental data > Prefer from first to last in check order
        exp_rt = list(set(methods_with_exp_rt) & set(check_order))  # Existing experimental RT sources (in check order)
        check_order_extended = exp_rt + check_order  # Prioritize sources with experimental RTs; If empty, goes through modeled RTs in check order
        for check_method in check_order_extended:
                rt_method = session.query(RetentionTime.rt).filter_by(
                    compound_id=uq_comp_id, chrom_method=check_method).one_or_none()
                if rt_method:
                    rt_bfg_pred = models_to_bfg[check_method](rt_method[0])
                    break

        # Replace predicted bfg RT in session by overwriting at RT ID
        if rt_bfg_pred:
            rt_id = session.query(RetentionTime.retention_time_id).filter_by(
                compound_id=uq_comp_id, chrom_method=BASE_METHOD).one_or_none()[0]

            # Check if the new predicted RT is different from the current one
            current_rt = session.query(RetentionTime.rt).filter_by(retention_time_id=rt_id).scalar()
            if current_rt != rt_bfg_pred and rt_bfg_pred > 0:
                rt_obj = session.query(RetentionTime).filter_by(retention_time_id=rt_id).one()
                rt_obj.rt = rt_bfg_pred
                recalc_comp_id.append(uq_comp_id)

        else:
            raise ValueError(f'No experimental RT found to predict BfG RT. '
                             f'Try to run <csl rtscan update path/to/CSL.db> first.')

        # Then recalculate all other predicted RTs
        for chrom_method in list(set(methods_with_pred_rt) - {BASE_METHOD}):
            # Predict missing RT based on bfg RT
            rt_pred = models_from_bfg[chrom_method](rt_bfg_pred)
            # Replace predicted RT in session by overwriting at RT ID
            rt_id = session.query(RetentionTime.retention_time_id).filter_by(
                compound_id=uq_comp_id, chrom_method=chrom_method).one_or_none()[0]

            # Check if the new predicted RT is different from the current one
            current_rt = session.query(RetentionTime.rt).filter_by(retention_time_id=rt_id).scalar()
            if current_rt != rt_pred and rt_pred > 0:
                rt_obj = session.query(RetentionTime).filter_by(retention_time_id=rt_id).one()
                rt_obj.rt = rt_pred
                recalc_comp_id.append(uq_comp_id)

    else:
        # Predict all existing predicted RTs using the existing experimental bfg RT (We assume it exists).
        for chrom_method in methods_with_pred_rt:
            # Get bfg RT
            rt_bfg = session.query(RetentionTime.rt).filter_by(
                compound_id=uq_comp_id, chrom_method=BASE_METHOD).one_or_none()
            if rt_bfg:
                # Predict missing RT based on bfg RT
                rt_pred = models_from_bfg[chrom_method](rt_bfg[0])
                # Replace predicted RT in session by overwriting at RT ID
                rt_id = session.query(RetentionTime.retention_time_id).filter_by(
                    compound_id=uq_comp_id, chrom_method=chrom_method).one_or_none()[0]

                # Check if the new predicted RT is different from the current one
                current_rt = session.query(RetentionTime.rt).filter_by(retention_time_id=rt_id).scalar()
                if current_rt != rt_pred and rt_pred > 0:
                    rt_obj = session.query(RetentionTime).filter_by(retention_time_id=rt_id).one()
                    rt_obj.rt = rt_pred
                    recalc_comp_id.append(uq_comp_id)

    return recalc_comp_id


def summarize_corrections_and_errors(uq_comp_ids, rt_pred_from_bfg_all, rt_pred_to_bfg_all, no_pred_rt_all,
                                     dupl_all, empty_pred_all):
    """
    Logs summary of errors and potential corrections that were collected in previous checks.

    Args:
        uq_comp_ids (list of int)          : All unique compound IDs.
        rt_pred_from_bfg_all (list of int) : Compounds where RT was predicted from BfG.
        rt_pred_to_bfg_all (list of int)   : Compounds where RT was predicted to BfG.
        no_pred_rt_all (list of int)       : Compounds where an RT could not be predicted for at least one method.
        dupl_all (list of int)             : Compounds with several RT entries for the same method (not corrected).
        empty_pred_all (list of int)       : Compounds with an empty "predicted" flag (not corrected).
    """
    import logging

    logger = logging.getLogger(__name__)

    logger.info('### Summary of errors and potential corrections')
    logger.info(f'Total unique compound IDs checked: {len(uq_comp_ids)}')
    if dupl_all:
        logger.warning(f'Duplicate RT entries for the same method (compounds skipped; please check manually): '
                       f'{len(dupl_all)} compound IDs: {dupl_all}')
    if empty_pred_all:
        logger.warning(f'Empty "predicted" flag (please check manually): '
                       f'{len(empty_pred_all)} compound IDs: {empty_pred_all}')
    if no_pred_rt_all:
        logger.error(f'RT could not be predicted for at least one method: '
                     f'{len(set(no_pred_rt_all))} compound IDs: {sorted(set(no_pred_rt_all))}')
    logger.info(f'Predicted RT based on BfG RT: {len(rt_pred_from_bfg_all)}')
    logger.info(f'Predicted BfG RT from other methods: {len(rt_pred_to_bfg_all)}')


def commit_changes_choice(path_csl, session):
    """
    Checks potential session changes and asks user for confirmation. Typing 'yes' commits session changes to the
    database file. Any other input will cancel the program. If no changes were made to the session or the user cancels
    the program, the session will be closes, and the previously created database (backup) file will be deleted.

    Args:
        path_csl (str) : Path to the CSL file.
        session (obj)  : SQLAlchemy session object connected to the database.
    """
    import logging

    logger = logging.getLogger(__name__)

    print('Commit changes to the CSL? \n  - Confirm by typing "yes" and press enter '
          '\n  - Cancel with any other input')
    choice = input()
    if choice == 'yes':
        session.commit()
        session.close()
        logger.info('Changes committed to the CSL.\nCSL path: {}'.format(path_csl))
    else:
        close_session_remove_file(path_csl, session)
        logger.info('Canceled by user. No changes to the CSL committed.')
