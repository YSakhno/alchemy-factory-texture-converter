import os
import struct

from . import globals
from .data_reader import DataReader, DataReaderError
from .image_writer import write_png
from .pf import PixelFormat
from .utils import print_message

# Offset of the texture header from the pixel format string
DIM_OFFSET = -struct.calcsize('<iii')


def extract_mip_level(reader, bulk_reader, level_idx, expected_width, expected_height, out_path, pixel_format):
    """
    Extracts a specific mipmap level from the data and saves it as a PNG.

    :param reader: The DataReader instance for the main asset file.
    :param bulk_reader: The DataReader instance for the bulk data (sidecar) file.
    :param level_idx: Index of the mipmap level to extract.
    :param expected_width: Expected width of this mipmap level.
    :param expected_height: Expected height of this mipmap level.
    :param out_path: Path where the resulting PNG will be saved.
    :param pixel_format: The pixel format to use for conversion.
    :return: An error message (if any).
    """
    try:
        stored_level_idx = reader.read_int32()
    except DataReaderError:
        return "Not enough data for level index"

    if stored_level_idx != level_idx:
        return f"Level index mismatch: expected {level_idx}, got {stored_level_idx}"

    # Determine which reader to use for pixel data
    chosen_reader = bulk_reader if bulk_reader.tell() < len(bulk_reader) else reader
    try:
        pixels = pixel_format.converter(chosen_reader, expected_width, expected_height)
    except DataReaderError as e:
        return str(e)

    try:
        w = reader.read_int32()
        h = reader.read_int32()
        d = reader.read_int32()
    except DataReaderError:
        return "Not enough data for dimensions"

    if w != expected_width or h != expected_height or d != 1:
        return f"Dimension mismatch: expected {expected_width}x{expected_height}x1, got {w}x{h}x{d}"

    write_png(out_path, expected_width, expected_height, pixels)
    return None


def convert_texture(uasset_path, out_dir):
    """
    Parses a .uasset file and converts its texture data to PNG files.

    :param uasset_path: Path to the input .uasset file.
    :param out_dir: Directory where the converted PNGs will be saved.
    """
    reader = DataReader.load_from_file(uasset_path)

    bulk_path = os.path.splitext(uasset_path)[0] + '.ubulk'
    bulk_reader = DataReader.load_from_file(bulk_path) if os.path.exists(bulk_path) else DataReader()

    # Find pixel format in data
    for pf in PixelFormat:
        pf_offset = reader.find(pf.signature)
        if pf_offset != -1:
            pixel_format = pf
            break
    else:
        print_message(f'Skipping {uasset_path}: supported pixel format not found')
        return False

    # Read dimensions
    dim_offset = pf_offset + DIM_OFFSET
    try:
        reader.seek(dim_offset)
        width = reader.read_int32()
        height = reader.read_int32()
    except DataReaderError:
        print_message(f'Skipping {uasset_path}: dimension offset invalid or not enough data')
        return False

    if width <= 0 or height <= 0 or width > 65536 or height > 65536:
        print_message(f'Skipping {uasset_path}: invalid dimensions ({width}x{height})')
        return False

    try:
        reader.seek(pf_offset + len(pixel_format.signature))
        reader.read_int32() # unused / irrelevant
        num_levels = reader.read_int32()
    except DataReaderError:
        print_message(f'Skipping {uasset_path}: not enough data for num_levels')
        return False

    if num_levels < 1:
        print_message(f'Skipping {uasset_path}: invalid number of mipmap levels ({num_levels})')
        return False

    name = os.path.splitext(os.path.basename(uasset_path))[0]

    curr_width, curr_height = width, height
    num_levels_to_convert = min(num_levels, globals.mip_level_limit + 1)

    for i in range(num_levels_to_convert):
        if i == 0:
            suffix = ""
        elif num_levels > 10:
            suffix = f"-mip{i:02d}"
        else:
            suffix = f"-mip{i}"

        out_path = os.path.join(out_dir, f"{name}{suffix}.png")

        error = extract_mip_level(reader, bulk_reader, i, curr_width, curr_height, out_path, pixel_format)
        if error:
            print_message(f"Error processing level {i} for {uasset_path}: {error}")
            return False

        curr_width = max(1, curr_width // 2)
        curr_height = max(1, curr_height // 2)

    if globals.mip_level_limit > 0:
        print_message(f'Converted to {name}.png ({width}x{height}; {num_levels_to_convert} mip-map levels)')
    else:
        print_message(f'Converted to {name}.png ({width}x{height})')
    return True
