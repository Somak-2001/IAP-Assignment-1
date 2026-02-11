## IAP Assignment 1 – Distributed Chat System

This repository implements a threaded chat server that evolves into a Redis-backed, multi-server system with TLS transport and Docker deployment. It uses raw sockets and Python threads (no high-level chat frameworks).

---

## Features (Problems 1–8)
1. **Thread-Based Server**: one thread per client, blocking I/O, graceful disconnects.
2. **Authentication**: `LOGIN <username> <password>` with bcrypt-hashed passwords.
3. **Duplicate Login Policy**: **force logout** of the existing session.
4. **Rooms**: `/join`, `/leave`, `/rooms` with default room `lobby`.
5. **Publish/Subscribe**: `/subscribe`, `/unsubscribe`.
   - Message delivery: **all users in the same room receive messages**, plus subscribers (room-filtered).
6. **Redis Distributed State**: sessions/rooms/subscriptions stored in Redis; cross-server messages via Redis Pub/Sub.
7. **TLS**: server sockets are TLS-wrapped; client verifies server cert.
8. **Docker**: Dockerfile + docker-compose for Redis + multiple servers.

---

## Prerequisites (Ubuntu)
- Python 3.9+
- Redis
- OpenSSL (for cert generation)

### Python venv (recommended)
Ubuntu uses PEP 668. Use a venv:
```
sudo apt update
sudo apt install -y python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirement.txt
```

### Generate TLS certs (one-time)
```
bash scripts/generate_certs.sh
```

### Start Redis (local)
```
sudo service redis-server start
```

---

## Run (Local, TLS + Redis)

### Start Two Servers
Terminal 1:
```
SERVER_ID=server-1 python server/main.py --port 5000
```

Terminal 2:
```
SERVER_ID=server-2 python server/main.py --port 5001
```

### Run Clients
```
python client/client.py --cafile certs/server.crt
```
If running from `client/` directory:
```
python client.py --cafile ../certs/server.crt
```

### Expected Output
Server:
- `Server started...`
- `Connected: ('127.0.0.1', <client_port>)`
- `<username> disconnected`

Client:
- Prompts for `Username:` and `Password:`
- After login: `Login successful! You can chat now.` and `Joined lobby`

---

## Commands (Client)
- `/login <username> <password>`
- `/createAccount <username> <password>`
- `/join <room>`
- `/leave`
- `/rooms`
- `/subscribe <user>`
- `/unsubscribe <user>`

---

## Credentials & Persistence

### Default Accounts
Seeded in-memory on each server start:
- `alice / 1234`
- `bob / 1234`
- `admin / admin`

### Create Account
```
/createAccount <username> <password>
```
Then login normally.

### Persistence Policy
- **Not persistent**: credentials, sessions, rooms, subscriptions. All state is in-memory/Redis and is lost on restart.

---

## Quick Test
1. Client A: `/join room1`
2. Client B: `/join room1`
3. Client A sends a message
Expected: Client B receives it.

---

## TLS Smoke Test (Optional)
```
python scripts/tls_smoke_test.py --host 127.0.0.1 --port 5000 --cafile certs/server.crt
```
Expected:
- `PASS: TLS handshake and login succeeded`

---

## Docker

Build and run:
```
sudo docker compose up --build
```

This starts Redis, `server1` on port `5000`, and `server2` on port `5001`.

Docker test:
1. Run client on `5000` and `5001`.
2. Join same room and send messages across servers.
Expected: cross-server delivery works.

---

## Project Layout
```
server/
  main.py
  server.py
  client_handler.py
  auth.py
  session_manager.py
  rooms.py
  pubsub.py
  redis_store.py
client/
  client.py
certs/
scripts/
  generate_certs.sh
  tls_smoke_test.py
docker/
  Dockerfile
docker-compose.yml
README.md
REPORT.md
REPORT.pdf
```
