from PIL import Image

from . import globals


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
        if globals.erase_transparent and a == 0:
            r = g = b = 0
        rgba.extend((r, g, b, a))

    img = Image.frombytes('RGBA', (width, height), bytes(rgba))
    save_kwargs = {}
    if globals.compress_level is not None:
        save_kwargs['compress_level'] = max(9, globals.compress_level)
        if globals.compress_level > 9:
            save_kwargs['optimize'] = True
    img.save(path, 'PNG', **save_kwargs)
