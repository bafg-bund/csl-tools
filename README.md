# Tools for the Collective Spectral Library (CSL)

## Name
csl-tools

## Description
Import, export, and curate spectral data for the Collective Spectral Library (CSL).

![Image](https://github.com/user-attachments/assets/b4a484ed-dc52-4670-9a6b-9fb748911e48)

## Background
The Collective Spectral Library (CSL) is a database containing a collection of reference spectra generated using 
high-resolution tandem mass spectrometry (HRMS²). 

The CSL is built collaboratively and currently includes reference spectra provided by:
- [Federal Institute of Hydrology](https://www.bafg.de) (Bundesanstalt für Gewässerkunde, BfG), Koblenz, Germany
- [Bavarian Environment Agency](https://www.lfu.bayern.de) (Bayerisches Landesamt für Umwelt, LfU Bayern), Augsburg, Germany
- [German Environment Agency](https://www.umweltbundesamt.de) (Umweltbundesamt, UBA), Berlin, Germany
- [Baden-Württemberg State Institute for the Environment](https://www.lubw.baden-wuerttemberg.de) (Landesanstalt für Umwelt Baden-Württemberg, LUBW), Karlsruhe, Germany
- [North Rhine-Westphalia Office of Nature, Environment and Climate](https://www.lanuk.nrw.de/) (Landesamt für Natur, Umwelt und Klima Nordrhein-Westfalen, LANUK), Duisburg, Germany

The CSL enables retrospective screening of environmental samples as part of Non-Target Screening (NTS) efforts. 
It is integrated into the open analysis workflow [ntsworkflow](https://github.com/bafg-bund/ntsworkflow) <sup>[1]</sup>, 
which supports matching of experimental MS² data with verified reference spectra. It is also connected to 
[NTSPortal](https://ntsportal.bafg.de) <sup>[2]</sup>, a platform for processing, archiving and visualizing NTS data to 
support the identification and assessment of trace contaminants in surface waters.

We continuously expand the CSL to improve its utility. 
The latest CSL file is available at: https://doi.org/10.5281/zenodo.16901589.

For more information or to contribute spectral reference data, check out the section [Contribution (spectral data)](#contribution-spectral-data)
and feel free to contact us at `ntsportal@bafg.de`.

><sup>**[1]** Jewell KS, Kunkel U, Ehlig B, et al. Comparing mass, retention time and tandem mass spectra as criteria 
> for the automated screening of small molecules in aqueous environmental samples analyzed by liquid 
> chromatography/quadrupole time-of-flight tandem mass spectrometry. Rapid Commun Mass Spectrom. 2020; 34:e8541. 
> [https://doi.org/10.1002/rcm.8541](https://doi.org/10.1002/rcm.8541)  
**[2]** Jewell, K.S., Hermes, N., Prodöhl, F. et al. Development of a retrospective processing and data aggregation 
> platform for non-target screening of surface waters. Environ Sci Eur (2026). 
> [https://doi.org/10.1186/s12302-026-01477-7](https://doi.org/10.1186/s12302-026-01477-7)

## Installation
```
pip install git+https://github.com/bafg-bund/csl-tools.git
```

## Development
To contribute to the development or to run the project in development mode:
1. Clone the repository
    ```
    git clone https://github.com/bafg-bund/csl-tools.git
    cd csl-tools
    ```
2. Create a virtual environment
    ```
    python -m venv .venv
    ```
3. Activate the virtual environment
    - Windows (Git Bash): `source .venv/Scripts/activate`
    - Windows (cmd.exe): `.venv\Scripts\activate.bat`
    - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
    - Linux / macOS: `source .venv/bin/activate`

4. Install the package and dependencies in editable mode
    ```
    pip install -e ".[dev]"
    ```
5. Run tests
    ```
    pytest
    ```

## Contribution (source code)
If you run into issues or have ideas for improvement, feel free to contact us.

To make changes, please create a new branch and open a pull request to the `dev` branch.

## Contribution (spectral data)
To contribute spectral data to the CSL, please refer to [this guideline](docs/SOP_contribution_spectra.md).  
Currently, the package can process:

- mzVault-based export files (_Thermo Fisher Scientific; Version 2.3.64.0 and 2.3.45.15_)
- LibraryView-based export files (_SCIEX; Version 1.8_) 
- MassBank documents (_Version 2.6.0_)

Note that all spectral data will be periodically published under the `CC BY 4.0` license on Zenodo.  
However, experimental data entries in the CSL and CSL-export files remain linked to contributor information, 
including author names, affiliations, and copyright statements.

## Usage
The package provides both a Command-Line Interface (CLI) and a Python API for operations on the CSL.  

After installation, you can run the CLI using:
```
csl <command> <arguments>
```
Alternatively, use the functions directly in Python:
```python
import csl
csl.export_data(...)
csl.process_data(...)
csl.scan_rt(...)
```

### Available commands:
- [process](#process) &#8594; Processing of MS2 data files.
- [export](#export) &#8594; Exporting the CSL in various formats.
- [rtscan](#rtscan) &#8594; Curation of retention time data.

You can either run the tools via terminal commands or import and run the corresponding functions in a Python script.

### `process`
Processes MS2 data files from a specified format and imports data into the CSL.
```
csl process <format> <path_csl> <path_data> <path_config> <--path_extra>
```

#### Arguments
- `format`: Specify import format.   
Choose from:
  - `mbank`: MassBank documents.
  - `mzvault`: mzVault-based data files.
  - `libview`: LibraryView-based data files.
- `path_csl`: Path to the CSL file.
- `path_data`: Path to the data file or directory (Default: Opens dialog to select files).
- `path_config`: Path to configuration file (YAML).
- `--path_extra`: (Optional, `libview` only) 
Path to a supplementary file (CSV UTF-8 semicolon-separated) containing compound names and retention times required for 
the import of LibraryView-based files. (Default: Opens dialog to select file)

#### Examples
Process data exported from mzVault as NIST MSP file (.msp).
```
csl process mzvault path/CSL.db path/data.msp path/config.yaml
```
```python
from csl import process_data
process_data(format='mzvault', path_csl='path/CSL.db', path_data='path/data.msp', path_config='path/config.yaml')
```
Process data exported from LibraryView as SDF file (.sdf).
```
csl process libview path/CSL.db path/data.sdf path/config.yaml --path_extra path/extra_file.csv
```
```python
from csl import process_data
process_data(format='libview', path_csl='path/CSL.db', path_data='path/data.sdf', path_config='path/config.yaml', path_extra='path/extra_file.csv')
```

### `export`
Exports the CSL to the specified format.  
```
csl export <format> <path_csl> <path_out> <--chrom_method> <--data_source>
```

#### Arguments
- `format`: Specify the export format.   
Choose from:
  - `mzvault`: NIST/MSP export format (e.g., for importing to mzVault).
  - `envi`: enviMass export format.
  - `mbank`: MassBank export format.
  - `libview`: LibraryView export format.
  - `sqlite`: SQLite export format (used to subset the CSL by one or more data sources).
- `path_csl`: Path to the CSL file.
- `path_out`: Path to the directory where the exported file(s) will be saved.
- `--chrom_method`: (Optional) Chromatographic method(s). RT-data of these methods will be exported. 
Choose one or more from the following list. For format 'mbank', exactly one method must be given. Ignored for format 'sqlite'.
  - `bfg_nts_rp1`
  - `lfuby_nts_rp1`
  - `uba_nts_rp1`
  - `lubw_nts_rp1`
  - `lanuk_nts_rp1`
  - `icpr_nts_rp1`
  - `bfg_nts_gc1`
  - `all`: Export all (Default)
- `--data_source`: (Optional) Data source(s) for subsetting the CSL data before exporting. 
For format 'mbank', exactly one data source must be given. Ignored for formats other than 'mbank' and 'sqlite'. 
Choose one or more from:
  - `bfg`: Federal Institute of Hydrology
  - `lfuby`: Bavarian Environment Agency
  - `uba`: German Environment Agency
  - `lubw`: Baden-Württemberg State Institute for the Environment
  - `lanuk`: North Rhine-Westphalia Office of Nature, Environment and Climate
  - `all`: No subsetting (Default)

#### Example
Exports the CSL into the NIST/MSP format, including RT-data of the chrom. methods 'bfg_nts_rp1' and 'uba_nts_rp1'.
```
csl export mzvault path/CSL.db path/output_dir --chrom_method bfg_nts_rp1 uba_nts_rp1
```
```python
from csl import export_data
export_data(format='mzvault', path_csl='path/CSL.db', path_out='path/output_dir', chrom_method=['bfg_nts_rp1', 'uba_nts_rp1'])
```

Exports all CSL-files into the NIST/MSP format.
```
csl export mzvault path/CSL.db path/output_dir
```
```python
from csl import export_data
export_data(format='mzvault', path_csl='path/CSL.db', path_out='path/output_dir')
```

Exports CSL-files from the data source 'bfg' into the MassBank format, including RT-data of the chrom. method 'bfg_nts_rp1'.
```
csl export mbank path/CSL.db path/output_dir --chrom_method bfg_nts_rp1 --data_source bfg
```
```python
from csl import export_data
export_data(format='mbank', path_csl='path/CSL.db', path_out='path/output_dir', chrom_method='bfg_nts_rp1', data_source='bfg')
```

### `rtscan`
Operates on retention-time data stored in the CSL.  
```
csl rtscan <operation> <path_csl>
```

#### Arguments
- `operation`: Specify the operation. Choose from:
  - `update`: Adds missing non-experimental retention times using available experimental data and corrects errors in associated entries in the CSL.
  - `recalc`: Recalculates and replaces all non-experimental retention times using available experimental data in the CSL.
- `path_csl`: Path to CSL file.

#### Example
```
csl rtscan update path/CSL.db
```
```python
from csl import scan_rt
scan_rt(operation='update', path_csl='path/CSL.db')
```

### Notes
- For file paths with spaces, enclose them in quotes, e.g., `"C:\My Documents\data.msp"`.
- Use the --help/-h flag with any command to see additional usage information, e.g., `csl export --help`

## Authors
Ole Lessmann, Björn Ehlig, Kevin S. Jewell, Arne Wick

## License
Copyright 2026 Federal Institute of Hydrology (Bundesanstalt für Gewässerkunde).

This package is licensed under the [GNU General Public License v3.0](LICENSE).
