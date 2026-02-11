import argparse
import socket
import ssl
import threading

def receive(sock, stop_event):
    while True:
        try:
            data = sock.recv(1024)
            if not data:
                print("Disconnected from server.")
                stop_event.set()
                break
            print(data.decode())
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            print("Disconnected from server.")
            stop_event.set()
            break

parser = argparse.ArgumentParser(description="Chat client")
parser.add_argument("--host", default="127.0.0.1", help="Server host")
parser.add_argument("--port", type=int, default=5000, help="Server port")
parser.add_argument("--cafile", default="certs/server.crt", help="CA/cert file to verify server")
args = parser.parse_args()

raw_sock = socket.socket()
raw_sock.connect((args.host, args.port))

context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=args.cafile)
context.check_hostname = False
sock = context.wrap_socket(raw_sock, server_hostname=args.host)

stop_event = threading.Event()
threading.Thread(target=receive, args=(sock, stop_event), daemon=True).start()

first = input().strip()
if first:
    sock.send((first + "\n").encode())

while True:
    if stop_event.is_set():
        break
    msg = input()
    if stop_event.is_set():
        break
    try:
        sock.send((msg + "\n").encode())
    except (ConnectionResetError, ConnectionAbortedError, OSError):
        print("Disconnected from server.")
        break
