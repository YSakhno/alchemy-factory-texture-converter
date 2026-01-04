import struct


class DataReaderError(Exception):
    """Exception raised when there is not enough data to read or an invalid operation is performed."""
    pass


class DataReader:
    """A class to read binary data from a byte array with the internally maintained reading position."""

    def __init__(self, data: bytes = bytes()):
        self._data = data
        self._offset = 0

    @staticmethod
    def load_from_file(path: str) -> DataReader:
        """Loads data from a file and returns a DataReader instance."""
        with open(path, 'rb') as f:
            return DataReader(f.read())

    def read(self, size: int) -> bytes:
        """Reads a specified number of bytes and advances the offset."""
        if self._offset + size > len(self._data):
            raise DataReaderError(f"Not enough data: requested {size} bytes, but only {len(self._data) - self._offset} left")
        result = self._data[self._offset:self._offset + size]
        self._offset += size
        return result

    def read_int32(self) -> int:
        """Reads a 32-bit signed integer and advances the offset."""
        return struct.unpack('<i', self.read(4))[0]

    def read_uint32(self) -> int:
        """Reads a 32-bit unsigned integer and advances the offset."""
        return struct.unpack('<I', self.read(4))[0]

    def read_uint16(self) -> int:
        """Reads a 16-bit unsigned integer and advances the offset."""
        return struct.unpack('<H', self.read(2))[0]

    def read_uint(self, size: int) -> int:
        """Reads an unsigned integer of the specified size and advances the offset."""
        return int.from_bytes(self.read(size), 'little')

    def find(self, pattern: bytes) -> int:
        """Searches for the occurrence of the specified byte array and returns its absolute position."""
        return self._data.find(pattern)

    def seek(self, offset: int):
        """Sets the current offset."""
        if offset < 0 or offset > len(self._data):
            raise DataReaderError(f"Invalid seek offset: {offset}")
        self._offset = offset

    def tell(self) -> int:
        """Returns the current offset."""
        return self._offset

    def __len__(self) -> int:
        """Returns the total size of the data."""
        return len(self._data)
