from bisect import bisect_left
from dataclasses import dataclass, field
from typing import List

from .config import WorldConfig


@dataclass
class BoundBoxPos:
    x: float = 0.0
    y: float = 0.0
    r: float = 0.0

    def intersect(self, other):
        from .math import intersect_circle
        return intersect_circle(self.x, self.y, other.x, other.y, self.r + other.r)


@dataclass
class BoundBox:
    pos: BoundBoxPos = field(default_factory=BoundBoxPos)
    id_: int = 0
    snake: 'Snake' = None
    sectors: List['Sector'] = field(default_factory=list)

    @property
    def x(self):
        return self.pos.x

    @x.setter
    def x(self, v):
        self.pos.x = v

    @property
    def y(self):
        return self.pos.y

    @y.setter
    def y(self, v):
        self.pos.y = v

    @property
    def r(self):
        return self.pos.r

    @r.setter
    def r(self, v):
        self.pos.r = v

    def insert(self, s):
        i = bisect_left(self.sectors, s)
        self.sectors.insert(i, s)

    def remove_unsorted(self, i):
        if i + 1 < len(self.sectors):
            self.sectors[i] = self.sectors[-1]
            self.sectors.pop()
            return True
        else:
            self.sectors.pop()
            return False

    def is_present(self, s):
        from bisect import bisect_left
        i = bisect_left(self.sectors, s)
        return i < len(self.sectors) and self.sectors[i] == s

    def sort(self):
        self.sectors.sort()

    @property
    def sectors_count(self):
        return len(self.sectors)

    @property
    def snakes_in_sectors_count(self):
        return sum(len(s.snakes) for s in self.sectors)


class Sector:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        half = WorldConfig.sector_size // 2
        self.box = BoundBoxPos(
            float(WorldConfig.sector_size * x + half),
            float(WorldConfig.sector_size * y + half),
            WorldConfig.sector_diag_size / 2.0
        )
        self.snakes: List[BoundBox] = []
        self.food: List['Food'] = []

    def intersect(self, box2):
        return self.box.intersect(box2)

    def insert_food(self, f):
        i = bisect_left(self.food, f.x, key=lambda x: x.x)
        self.food.insert(i, f)

    def remove_food(self, i):
        if 0 <= i < len(self.food):
            del self.food[i]

    def find_closest_food(self, fx):
        return bisect_left(self.food, fx, key=lambda x: x.x)

    def sort_food(self):
        self.food.sort(key=lambda x: x.x)

    def remove_snake(self, id_):
        self.snakes = [bb for bb in self.snakes if bb.id_ != id_]

    def __lt__(self, other):
        return (self.x, self.y) < (other.x, other.y)

    def __eq__(self, other):
        if isinstance(other, Sector):
            return self.x == other.x and self.y == other.y
        return NotImplemented

    def __hash__(self):
        return hash((self.x, self.y))


class SectorSeq:
    def __init__(self):
        self.sectors = []

    def init_sectors(self):
        count = WorldConfig.sector_count_along_edge
        self.sectors = [
            Sector(i % count, i // count)
            for i in range(count * count)
        ]

    def get_index(self, x, y):
        return y * WorldConfig.sector_count_along_edge + x

    def get_sector(self, x, y):
        return self.sectors[self.get_index(x, y)]

    def __iter__(self):
        return iter(self.sectors)


class SnakeBoundBox(BoundBox):
    def insert_sorted_with_reg(self, s):
        self.insert(s)
        s.snakes.append(self)

    def update_box_new_sectors(self, ss, bb_r, new_x, new_y, old_x, old_y):
        new_sx = int(new_x / WorldConfig.sector_size)
        new_sy = int(new_y / WorldConfig.sector_size)
        old_sx = int(old_x / WorldConfig.sector_size)
        old_sy = int(old_y / WorldConfig.sector_size)
        if new_sx == old_sx and new_sy == old_sy:
            return
        box = BoundBoxPos(new_x, new_y, bb_r)
        map_w = int(WorldConfig.sector_count_along_edge)
        for j in range(new_sy - 1, new_sy + 2):
            for i in range(new_sx - 1, new_sx + 2):
                if 0 <= i < map_w and 0 <= j < map_w:
                    new_sector = ss.get_sector(i, j)
                    if not self.is_present(new_sector) and new_sector.intersect(box):
                        self.insert_sorted_with_reg(new_sector)

    def update_box_old_sectors(self):
        prev_len = len(self.sectors)
        i = 0
        while i < len(self.sectors):
            sec = self.sectors[i]
            if not sec.intersect(self.pos):
                sec.remove_snake(self.id_)
                if self.remove_unsorted(i):
                    continue
                else:
                    break
            i += 1
        if prev_len != len(self.sectors):
            self.sort()


class ViewPort(BoundBox):
    def __init__(self):
        super().__init__()
        self.new_sectors = []
        self.old_sectors = []

    def reg_new_sector_if_missing(self, s):
        if s not in self.new_sectors:
            self.new_sectors.append(s)

    def reg_old_sector_if_missing(self, s):
        if s not in self.old_sectors:
            self.old_sectors.append(s)

    def insert_sorted_with_delta(self, s):
        self.insert(s)
        self.reg_new_sector_if_missing(s)

    def update_box_new_sectors(self, ss, new_x, new_y, old_x, old_y):
        new_sx = int(new_x / WorldConfig.sector_size)
        new_sy = int(new_y / WorldConfig.sector_size)
        old_sx = int(old_x / WorldConfig.sector_size)
        old_sy = int(old_y / WorldConfig.sector_size)
        if new_sx == old_sx and new_sy == old_sy:
            return
        map_w = int(WorldConfig.sector_count_along_edge)
        for j in range(new_sy - 3, new_sy + 4):
            for i in range(new_sx - 3, new_sx + 4):
                if 0 <= i < map_w and 0 <= j < map_w:
                    new_sector = ss.get_sector(i, j)
                    if not self.is_present(new_sector) and new_sector.intersect(self.pos):
                        self.insert_sorted_with_delta(new_sector)

    def update_box_old_sectors(self):
        prev_len = len(self.sectors)
        i = 0
        while i < len(self.sectors):
            sec = self.sectors[i]
            if not sec.intersect(self.pos):
                self.reg_old_sector_if_missing(sec)
                if self.remove_unsorted(i):
                    continue
                else:
                    break
            i += 1
        if prev_len != len(self.sectors):
            self.sort()
