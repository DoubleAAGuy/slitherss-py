from .format import write_uint8, write_uint16

# Incoming packet types
IN_PACKET_ANGLE = 0       # 0-250 mouseMove
IN_PACKET_PING = 251
IN_PACKET_ROT_LEFT = 108
IN_PACKET_ROT_RIGHT = 114
IN_PACKET_START_ACC = 253
IN_PACKET_STOP_ACC = 254
IN_PACKET_USERNAME_SKIN = ord('s')  # 115
IN_PACKET_VICTORY_MESSAGE = 255


class OutPacketType:
    INIT = ord('a')
    ROT_CCW_WANG_SP = ord('E')
    ROT_CCW_WANG = ord('E')
    ROT_CCW_ANG_WANG = ord('3')
    ROT_CCW_SP = ord('3')
    ROT_CCW_ANG_WANG_SP = ord('e')
    ROT_CCW_ANG_SP = ord('e')
    ROT_CCW_ANG = ord('e')
    ROT_CW_ANG_WANG_SP = ord('4')
    ROT_CW_WANG_SP = ord('4')
    ROT_CW_WANG = ord('4')
    ROT_CW_ANG_WANG = ord('5')
    SET_FULLNESS = ord('h')
    REM_PART = ord('r')
    MOV = ord('g')
    MOV_REL = ord('G')
    INC = ord('n')
    INC_REL = ord('N')
    LEADERBOARD = ord('l')
    END = ord('v')
    ADD_SECTOR = ord('W')
    REM_SECTOR = ord('w')
    HIGHSCORE = ord('m')
    PONG = ord('p')
    MINIMAP = ord('u')
    SNAKE = ord('s')
    SET_FOOD = ord('F')
    SPAWN_FOOD = ord('b')
    ADD_FOOD = ord('f')
    EAT_FOOD = ord('c')
    MOV_PREY = ord('j')
    ADD_PREY = ord('y')
    REM_PREY = ord('y')
    KILL = ord('k')

    # debug
    D_RESET = ord('0')
    D_DRAW = ord('!')


def write_packet_header(packet_type, client_time=0):
    return write_uint16(client_time) + write_uint8(packet_type)
