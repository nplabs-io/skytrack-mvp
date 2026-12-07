"""det_view.py - Kamera + YOLO canli. Kutu ciz, tespit orani ve sure olc.
Kullanim: python scripts/det_view.py [sure_sn=0 (sinirsiz)] [model=yolo11n.pt] [imgsz=1280] [conf=0.15]
Tuslar: q = cik, s = kareyi logs/frames/ icine kaydet"""
import os, sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
import cv2
import numpy as np
import torch
from camera import Camera
from detector import Detector

sure = float(sys.argv[1]) if len(sys.argv) > 1 else 0
model = sys.argv[2] if len(sys.argv) > 2 else "yolo11n.pt"
os.makedirs("logs/frames", exist_ok=True)

imgsz = int(sys.argv[3]) if len(sys.argv) > 3 else 1280
conf = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15
det = Detector(model, conf=conf, imgsz=imgsz)
cam = Camera()
print("kare bekleniyor...")
last, prev, kare, bulunan = -1, None, 0, 0
sureler, t_basla, t_print = [], None, time.monotonic()
while True:
    frame, stamp, wall, n = cam.latest()
    if frame is None or n == last:
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        continue
    last = n
    if t_basla is None:
        t_basla = time.monotonic()
    hedef, n_kutu, ms = det.detect(frame, prev)
    kare += 1
    sureler.append(ms)
    show = frame.copy()
    if hedef:
        bulunan += 1
        prev = (hedef["cx"], hedef["cy"])
        x1, y1, x2, y2 = hedef["box"]
        cv2.rectangle(show, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(show, f"person {hedef['conf']:.2f} {x2-x1}x{y2-y1}px", (x1, max(y1 - 5, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    else:
        prev = None
    oran = 100 * bulunan / kare
    cv2.putText(show, f"tespit %{oran:.0f}  {ms:.1f} ms  sim {stamp:.1f}s", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.imshow("YOLO", show)
    k = cv2.waitKey(1) & 0xFF
    if k == ord("s"):
        p = f"logs/frames/kare_{n}.png"
        cv2.imwrite(p, frame)
        print("kaydedildi:", p)
    now = time.monotonic()
    if now - t_print >= 2:
        t_print = now
        print(f"kare={kare} tespit=%{oran:.1f} sure={ms:.1f} ms kutu={n_kutu}")
    if k == ord("q") or (sure > 0 and now - t_basla >= sure):
        break
cv2.destroyAllWindows()
if kare:
    s = np.array(sureler)
    gecen = time.monotonic() - t_basla
    print(f"\n=== OZET ({model}, imgsz {imgsz}, conf {conf}) ===")
    print(f"sure {gecen:.1f} sn, kare {kare}, islenen fps {kare/gecen:.1f}")
    print(f"tespit orani %{100*bulunan/kare:.1f} ({bulunan}/{kare})")
    print(f"cikarim ms: p50 {np.percentile(s,50):.1f}  p95 {np.percentile(s,95):.1f}  max {s.max():.1f}")
    print(f"torch VRAM (en yuksek): {torch.cuda.max_memory_allocated()/1e6:.0f} MB")
