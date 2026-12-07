import sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
from mav import Mav

mav = Mav()
mav.set_mode("GUIDED")
mav.arm()
mav.takeoff(5.0)
print("5 sn hover...")
t0 = time.time()
while time.time() - t0 < 5:
    mav.vel_body(0, 0, 0, 0)
    mav.update()
    time.sleep(0.1)
print(f"irtifa: {mav.alt():.2f} m, yaw: {mav.yaw():.2f} rad")
mav.land()
print("LAND verildi, Gazebo'da inisi izle.")
