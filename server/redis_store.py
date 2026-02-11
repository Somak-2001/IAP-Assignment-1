import json
import os
import socket
import threading

import redis


class RedisStore:
    def __init__(self, host=None, port=None, db=None, default_room="lobby"):
        self.server_id = os.getenv("SERVER_ID") or f"{socket.gethostname()}-{os.getpid()}"
        self.default_room = default_room
        host = host or os.getenv("REDIS_HOST", "localhost")
        port = int(port or os.getenv("REDIS_PORT", "6379"))
        db = int(db or os.getenv("REDIS_DB", "0"))
        self.client = redis.Redis(host=host, port=port, db=db, decode_responses=True)

    def start_listener(self, on_message, on_logout):
        def run():
            pubsub = self.client.pubsub()
            pubsub.subscribe("chat:messages", "chat:logout")
            for item in pubsub.listen():
                if item.get("type") != "message":
                    continue
                channel = item.get("channel")
                try:
                    payload = json.loads(item.get("data") or "{}")
                except json.JSONDecodeError:
                    continue

                if channel == "chat:messages":
                    sender = payload.get("sender")
                    message = payload.get("message")
                    origin = payload.get("origin")
                    if sender and message is not None and origin:
                        on_message(sender, message, origin)
                elif channel == "chat:logout":
                    username = payload.get("username")
                    target = payload.get("target")
                    if username and target:
                        on_logout(username, target)

        threading.Thread(target=run, daemon=True).start()

    def set_session(self, username):
        key = f"session:{username}"
        old_server = self.client.get(key)
        self.client.set(key, self.server_id)
        return old_server

    def release_session(self, username):
        key = f"session:{username}"
        current = self.client.get(key)
        if current == self.server_id:
            self.client.delete(key)

    def publish_logout(self, username, target_server):
        payload = {"username": username, "target": target_server}
        self.client.publish("chat:logout", json.dumps(payload))

    def publish_message(self, sender_username, message):
        payload = {"sender": sender_username, "message": message, "origin": self.server_id}
        self.client.publish("chat:messages", json.dumps(payload))

    def join_room(self, username, room_name):
        if not room_name:
            room_name = self.default_room
        current_room = self.get_user_room(username)
        if current_room == room_name:
            return current_room, room_name, False

        if current_room:
            self.client.srem(f"room:{current_room}:users", username)
            if current_room != self.default_room and self.client.scard(f"room:{current_room}:users") == 0:
                self.client.srem("rooms", current_room)

        self.client.sadd("rooms", room_name)
        self.client.sadd(f"room:{room_name}:users", username)
        self.client.set(f"user:{username}:room", room_name)
        return current_room, room_name, True

    def leave_room(self, username):
        return self.join_room(username, self.default_room)

    def get_user_room(self, username):
        return self.client.get(f"user:{username}:room") or self.default_room

    def list_rooms(self):
        rooms = self.client.smembers("rooms")
        if not rooms:
            return [self.default_room]
        return sorted(rooms)

    def get_room_members(self, room_name):
        if not room_name:
            room_name = self.default_room
        return list(self.client.smembers(f"room:{room_name}:users"))

    def remove_user_from_room(self, username):
        current_room = self.client.get(f"user:{username}:room")
        if not current_room:
            return
        self.client.delete(f"user:{username}:room")
        self.client.srem(f"room:{current_room}:users", username)
        if current_room != self.default_room and self.client.scard(f"room:{current_room}:users") == 0:
            self.client.srem("rooms", current_room)

    def subscribe(self, subscriber, publisher):
        self.client.sadd(f"pubsub:{publisher}", subscriber)
        self.client.sadd(f"subs:{subscriber}", publisher)

    def unsubscribe(self, subscriber, publisher):
        removed = self.client.srem(f"pubsub:{publisher}", subscriber) == 1
        self.client.srem(f"subs:{subscriber}", publisher)
        return removed

    def get_subscribers(self, publisher):
        return list(self.client.smembers(f"pubsub:{publisher}"))

    def clear_subscriptions(self, subscriber):
        publishers = list(self.client.smembers(f"subs:{subscriber}"))
        for publisher in publishers:
            self.client.srem(f"pubsub:{publisher}", subscriber)
        self.client.delete(f"subs:{subscriber}")
