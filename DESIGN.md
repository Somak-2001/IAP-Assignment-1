# Design Document – IAP Assignment 1 Chat System

## 1. Overview
This project implements a progressive chat system that evolves from a basic threaded TCP server into a distributed, Redis-backed publish/subscribe messaging system. The system is implemented using raw sockets without high-level frameworks.

Completed phases:
- Threaded server (Problem 1)
- Authentication (Problem 2)
- Duplicate login policy (Problem 3)
- Rooms (Problem 4)
- Publish/Subscribe (Problem 5)
- Redis distribution (Problem 6)
- TLS encryption (Problem 7)
- Docker deployment (Problem 8)

---

## 2. Architecture (Current)

### 2.1 Local Server Components
- **`server.py`**: Accepts TCP connections, spawns client threads.
- **`client_handler.py`**: Handles login, commands, and message routing.
- **`auth.py`**: bcrypt-based password verification.
- **`session_manager.py`**: Tracks active local sessions (username → socket).
- **`redis_store.py`**: Central state and pub/sub integration.

### 2.2 Redis as Central State
Redis stores:
- Sessions: `session:<username> → <server_id>`
- User rooms: `user:<username>:room → <room>`
- Rooms registry: `rooms` set, `room:<room>:users` set
- Pub/Sub: `pubsub:<publisher>` set of subscribers

Cross-server communication:
- `chat:messages` channel for published messages
- `chat:logout` channel for forced logout across servers

### 2.3 Runtime Flow
1. Client connects to server.
2. Must send `LOGIN <user> <pass>`.
3. Redis marks session ownership (`session:<user>`).
4. If another server owned that session, a logout notification is published.
5. User enters default room `lobby`.
6. Messages are routed to **room members**, and also to **subscribers in the same room**.

---

## 3. Message Model

### 3.1 Commands
- `/join <room>`
- `/leave`
- `/rooms`
- `/subscribe <user>`
- `/unsubscribe <user>`

### 3.2 Delivery Rule
A message from sender S is delivered to:
- all users in the same room as S
- any subscribers of S who are also in that room
- on any server instance (via Redis Pub/Sub)

---

## 4. Concurrency and Consistency

### 4.1 Duplicate Login Policy
Policy: **Force logout existing session**.
When a second login occurs:
- Existing session is notified and closed.
- New session becomes active.
Across servers, Redis `chat:logout` ensures the old server closes the socket.

### 4.2 Thread Safety
Local data structures (active sockets) are guarded by locks. Redis operations provide centralized consistency for sessions, rooms, and subscriptions.

---

## 5. Security (TLS)
Transport security is provided with TLS:
- Server wraps sockets in SSL.
- Clients verify server certificates.
- Certificates stored under `certs/`.

---

## 6. Deployment (Docker)
Docker support is provided:
- `docker-compose.yml` to run Redis + multiple servers.
- `Dockerfile` for server image.

---

## 7. Ubuntu/WSL Deployment
Ubuntu/WSL is recommended for running Redis and multi-server tests on Windows. See `README.md` for steps.
