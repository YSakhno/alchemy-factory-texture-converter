import argparse
import os
import struct
import sys

from PIL import Image

# This utility's name
APP_NAME = 'UI Asset Converter for Alchemy Factory'
APP_VERSION = '1.0'
AUTHOR_AND_COPYRIGHT = 'Copyright (c) 2026 Yurii Sakhno'

PIXEL_FORMAT_B8G8R8A8 = b'\x0C\x00\x00\x00PF_B8G8R8A8\x00'
PIXEL_FORMAT_DXT5 = b'\x08\x00\x00\x00PF_DXT5\x00'

# Offset of the texture header from the pixel format string
DIM_OFFSET = -struct.calcsize('<iii')
INTEGER_SIZE = struct.calcsize('<i')


# Global configuration variables
input_dir: str = '.'
output_dir: str | None = None
recursive_mode = False
compress_level: int | None = None
mip_level_limit = 0
erase_transparent = False
silent_mode = False
fail_on_error_mode = False


def log(message: str):
    """ Prints a message to standard output if not in silent mode."""
    if not silent_mode:
        print(message)


def write_png(path, width, height, bgra):
    """
    Writes BGRA image data to a PNG file.

    :param path: Path to the output PNG file.
    :param width: Width of the image.
    :param height: Height of the image.
    :param bgra: Raw BGRA pixel data.
    """
    # Convert BGRA → RGBA
    rgba = bytearray()
    for i in range(0, len(bgra), 4):
        b, g, r, a = bgra[i:i+4]
        # Clean up the image data for completely invisible pixels
        if erase_transparent and a == 0:
            r = g = b = 0
        rgba.extend((r, g, b, a))

    img = Image.frombytes('RGBA', (width, height), bytes(rgba))
    save_kwargs = {}
    if compress_level is not None:
        save_kwargs['compress_level'] = max(9, compress_level)
        if compress_level > 9:
            save_kwargs['optimize'] = True
    img.save(path, 'PNG', **save_kwargs)


def decode_dxt5(data, width, height):
    """
    Decodes DXT5 compressed image data into BGRA format.

    :param data: Compressed DXT5 data.
    :param width: Image width.
    :param height: Image height.
    :return: The decoded image data in BGRA format.
    """
    bgra = bytearray(width * height * 4)
    offset = 0

    for y_block in range(0, height, 4):
        for x_block in range(0, width, 4):
            if offset + 16 > len(data):
                break

            # Alpha block
            a0, a1 = data[offset:offset + 2]
            a_bits = int.from_bytes(data[offset + 2:offset + 8], 'little')
            offset += 8

            alphas = [0] * 8
            alphas[0] = a0
            alphas[1] = a1
            if a0 > a1:
                for i in range(6):
                    alphas[i+2] = ((6 - i) * a0 + (i + 1) * a1) // 7
            else:
                for i in range(4):
                    alphas[i+2] = ((4 - i) * a0 + (i + 1) * a1) // 5
                alphas[7] = 255

            # Color block
            c0, c1 = struct.unpack_from('<HH', data, offset)
            c_bits, = struct.unpack_from('<I', data, offset + 4)
            offset += 8

            def rgb565_to_888(c):
                r = ((c >> 11) & 0x1F) << 3
                g = ((c >> 5) & 0x3F) << 2
                b = ((c >> 0) & 0x1F) << 3
                return [r | (r >> 5), g | (g >> 6), b | (b >> 5)]

            components = [[0, 0, 0]] * 4
            components[0] = rgb565_to_888(c0)
            components[1] = rgb565_to_888(c1)
            if c0 > c1:
                components[2] = [(2 * components[0][i] + 1 * components[1][i]) // 3 for i in range(3)]
                components[3] = [(1 * components[0][i] + 2 * components[1][i]) // 3 for i in range(3)]
            else:
                components[2] = [(components[0][i] + components[1][i]) // 2 for i in range(3)]

            for i in range(16):
                x = x_block + i % 4
                y = y_block + i // 4
                if x < width and y < height:
                    pixel_color = components[(c_bits >> (i * 2)) & 0x03]
                    pixel_idx = (y * width + x) * 4
                    # Store components in reverse order (BGR), because that's what write_png expects
                    bgra[pixel_idx + 0] = pixel_color[2]
                    bgra[pixel_idx + 1] = pixel_color[1]
                    bgra[pixel_idx + 2] = pixel_color[0]
                    bgra[pixel_idx + 3] = alphas[(a_bits >> (i * 3)) & 0x07]

    return bgra


def extract_mip_level(data, offset, level_idx, expected_width, expected_height, out_path, is_dxt5=False):
    """
    Extracts a specific mipmap level from the data and saves it as a PNG.

    :param data: The full binary data of the .uasset file.
    :param offset: Current byte offset in the data.
    :param level_idx: Index of the mipmap level to extract.
    :param expected_width: Expected width of this mipmap level.
    :param expected_height: Expected height of this mipmap level.
    :param out_path: Path where the resulting PNG will be saved.
    :param is_dxt5: Whether the pixel data is in DXT5 format.
    :return: A tuple containing the new offset (after successfully extracting the mip level)
     and an error message (if any).
    """
    if offset + INTEGER_SIZE > len(data):
        return None, "Not enough data for level index"

    stored_level_idx, = struct.unpack_from('<i', data, offset)
    if stored_level_idx != level_idx:
        return None, f"Level index mismatch: expected {level_idx}, got {stored_level_idx}"
    offset += INTEGER_SIZE

    if is_dxt5:
        # DXT5 blocks are 4x4 pixels and take 16 bytes, size is 1 byte per pixel on average.
        # But still need to ensure dimensions are multiples of 4 for block calculation.
        blocks_x = (expected_width + 3) // 4
        blocks_y = (expected_height + 3) // 4
        pixel_data_size = blocks_x * blocks_y * 16
    else:
        pixel_data_size = expected_width * expected_height * 4

    if offset + pixel_data_size > len(data):
        return None, "Not enough data for pixels"

    pixel_data = data[offset:offset + pixel_data_size]
    offset += pixel_data_size
    if is_dxt5:
        pixels = decode_dxt5(pixel_data, expected_width, expected_height)
    else:
        pixels = pixel_data

    if offset + INTEGER_SIZE * 3 > len(data):
        return None, "Not enough data for dimensions"

    w, h, d = struct.unpack_from('<iii', data, offset)
    if w != expected_width or h != expected_height or d != 1:
        return None, f"Dimension mismatch: expected {expected_width}x{expected_height}x1, got {w}x{h}x{d}"
    offset += INTEGER_SIZE * 3

    write_png(out_path, expected_width, expected_height, pixels)
    return offset, None


def convert_texture(uasset_path, out_dir):
    """
    Parses a .uasset file and converts its texture data to PNG files.

    :param uasset_path: Path to the input .uasset file.
    :param out_dir: Directory where the converted PNGs will be saved.
    """
    with open(uasset_path, 'rb') as f:
        data = f.read()

    # Find PF_B8G8R8A8 or PF_DXT5 in data
    for pf_format, is_dxt5 in [(PIXEL_FORMAT_B8G8R8A8, False), (PIXEL_FORMAT_DXT5, True)]:
        pf_offset = data.find(pf_format)
        if pf_offset != -1:
            break
    else:
        log(f'Skipping {uasset_path}: supported pixel format not found')
        return False

    # Read dimensions
    dim_offset = pf_offset + DIM_OFFSET
    if dim_offset < 0 or dim_offset + struct.calcsize('<ii') > len(data):
        log(f'Skipping {uasset_path}: dimension offset invalid')
        return False

    width, height = struct.unpack_from('<ii', data, dim_offset)

    if width <= 0 or height <= 0 or width > 65536 or height > 65536:
        log(f'Skipping {uasset_path}: invalid dimensions ({width}x{height})')
        return False

    pixel_offset = pf_offset + len(pf_format) + INTEGER_SIZE
    if pixel_offset + INTEGER_SIZE > len(data):
        log(f'Skipping {uasset_path}: not enough data for num_levels')
        return False

    num_levels, = struct.unpack_from('<i', data, pixel_offset)
    if num_levels < 1:
        log(f'Skipping {uasset_path}: invalid number of mipmap levels ({num_levels})')
        return False

    pixel_offset += INTEGER_SIZE
    name = os.path.splitext(os.path.basename(uasset_path))[0]

    curr_width, curr_height = width, height
    num_levels_to_convert = min(num_levels, mip_level_limit + 1)

    for i in range(num_levels_to_convert):
        if i == 0:
            suffix = ""
        elif num_levels > 10:
            suffix = f"-mip{i:02d}"
        else:
            suffix = f"-mip{i}"

        out_path = os.path.join(out_dir, f"{name}{suffix}.png")

        pixel_offset, error = extract_mip_level(data, pixel_offset, i, curr_width, curr_height, out_path, is_dxt5)
        if error:
            log(f"Error processing level {i} for {uasset_path}: {error}")
            return False

        curr_width = max(1, curr_width // 2)
        curr_height = max(1, curr_height // 2)

    if mip_level_limit > 0:
        log(f'Converted to {name}.png ({width}x{height}; {num_levels_to_convert} mip-map levels)')
    else:
        log(f'Converted to {name}.png ({width}x{height})')
    return True


def main():
    """
    Main entry point for the UI Asset Converter.
    Parses command-line arguments and orchestrates the conversion process.
    """
    global input_dir, output_dir, recursive_mode, compress_level, mip_level_limit, erase_transparent, silent_mode, fail_on_error_mode

    class CustomParser(argparse.ArgumentParser):
        def error(self, message):
            print(APP_NAME + ' v' + APP_VERSION)
            print(AUTHOR_AND_COPYRIGHT + '\n')
            sys.stdout.flush()
            sys.stderr.write(f'error: {message}\n')
            sys.stderr.flush()
            self.print_help()
            sys.exit(2)

    parser = CustomParser(
        description='A tool to convert Unreal Engine asset (.uasset) files for the game Alchemy Factory into PNG format.',
        allow_abbrev=False,
        add_help=False,
    )

    parser.add_argument('-i', '--input', dest='input_dir', default='.', help='Input directory containing .uasset files (default: current directory)')
    parser.add_argument('-o', '--output', dest='output_dir', default=None, help='Output directory for PNG files (default: same as input directory)')
    parser.add_argument('-r', '--recursive', action='store_true', help='Process directories recursively')
    parser.add_argument('--compress-level', type=int, choices=range(0, 11), help='PNG compression level (0-10)')
    parser.add_argument('--mip-level', type=int, default=0, help='Highest mip level to output (default: 0)')
    parser.add_argument('--erase-transparent', action='store_true', help='Erase completely transparent pixels')
    parser.add_argument('-s', '--silent', action='store_true', help='Perform conversion silently')
    parser.add_argument('--fail-on-error', action='store_true', help='Fail and stop processing on first error')
    parser.add_argument('-v', '--version', action='version', version=APP_VERSION)
    parser.add_argument('-h', '--help', action='store_true', help='Show this help message and exit')

    # argparse will exit and show help/error if arguments are invalid
    try:
        args = parser.parse_args()
    except SystemExit as e:
        sys.exit(e.code)

    input_dir = os.path.abspath(args.input_dir)
    output_dir = os.path.abspath(args.output_dir) if args.output_dir else input_dir
    recursive_mode = args.recursive
    compress_level = args.compress_level
    mip_level_limit = args.mip_level
    erase_transparent = args.erase_transparent
    silent_mode = args.silent
    fail_on_error_mode = args.fail_on_error

    log(APP_NAME + ' v' + APP_VERSION)
    log(AUTHOR_AND_COPYRIGHT + '\n')
    if args.help:
        parser.print_help()
        sys.exit(0)

    if not os.path.isdir(input_dir):
        print(f"Error: Input directory '{input_dir}' does not exist", file=sys.stderr)
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    def list_files():
        if not recursive_mode:
            yield input_dir, [], [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        else:
            yield from os.walk(input_dir)

    for root, dirs, files in list_files():
        uasset_files = [f for f in files if f.lower().endswith('.uasset')]
        if not uasset_files:
            continue

        if recursive_mode:
            log(f'Processing directory {root}...')

        # Replicate directory structure
        rel_path = os.path.relpath(root, input_dir)
        current_out_dir = os.path.abspath(os.path.join(output_dir, rel_path))
        os.makedirs(current_out_dir, exist_ok=True)

        for name in uasset_files:
            uasset_path = os.path.join(root, name)
            if not convert_texture(uasset_path, current_out_dir) and fail_on_error_mode:
                sys.exit(1)


if __name__ == '__main__':
    main()
