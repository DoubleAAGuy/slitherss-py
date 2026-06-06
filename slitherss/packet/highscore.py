from .base import OutPacketType, write_packet_header
from .format import write_uint24, write_fp24, write_string, write_raw_string


def build_packet_highscore(winner, message="", client_time=0):
    data = write_packet_header(OutPacketType.HIGHSCORE, client_time)
    data += write_uint24(len(winner.parts))
    data += write_fp24(winner.fullness / 100.0)
    data += write_string(winner.name)
    data += write_raw_string(message)
    return data
