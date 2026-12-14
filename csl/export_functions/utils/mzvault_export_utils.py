from csl.export_functions.utils.export_utils import *
from dataclasses import dataclass
from typing import Optional, Union, List


def extract_experiment_chunk_mzvault(exp_id, chrom_method, csl_version, CSLTOOLS_VERSION, sql_data_dict):
    """
    Extracts data for a specific experiment id and formats data for mzVault (ThermoFisher) documents (.msp).

    Args:
        exp_id (int)           : Experiment ID used to query the database.
        chrom_method (str)     : Chromatographic method identifier.
        csl_version (str)      : Current version of the CSL database.
        CSLTOOLS_VERSION (str) : Current version of the python package.
        sql_data_dict (dict[int, SqlQueryResult(dataclass)]) : Mapping of exp_id to SqlQueryResult

    Returns:
        export_chunk (str) : Text chunk formatted for a single mzVault entry.
    """
    # SQL queries based on experiment ID
    SqlQueryResult = sql_data_dict.get(exp_id)
    if not SqlQueryResult:
        return None

    # Only export experiments that match the type (GC/LC) of the chromatographic method
    is_gc_method = "_gc" in chrom_method
    is_gc_experiment = SqlQueryResult.parameter.electron_energy is not None
    if is_gc_method != is_gc_experiment:
        return None

    # Format data to meet mzVault format requirements
    FormattedDataMzvault = extract_and_format_mzvault_data(exp_id, chrom_method, csl_version, CSLTOOLS_VERSION, SqlQueryResult)

    # Assemble text chunk for the mzVault entry
    export_chunk = build_export_chunk_mzvault(FormattedDataMzvault)

    return export_chunk


@dataclass
class FormattedDataMzvault:
    accession: str
    adduct: str
    authors: str
    cas: str
    ce: Optional[int]
    ee: Optional[int]
    comment_chunk: str
    compound_classes: Optional[Union[str, List[str]]]  # Can be a single str, a list of str, or None
    compound_name: str
    date: str
    def_centroided: str
    def_mslevel: str
    exact_mass: float
    formula: str
    frag_mode: str
    inchi: str
    inchikey: str
    pubchem_id: Optional[int]
    dsrc_copyright: str
    dsrc_license: Optional[str]
    instrument_name: str
    instrument_type: str
    ion_mode: str
    ionization: str
    nr_peaks: int
    precursor_charge: int
    precursor_mz: float
    rt: float
    pred: str
    rt_index: Optional[float]
    spectrum: list
    splash_code: str
    smiles: str
    title: str


def extract_and_format_mzvault_data(exp_id, chrom_method, csl_version, CSLTOOLS_VERSION, sql_data: SqlQueryResult):
    """
    Extracts, processes, and formats experimental data into a structured format for mzVault documents.

    Args:
        exp_id (int)           : Experiment ID used to query the database.
        chrom_method (str)     : Chromatographic method identifier.
        csl_version (str)      : Current version of the CSL database.
        CSLTOOLS_VERSION (str) : Current version of the python package.
        sql_data (dataclass)   : Dataclass containing experiment data and metadata.

    Returns:
          FormattedData (dataclass) : Dataclass containing the formatted data required for constructing the entry.
    """
    from datetime import datetime
    from rdkit import Chem
    from rdkit.Chem import Descriptors

    # Default configuration
    def_centroided = 'TRUE'
    def_mslevel = 'MS2'

    # Fragmentation data / Spectrum
    spectrum = get_spectrum(sql_data.fragments)  # Includes rel. intensities
    spectrum = format_spectrum_mzvault(spectrum)  # Rounding and removing zeros in intensity
    nr_peaks = len(spectrum)
    splash_code = get_splash_code(spectrum)

    # Experiment related
    precursor_mz = sql_data.experiment.mz
    adduct = sql_data.experiment.adduct
    precursor_charge = get_precursor_charge(sql_data.experiment.adduct)

    # Compute exact mass using RDKit
    mol = Chem.MolFromSmiles(sql_data.compound.smiles)
    exact_mass = round(Descriptors.ExactMolWt(mol), 4)

    # Compound related
    compound_name = sql_data.compound.name
    cas = sql_data.compound.cas
    smiles = sql_data.compound.smiles
    inchi = sql_data.compound.inchi
    inchikey = sql_data.compound.inchikey
    formula = sql_data.compound.formula
    compound_classes = get_compound_classes(sql_data.compound_groups)
    pubchem_id = sql_data.compound.pubchem_id

    # Retention time
    rt_entry = next(
        (entry for entry in sql_data.retention_time if entry.chrom_method == chrom_method),
        None
    )
    rt = rt_entry.rt
    pred = rt_entry.predicted
    if "_gc" in chrom_method:
        rt_index = next(
            (entry.rt for entry in sql_data.retention_time if entry.chrom_method == "retention_index_kovats"),
            None
        )
    else:
        rt_index = None

    # Parameter related
    if sql_data.parameter.ce:
        ce = int(sql_data.parameter.ce)
        ce_unit = sql_data.parameter.ce_unit
        ee = None
        ee_unit = None
    else:
        ee = int(sql_data.parameter.electron_energy)
        ee_unit = sql_data.parameter.electron_energy_unit
        ce = None
        ce_unit = None
    instrument_type = sql_data.parameter.instrument.split()[0]
    instrument_name = " ".join(sql_data.parameter.instrument.split()[1:])
    ionization = sql_data.parameter.ionisation
    ion_mode = get_ion_mode_mzvault(sql_data.parameter.polarity)
    frag_mode = sql_data.parameter.collision_type

    # Legal stuff
    authors, dsrc_copyright, contrib_prefix, dsrc_license = get_contributors_copyright(sql_data.data_src)
    if not authors:
        raise ValueError(f"Unknown contributor for experiment ID {exp_id}. Check link to table data_source in CSL.")

    # Construct title
    if ce:
        title = f"{sql_data.compound.name}; {sql_data.parameter.instrument.split()[0]}; {def_mslevel}; {ce} {ce_unit}"
    else:
        title = f"{sql_data.compound.name}; {sql_data.parameter.instrument.split()[0]}; {def_mslevel}; {ee} {ee_unit}"

    # Current date
    date = datetime.now().strftime('%Y.%m.%d')

    # Unique experiment identifier
    accession = f"{exp_id}"

    # Comments
    comment_chunk = "".join(filter(None, [
        f"COMMENT: CONFIDENCE Reference Standard (Level 1)\n",
        f"COMMENT: Chromatography method: {chrom_method}\n",
        f"COMMENT: Export with csl-tools {CSLTOOLS_VERSION} and CSL_v{csl_version}\n"
        ]))

    return FormattedDataMzvault(accession, adduct, authors, cas, ce, ee, comment_chunk, compound_classes, compound_name,
                               date, def_centroided, def_mslevel, exact_mass, formula, frag_mode, inchi, inchikey,
                                pubchem_id, dsrc_copyright, dsrc_license, instrument_name, instrument_type, ion_mode, ionization,
                               nr_peaks, precursor_charge, precursor_mz, rt, pred, rt_index, spectrum, splash_code, smiles, title)


def build_export_chunk_mzvault(f_data: FormattedDataMzvault):
    """
    Assembles the text chunk in the required order.

    Args:
        f_data (dataclass) : Dataclass containing the relevant formatted data.

    Returns:
        export_chunk (str) : Formatted text chunk for the mzVault document.
    """
    # Creating export text chunk
    export_chunk = "".join(filter(None, [
         f"NAME: {f_data.compound_name}\n",
         f"ACCESSION: {f_data.accession}\n",
         f"RECORD_TITLE: {f_data.title}\n",
         f"DATE: {f_data.date}\n",
         f"AUTHORS: {f_data.authors}\n",
         f"LICENSE: {f_data.dsrc_license}\n",
         f"COPYRIGHT: {f_data.dsrc_copyright}\n",
         f"{f_data.comment_chunk}" if f_data.comment_chunk else None,
         f"COMPOUNDCLASS: {f_data.compound_classes}\n" if f_data.compound_classes else f"COMPOUNDCLASS: \n",
         f"PUBCHEM_ID: {f_data.pubchem_id}\n",
         f"FORMULA: {f_data.formula}\n",
         f"EXACT_MASS: {f_data.exact_mass}\n",
         f"CENTROIDED: {f_data.def_centroided}\n",
         f"SMILES: {f_data.smiles}\n",
         f"INCHI: {f_data.inchi}\n",
         f"CASNO: {f_data.cas}\n",
         f"INCHIKEY: {f_data.inchikey}\n",
         f"INSTRUMENT: {f_data.instrument_name}\n",
         f"INSTRUMENTTYPE: {f_data.instrument_type}\n",
         f"MS_TYPE: {f_data.def_mslevel}\n",
         f"ION_MODE: {f_data.ion_mode}\n",
         f"COLLISION_ENERGY: {f_data.ce}\n" if f_data.ce else f"ELECTRON_ENERGY: {f_data.ee}\n",
         f"FRAGMENTATION_MODE: {f_data.frag_mode}\n",
         f"IONIZATION: {f_data.ionization}\n",
         f"RETENTIONTIME: {f_data.rt}\n",
         f"PREDICTED_RT: {f_data.pred}\n",
         f"RETENTIONINDEX_KOVATS: {f_data.rt_index}\n" if f_data.rt_index else None,
         f"PRECURSORMZ: {f_data.precursor_mz}\n",
         f"PRECURSORTYPE: {f_data.adduct}\n",
         f"PRECURSOR_CHARGE: {f_data.precursor_charge}\n",
         f"SPLASH: {f_data.splash_code}\n",
         f"Num Peaks: {f_data.nr_peaks}\n",
         ]))

    # Add the spectrum data
    for mz, intensity in f_data.spectrum:
        export_chunk += f"{mz} {intensity}\n"

    return export_chunk


def format_spectrum_mzvault(spectrum):
    """Removes entries with intensity-values of zero and rounding values for m/z and intensity."""
    # Remove zeros in intensity
    spectrum_nozero = [entry for entry in spectrum if entry[1] != 0]
    # Round values to 4 decimals for mz and intensity.
    formatted_spectrum = [(round(mz,4), round(intensity,4)) for (mz, intensity) in spectrum_nozero]
    return formatted_spectrum


def get_ion_mode_mzvault(pol):
    """Returns the mzVault-specific format for polarity information based on the CSL-specific format."""
    if pol == 'pos':
        ion_mode = 'Positive'
    elif pol == 'neg':
        ion_mode = 'Negative'
    else:
        raise ValueError(f"Unknown polarity format {pol}.")
    return ion_mode
