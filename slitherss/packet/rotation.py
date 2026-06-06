from .base import OutPacketType, write_packet_header
from .format import write_uint16, write_ang8, write_uint8


def build_packet_rotation(snake_id, ang=None, wang=None, speed=None, client_time=0):
    if wang is None and speed is None:
        if ang is None:
            ptype = OutPacketType.ROT_CCW_ANG
        else:
            ptype = OutPacketType.ROT_CCW_ANG
    elif wang is not None:
        if ang is None:
            if speed is None:
                ptype = OutPacketType.ROT_CCW_WANG
            else:
                ptype = OutPacketType.ROT_CCW_WANG_SP
        else:
            if speed is None:
                d_angle = _get_delta(ang, wang)
                if d_angle > 0:
                    ptype = OutPacketType.ROT_CW_ANG_WANG
                else:
                    ptype = OutPacketType.ROT_CCW_ANG_WANG
            else:
                d_angle = _get_delta(ang, wang)
                if d_angle > 0:
                    ptype = OutPacketType.ROT_CW_ANG_WANG_SP
                else:
                    ptype = OutPacketType.ROT_CCW_ANG_WANG_SP
    else:
        if ang is not None:
            ptype = OutPacketType.ROT_CCW_ANG_SP
        else:
            ptype = OutPacketType.ROT_CCW_SP

    data = write_packet_header(ptype, client_time)
    data += write_uint16(snake_id)

    if ang is not None:
        data += write_ang8(ang)
    if wang is not None:
        data += write_ang8(wang)
    if speed is not None:
        data += write_uint8(int(speed * 18.0))

    return data


def _get_delta(ang, wang):
    import math
    f_pi = math.pi
    f_2pi = 2.0 * f_pi
    d = wang - ang
    d = d - f_2pi * math.floor(d / f_2pi)
    if d > f_pi:
        d -= f_2pi
    return d
