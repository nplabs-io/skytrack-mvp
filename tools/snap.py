"""snap.py - Ucus sirasinda kameradan kare alir, YOLO'yu TUM siniflarla calistirir,
kutulu resmi reports/snap_<ad>_<n>.jpg olarak kaydeder. MAVLink'e dokunmaz.
Kullanim: python tools/snap.py [ad=snap] [adet=10] [aralik_sn=3] [bekle_sn=25]"""
import os, sys, time
import cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from camera import Camera
from ultralytics import YOLO

AD = sys.argv[1] if len(sys.argv) > 1 else "snap"
ADET = int(sys.argv[2]) if len(sys.argv) > 2 else 10
ARALIK = float(sys.argv[3]) if len(sys.argv) > 3 else 3
BEKLE = float(sys.argv[4]) if len(sys.argv) > 4 else 25
os.makedirs("reports", exist_ok=True)
model = YOLO("yolo11n.pt")
cam = Camera()
print(f"[snap] {BEKLE:.0f} sn bekliyorum (kalkis), sonra {ADET} kare")
time.sleep(BEKLE)
for n in range(ADET):
    kare = cam.latest()[0]
    if kare is None:
        print("[snap] kare yok"); time.sleep(ARALIK); continue
    r = model.predict(kare, imgsz=1280, conf=0.10, device=0, verbose=False)[0]
    bul = [f"{r.names[int(c)]} {float(p):.2f}" for c, p in zip(r.boxes.cls, r.boxes.conf)]
    yol = f"reports/snap_{AD}_{n:02d}.jpg"
    cv2.imwrite(yol, r.plot())
    print(f"[snap] {yol}: {', '.join(bul) if bul else 'HICBIR SEY'}")
    time.sleep(ARALIK)
os._exit(0)
