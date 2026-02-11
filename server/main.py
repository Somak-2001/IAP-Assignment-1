import argparse
from server import ChatServer

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chat server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host")
    parser.add_argument("--port", type=int, default=5000, help="Bind port")
    parser.add_argument("--cert", default=None, help="TLS certificate path")
    parser.add_argument("--key", default=None, help="TLS key path")
    args = parser.parse_args()

    server = ChatServer(args.host, args.port, certfile=args.cert, keyfile=args.key)
    server.start()
