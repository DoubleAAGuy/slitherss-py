from ..base import OutPacketType, write_packet_header


def build_packet_debug_reset(client_time=0):
    return write_packet_header(OutPacketType.D_RESET, client_time)
