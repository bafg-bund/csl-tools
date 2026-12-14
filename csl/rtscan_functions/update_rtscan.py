from csl.config import WHITELIST_CHROM_METHOD
from csl.utils import *
from csl.rtscan_functions.operation_rtscan import OperationRtscan
from csl.rtscan_functions.utils.rtscan_utils import *
from csl.rtscan_functions.utils.rtscan_config import *


class UpdateRtscan(OperationRtscan):
    def rtscan(self):
        """Workflow for adding missing non-experimental retention times (RT) and reporting errors in associated entries in the CSL."""
        import logging
        import os
        import shutil
        from tqdm import tqdm

        logger = logging.getLogger(__name__)
        logger.info('Executing update rtscan workflow')

        # Load RT models
        models_from_bfg_to_x, models_from_x_to_bfg = load_rt_models()

        # Get list of chrom. methods in order of importance to predict BfG RT
        check_order = check_order_pred_bfg_rt()

        # Backup the database file with updated filename
        filename = os.path.basename(self.path_csl)
        release_type = 'minor'  # Fixed release type for rtscan operations
        updated_filename = update_version_filename(filename, release_type)
        new_path_csl = str(os.path.join(os.path.dirname(self.path_csl), updated_filename))
        shutil.copy(self.path_csl, new_path_csl)

        # Connect to the database
        session = create_session(new_path_csl)

        # Get list of all (non-GC) unique compound IDs
        uq_comp_ids = get_unique_non_gc_comp_ids(session)

        # Filter for non-GC data sources
        WHITELIST_CHROM_METHOD_LC = [method for method in WHITELIST_CHROM_METHOD if "_gc" not in method]

        # Checks that only report (nothing is corrected, as there is no ground truth for the flag anymore)
        dupl_all = get_comp_ids_duplicate_rt(session, WHITELIST_CHROM_METHOD_LC)
        empty_pred_all = get_comp_ids_empty_predicted(session, WHITELIST_CHROM_METHOD_LC)

        # Initialize empty lists
        (pred_from_bfg_all, pred_to_bfg_all, no_pred_rt_all) = [], [], []

        for uq_comp_id in tqdm(uq_comp_ids):
            # Skip compounds with duplicate RT entries, as the queries below expect one entry per method
            if uq_comp_id in dupl_all:
                continue

            # Get chrom. methods names that have any RT / experimental RT / predicted RT for the compound
            methods_with_rt, methods_with_exp_rt, methods_with_pred_rt = get_method_rt_info(
                uq_comp_id, session, WHITELIST_CHROM_METHOD_LC)

            # Predict BfG RT if missing
            if BASE_METHOD not in methods_with_rt:
                rt_bfg_pred = predict_bfg_rt(uq_comp_id, session, models_from_x_to_bfg, check_order, methods_with_rt)
                if rt_bfg_pred:
                    methods_with_rt.append(BASE_METHOD)
                    pred_to_bfg_all.append(uq_comp_id)

            # Predict all other missing methods from BfG
            for method_need_rt in [m for m in WHITELIST_CHROM_METHOD_LC if m not in methods_with_rt]:
                rt_pred = predict_rt(uq_comp_id, session, models_from_bfg_to_x, method_need_rt)
                if rt_pred:
                    pred_from_bfg_all.append(uq_comp_id)
                else:
                    no_pred_rt_all.append(uq_comp_id)

        # Summarize the result
        summarize_corrections_and_errors(uq_comp_ids, pred_from_bfg_all, pred_to_bfg_all, no_pred_rt_all,
                                         dupl_all, empty_pred_all)

        # Check if the session was modified
        if pred_to_bfg_all or pred_from_bfg_all:
            # Ask for user input and commit changes if confirmed. Ends the session.
            commit_changes_choice(new_path_csl, session)
        else:
            close_session_remove_file(new_path_csl, session)
            logger.info('No changes in current session detected.')

        logger.info('End of update rtscan workflow')
