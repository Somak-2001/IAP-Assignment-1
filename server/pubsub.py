import threading


class PubSubManager:
    def __init__(self):
        self._lock = threading.Lock()
        self._subscribers_by_publisher = {}  # publisher -> set(subscriber)

    def subscribe(self, subscriber, publisher):
        with self._lock:
            self._subscribers_by_publisher.setdefault(publisher, set()).add(subscriber)

    def unsubscribe(self, subscriber, publisher):
        with self._lock:
            subs = self._subscribers_by_publisher.get(publisher)
            if not subs:
                return False
            if subscriber in subs:
                subs.remove(subscriber)
                if not subs:
                    del self._subscribers_by_publisher[publisher]
                return True
            return False

    def get_subscribers(self, publisher):
        with self._lock:
            return list(self._subscribers_by_publisher.get(publisher, set()))
