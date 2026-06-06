from .base import OutPacketType, write_packet_header
from .format import write_uint16, write_uint8


def build_packet_move(snake_id, x, y, client_time=0):
    data = write_packet_header(OutPacketType.MOV, client_time)
    data += write_uint16(snake_id)
    data += write_uint16(x)
    data += write_uint16(y)
    return data


def build_packet_move_rel(snake_id, dx, dy, client_time=0):
    data = write_packet_header(OutPacketType.MOV_REL, client_time)
    data += write_uint16(snake_id)
    data += write_uint8((dx + 128) & 0xFF)
    data += write_uint8((dy + 128) & 0xFF)
    return data
