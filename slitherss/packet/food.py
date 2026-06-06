from .base import OutPacketType, write_packet_header
from .format import write_uint8, write_uint16


def build_packet_set_food(food_list, client_time=0):
    data = write_packet_header(OutPacketType.SET_FOOD, client_time)
    for f in food_list:
        data += write_uint8(f.color)
        data += write_uint16(f.x)
        data += write_uint16(f.y)
        data += write_uint8(f.size * 5)
    return data


def build_packet_spawn_food(f, client_time=0):
    data = write_packet_header(OutPacketType.SPAWN_FOOD, client_time)
    data += write_uint8(f.color)
    data += write_uint16(f.x)
    data += write_uint16(f.y)
    data += write_uint8(f.size * 5)
    return data


def build_packet_add_food(f, client_time=0):
    data = write_packet_header(OutPacketType.ADD_FOOD, client_time)
    data += write_uint8(f.color)
    data += write_uint16(f.x)
    data += write_uint16(f.y)
    data += write_uint8(f.size * 5)
    return data


def build_packet_eat_food(food_x, food_y, snake_id=0, client_time=0):
    data = write_packet_header(OutPacketType.EAT_FOOD, client_time)
    data += write_uint16(food_x)
    data += write_uint16(food_y)
    if snake_id > 0:
        data += write_uint16(snake_id)
    return data
