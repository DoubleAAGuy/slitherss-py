from .base import OutPacketType, write_packet_header


def build_packet_minimap(data_bytes, client_time=0):
    data = write_packet_header(OutPacketType.MINIMAP, client_time)
    data += bytes(data_bytes)
    return data
