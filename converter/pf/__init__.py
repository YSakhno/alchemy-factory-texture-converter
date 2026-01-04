from enum import Enum

from . import b8g8r8a8, bc5, dxt1, dxt5


class PixelFormat(Enum):
    B8G8R8A8 = 'B8G8R8A8'
    DXT1 = 'DXT1'
    DXT5 = 'DXT5'
    BC5 = 'BC5'

    def __init__(self, label):
        self.label = label
        identifier = f'PF_{label}'.encode('utf-8') + b'\x00'
        self.signature = bytes(len(identifier).to_bytes(4, 'little') + identifier)

    @property
    def converter(self):
        # noinspection PyProtectedMember
        return PixelFormat._converters[self]

    def __str__(self):
        return f'PF_{self.label}'

    def __repr__(self):
        return f'{self.__class__.__name__}.{self.label}'


PixelFormat._converters = {
    PixelFormat.B8G8R8A8: b8g8r8a8.convert,
    PixelFormat.DXT1: dxt1.convert,
    PixelFormat.DXT5: dxt5.convert,
    PixelFormat.BC5: bc5.convert,
}
