from .base import OutPacketType, write_packet_header
from .format import write_uint8, write_uint16, write_fp24, write_string


def build_packet_leaderboard(top_snakes, local_rank=0, players=0, client_time=0):
    data = write_packet_header(OutPacketType.LEADERBOARD, client_time)
    rank = 0
    if local_rank > 0:
        for i, s in enumerate(top_snakes):
            if s.id == local_rank:
                rank = i + 1
                break
    data += write_uint8(rank)
    data += write_uint16(local_rank)
    data += write_uint16(players)
    for s in top_snakes:
        data += write_uint16(len(s.parts))
        data += write_fp24(s.fullness / 100.0)
        data += write_uint8(s.skin)
        data += write_string(s.name)
    return data
