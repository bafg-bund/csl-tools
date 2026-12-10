# """
# Main entry point for the CSL Operations Program.
#
# This script provides command-line interface options for processing and importing MS2 data files from various
# formats and exporting the Collective Spectral Library (CSL) in different formats.
#
# Commands:
#     process : Processes MS2 data files based on the format and imports the data into the CSL database.
#     export  : Exports the CSL to the specified formats.
#     rtscan  : Operates on retention time data stored in the CSL.
#
# Usage:
#     python main.py <command> [options]
# """
from argparse import ArgumentParser, Namespace
from csl.main_functions.process import process_data
from csl.main_functions.export import export_data
from csl.main_functions.rtscan import scan_rt
from csl.config import WHITELIST_DATA_SOURCE, WHITELIST_CHROM_METHOD
from tkinter import Tk
from tkinter.filedialog import askopenfilenames, askopenfilename


def select_data_files():
    """Opens a file dialog to select one or more files."""
    root = Tk()
    root.withdraw()  # Hide the root window
    fpaths = askopenfilenames(title="Select one or more data files")
    root.destroy()
    return list(fpaths)


def select_one_file(sel_file_str):
    """Opens a file dialog to select one file."""
    root = Tk()
    root.withdraw()  # Hide the root window
    fpath = askopenfilename(title=f"Select {sel_file_str}")
    root.destroy()
    return fpath


# Prepare the argument parser
parser = ArgumentParser(
    usage='python main.py <command> [options]',
    description='This program handles operations associated with the Collective Spectral Library (CSL).'
)

# Add subparsers to define various commands
subparsers = parser.add_subparsers(dest='command', help='Available commands')

# Define 'process' command and its arguments
process_parser = subparsers.add_parser('process', help='Processes MS2 data files from a specified format and imports the data into the CSL')

process_parser.add_argument('format', type=str, choices=['mbank', 'mzvault', 'libview', 'gcdata'],
                            help='Specify import format')
process_parser.add_argument('path_csl', type=str, help='Path to CSL file')
process_parser.add_argument('path_data', type=str, nargs='?',
                            help='Path to data file or directory. Default: Opens dialog to select files')
process_parser.add_argument('path_config', type=str, nargs='?', help='Path to configuration file (YAML)')
process_parser.add_argument('--path_extra', type=str, help='Path to supplementary data file '
                                                           '(compound name and retention time; CSV UTF-8 semicolon-separated)')

# Define 'export' command and its arguments
export_parser = subparsers.add_parser('export', help='Exports the CSL to various formats')
export_parser.add_argument('format', type=str, choices=['mzvault', 'envi', 'mbank', 'libview', 'sqlite'],
                           help='Specify export format')
export_parser.add_argument('path_csl', type=str, help='Path to CSL file')
export_parser.add_argument('path_out', type=str, help='Path to the directory where the exported file(s) will be saved.')
export_parser.add_argument('--chrom_method', type=str, nargs='+', choices=[*WHITELIST_CHROM_METHOD, 'all'],
                           default = ['all'], metavar='METHOD',
                           help=f'(Optional) Chromatographic method(s). RT-data of these methods will be exported. '
                                f'Choices: {", ".join([*WHITELIST_CHROM_METHOD, "all"])}. '
                                f'Default: all. For format "mbank", exactly one method must be given. '
                                f'Ignored for format "sqlite".')
export_parser.add_argument('--data_source', type=str, nargs='+', choices=[*WHITELIST_DATA_SOURCE, 'all'],
                           default= ['all'], metavar='SOURCE',
                           help=f'(Optional) Subset by data source(s). '
                                f'Choices: {", ".join([*WHITELIST_DATA_SOURCE, "all"])}. Default: all. '
                                f'Used for formats "mbank" (exactly one source must be given) and "sqlite"; '
                                f'ignored for other formats (always all).')

# Define 'rtscan' command and its arguments
rtscan_parser = subparsers.add_parser('rtscan', help='Operates on retention time data in the CSL')
rtscan_parser.add_argument('operation', type=str, choices=['update', 'recalc'], help='Specify operation type',)
rtscan_parser.add_argument('path_csl', type=str, help='Path to CSL file')

def main():
    # Parse the command-line arguments
    args: Namespace = parser.parse_args()

    # Execute functions based on the command type
    if args.command == 'process':
        if not args.path_data:
            file_paths = select_data_files()
            if not file_paths:
                process_parser.error('No files selected.')
            args.path_data = file_paths
        if not args.path_config:
            file_path = select_one_file('configuration file (.yaml)')
            if not file_path:
                process_parser.error('No file selected.')
            args.path_config = file_path
        if args.format == 'libview':
            if not args.path_extra:
                file_path = select_one_file('supplementary file containing compound name and retention time (.csv)')
                if not file_path:
                    process_parser.error('No file selected.')
                args.path_extra = file_path
        process_data(args.format, args.path_csl, args.path_data, args.path_config, args.path_extra)

    elif args.command == 'export':
        if args.format == 'mbank':
            if len(args.chrom_method) != 1 or 'all' in args.chrom_method:
                export_parser.error('mbank export requires exactly one --chrom_method (not "all").')
            if len(args.data_source) != 1 or 'all' in args.data_source:
                export_parser.error('mbank export requires exactly one --data_source (not "all").')
        elif args.format != 'sqlite' and args.data_source != ['all']:
            print(f'Note: --data_source is ignored for format "{args.format}" (all sources are exported).')
            args.data_source = ['all']
        if args.format == 'sqlite' and args.chrom_method != ['all']:
            print('Note: --chrom_method is ignored for format "sqlite".')
            args.chrom_method = ['all']
        export_data(args.format, args.path_csl, args.path_out, args.chrom_method, args.data_source)

    elif args.command == 'rtscan':
        scan_rt(args.operation, args.path_csl)

if __name__ == "__main__":
    main()
