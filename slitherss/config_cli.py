import argparse

from .config import WorldConfig


class IncomingConfig:
    def __init__(self):
        self.port = 8080
        self.help = False
        self.version = False
        self.verbose = False
        self.debug = False
        self.use_tls = False
        self.tls_cert_file = ""
        self.tls_key_file = ""
        self.world = WorldConfig()


def parse_command_line():
    parser = argparse.ArgumentParser(
        description="slither.io server in Python",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('-p', '--port', type=int, default=8080,
                        help='bind port (default: 8080)')
    parser.add_argument('-b', '--bots', type=int, default=0,
                        help='spawn bots on startup (default: 0)')
    parser.add_argument('--avg_len', type=int, default=2,
                        help='init snake average length (default: 2)')
    parser.add_argument('--min_len', type=int, default=2,
                        help='init snake min length (default: 2)')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='set verbose output')
    parser.add_argument('-d', '--debug', action='store_true',
                        help='enable debug mode')
    parser.add_argument('--tls', action='store_true',
                        help='enable TLS/SSL (WSS) support')
    parser.add_argument('--cert', type=str, default='',
                        help='path to TLS certificate file')
    parser.add_argument('--key', type=str, default='',
                        help='path to TLS private key file')

    args = parser.parse_args()

    config = IncomingConfig()
    config.port = args.port
    config.verbose = args.verbose
    config.debug = args.debug
    config.world.bots = args.bots
    config.world.snake_average_length = args.avg_len
    config.world.snake_min_length = args.min_len
    config.use_tls = args.tls
    config.tls_cert_file = args.cert
    config.tls_key_file = args.key

    if config.use_tls and (not config.tls_cert_file or not config.tls_key_file):
        parser.error("--cert and --key are required when --tls is enabled")

    return config
