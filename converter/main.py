import os
import sys

from converter import globals
from converter.constants import APP_NAME, APP_VERSION, AUTHOR_AND_COPYRIGHT
from converter.converter_argument_parser import ConverterArgumentParser
from converter.logic import convert_texture
from converter.utils import print_message


def main():
    """
    Main entry point for the UI Asset Converter.
    Parses command-line arguments and orchestrates the conversion process.
    """
    parser = ConverterArgumentParser()

    # argparse will exit and show help/error if arguments are invalid
    try:
        args = parser.parse_args()
    except SystemExit as e:
        sys.exit(e.code)

    print_message(APP_NAME + ' v' + APP_VERSION)
    print_message(AUTHOR_AND_COPYRIGHT + '\n')
    if args.help:
        parser.print_help()
        sys.exit(0)

    if not os.path.isdir(globals.input_dir):
        print(f"Error: Input directory '{globals.input_dir}' does not exist", file=sys.stderr)
        sys.exit(1)

    os.makedirs(globals.output_dir, exist_ok=True)

    def list_files():
        if not globals.recursive_mode:
            yield globals.input_dir, [], [f for f in os.listdir(globals.input_dir) if os.path.isfile(os.path.join(globals.input_dir, f))]
        else:
            yield from os.walk(globals.input_dir)

    for root, dirs, files in list_files():
        uasset_files = [f for f in files if f.lower().endswith('.uasset')]
        if not uasset_files:
            continue

        if globals.recursive_mode:
            print_message(f'Processing directory {root}...')

        # Replicate directory structure
        rel_path = os.path.relpath(root, globals.input_dir)
        current_out_dir = os.path.abspath(os.path.join(globals.output_dir, rel_path))
        os.makedirs(current_out_dir, exist_ok=True)

        for name in uasset_files:
            uasset_path = os.path.join(root, name)
            if not convert_texture(uasset_path, current_out_dir) and globals.fail_on_error_mode:
                sys.exit(1)
