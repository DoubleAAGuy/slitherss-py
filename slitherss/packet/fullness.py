from .base import OutPacketType, write_packet_header
from .format import write_uint16, write_fp24


def build_packet_fullness(snake_id, fullness, client_time=0):
    data = write_packet_header(OutPacketType.SET_FULLNESS, client_time)
    data += write_uint16(snake_id)
    data += write_fp24(fullness / 100.0)
    return data
