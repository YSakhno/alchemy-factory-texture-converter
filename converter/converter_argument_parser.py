import argparse
import os
import sys

from . import constants, globals


class ConverterArgumentParser(argparse.ArgumentParser):

    def __init__(self):
        """Initializes the ConverterArgumentParser with default settings and argument setup."""
        super().__init__(
            description='A tool to convert Unreal Engine asset (.uasset) files for the game Alchemy Factory into PNG format.',
            allow_abbrev=False,
            add_help=False,
        )
        self._setup_arguments()

    def parse_args(self, args=None, namespace=None):
        """Parses command-line arguments and sets global configuration variables."""
        args = super().parse_args(args, namespace)

        globals.input_dir = os.path.abspath(args.input_dir)
        globals.output_dir = os.path.abspath(args.output_dir) if args.output_dir else globals.input_dir
        globals.recursive_mode = args.recursive
        globals.compress_level = args.compress_level
        globals.mip_level_limit = args.mip_level
        globals.erase_transparent = args.erase_transparent
        globals.silent_mode = args.silent
        globals.fail_on_error_mode = args.fail_on_error
        return args

    def _setup_arguments(self):
        """Sets up command-line argument parsing and configuration for the converter."""
        self.add_argument('-i', '--input', dest='input_dir', default='.', help='Input directory containing .uasset files (default: current directory)')
        self.add_argument('-o', '--output', dest='output_dir', default=None, help='Output directory for PNG files (default: same as input directory)')
        self.add_argument('-r', '--recursive', action='store_true', help='Process directories recursively')
        self.add_argument('--compress-level', type=int, choices=range(0, 11), help='PNG compression level (0-10)')
        self.add_argument('--mip-level', type=int, default=0, help='Highest mip level to output (default: 0)')
        self.add_argument('--erase-transparent', action='store_true', help='Erase completely transparent pixels')
        self.add_argument('-s', '--silent', action='store_true', help='Perform conversion silently')
        self.add_argument('--fail-on-error', action='store_true', help='Fail and stop processing on first error')
        self.add_argument('-v', '--version', action='version', version=constants.APP_VERSION)
        self.add_argument('-h', '--help', action='store_true', help='Show this help message and exit')

    def error(self, message):
        """Prints an error message and exits the program."""
        print(constants.APP_NAME + ' v' + constants.APP_VERSION)
        print(constants.AUTHOR_AND_COPYRIGHT + '\n')
        sys.stdout.flush()
        sys.stderr.write(f'error: {message}\n')
        sys.stderr.flush()
        self.print_help()
        sys.exit(2)
