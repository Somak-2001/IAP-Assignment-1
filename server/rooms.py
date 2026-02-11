import threading


class RoomsManager:
    def __init__(self, default_room="lobby"):
        self.default_room = default_room
        self._lock = threading.Lock()
        self._room_members = {default_room: set()}
        self._client_room = {}  # socket -> room

    def join_room(self, client_socket, room_name):
        if not room_name:
            room_name = self.default_room
        with self._lock:
            current_room = self._client_room.get(client_socket)
            if current_room == room_name:
                return current_room, room_name, False

            if current_room:
                members = self._room_members.get(current_room)
                if members:
                    members.discard(client_socket)
                    if not members and current_room != self.default_room:
                        del self._room_members[current_room]

            self._room_members.setdefault(room_name, set()).add(client_socket)
            self._client_room[client_socket] = room_name
            return current_room, room_name, True

    def leave_room(self, client_socket):
        return self.join_room(client_socket, self.default_room)

    def get_room(self, client_socket):
        with self._lock:
            return self._client_room.get(client_socket, self.default_room)

    def list_rooms(self):
        with self._lock:
            return sorted(self._room_members.keys())

    def remove_client(self, client_socket):
        with self._lock:
            current_room = self._client_room.pop(client_socket, None)
            if current_room:
                members = self._room_members.get(current_room)
                if members:
                    members.discard(client_socket)
                    if not members and current_room != self.default_room:
                        del self._room_members[current_room]

    def get_room_members(self, room_name):
        with self._lock:
            return list(self._room_members.get(room_name, set()))
