import threading

import bcrypt

_LOCK = threading.Lock()
_DEFAULT_USERS = {
    "alice": "1234",
    "bob": "1234",
    "admin": "admin",
}

_USERS = {
    username: bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    for username, password in _DEFAULT_USERS.items()
}


def verify_user(username, password):
    with _LOCK:
        stored_hash = _USERS.get(username)
        if not stored_hash:
            return False
        return bcrypt.checkpw(password.encode(), stored_hash)


def create_user(username, password):
    if not username or not password:
        return False, "Username and password required"
    with _LOCK:
        if username in _USERS:
            return False, "Username already exists"
        _USERS[username] = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        return True, "Account created"
