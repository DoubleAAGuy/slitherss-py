from .base import OutPacketType, write_packet_header
from .format import write_uint24, write_uint16, write_fp8, write_fp16_2, write_fp16_3, write_uint8


def build_init_packet():
    from ..config import WorldConfig
    from ..snake import Snake

    data = write_packet_header(OutPacketType.INIT)
    data += write_uint24(WorldConfig.game_radius)
    data += write_uint16(WorldConfig.max_snake_parts)
    data += write_uint16(WorldConfig.sector_size)
    data += write_uint16(WorldConfig.sector_count_along_edge)
    data += write_fp8(Snake.spangdv)
    data += write_fp16_2(Snake.nsp1)
    data += write_fp16_2(Snake.nsp2)
    data += write_fp16_2(Snake.nsp3)
    data += write_fp16_3(8.0 * Snake.snake_angular_speed / 1000.0)
    data += write_fp16_3(8.0 * Snake.prey_angular_speed / 1000.0)
    data += write_fp16_3(Snake.snake_tail_k)
    data += write_uint8(WorldConfig.protocol_version)
    return data
