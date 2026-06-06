import math
from dataclasses import dataclass, field
from typing import List, Callable

from .config import WorldConfig
from .math import normalize_angle, f_pi, f_2pi, intersect_circle, distance_squared
from .food import Food
from .sector import SnakeBoundBox, ViewPort, SectorSeq, Sector


class SnakeChanges:
    change_pos = 1
    change_angle = 2
    change_wangle = 4
    change_speed = 8
    change_fullness = 16
    change_dying = 32
    change_dead = 64


@dataclass
class Body:
    x: float = 0.0
    y: float = 0.0

    def from_(self, p):
        self.x = p.x
        self.y = p.y

    def offset(self, dx, dy):
        self.x += dx
        self.y += dy

    def distance_squared(self, dx, dy):
        a = self.x - dx
        b = self.y - dy
        return a * a + b * b


class Snake:
    spangdv = 4.8
    nsp1 = 5.39
    nsp2 = 0.4
    nsp3 = 14.0

    base_move_speed = 185
    boost_speed = 448
    speed_acceleration = 1000

    prey_angular_speed = 3.5
    snake_angular_speed = 4.125
    snake_tail_k = 0.43

    parts_skip_count = 3
    parts_start_move_count = 4
    tail_step_distance = 24.0
    rot_step_angle = 1.0 * WorldConfig.move_step_distance / boost_speed * snake_angular_speed
    rot_step_interval = int(1000.0 * rot_step_angle / snake_angular_speed)
    ai_step_interval = 1000

    def __init__(self):
        self.id = 0
        self.skin = 0
        self.update = 0
        self.acceleration = False
        self.bot = False
        self.name = ""
        self.speed = Snake.base_move_speed
        self.angle = 0.0
        self.wangle = 0.0
        self.fullness = 0
        self.sbb = SnakeBoundBox()
        self.vp = ViewPort()
        self.parts: List[Body] = []
        self.eaten: List[Food] = []
        self.spawn: List[Food] = []
        self.clientPartsIndex = 0

        self._mov_ticks = 0
        self._rot_ticks = 0
        self._ai_ticks = 0
        self._gsc = 0.0
        self._sc = 0.0
        self._scang = 0.0
        self._ssp = 0.0
        self._fsp = 0.0
        self._sbpr = 0.0

    def tick(self, dt, ss):
        changes = 0

        if self.update & (SnakeChanges.change_dying | SnakeChanges.change_dead):
            return False

        if self.bot:
            self._ai_ticks += dt
            if self._ai_ticks > Snake.ai_step_interval:
                frames = self._ai_ticks // Snake.ai_step_interval
                frames_ticks = frames * Snake.ai_step_interval
                self._tick_ai(frames)
                self._ai_ticks -= frames_ticks

        if self.angle != self.wangle:
            self._rot_ticks += dt
            if self._rot_ticks >= Snake.rot_step_interval:
                frames = self._rot_ticks // Snake.rot_step_interval
                frames_ticks = frames * Snake.rot_step_interval
                rotation = Snake.snake_angular_speed * frames_ticks / 1000.0
                d_angle = normalize_angle(self.wangle - self.angle)
                if d_angle > f_pi:
                    d_angle -= f_2pi
                if abs(d_angle) < rotation:
                    self.angle = self.wangle
                else:
                    self.angle += rotation * (1.0 if d_angle > 0 else -1.0)
                self.angle = normalize_angle(self.angle)
                changes |= SnakeChanges.change_angle
                self._rot_ticks -= frames_ticks

        self._mov_ticks += dt
        mov_frame_interval = 1000 * WorldConfig.move_step_distance // self.speed
        if self._mov_ticks >= mov_frame_interval:
            frames = self._mov_ticks // mov_frame_interval
            frames_ticks = frames * mov_frame_interval
            move_dist = self.speed * frames_ticks / 1000.0
            length = len(self.parts)

            head = self.parts[0]
            prev = Body(head.x, head.y)
            head.x += math.cos(self.angle) * move_dist
            head.y += math.sin(self.angle) * move_dist

            self.sbb.update_box_new_sectors(ss, WorldConfig.sector_size / 2,
                                            head.x, head.y, prev.x, prev.y)
            if not self.bot:
                self.vp.update_box_new_sectors(ss, head.x, head.y, prev.x, prev.y)

            bbx = head.x
            bby = head.y

            for i in range(1, min(length, Snake.parts_skip_count)):
                old = Body(self.parts[i].x, self.parts[i].y)
                self.parts[i].from_(prev)
                bbx += prev.x
                bby += prev.y
                prev = old

            for i in range(Snake.parts_skip_count,
                           min(length, Snake.parts_skip_count + Snake.parts_start_move_count)):
                j = i - Snake.parts_skip_count
                pt = self.parts[i]
                last = self.parts[i - 1]
                old = Body(pt.x, pt.y)
                pt.from_(prev)
                move_coeff = Snake.snake_tail_k * (j + 1) / Snake.parts_start_move_count
                pt.offset(move_coeff * (last.x - pt.x), move_coeff * (last.y - pt.y))
                bbx += pt.x
                bby += pt.y
                prev = old

            tail_step = int(WorldConfig.sector_size / Snake.tail_step_distance)
            for i in range(Snake.parts_skip_count + Snake.parts_start_move_count, length):
                j = i - Snake.parts_skip_count - Snake.parts_start_move_count
                pt = self.parts[i]
                last = self.parts[i - 1]
                old = Body(pt.x, pt.y)
                pt.from_(prev)
                pt.offset(Snake.snake_tail_k * (last.x - pt.x),
                          Snake.snake_tail_k * (last.y - pt.y))
                if j + tail_step >= i:
                    self.sbb.update_box_new_sectors(ss, WorldConfig.sector_size / 2,
                                                    pt.x, pt.y, old.x, old.y)
                    j = i
                bbx += pt.x
                bby += pt.y
                prev = old

            changes |= SnakeChanges.change_pos

            self.sbb.x = bbx / len(self.parts)
            self.sbb.y = bby / len(self.parts)
            self.vp.x = head.x
            self.vp.y = head.y
            self._update_box_radius()
            self.sbb.update_box_old_sectors()
            if not self.bot:
                self.vp.update_box_old_sectors()
            self._update_eaten_food(ss)

            if self.acceleration:
                if len(self.parts) <= 3:
                    self.acceleration = False
                else:
                    self.decrease_snake(33)

            wanted_speed = Snake.boost_speed if self.acceleration else Snake.base_move_speed
            if self.speed != wanted_speed:
                sgn = 1.0 if wanted_speed > self.speed else -1.0
                acc = int(Snake.speed_acceleration * frames_ticks / 1000.0)
                if abs(wanted_speed - self.speed) <= acc:
                    self.speed = wanted_speed
                else:
                    self.speed += int(sgn * acc)
                changes |= SnakeChanges.change_speed

            self._mov_ticks -= frames_ticks

        if changes:
            self.update |= changes
            return True
        return False

    def _tick_ai(self, frames):
        for _ in range(frames):
            ai_angle = math.atan2(
                self.get_head_y() - WorldConfig.game_radius,
                self.get_head_x() - WorldConfig.game_radius
            )
            ai_angle = normalize_angle(ai_angle + f_pi / 2.0)
            if abs(self.wangle - ai_angle) > 0.01:
                self.wangle = ai_angle
                self.update |= SnakeChanges.change_wangle

    def _update_box_center(self):
        x = sum(p.x for p in self.parts) / len(self.parts)
        y = sum(p.y for p in self.parts) / len(self.parts)
        self.sbb.x = x
        self.sbb.y = y
        self.vp.x = self.get_head_x()
        self.vp.y = self.get_head_y()

    def _update_box_radius(self):
        d = 42.0 + 42.0 + 42.0 + 37.7 + 37.7 + 33.0 + 28.5
        if len(self.parts) > 8:
            d += Snake.tail_step_distance * (len(self.parts) - 8)
        self.sbb.r = (d + WorldConfig.move_step_distance) / 2.0
        self.vp.r = WorldConfig.sector_diag_size * 3.0

    def init_box_new_sectors(self, ss):
        head = self.parts[0]
        self.sbb.update_box_new_sectors(ss, WorldConfig.sector_size / 2,
                                        head.x, head.y, 0.0, 0.0)
        if not self.bot:
            self.vp.update_box_new_sectors(ss, head.x, head.y, 0.0, 0.0)
        tail_step = int(WorldConfig.sector_size / Snake.tail_step_distance)
        for i in range(3, len(self.parts), tail_step):
            pt = self.parts[i]
            self.sbb.update_box_new_sectors(ss, WorldConfig.sector_size / 2,
                                            pt.x, pt.y, 0.0, 0.0)

    def _update_eaten_food(self, ss):
        hx = int(self.get_head_x())
        hy = int(self.get_head_y())
        r = int(14 + self.get_snake_body_part_radius() + WorldConfig.move_step_distance)
        r2 = r * r

        sx = hx // WorldConfig.sector_size
        sy = hy // WorldConfig.sector_size

        sec = ss.get_sector(sx, sy)
        if not sec.food:
            return

        i = sec.find_closest_food(hx)
        foods = sec.food

        # to left
        left = i - 1
        while left >= 0:
            f = foods[left]
            if distance_squared(f.x, f.y, hx, hy) <= r2:
                self._on_food_eaten(f)
                sec.remove_food(left)
                i -= 1
                left -= 1
            else:
                break

        # to right
        while i < len(foods):
            f = foods[i]
            if distance_squared(f.x, f.y, hx, hy) <= r2:
                self._on_food_eaten(f)
                sec.remove_food(i)
            else:
                break

    def get_new_box(self):
        from .sector import BoundBox
        return BoundBox()

    def intersect_body(self, foe, prev, iter_idx, end_idx):
        parts = self.parts
        while iter_idx < end_idx:
            pt = parts[iter_idx]
            if intersect_circle(pt.x, pt.y, foe.x, foe.y, WorldConfig.move_step_distance * 2):
                r = foe.r + self.get_snake_body_part_radius()
                prev_pt = parts[prev]
                mid_x = pt.x + (prev_pt.x - pt.x) / 2.0
                mid_y = pt.y + (prev_pt.y - pt.y) / 2.0
                if (intersect_circle(pt.x, pt.y, foe.x, foe.y, r) or
                        intersect_circle(prev_pt.x, prev_pt.y, foe.x, foe.y, r) or
                        intersect_circle(mid_x, mid_y, foe.x, foe.y, r)):
                    return True
            prev = iter_idx
            iter_idx += 1
        return False

    def intersect(self, foe):
        head_size = 8
        tail_step = int(WorldConfig.sector_size / Snake.tail_step_distance)
        tail_step_half = tail_step // 2
        length = len(self.parts)

        if length <= head_size + tail_step:
            return self.intersect_body(foe, 0, 1, length)

        head = self.parts[3]
        if intersect_circle(head.x, head.y, foe.x, foe.y, WorldConfig.sector_size / 2):
            if self.intersect_body(foe, 0, 1, min(9, length)):
                return True

        end = length
        for i in range(7 + tail_step_half, end, tail_step):
            pt = self.parts[i]
            if intersect_circle(pt.x, pt.y, foe.x, foe.y, WorldConfig.sector_size / 2):
                start = i - tail_step_half
                last = min(i + tail_step_half, end)
                if self.intersect_body(foe, start, start + 1, last):
                    return True
        return False

    def _on_food_eaten(self, f):
        self.increase_snake(f.size)
        self.eaten.append(f)

    def increase_snake(self, volume):
        self.fullness += volume
        if self.fullness >= 100:
            self.fullness -= 100
            self.parts.append(Body(self.parts[-1].x, self.parts[-1].y))
        self.update |= SnakeChanges.change_fullness
        self._update_snake_consts()

    def decrease_snake(self, volume):
        if volume > self.fullness:
            volume -= self.fullness
            reduce = 1 + volume // 100
            for _ in range(reduce):
                if len(self.parts) > 3:
                    last = self.parts[-1]
                    self.spawn_food(Food(
                        x=int(last.x),
                        y=int(last.y),
                        size=100,
                        color=self.skin
                    ))
                    self.parts.pop()
            self.fullness = 100 - volume % 100
        else:
            self.fullness -= volume
        self.update |= SnakeChanges.change_fullness
        self._update_snake_consts()

    def spawn_food(self, f):
        sx = f.x // WorldConfig.sector_size
        sy = f.y // WorldConfig.sector_size
        for sec in self.sbb.sectors:
            if sec.x == sx and sec.y == sy:
                sec.insert_food(f)
                self.spawn.append(f)
                break

    def on_dead_food_spawn(self, ss, next_randomf):
        r = self.get_snake_body_part_radius()
        r2 = int(r * 3)
        count = int(self._sc * 2)
        food_size = int(100 / max(count, 1))

        for pt in self.parts:
            sx = int(pt.x / WorldConfig.sector_size)
            sy = int(pt.y / WorldConfig.sector_size)
            if 0 < sx < WorldConfig.sector_count_along_edge - 1 and 0 < sy < WorldConfig.sector_count_along_edge - 1:
                for _ in range(count):
                    f = Food(
                        x=int(pt.x + r - next_randomf() * r2),
                        y=int(pt.y + r - next_randomf() * r2),
                        size=food_size,
                        color=int(29 * next_randomf())
                    )
                    sec = ss.get_sector(sx, sy)
                    sec.insert_food(f)
                    self.spawn.append(f)

    def get_snake_scale(self):
        return self._gsc

    def get_snake_body_part_radius(self):
        return self._sbpr

    def get_snake_score(self):
        max_parts = WorldConfig.max_snake_parts
        fmlts = [(1.0 - i / max_parts) ** 2.25 for i in range(max_parts)]
        fpsls = [0.0] * max_parts
        for i in range(1, max_parts):
            fpsls[i] = fpsls[i - 1] + 1.0 / fmlts[i - 1]

        sct = min(len(self.parts) - 1, max_parts - 1)
        score = 15.0 * (fpsls[sct] + self.fullness / 100.0 / fmlts[sct] - 1) - 5
        return max(0, int(score))

    def _update_snake_consts(self):
        n = len(self.parts)
        self._gsc = 0.5 + 0.4 / max(1.0, 1.0 * (n - 1 + 16) / 36.0)
        self._sc = min(6.0, 1.0 + 1.0 * (n - 1 - 2) / 106.0)
        scang_x = 1.0 * (7 - (n - 1)) / 6.0
        self._scang = 0.13 + 0.87 * scang_x * scang_x
        self._ssp = Snake.nsp1 + Snake.nsp2 * self._sc
        self._fsp = self._ssp + 0.1
        self._sbpr = 29.0 * 0.5 * self._sc

    def get_head(self):
        return self.parts[0]

    def get_head_x(self):
        return self.parts[0].x

    def get_head_y(self):
        return self.parts[0].y

    def get_head_dx(self):
        return self.parts[0].x - self.parts[1].x

    def get_head_dy(self):
        return self.parts[0].y - self.parts[1].y

    def get_ptr(self):
        return self
