def convert(reader, width, height):
    """
    Decodes BC5 compressed image data into BGRA format.

    :param reader: The DataReader instance.
    :param width: Image width.
    :param height: Image height.
    :return: The decoded image data in BGRA format.
    """
    bgra = bytearray(width * height * 4)

    for y_block in range(0, height, 4):
        for x_block in range(0, width, 4):

            # Red channel block
            r_header = reader.read(2)
            r0, r1 = r_header[0], r_header[1]
            r_bits = reader.read_uint(6)

            reds = [0] * 8
            reds[0] = r0
            reds[1] = r1
            if r0 > r1:
                for i in range(6):
                    reds[i + 2] = ((6 - i) * r0 + (i + 1) * r1) // 7
            else:
                for i in range(4):
                    reds[i + 2] = ((4 - i) * r0 + (i + 1) * r1) // 5
                reds[6] = 0
                reds[7] = 255

            # Green channel block
            g_header = reader.read(2)
            g0, g1 = g_header[0], g_header[1]
            g_bits = reader.read_uint(6)

            greens = [0] * 8
            greens[0] = g0
            greens[1] = g1
            if g0 > g1:
                for i in range(6):
                    greens[i + 2] = ((6 - i) * g0 + (i + 1) * g1) // 7
            else:
                for i in range(4):
                    greens[i + 2] = ((4 - i) * g0 + (i + 1) * g1) // 5
                greens[6] = 0
                greens[7] = 255

            for i in range(16):
                x = x_block + i % 4
                y = y_block + i // 4
                if x < width and y < height:
                    pixel_idx = (y * width + x) * 4
                    # BC5 is typically used for normal maps.
                    # Store Red, Green, and set Blue to 255, Alpha to 255.
                    bgra[pixel_idx + 0] = 255  # B
                    bgra[pixel_idx + 1] = greens[(g_bits >> (i * 3)) & 0x07]  # G
                    bgra[pixel_idx + 2] = reds[(r_bits >> (i * 3)) & 0x07]  # R
                    bgra[pixel_idx + 3] = 255  # A

    return bgra
