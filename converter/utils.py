from . import globals


def print_message(message: str):
    """ Prints a message to standard output if not in silent mode."""
    if not globals.silent_mode:
        print(message)
