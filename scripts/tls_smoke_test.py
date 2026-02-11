import argparse
import socket
import ssl
import sys
import time


def recv_line(sock, timeout):
    sock.settimeout(timeout)
    buf = b""
    while b"\n" not in buf:
        chunk = sock.recv(1024)
        if not chunk:
            break
        buf += chunk
    return buf.decode(errors="replace").strip()


def main():
    parser = argparse.ArgumentParser(description="TLS smoke test for chat server")
    parser.add_argument("--host", default="127.0.0.1", help="Server host")
    parser.add_argument("--port", type=int, default=5000, help="Server port")
    parser.add_argument("--cafile", default="certs/server.crt", help="CA/cert file to verify server")
    parser.add_argument("--username", default="alice", help="Test username")
    parser.add_argument("--password", default="1234", help="Test password")
    parser.add_argument("--timeout", type=float, default=3.0, help="Socket timeout in seconds")
    args = parser.parse_args()

    raw_sock = socket.socket()
    raw_sock.settimeout(args.timeout)
    raw_sock.connect((args.host, args.port))

    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=args.cafile)
    context.check_hostname = False

    with context.wrap_socket(raw_sock, server_hostname=args.host) as sock:
        banner = recv_line(sock, args.timeout)
        if "Please login" not in banner:
            print(f"FAIL: unexpected banner: {banner}")
            return 1

        login = f"LOGIN {args.username} {args.password}\n".encode()
        sock.sendall(login)

        response = recv_line(sock, args.timeout)
        if "Login successful" not in response:
            print(f"FAIL: unexpected login response: {response}")
            return 1

        time.sleep(0.1)
        print("PASS: TLS handshake and login succeeded")
        return 0


if __name__ == "__main__":
    sys.exit(main())
