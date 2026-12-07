"""sim_clock.py - Gazebo /clock topic'ini dinler, anlik sim zamanini verir."""
import threading
import time

from gz.msgs10.clock_pb2 import Clock
from gz.transport13 import Node


class SimClock:
    def __init__(self, topic="/clock"):
        self._lock = threading.Lock()
        self._sim = None    # sim zamani (sn)
        self._wall = None   # geldigi duvar saati (time.monotonic)
        self._node = Node()
        if not self._node.subscribe(Clock, topic, self._on_clock):
            raise RuntimeError(f"abone olunamadi: {topic}")

    def _on_clock(self, msg):
        t = msg.sim.sec + msg.sim.nsec * 1e-9
        with self._lock:
            self._sim, self._wall = t, time.monotonic()

    def now(self):
        """(sim_zamani, duvar_zamani). Henuz mesaj yoksa (None, None)."""
        with self._lock:
            return self._sim, self._wall
