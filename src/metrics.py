"""metrics.py - Olcum (Ch6, PROJECT.md §6). Iki saat ayrimi (D-010):
duvar saati = time.monotonic() (camera.py ile ayni saat), sim zamani = kare stamp'i ve /stats.
Kare basina zamanlar:
  t0 kare geldi (camera.py geri cagirmasi)   t1 ana dongu kareyi aldi
  t2 YOLO bitti                               t3 MAVLink komutu gonderildi
Bu zamanlar main.py'nin track_*.csv loguna yazilir; analiz: tools/analyze_metrics.py.
RTF: /stats mesajindan, sim_time ve real_time farklarindan hesaplanir."""
import threading
import time

from gz.msgs10.world_stats_pb2 import WorldStatistics
from gz.transport13 import Node


def _sn(t):
    return t.sec + t.nsec * 1e-9


class SimStats:
    """/stats aboneligi: son sim zamani ve RTF (son ~1 sn icin)."""

    def __init__(self, topic="/stats"):
        self._lock = threading.Lock()
        self.sim = None          # son sim zamani (sn)
        self.rtf = None          # son hesaplanan RTF
        self._ref = None         # (sim, real) RTF penceresi baslangici
        self._node = Node()
        if not self._node.subscribe(WorldStatistics, topic, self._on_stats):
            raise RuntimeError(f"abone olunamadi: {topic}")

    def _on_stats(self, msg):
        sim, real = _sn(msg.sim_time), _sn(msg.real_time)
        with self._lock:
            self.sim = sim
            if self._ref is None:
                self._ref = (sim, real)
            elif real - self._ref[1] >= 1.0:
                self.rtf = (sim - self._ref[0]) / (real - self._ref[1])
                self._ref = (sim, real)

    def get(self):
        with self._lock:
            return self.sim, self.rtf


if __name__ == "__main__":     # hizli test: Gazebo acikken 5 sn RTF yazdir
    s = SimStats()
    for _ in range(5):
        time.sleep(1.2)
        sim, rtf = s.get()
        print(f"sim {sim}  rtf {rtf}")
