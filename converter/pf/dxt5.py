def convert(reader, width, height):
    """
    Decodes DXT5 compressed image data into BGRA format.

    :param reader: The DataReader instance.
    :param width: Image width.
    :param height: Image height.
    :return: The decoded image data in BGRA format.
    """
    bgra = bytearray(width * height * 4)

    for y_block in range(0, height, 4):
        for x_block in range(0, width, 4):

            # Alpha block
            alpha_header = reader.read(2)
            a0, a1 = alpha_header[0], alpha_header[1]
            a_bits = reader.read_uint(6)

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
            c0 = reader.read_uint16()
            c1 = reader.read_uint16()
            c_bits = reader.read_uint32()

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
                    # Store components in reverse order (BGR)
                    bgra[pixel_idx + 0] = pixel_color[2]
                    bgra[pixel_idx + 1] = pixel_color[1]
                    bgra[pixel_idx + 2] = pixel_color[0]
                    bgra[pixel_idx + 3] = alphas[(a_bits >> (i * 3)) & 0x07]

    return bgra
