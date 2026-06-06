#!/usr/bin/env python3
import asyncio
import logging

from slitherss.config_cli import parse_command_line
from slitherss.server import GameServer


def main():
    config = parse_command_line()

    level = logging.DEBUG if config.debug else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s [%(name)s] %(levelname)s: %(message)s'
    )

    server = GameServer(config)
    asyncio.run(server.run())


if __name__ == '__main__':
    main()
