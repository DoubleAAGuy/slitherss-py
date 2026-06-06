import math
import random
from typing import Dict, List

from .config import WorldConfig
from .math import normalize_angle, f_2pi, f_pi, distance_squared_int
from .food import Food
from .snake import Snake, SnakeChanges, Body
from .sector import SectorSeq, SnakeBoundBox, ViewPort, BoundBoxPos


class World:
    def __init__(self):
        self.snakes: Dict[int, Snake] = {}
        self.dead: List[int] = []
        self.sectors = SectorSeq()
        self.changes: List[Snake] = []
        self._last_snake_id = 0
        self._ticks = 0
        self._frames = 0
        self._config = WorldConfig()

    def init(self, in_config):
        self._config = in_config
        random.seed()
        self.sectors.init_sectors()
        self._init_food()
        self._spawn_num_snakes(in_config.bots)

    def _init_food(self):
        cx = WorldConfig.sector_count_along_edge // 2
        cy = cx
        for s in self.sectors:
            dist = (s.x - cx) ** 2 + (s.y - cy) ** 2
            dp = 1.0 - 1.0 * dist / (WorldConfig.sector_count_along_edge ** 2)
            density = int(dp * 10)
            for _ in range(density):
                f = Food(
                    x=int(s.x * WorldConfig.sector_size +
                           random.randint(0, WorldConfig.sector_size - 1)),
                    y=int(s.y * WorldConfig.sector_size +
                           random.randint(0, WorldConfig.sector_size - 1)),
                    size=random.randint(1, 10),
                    color=random.randint(0, 28)
                )
                s.insert_food(f)
            s.sort_food()

    def tick(self, dt):
        self._ticks += dt
        vfr = self._ticks // WorldConfig.frame_time_ms
        if vfr > 0:
            vfr_time = vfr * WorldConfig.frame_time_ms
            self._tick_snakes(vfr_time)
            self._ticks -= vfr_time
            self._frames += vfr

    def _tick_snakes(self, dt):
        for snake in list(self.snakes.values()):
            if snake.tick(dt, self.sectors):
                self.changes.append(snake)

        for s in self.changes:
            if s.update & SnakeChanges.change_pos:
                self._check_snake_bounds(s)

    def _check_snake_bounds(self, s):
        cs_cache = set()
        head = s.get_head()

        # world bounds
        if head.distance_squared(WorldConfig.game_radius, WorldConfig.game_radius) >= \
                WorldConfig.death_radius ** 2:
            s.update |= SnakeChanges.change_dying
            return

        check = BoundBoxPos(s.get_head_x(), s.get_head_y(),
                            s.get_snake_body_part_radius())

        sx = int(check.x / WorldConfig.sector_size)
        sy = int(check.y / WorldConfig.sector_size)
        map_w = int(WorldConfig.sector_count_along_edge)

        for j in range(sy - 1, sy + 2):
            for i in range(sx - 1, sx + 2):
                if 0 <= i < map_w and 0 <= j < map_w:
                    sec = self.sectors.get_sector(i, j)
                    if sec.intersect(BoundBoxPos(check.x, check.y, WorldConfig.move_step_distance)):
                        for bb in sec.snakes:
                            s2 = bb.snake
                            if s is s2:
                                continue
                            if s2.id in cs_cache:
                                continue
                            cs_cache.add(s2.id)
                            if s2.intersect(check):
                                s.update |= SnakeChanges.change_dying
                                return

    def create_snake(self):
        self._last_snake_id += 1
        s = Snake()
        s.id = self._last_snake_id
        s.name = ""
        s.skin = random.randint(9, 21)
        s.speed = Snake.base_move_speed
        s.fullness = 0

        angle = f_2pi * random.random()
        dist = 1000.0 + random.random() * 5000
        x = int(WorldConfig.game_radius + dist * math.cos(angle))
        y = int(WorldConfig.game_radius + dist * math.sin(angle))
        angle = normalize_angle(angle + f_pi)

        length = 1 + 2 + max(
            self._config.snake_min_length,
            random.randint(0, self._config.snake_average_length)
        )

        for i in range(min(length, Snake.parts_skip_count + Snake.parts_start_move_count)):
            s.parts.append(Body(float(x), float(y)))
            x += math.cos(angle) * WorldConfig.move_step_distance
            y += math.sin(angle) * WorldConfig.move_step_distance

        for i in range(Snake.parts_skip_count + Snake.parts_start_move_count, length):
            s.parts.append(Body(float(x), float(y)))
            x += math.cos(angle) * Snake.tail_step_distance
            y += math.sin(angle) * Snake.tail_step_distance

        s.clientPartsIndex = len(s.parts)
        s.angle = normalize_angle(angle + f_pi)
        s.wangle = normalize_angle(angle + f_pi)

        from .sector import SnakeBoundBox, ViewPort
        head = s.get_head()
        bb_pos = BoundBoxPos(head.x, head.y, 0)
        s.sbb = SnakeBoundBox(bb_pos, s.id, s, [])
        s.vp = ViewPort()
        s.vp.x = head.x
        s.vp.y = head.y
        s.vp.snake = s
        s.vp.id_ = s.id
        s._update_box_center()
        s._update_box_radius()
        s._update_snake_consts()
        s.init_box_new_sectors(self.sectors)

        return s

    def create_snake_bot(self):
        s = self.create_snake()
        s.bot = True
        return s

    def add_snake(self, s):
        self.snakes[s.id] = s

    def remove_snake(self, id_):
        self._flush_changes_for(id_)
        if id_ in self.snakes:
            s = self.snakes[id_]
            for sec in s.sbb.sectors:
                sec.remove_snake(id_)
            del self.snakes[id_]

    def get_snake(self, id_):
        return self.snakes.get(id_)

    def get_snakes(self):
        return self.snakes

    def get_dead(self):
        return self.dead

    def get_changed_snakes(self):
        return self.changes

    def flush_changes(self):
        self.changes.clear()

    def _flush_changes_for(self, id_):
        self.changes = [s for s in self.changes if s.id != id_]

    def _spawn_num_snakes(self, count):
        for _ in range(count):
            s = self.create_snake_bot()
            self.add_snake(s)

    def next_random(self):
        return random.random()

    def next_random_int(self, base):
        return random.randint(0, base - 1) if base > 0 else 0

    def next_randomf(self):
        return random.random()
