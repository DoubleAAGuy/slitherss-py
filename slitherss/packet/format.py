import struct

M_2PI = 2.0 * 3.14159265358979323846


def write_uint8(v):
    return struct.pack('!B', v & 0xFF)


def write_uint16(v):
    return struct.pack('!H', v & 0xFFFF)


def write_uint24(v):
    return struct.pack('!I', v & 0xFFFFFF)[1:]


def write_uint32(v):
    return struct.pack('!I', v & 0xFFFFFFFF)


def write_int8(v):
    return struct.pack('!b', v)


def write_int16(v):
    return struct.pack('!h', v)


def write_fp8(v):
    return write_uint8(int(10.0 * v))


def write_fp16_2(v):
    return write_uint16(int(100.0 * v))


def write_fp16_3(v):
    return write_uint16(int(1000.0 * v))


def write_fp24(v):
    return write_uint24(int(v * 0xFFFFFF))


def write_ang8(v):
    return write_uint8(int(256 * v / M_2PI))


def write_ang24(v):
    return write_uint24(int(0xFFFFFF * v / M_2PI))


def write_string(s):
    enc = s.encode('utf-8') if isinstance(s, str) else s
    return write_uint8(len(enc)) + enc


def write_raw_string(s):
    enc = s.encode('utf-8') if isinstance(s, str) else s
    return enc


def read_uint8(data, offset=0):
    return struct.unpack_from('!B', data, offset)[0], offset + 1


def read_uint16(data, offset=0):
    return struct.unpack_from('!H', data, offset)[0], offset + 2


def read_uint24(data, offset=0):
    b = data[offset:offset + 3]
    return struct.unpack('!I', b'\x00' + b)[0], offset + 3


def read_int8(data, offset=0):
    return struct.unpack_from('!b', data, offset)[0], offset + 1


def read_uint16(data, offset=0):
    return struct.unpack_from('!H', data, offset)[0], offset + 2


def read_string(data, offset=0):
    length = data[offset]
    offset += 1
    s = data[offset:offset + length].decode('utf-8', errors='replace')
    return s, offset + length
