"""car_mover.py - Ch6 araba hedefi: statik arabayi "yol" uzerinde surer (gz set_pose servisi).
Yol: iki duz kisim (L m) + iki U donus (yaricap R) = kosu pisti seklinde, merkez (0, 10).
Kullanim: python tools/car_mover.py [sure_sn=120] [hiz=1.5] [L=10] [R=3]"""
import math, sys, time
from gz.transport13 import Node
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.boolean_pb2 import Boolean

SURE = float(sys.argv[1]) if len(sys.argv) > 1 else 120
HIZ = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
L = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
R = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
CY = 10.0
SERVIS = "/world/iris_runway/set_pose"
YARIM = math.pi * R
CEVRE = 2 * L + 2 * YARIM


def nokta(s):
    """yol uzerindeki s. metrenin (x, y, yon) degeri"""
    s %= CEVRE
    if s < L:                                   # alt duz, doguya
        return -L / 2 + s, CY - R, 0.0
    s -= L
    if s < YARIM:                               # sag U donus
        t = -math.pi / 2 + s / R
        return L / 2 + R * math.cos(t), CY + R * math.sin(t), t + math.pi / 2
    s -= YARIM
    if s < L:                                   # ust duz, batiya
        return L / 2 - s, CY + R, math.pi
    s -= L                                      # sol U donus
    t = math.pi / 2 + s / R
    return -L / 2 + R * math.cos(t), CY + R * math.sin(t), t + math.pi / 2


node = Node()
t0 = time.monotonic(); hata = 0
print(f"[car] {SURE:.0f} sn, {HIZ} m/s, yol: {L:g} m duz + U donus r={R:g} m, tur {CEVRE / HIZ:.0f} sn")
while time.monotonic() - t0 < SURE:
    x, y, yaw = nokta(HIZ * (time.monotonic() - t0))
    p = Pose(); p.name = "araba"
    p.position.x, p.position.y, p.position.z = x, y, 0.0
    p.orientation.z, p.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    ok, rep = node.request(SERVIS, p, Pose, Boolean, 200)
    if not (ok and rep.data):
        hata += 1
        if hata in (5, 50):
            print(f"[car] UYARI: {hata} set_pose istegi basarisiz")
    time.sleep(0.05)               # 20 Hz
print(f"[car] bitti, basarisiz istek {hata}")
