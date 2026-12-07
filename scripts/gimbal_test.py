"""gimbal_test.py - Gimbal'i Python'dan sirayla 0, -30, -45, -90 dereceye eger."""
import sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
from mav import Mav

mav = Mav()
for deg in [0, -30, -45, -90, -45]:
    mav.gimbal_pitch(deg)
    t0 = time.time()
    while time.time() - t0 < 4:
        mav.update()
        time.sleep(0.1)
print("bitti: gimbal -45 derecede birakildi")
