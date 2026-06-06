import asyncio
import logging
import time
from typing import Dict

import websockets

from .world import World
from .config import WorldConfig
from .snake import Snake, SnakeChanges
from .packet.init import build_init_packet
from .packet.move import build_packet_move
from .packet.food import (build_packet_set_food, build_packet_spawn_food,
                           build_packet_eat_food)
from .packet.rotation import build_packet_rotation
from .packet.fullness import build_packet_fullness
from .packet.inc import build_packet_inc
from .packet.snake_pkt import build_packet_add_snake, build_packet_remove_snake
from .packet.sector_pkt import build_packet_add_sector, build_packet_remove_sector
from .packet.end import build_packet_end
from .packet.pong import build_packet_pong
from .packet.remove_part import build_packet_remove_part
from .packet.format import read_uint8, write_uint16

logger = logging.getLogger('slitherss')


class Session:
    def __init__(self, snake_id, now):
        self.snake_id = snake_id
        self.last_packet_time = now
        self.name = ""
        self.message = ""
        self.protocol_version = 0
        self.skin = 0


class GameServer:
    timer_interval_ms = 10

    def __init__(self, config):
        self.config = config
        self.world = World()
        self.world.init(config.world)

        self.sessions: Dict[websockets.WebSocketServerProtocol, Session] = {}
        self.connections: Dict[int, websockets.WebSocketServerProtocol] = {}

        self._init_packet = build_init_packet()
        self._last_time_point = 0
        self._running = True

    async def handle_connection(self, websocket):
        hdl = websocket
        session = Session(0, self._get_current_time())

        try:
            new_snake = self.world.create_snake()
            self.world.add_snake(new_snake)
            session.snake_id = new_snake.id
            self.sessions[hdl] = session
            self.connections[new_snake.id] = hdl

            await self._send_binary(hdl, self._init_packet)

            # broadcast add snake to all
            add_pkt = build_packet_add_snake(new_snake)
            await self._broadcast_binary(add_pkt)

            # send move for new snake
            move_pkt = build_packet_move(new_snake.id,
                                          int(new_snake.get_head_x()),
                                          int(new_snake.get_head_y()))
            await self._broadcast_binary(move_pkt)

            # send POV sectors
            await self._send_pov_update(session, new_snake)

            # introduce other snakes
            for sid, s in self.world.get_snakes().items():
                if sid != new_snake.id:
                    await self._send_binary(hdl, build_packet_add_snake(s))
                    await self._send_binary(hdl, build_packet_move(
                        s.id, int(s.get_head_x()), int(s.get_head_y())))

            async for message in websocket:
                if isinstance(message, bytes):
                    try:
                        self._handle_message(hdl, session, message)
                    except Exception as e:
                        logger.error(f"Error handling message: {e}")
                else:
                    logger.warning("Unknown message type")

        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if hdl in self.sessions:
                sid = self.sessions[hdl].snake_id
                del self.sessions[hdl]
                self._remove_snake(sid)

    def _handle_message(self, hdl, session, data):
        if not data:
            return

        packet_type = data[0]
        length = len(data)

        if packet_type <= 250 and length == 1:
            angle = 3.141592653589793 * packet_type / 125.0
            self._do_snake(session.snake_id, lambda s: (
                setattr(s, 'wangle', angle),
                setattr(s, 'update', s.update | SnakeChanges.change_wangle)
            ))
            return

        if packet_type == 251:  # ping
            asyncio.ensure_future(self._send_binary(hdl, build_packet_pong()))
            return

        if packet_type == ord('s'):  # username/skin
            if length >= 3:
                session.protocol_version = data[1]
                session.skin = data[2]
                if length > 3:
                    name_len = data[3]
                    session.name = data[4:4 + name_len].decode('utf-8', errors='replace')
                self._do_snake(session.snake_id, lambda s: (
                    setattr(s, 'name', session.name),
                    setattr(s, 'skin', session.skin)
                ))
            return

        if packet_type == 255:  # victory message
            if length > 1:
                pass  # unused in original code
            return

        if packet_type == 253:  # start acc
            self._do_snake(session.snake_id, lambda s: setattr(s, 'acceleration', True))
            return

        if packet_type == 254:  # stop acc
            self._do_snake(session.snake_id, lambda s: setattr(s, 'acceleration', False))
            return

        logger.debug(f"Unknown packet type {packet_type}, len {length}")

    def _do_snake(self, snake_id, func):
        if snake_id > 0:
            s = self.world.get_snake(snake_id)
            if s:
                func(s)

    async def _send_binary(self, hdl, data):
        try:
            await hdl.send(data)
        except websockets.exceptions.ConnectionClosed:
            pass

    async def _broadcast_binary(self, data):
        now = self._get_current_time()
        to_remove = []
        for hdl, session in self.sessions.items():
            interval = int(now - session.last_packet_time)
            session.last_packet_time = now
            pkt = write_uint16(interval) + data[2:]
            try:
                await hdl.send(pkt)
            except websockets.exceptions.ConnectionClosed:
                to_remove.append(hdl)
        for hdl in to_remove:
            if hdl in self.sessions:
                sid = self.sessions[hdl].snake_id
                del self.sessions[hdl]
                self._remove_snake(sid)

    async def _send_pov_update(self, session, snake):
        for s in snake.vp.new_sectors:
            await self._send_binary_hdl(session, build_packet_add_sector(s.x, s.y))
            await self._send_binary_hdl(session, build_packet_set_food(s.food))
        snake.vp.new_sectors.clear()

        for s in snake.vp.old_sectors:
            await self._send_binary_hdl(session, build_packet_remove_sector(s.x, s.y))
        snake.vp.old_sectors.clear()

    async def _send_binary_hdl(self, session, data):
        hdl = self.connections.get(session.snake_id)
        if hdl and session:
            now = self._get_current_time()
            interval = int(now - session.last_packet_time)
            session.last_packet_time = now
            pkt = write_uint16(interval) + data[2:]
            try:
                await hdl.send(pkt)
            except websockets.exceptions.ConnectionClosed:
                pass
            except Exception as e:
                logger.error(f"Connection handler error: {e}", exc_info=True)

    def _remove_snake(self, snake_id):
        if snake_id in self.connections:
            del self.connections[snake_id]
        self.world.remove_snake(snake_id)

    async def _game_loop(self):
        while self._running:
            now = self._get_current_time()
            dt = now - self._last_time_point
            self._last_time_point = now

            self.world.tick(dt)
            await self._broadcast_updates()
            self._remove_dead_snakes()

            elapsed = self._get_current_time() - now
            if elapsed > 10:
                logger.warning(f"Load is too high, step took {elapsed}ms")

            await asyncio.sleep(max(0, self.timer_interval_ms - elapsed) / 1000.0)

    async def _broadcast_updates(self):
        for s in self.world.get_changed_snakes():
            sid = s.id
            flags = s.update

            if flags & SnakeChanges.change_dead:
                continue

            if flags & SnakeChanges.change_dying:
                logger.info(f"Found dying snake {sid}")

                if not s.bot:
                    ses = self._load_session(sid)
                    if ses:
                        await self._send_binary_hdl(ses, build_packet_end(0))

                s.on_dead_food_spawn(self.world.sectors, self.world.next_randomf)
                await self._send_food_update(s)

                await self._broadcast_binary(build_packet_remove_snake(s.id, 1))
                await self._broadcast_binary(build_packet_remove_snake(s.id, 0))

                s.update |= SnakeChanges.change_dead
                if s.bot:
                    self.world.dead.append(s.id)
                continue

            if flags:
                if flags & (SnakeChanges.change_angle | SnakeChanges.change_speed):
                    rot = {}
                    rot['snakeId'] = sid
                    if flags & SnakeChanges.change_angle:
                        s.update ^= SnakeChanges.change_angle
                        rot['ang'] = s.angle
                        if flags & SnakeChanges.change_wangle:
                            s.update ^= SnakeChanges.change_wangle
                            rot['wang'] = s.wangle
                    if flags & SnakeChanges.change_speed:
                        s.update ^= SnakeChanges.change_speed
                        rot['speed'] = s.speed / 32.0

                    pkt = build_packet_rotation(
                        rot.get('snakeId'),
                        rot.get('ang'),
                        rot.get('wang'),
                        rot.get('speed')
                    )
                    await self._broadcast_binary(pkt)

                if flags & SnakeChanges.change_pos:
                    s.update ^= SnakeChanges.change_pos
                    if s.clientPartsIndex < len(s.parts):
                        pkt = build_packet_inc(s.id,
                                               int(s.get_head_x()),
                                               int(s.get_head_y()),
                                               s.fullness)
                        await self._broadcast_binary(pkt)
                        s.clientPartsIndex += 1
                    else:
                        if s.clientPartsIndex > len(s.parts):
                            pkt = build_packet_remove_part(s.id, s.fullness)
                            await self._broadcast_binary(pkt)
                            s.clientPartsIndex -= 1
                        pkt = build_packet_move(s.id, int(s.get_head_x()),
                                                int(s.get_head_y()))
                        await self._broadcast_binary(pkt)

                    await self._send_food_update(s)
                    if not s.bot:
                        ses = self._load_session(sid)
                        if ses:
                            await self._send_pov_update(ses, s)
                            if flags & SnakeChanges.change_fullness:
                                await self._send_binary_hdl(ses,
                                    build_packet_fullness(s.id, s.fullness))
                                s.update ^= SnakeChanges.change_fullness

        self.world.flush_changes()

    async def _send_food_update(self, snake):
        for f in snake.eaten:
            await self._broadcast_binary(build_packet_eat_food(f.x, f.y, snake.id))
        snake.eaten.clear()

        for f in snake.spawn:
            await self._broadcast_binary(build_packet_spawn_food(f))
        snake.spawn.clear()

    def _remove_dead_snakes(self):
        for sid in list(self.world.dead):
            self._remove_snake(sid)
        self.world.dead.clear()

    def _load_session(self, snake_id):
        hdl = self.connections.get(snake_id)
        if hdl and hdl in self.sessions:
            return self.sessions[hdl]
        return None

    def _get_current_time(self):
        return int(time.time() * 1000)

    async def run(self):
        self._last_time_point = self._get_current_time()
        logger.info(f"Running slither server on port {self.config.port}")

        asyncio.ensure_future(self._game_loop())

        async with websockets.serve(
            self.handle_connection,
            "0.0.0.0",
            self.config.port,
            ping_interval=None,
            max_size=2 ** 20
        ):
            logger.info("Server started...")
            await asyncio.Future()  # run forever
