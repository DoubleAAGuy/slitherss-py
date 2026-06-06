class WorldConfig:
    game_radius = 21600
    max_snake_parts = 411
    sector_size = 300
    sector_count_along_edge = 2 * game_radius // sector_size  # 144
    death_radius = game_radius - sector_size
    sector_diag_size = 425
    move_step_distance = 42
    frame_time_ms = 8
    protocol_version = 8

    def __init__(self):
        self.bots = 0
        self.snake_average_length = 2
        self.snake_min_length = 2
