from .base import OutPacketType, write_packet_header
from .format import write_uint16, write_fp24


def build_packet_inc(snake_id, x, y, fullness, client_time=0):
    data = write_packet_header(OutPacketType.INC, client_time)
    data += write_uint16(snake_id)
    data += write_uint16(x)
    data += write_uint16(y)
    data += write_fp24(fullness / 100.0)
    return data


def build_packet_inc_rel(snake_id, dx, dy, fullness, client_time=0):
    data = write_packet_header(OutPacketType.INC_REL, client_time)
    data += write_uint16(snake_id)
    data += write_uint8((dx + 128) & 0xFF)
    data += write_uint8((dy + 128) & 0xFF)
    data += write_fp24(fullness / 100.0)
    return data
