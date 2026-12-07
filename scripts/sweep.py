"""sweep.py - Irtifa x gimbal acisi taramasi (Ch4). Tek kalkis, her kombinasyonda
irtifaya git, gimbal'i eg, bekle, N sn YOLO olc. Sonuc: logs/sweep_*.csv + tablo.
Kullanim: python scripts/sweep.py [sure_sn=60] [imgsz=1280] [conf=0.15]
Ctrl+C -> LAND. Bu script calisirken hover_look.py CALISMAMALI (tek MAVLink sahibi)."""
import csv, subprocess, sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
import cv2
import numpy as np
from mav import Mav
from camera import Camera
from detector import Detector

SURE = float(sys.argv[1]) if len(sys.argv) > 1 else 60
IMGSZ = int(sys.argv[2]) if len(sys.argv) > 2 else 1280
CONF = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
KOMBI = [(6, -30), (6, -45), (8, -30), (8, -45), (10, -30), (10, -45)]


def vram_mb():
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used",
                                       "--format=csv,noheader,nounits"], text=True)
        return int(out.split()[0])
    except Exception:
        return -1


def hover(mav, sn):
    t0 = time.time()
    while time.time() - t0 < sn:
        mav.vel_body(0, 0, 0, 0)
        mav.update()
        time.sleep(0.1)


def irtifaya_git(mav, hedef, timeout=40):
    t0, iyi = time.time(), 0
    while time.time() - t0 < timeout:
        mav.update()
        a = mav.alt()
        if a is not None:
            hata = hedef - a
            vz = -max(-1.0, min(1.0, 0.8 * hata))  # vz + = asagi
            mav.vel_body(0, 0, vz, 0)
            iyi = iyi + 1 if abs(hata) < 0.15 else 0
            if iyi >= 10:
                return a
        time.sleep(0.1)
    return mav.alt()


def olc(mav, cam, det, sure, etiket):
    last, prev, kare, bulunan = -1, None, 0, 0
    sureler, boylar, t_cmd = [], [], 0
    t0 = time.monotonic()
    while time.monotonic() - t0 < sure:
        if time.monotonic() - t_cmd > 0.1:
            t_cmd = time.monotonic()
            mav.vel_body(0, 0, 0, 0)
            mav.update()
        frame, stamp, wall, n = cam.latest()
        if frame is None or n == last:
            cv2.waitKey(1)
            continue
        last = n
        hedef, n_kutu, ms = det.detect(frame, prev)
        kare += 1
        sureler.append(ms)
        if hedef:
            bulunan += 1
            prev = (hedef["cx"], hedef["cy"])
            x1, y1, x2, y2 = hedef["box"]
            boylar.append(y2 - y1)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
        else:
            prev = None
        cv2.putText(frame, f"{etiket}  tespit %{100*bulunan/kare:.0f}  {ms:.1f} ms", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow("sweep", frame)
        cv2.waitKey(1)
    s = np.array(sureler) if sureler else np.array([0.0])
    return dict(kare=kare, tespit=round(100 * bulunan / max(kare, 1), 1),
                p50=round(float(np.percentile(s, 50)), 1), p95=round(float(np.percentile(s, 95)), 1),
                boy_px=int(np.median(boylar)) if boylar else 0, vram=vram_mb())


det = Detector("yolo11n.pt", conf=CONF, imgsz=IMGSZ)
cam = Camera()
mav = Mav()
mav.set_mode("GUIDED")
mav.arm()
mav.takeoff(KOMBI[0][0])
dosya = time.strftime("logs/sweep_%Y%m%d_%H%M%S.csv")
sonuc = []
try:
    for alt, deg in KOMBI:
        a = irtifaya_git(mav, alt)
        mav.gimbal_pitch(deg)
        hover(mav, 3)
        etiket = f"{alt} m / {deg} derece"
        print(f"\n>>> {etiket} (irtifa {a:.2f} m), {SURE:.0f} sn olculuyor...")
        r = olc(mav, cam, det, SURE, etiket)
        r.update(alt=alt, deg=deg, alt_gercek=round(a, 2))
        sonuc.append(r)
        print(f"    tespit %{r['tespit']}  p50 {r['p50']} ms  p95 {r['p95']} ms  "
              f"boy {r['boy_px']} px  VRAM {r['vram']} MB")
        with open(dosya, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
            w.writeheader()
            w.writerows(sonuc)
except KeyboardInterrupt:
    print("\nCtrl+C: tarama durduruldu")
finally:
    cv2.destroyAllWindows()
    mav.land()
    print(f"\n=== TARAMA OZETI (yolo11n, imgsz {IMGSZ}, conf {CONF}, {SURE:.0f} sn) ===")
    print("irtifa  aci   tespit%  p50ms  p95ms  boy_px  VRAM_MB")
    for r in sonuc:
        print(f"{r['alt']:>5} m {r['deg']:>4}   {r['tespit']:>6}  {r['p50']:>5}  {r['p95']:>5}  "
              f"{r['boy_px']:>6}  {r['vram']:>7}")
    print("kayit:", dosya)
