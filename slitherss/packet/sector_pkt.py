from .base import OutPacketType, write_packet_header
from .format import write_uint8


def build_packet_add_sector(x, y, client_time=0):
    data = write_packet_header(OutPacketType.ADD_SECTOR, client_time)
    data += write_uint8(x)
    data += write_uint8(y)
    return data


def build_packet_remove_sector(x, y, client_time=0):
    data = write_packet_header(OutPacketType.REM_SECTOR, client_time)
    data += write_uint8(x)
    data += write_uint8(y)
    return data
