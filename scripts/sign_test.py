import sys, time, math
sys.path.insert(0, "/data/robotics/mvp/src")
from mav import Mav

RATE = 10.0

def hold(mav, sec, vx=0, vy=0, vz=0, yr=0):
    n, t0 = 0, time.time()
    while time.time() - t0 < sec:
        mav.vel_body(vx, vy, vz, yr)
        mav.update()
        n += 1
        time.sleep(1.0 / RATE)
    return n / (time.time() - t0)

def snap(mav):
    mav.update()
    x, y, z, *_ = mav.local()
    return x, y, z, mav.yaw()

def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi

mav = Mav()
mav.set_mode("GUIDED")
mav.arm()
mav.takeoff(5.0)
hold(mav, 3)

tests = [("ileri  vx=+1", 1, 0, 0, 0), ("sag    vy=+1", 0, 1, 0, 0),
         ("yukari vz=-0.5", 0, 0, -0.5, 0), ("yaw    +0.3 rad/s", 0, 0, 0, 0.3)]
print("\ntest              ileri(m)  sag(m)  yukari(m)  yaw(derece)  Hz")
for name, vx, vy, vz, yr in tests:
    x0, y0, z0, w0 = snap(mav)
    hz = hold(mav, 5, vx, vy, vz, yr)
    hold(mav, 2)
    x1, y1, z1, w1 = snap(mav)
    dn, de = x1 - x0, y1 - y0
    fwd = dn * math.cos(w0) + de * math.sin(w0)
    right = -dn * math.sin(w0) + de * math.cos(w0)
    up = -(z1 - z0)
    dyaw = math.degrees(wrap(w1 - w0))
    print(f"{name:17s} {fwd:8.2f} {right:7.2f} {up:9.2f} {dyaw:11.1f} {hz:5.1f}")

print("\nDurma testi: 3 sn vx=+2, sonra komut KESILIYOR...")
hold(mav, 3, 2, 0, 0, 0)
t0 = time.time()
stop_t = None
while time.time() - t0 < 8:
    mav.update()
    _, _, _, vx, vy, _ = mav.local()
    v = math.hypot(vx, vy)
    if stop_t is None and v < 0.2:
        stop_t = time.time() - t0
    print(f"  t={time.time() - t0:4.1f} s  hiz={v:4.2f} m/s")
    time.sleep(0.5)
print("durma suresi:", f"{stop_t:.1f} s" if stop_t is not None else "8 sn'de durmadi")

mav.land()
print("LAND verildi.")
