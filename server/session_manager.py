import threading


class SessionManager:
    def __init__(self):
        self.active_users = {}   # username -> socket
        self._lock = threading.Lock()

    def login(self, username, client_socket):
        with self._lock:
            old_socket = self.active_users.get(username)
            self.active_users[username] = client_socket
            return old_socket   # return old session if existed

    def logout_if_match(self, username, client_socket):
        with self._lock:
            if self.active_users.get(username) is client_socket:
                del self.active_users[username]
                return True
        return False

    def get_socket(self, username):
        with self._lock:
            return self.active_users.get(username)
