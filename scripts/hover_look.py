"""hover_look.py - Kalk, sabit irtifada hover yap, gimbal'i eg. Ctrl+C -> LAND.
Kullanim: python scripts/hover_look.py [irtifa_m=8] [gimbal_deg=-45]"""
import sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
from mav import Mav

alt = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0
deg = float(sys.argv[2]) if len(sys.argv) > 2 else -45.0

mav = Mav()
mav.set_mode("GUIDED")
mav.arm()
mav.takeoff(alt)
mav.gimbal_pitch(deg)
print(f"hover: {alt} m, gimbal {deg} derece. Inmek icin Ctrl+C")
try:
    t_print = 0
    while True:
        mav.vel_body(0, 0, 0, 0)
        mav.update()
        if time.time() - t_print > 2:
            t_print = time.time()
            print(f"irtifa {mav.alt():.2f} m")
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\nCtrl+C: LAND")
    mav.land()
