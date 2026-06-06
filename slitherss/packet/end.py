from .base import OutPacketType, write_packet_header
from .format import write_uint8, write_uint16, write_uint24


def build_packet_end(death_type=0, client_time=0):
    data = write_packet_header(OutPacketType.END, client_time)
    data += write_uint8(death_type)
    return data


def build_packet_kill(snake_id, kills=0, client_time=0):
    data = write_packet_header(OutPacketType.KILL, client_time)
    data += write_uint16(snake_id)
    data += write_uint24(kills)
    return data
