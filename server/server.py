import os
import socket
import ssl
import threading
from client_handler import handle_client, deliver_message_to_local_subscribers
from session_manager import SessionManager
from redis_store import RedisStore

class ChatServer:
    def __init__(self, host, port, certfile=None, keyfile=None):
        self.host = host
        self.port = port
        self.clients = set()        # store sockets
        self.lock = threading.Lock()
        self.sessions = SessionManager()
        self.store = RedisStore()
        self.certfile = certfile or os.getenv("TLS_CERT", "certs/server.crt")
        self.keyfile = keyfile or os.getenv("TLS_KEY", "certs/server.key")
        self._ssl_context = None

    def start(self):
        if not self.certfile or not self.keyfile:
            raise RuntimeError("TLS cert/key not configured")
        self._ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        self._ssl_context.load_cert_chain(certfile=self.certfile, keyfile=self.keyfile)

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind((self.host, self.port))
        sock.listen(5)

        print("Server started...")
        self.store.start_listener(self._handle_pubsub_message, self._handle_logout_message)

        while True:
            client_socket, addr = sock.accept()
            try:
                client_socket = self._ssl_context.wrap_socket(client_socket, server_side=True)
            except ssl.SSLError:
                try:
                    client_socket.close()
                except (ConnectionResetError, ConnectionAbortedError, OSError):
                    pass
                continue

            print(f"Connected: {addr}")

            # ADD CLIENT
            with self.lock:
                self.clients.add(client_socket)

            thread = threading.Thread(
                target=handle_client,
                args=(client_socket, self),
                daemon=True
            )
            thread.start()

    def _handle_pubsub_message(self, sender_username, message, origin_server):
        if origin_server == self.store.server_id:
            return
        deliver_message_to_local_subscribers(sender_username, message, self)

    def _handle_logout_message(self, username, target_server):
        if target_server != self.store.server_id:
            return
        client_socket = self.sessions.get_socket(username)
        if not client_socket:
            return
        try:
            client_socket.sendall(
                b"You were logged out because another session logged in.\n"
            )
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        try:
            client_socket.close()
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        self.sessions.logout_if_match(username, client_socket)
