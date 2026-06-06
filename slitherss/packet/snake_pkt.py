from .base import OutPacketType, write_packet_header
from .format import (write_uint16, write_ang24, write_uint8, write_fp16_3,
                     write_fp24, write_uint24, write_string)


def build_packet_add_snake(snake, client_time=0):
    from ..snake import Snake
    data = write_packet_header(OutPacketType.SNAKE, client_time)
    data += write_uint16(snake.id)
    data += write_ang24(snake.angle)
    data += write_uint8(0)
    data += write_ang24(snake.angle)
    data += write_fp16_3(snake.speed / 32.0)
    data += write_fp24(snake.fullness / 100.0)
    data += write_uint8(snake.skin)
    data += write_uint24(int(snake.get_head_x() * 5.0))
    data += write_uint24(int(snake.get_head_y() * 5.0))
    data += write_string(snake.name)

    if snake.parts:
        tail = snake.parts[-1]
        hx = tail.x
        hy = tail.y
        data += write_uint24(int(hx * 5.0))
        data += write_uint24(int(hy * 5.0))
        for pt in reversed(snake.parts[:-1]):
            bpx = pt.x - hx
            bpy = pt.y - hy
            data += write_uint8(int(bpx * 2.0 + 127.0))
            data += write_uint8(int(bpy * 2.0 + 127.0))
            hx += bpx
            hy += bpy

    return data


def build_packet_remove_snake(snake_id, status=0, client_time=0):
    data = write_packet_header(OutPacketType.SNAKE, client_time)
    data += write_uint16(snake_id)
    data += write_uint8(status)
    return data
