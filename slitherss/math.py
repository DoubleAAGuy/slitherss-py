import math

f_pi = math.pi
f_2pi = 2.0 * math.pi


def normalize_angle(ang):
    return ang - f_2pi * math.floor(ang / f_2pi)


def intersect_segments(p0_x, p0_y, p1_x, p1_y,
                       p2_x, p2_y, p3_x, p3_y):
    s1_x = p1_x - p0_x
    s1_y = p1_y - p0_y
    s2_x = p3_x - p2_x
    s2_y = p3_y - p2_y
    d = (-s2_x * s1_y + s1_x * s2_y)
    epsilon = 0.0001
    if -epsilon <= d <= epsilon:
        return False
    s = (-s1_y * (p0_x - p2_x) + s1_x * (p0_y - p2_y))
    if s < 0 or s > d:
        return False
    t = (s2_x * (p0_y - p2_y) - s2_y * (p0_x - p2_x))
    return not (t < 0 or t > d)


def distance_squared_point_segment(v_x, v_y, w_x, w_y, p_x, p_y):
    l2 = distance_squared(v_x, v_y, w_x, w_y)
    if l2 == 0.0:
        return distance_squared(p_x, p_y, w_x, w_y)
    t = ((p_x - v_x) * (w_x - v_x) + (p_y - v_y) * (w_y - v_y)) / l2
    t = max(0.0, min(1.0, t))
    return distance_squared(p_x, p_y, v_x + t * (w_x - v_x), v_y + t * (w_y - v_y))


def distance_squared(p0_x, p0_y, p1_x, p1_y):
    dx = p0_x - p1_x
    dy = p0_y - p1_y
    return dx * dx + dy * dy


def distance_squared_int(p0_x, p0_y, p1_x, p1_y):
    dx = p0_x - p1_x
    dy = p0_y - p1_y
    return dx * dx + dy * dy


def intersect_circle(c_x, c_y, p_x, p_y, r):
    return distance_squared(c_x, c_y, p_x, p_y) <= r * r
