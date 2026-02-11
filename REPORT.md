# IAP Assignment 1 – Design Report

## 1. Overview
This project implements a distributed chat system for the Internet Architecture and Protocols (IAP) assignment. It starts from a threaded TCP server and incrementally adds authentication, rooms, publish/subscribe routing, Redis-backed shared state, TLS transport security, and Dockerized deployment.

The system uses only Python sockets and threads (no high-level chat frameworks) and is compatible with Python 3.9+.

---

## 2. Architecture

### 2.1 Components
- **`server/main.py`**: CLI entry point, config for host/port/TLS cert paths.
- **`server/server.py`**: Accepts TCP connections, wraps sockets with TLS, spawns one thread per client.
- **`server/client_handler.py`**: Login/create-account flow, command handling, message routing.
- **`server/auth.py`**: bcrypt password hashing + persistent user store (`server/users.json`).
- **`server/session_manager.py`**: Local active sockets per username (thread-safe).
- **`server/redis_store.py`**: Redis-backed sessions, rooms, subscriptions; Pub/Sub for cross-server delivery.
- **`client/client.py`**: TLS client with optional `/createAccount`, then normal login.

### 2.2 Data Stores
**In-memory / ephemeral:**
- User credentials (bcrypt hashes stored in memory).
- Sessions, rooms, and subscriptions (Redis-backed but not persisted).

---

## 3. Protocol and Commands

### 3.1 Login / Account Creation
- **Create account:** `/createAccount <username> <password>`
- **Login:** `/login <username> <password>`

Passwords are hashed with bcrypt before being stored.

### 3.2 Room Commands
- `/join <room>`
- `/leave` (returns to `lobby`)
- `/rooms`

### 3.3 Subscribe Commands
- `/subscribe <user>`
- `/unsubscribe <user>`

---

## 4. Message Routing Rules

The system combines **rooms** and **publish/subscribe**:
- A message from sender **S** is delivered to **all users in S’s current room**.
- Subscribers of **S** also receive the message **only if they are in the same room**.
- Ordering is preserved per publisher due to single-threaded send per client handler.

This keeps room chat intuitive while still supporting explicit subscriptions without cross-room leakage.

---

## 5. Duplicate Login Policy
Policy: **Force logout existing session**.
- When a user logs in, any existing session for that username is terminated.
- The old session receives a forced logout message before its socket is closed.
- This works across servers via Redis `chat:logout` notifications.

---

## 6. Redis Schema

**Keys:**
- `session:<username> -> <server_id>`
- `user:<username>:room -> <room>`
- `rooms` (set of room names)
- `room:<room>:users` (set of usernames)
- `pubsub:<publisher>` (set of subscribers)
- `subs:<subscriber>` (set of publishers subscribed to)

**Pub/Sub Channels:**
- `chat:messages` for cross-server message delivery
- `chat:logout` for forced logout across servers

---

## 7. Thread Safety
- Each client connection runs in its own thread with blocking I/O.
- Local session state is protected by a lock in `SessionManager`.
- Redis provides the global shared state for rooms and subscriptions.

---

## 8. TLS Security
- Server wraps accepted sockets with TLS (`ssl` module).
- Client verifies server certificates using a pinned cert file (`certs/server.crt`).
- Plaintext connections are rejected.

Self-signed certificates are generated with:
```
bash scripts/generate_certs.sh
```

---

## 9. Docker Deployment
- `docker/Dockerfile`: builds the server image.
- `docker-compose.yml`: starts Redis + two server instances.

Command:
```
sudo docker compose up --build
```

---

## 10. Testing

### Local (non-Docker)
1. Start Redis.
2. Run two servers on ports 5000 and 5001.
3. Run two clients (one per port).
4. Join same room and verify cross-server message delivery.

### TLS Smoke Test
```
python scripts/tls_smoke_test.py --host 127.0.0.1 --port 5000 --cafile certs/server.crt
```
Expected: `PASS: TLS handshake and login succeeded`

---

## 11. Conclusion
The system satisfies the assignment requirements by combining threaded TCP I/O, bcrypt-backed authentication, room-based chat, publish/subscribe routing, Redis-backed distributed state, TLS transport security, and Dockerized deployment. All runtime state is ephemeral and cleared on restart.
