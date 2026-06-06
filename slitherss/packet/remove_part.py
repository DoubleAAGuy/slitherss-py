from .base import OutPacketType, write_packet_header
from .format import write_uint16, write_fp24


def build_packet_remove_part(snake_id, fullness=0, client_time=0):
    data = write_packet_header(OutPacketType.REM_PART, client_time)
    data += write_uint16(snake_id)
    if fullness > 0:
        data += write_fp24(fullness / 100.0)
    return data
