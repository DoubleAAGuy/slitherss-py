from .base import OutPacketType, write_packet_header


def build_packet_pong(client_time=0):
    return write_packet_header(OutPacketType.PONG, client_time)
