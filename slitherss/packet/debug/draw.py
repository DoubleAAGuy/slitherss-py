from ..base import OutPacketType, write_packet_header
from ..format import write_uint8, write_uint24, write_uint16


def build_packet_debug_draw(circles=None, client_time=0):
    data = write_packet_header(OutPacketType.D_DRAW, client_time)
    circles = circles or []
    for c in circles:
        data += write_uint8(ord('o'))
        data += write_uint24(c['id'])
        data += write_uint16(int(c['x']))
        data += write_uint16(int(c['y']))
        data += write_uint16(int(c['r']))
        data += write_uint24(c['color'])
    return data
