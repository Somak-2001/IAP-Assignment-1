from auth import verify_user, create_user


def handle_client(client_socket, server):
    username = None

    try:
        # ---- PRE-AUTH PHASE ----
        show_prompt = True
        while True:
            if show_prompt:
                client_socket.sendall(
                    b"Please login: /login <username> <password>\n"
                    b"Or create account: /createAccount <username> <password>\n"
                )
            show_prompt = True

            data = client_socket.recv(1024).decode().strip()
            if not data:
                return
            parts = data.split()

            if len(parts) == 3 and parts[0] == "/createAccount":
                ok, msg = create_user(parts[1], parts[2])
                client_socket.sendall((msg + "\n").encode())
                client_socket.sendall(b"Now login with: /login <username> <password>\n")
                show_prompt = False
                continue

            if len(parts) == 3 and parts[0] == "/login":
                username, password = parts[1], parts[2]
                break

            client_socket.sendall(b"Invalid command. Use /login or /createAccount\n")
            continue

        if not verify_user(username, password):
            client_socket.sendall(b"Authentication failed\n")
            return

        old_server = server.store.set_session(username)
        old_session = server.sessions.login(username, client_socket)
        server.store.clear_subscriptions(username)

        # FORCE LOGOUT OLD SESSION
        if old_session:
            try:
                old_session.sendall(
                    b"You were logged out because another session logged in.\n"
                )
                old_session.close()
            except (ConnectionResetError, ConnectionAbortedError, OSError):
                pass
        elif old_server and old_server != server.store.server_id:
            server.store.publish_logout(username, old_server)

        client_socket.sendall(b"Login successful! You can chat now.\n")
        server.store.join_room(username, server.store.default_room)
        client_socket.sendall(b"Joined lobby\n")
        try:
            peer = client_socket.getpeername()
        except (OSError, AttributeError):
            peer = "unknown"
        print(f"{username} logged in from {peer}")

        # ---- CHAT PHASE ----
        while True:
            try:
                msg = client_socket.recv(1024).decode().strip()
            except (ConnectionResetError, ConnectionAbortedError, OSError):
                break
            if not msg:
                break

            if msg.startswith("/"):
                handle_command(msg, username, client_socket, server)
                continue

            publish(username, msg, server)

    finally:
        if username:
            is_active = server.sessions.logout_if_match(username, client_socket)
            print(f"{username} disconnected")
        else:
            print("Unauthenticated client disconnected")

        if username and is_active:
            server.store.clear_subscriptions(username)
            server.store.release_session(username)
            server.store.remove_user_from_room(username)
        with server.lock:
            if client_socket in server.clients:
                server.clients.remove(client_socket)
        try:
            client_socket.close()
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            pass


def publish(sender_username, message, server):
    deliver_message_to_local_subscribers(sender_username, message, server)
    server.store.publish_message(sender_username, message)


def deliver_message_to_local_subscribers(sender_username, message, server):
    sender_room = server.store.get_user_room(sender_username)
    room_members = server.store.get_room_members(sender_room)
    subscribers = server.store.get_subscribers(sender_username)
    recipients = set(room_members) | set(subscribers)
    dead_clients = []

    for recipient in recipients:
        if recipient == sender_username:
            continue
        if server.store.get_user_room(recipient) != sender_room:
            continue
        client = server.sessions.get_socket(recipient)
        if not client:
            continue
        try:
            client.sendall((f"{sender_username}: {message}\n").encode())
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            dead_clients.append(client)

    if dead_clients:
        with server.lock:
            for dc in dead_clients:
                if dc in server.clients:
                    server.clients.remove(dc)


def handle_command(message, username, client_socket, server):
    parts = message.split(maxsplit=1)
    command = parts[0]

    if command == "/join":
        if len(parts) != 2 or not parts[1].strip():
            client_socket.sendall(b"Usage: /join <room>\n")
            return
        room_name = parts[1].strip()
        _, joined_room, changed = server.store.join_room(username, room_name)
        if changed:
            client_socket.sendall(f"Joined {joined_room}\n".encode())
            print(f"{username} joined room {joined_room}")
        else:
            client_socket.sendall(f"Already in {joined_room}\n".encode())
        return

    if command == "/leave":
        _, joined_room, changed = server.store.leave_room(username)
        if changed:
            client_socket.sendall(f"Joined {joined_room}\n".encode())
            print(f"{username} joined room {joined_room}")
        else:
            client_socket.sendall(f"Already in {joined_room}\n".encode())
        return

    if command == "/rooms":
        rooms = server.store.list_rooms()
        if rooms:
            client_socket.sendall(("Rooms: " + ", ".join(rooms) + "\n").encode())
        else:
            client_socket.sendall(b"No rooms available\n")
        return

    if command == "/subscribe":
        if len(parts) != 2 or not parts[1].strip():
            client_socket.sendall(b"Usage: /subscribe <user>\n")
            return
        target = parts[1].strip()
        if target == "":
            client_socket.sendall(b"Usage: /subscribe <user>\n")
            return
        server.store.subscribe(username, target)
        client_socket.sendall(f"Subscribed to {target}\n".encode())
        print(f"{username} subscribed to {target}")
        return

    if command == "/unsubscribe":
        if len(parts) != 2 or not parts[1].strip():
            client_socket.sendall(b"Usage: /unsubscribe <user>\n")
            return
        target = parts[1].strip()
        removed = server.store.unsubscribe(username, target)
        if removed:
            client_socket.sendall(f"Unsubscribed from {target}\n".encode())
            print(f"{username} unsubscribed from {target}")
        else:
            client_socket.sendall(f"Not subscribed to {target}\n".encode())
        return

    client_socket.sendall(b"Unknown command\n")
