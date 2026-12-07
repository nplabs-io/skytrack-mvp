"""cam_view.py - Kamerayi OpenCV penceresinde canli gosterir. Cikis: q"""
import sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
import cv2
from camera import Camera

cam = Camera()
print("kare bekleniyor... (Gazebo acik ve calisiyor olmali)")
t0, n0, last = time.monotonic(), 0, -1
fps = 0.0
while True:
    frame, stamp, wall, n = cam.latest()
    if frame is not None and n != last:
        last = n
        now = time.monotonic()
        if now - t0 >= 1.0:
            fps = (n - n0) / (now - t0)
            t0, n0 = now, n
            print(f"kare={n} duvar_fps={fps:.1f} sim_t={stamp:.2f}")
        show = frame.copy()
        cv2.putText(show, f"{fps:.1f} fps  sim {stamp:.1f}s", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.imshow("gimbal kamera", show)
    if cv2.waitKey(5) & 0xFF == ord("q"):
        break
cv2.destroyAllWindows()
