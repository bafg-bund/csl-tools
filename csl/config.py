# Set default configurations here
import os

# Python package version
CSLTOOLS_VERSION = '1.1.0'

# Root directory of the project
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# List of available data sources
WHITELIST_DATA_SOURCE = ['bfg', 'uba', 'lfuby', 'lubw', 'lanuk']

# List of available chromatographic methods
# LC methods ".._rp1"; GC methods ".._gc1".
# Different rules may apply for GC methods downstream (e.g., excluded from rtscan functions; or different metadata rules)
WHITELIST_CHROM_METHOD = ['bfg_nts_rp1', 'uba_nts_rp1', 'lfuby_nts_rp1', 'lubw_nts_rp1', 'lanuk_nts_rp1',
                             'icpr_nts_rp1', 'bfg_nts_gc1']

# Dictionary with pairs of instrument name and instrument type as they should appear in the CSL
# Functions as whitelist when importing data
WHITELIST_INSTR_NAME_TYPE = {
    'TripleTOF 5600 SCIEX': 'LC-ESI-QTOF',
    'TripleTOF 6600 SCIEX': 'LC-ESI-QTOF',
    'QExactive Thermo': 'LC-ESI-Orbitrap',
    'Agilent 6500 Series Q-TOF': 'LC-ESI-QTOF',
    'TripleTOF X500R SCIEX': 'LC-ESI-QTOF',
    'ZenoTOF 7600 SCIEX': 'LC-ESI-QTOF',
    'Exploris 240 Thermo': 'LC-ESI-Orbitrap',
    'Exploris 60K Thermo': 'GC-EI-Orbitrap',
}

# Whitelists for various parameters (simple quality assurance)
WHITELIST_IONIZATION_TYPE = ['ESI', 'APCI', 'APPI', 'EI', 'CI']
WHITELIST_COLLISION_TYPE = ['HCD', 'Q', 'CID', 'in-source']
WHITELIST_ISOTOPE = ['monoisotopic', 'polyisotopic', '37Cl', '37Cl2', '37Cl81Br']
WHITELIST_CE_UNIT = ['V']
WHITELIST_EE_UNIT = ['eV']
