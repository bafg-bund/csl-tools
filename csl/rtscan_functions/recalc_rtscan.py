from csl.config import WHITELIST_CHROM_METHOD
from csl.utils import *
from csl.rtscan_functions.operation_rtscan import OperationRtscan
from csl.rtscan_functions.utils.rtscan_utils import *


class RecalcRtscan(OperationRtscan):
    def rtscan(self):
        """Workflow for recalculating and replacing all non-experimental RTs in the CSL."""
        import logging
        import os
        import shutil
        from tqdm import tqdm

        logger = logging.getLogger(__name__)
        logger.info('Executing recalc rtscan workflow')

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

        # Initialize empty list
        recalc_comp_id_all = []

        # Loop through compound IDs to recalculate and replace predicted RT data
        with session.no_autoflush:
            for uq_comp_id in tqdm(uq_comp_ids):

                # Get chrom. methods names that have an experimental RT / predicted RT for the compound
                _, methods_with_exp_rt, methods_with_pred_rt = get_method_rt_info(
                    uq_comp_id, session, WHITELIST_CHROM_METHOD_LC)

                # Recalculate the predicted RTs for all chrom. methods based on available experimental RT data
                recalc_comp_id = recalculate_pred_rt(uq_comp_id, session, methods_with_exp_rt, methods_with_pred_rt,
                                                     models_from_bfg_to_x, models_from_x_to_bfg, check_order)
                recalc_comp_id_all.extend(recalc_comp_id)

            # Summarize the result
            logger.info('### Summary')
            logger.info(f'Total unique compound IDs checked: {len(uq_comp_ids)}')
            logger.info(f'Number of recalculated and updated predicted RTs: {len(recalc_comp_id_all)}')

            # Ask for user input and commit changes if confirmed. Ends the session.
            if len(recalc_comp_id_all) > 0:
                commit_changes_choice(new_path_csl, session)
            else:
                close_session_remove_file(new_path_csl, session)
                logger.info('No changes in current session detected.')

        logger.info('End of recalc rtscan workflow')
