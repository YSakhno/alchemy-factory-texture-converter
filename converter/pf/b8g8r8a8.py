def convert(reader, width, height):
    """
    Decodes B8G8R8A8 image data into BGRA format.

    :param reader: The DataReader instance.
    :param width: Image width.
    :param height: Image height.
    :return: The decoded image data in BGRA format.
    """
    pixel_data_size = width * height * 4
    return reader.read(pixel_data_size)
