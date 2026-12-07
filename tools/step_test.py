"""step_test.py - Basamak testi: uctan uca gecikme (Ch6, PROJECT.md §6.3).
Drone 6 m'de hover. Kontrolcuye YAPAY bir hedef verilir: hedef aniden saga (ya da sola) kaymis gibi.
Olculen (duvar saati, RTF ~1 oldugu icin sim zamanina esit sayilir; RTF de yazilir):
  t0     basamagin uygulandigi ilk karenin gelisi
  t3     o kare icin yaw komutunun gonderilmesi
  t_bas  ATTITUDE.yawspeed esigi (0.05 rad/s) ilk gectigi an  -> drone donmeye BASLADI
  t_yari yawspeed komutun yarisina ulastigi an                -> tepkinin yarisi
Uctan uca = t_bas - t0.  Otopilot + dinamik = t_bas - t3.  (Kamera render->gelis ~20 ms ayrica: tasima yasi.)
Kullanim: python tools/step_test.py [tekrar=5] [ex=0.5]
YOLO her karede calisir (gercek pipeline suresi olsun diye) ama sonucu KULLANILMAZ."""
import csv, os, sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
import numpy as np
from pymavlink import mavutil
from camera import Camera
from controller import Controller
from detector import Detector
from mav import Mav
from metrics import SimStats

TEKRAR = int(sys.argv[1]) if len(sys.argv) > 1 else 5
EX = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
ALT, GIMBAL, ESIK = 6.0, -30.0, 0.05
ONCE, BASAMAK, GERI = 2.0, 1.5, 3.0          # sn

ctl = Controller(fwd_on=False, h_ref=ALT, lost_frames=30)
det = Detector()
cam = Camera()
stats = SimStats()
mav = Mav()
mav.set_mode("GUIDED"); mav.arm(); mav.takeoff(ALT); mav.gimbal_pitch(GIMBAL)


def att_50hz():
    """ATTITUDE'u 50 Hz iste. MAVProxy kendi akis hizini (4 Hz) arada geri yazabiliyor (ch6-003),
    o yuzden her evrenin basinda tekrar gonderilir. Olcum cozunurlugu = mesaj araligi."""
    mav._cmd(mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 30, 20000)


att = []                                      # (gelis_wall, yawspeed, time_boot_ms)


def oku():
    while True:
        m = mav.m.recv_match(blocking=False)
        if m is None:
            return
        tip = m.get_type()
        mav.last[tip] = m
        if tip == "ATTITUDE":
            att.append((time.monotonic(), m.yawspeed, m.time_boot_ms))


def evre(sure, yr_hedef):
    """sure boyunca her yeni karede YOLO + komut. yr_hedef None: yaw 0, sayi: yapay hedef ex'i.
    Doner: ilk karenin (t0, t3, stamp, yr)"""
    att_50hz()
    ilk, last, t_bas = None, -1, time.monotonic()
    while time.monotonic() - t_bas < sure:
        oku()
        frame, stamp, wall, n = cam.latest()
        if frame is None or n == last:
            time.sleep(0.001); continue
        last = n
        h, w = frame.shape[:2]
        det.detect(frame)                                   # gercek sure, sonuc kullanilmiyor
        hedef = None if yr_hedef is None else {"cx": w / 2 * (1 + yr_hedef), "cy": h / 2}
        if hedef is None:
            yr, vz = 0.0, ctl.altitude(mav.alt())
        else:
            _, vz, yr, _ = ctl.update(hedef, w, h, stamp, mav.alt())
        mav.vel_body(0, 0, vz, yr)
        t3 = time.monotonic()
        if ilk is None:
            ilk = (wall, t3, stamp, yr)
    return ilk


evre(3.0, None)                               # gimbal otursun, hover
oku(); n_att = len(att); evre(2.0, None); oku()
hz = (len(att) - n_att) / 2.0
print(f">>> ATTITUDE {hz:.0f} Hz geliyor (cozunurluk ~{1000 / max(hz, 1):.0f} ms)")

os.makedirs("logs", exist_ok=True)
dosya = time.strftime("logs/step_%Y%m%d_%H%M%S.csv")
sonuc = []
try:
    for k in range(TEKRAR):
        isaret = 1 if k % 2 == 0 else -1
        evre(ONCE, None)
        i0 = len(att)
        t0, t3, stamp, yr = evre(BASAMAK, isaret * EX)
        oku()
        att_hz = (len(att) - i0) / BASAMAK                  # bu basamaktaki ATTITUDE hizi
        t_bas = next((a[0] for a in att[i0:] if a[0] > t0 and isaret * a[1] > ESIK), None)
        t_yari = next((a[0] for a in att[i0:] if a[0] > t0 and isaret * a[1] > abs(yr) / 2), None)
        evre(GERI, None)
        _, rtf = stats.get()
        r = dict(tekrar=k + 1, yon=isaret, yr_komut=round(yr, 3), stamp=round(stamp, 3),
                 pipe_ms=round((t3 - t0) * 1000, 1),
                 uctan_uca_ms=round((t_bas - t0) * 1000, 1) if t_bas else "",
                 otopilot_ms=round((t_bas - t3) * 1000, 1) if t_bas else "",
                 yari_ms=round((t_yari - t0) * 1000, 1) if t_yari else "",
                 rtf=round(rtf, 3) if rtf else "", att_hz=round(att_hz))
        sonuc.append(r)
        print(f"[{k + 1}/{TEKRAR}] yon {isaret:+d} komut {yr:+.2f} rad/s | pipeline {r['pipe_ms']} ms | "
              f"uctan uca {r['uctan_uca_ms']} ms | otopilot {r['otopilot_ms']} ms | ATTITUDE {att_hz:.0f} Hz"
              + ("  <-- GECERSIZ (<40 Hz)" if att_hz < 40 else ""))
except KeyboardInterrupt:
    print("\nCtrl+C")
finally:
    mav.vel_body(0, 0, 0, 0)
    mav.land()
    if sonuc:
        with open(dosya, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(sonuc[0])); w.writeheader(); w.writerows(sonuc)
        print("\n=== BASAMAK TESTI OZETI (sadece ATTITUDE >= 40 Hz olan tekrarlar) ===")
        for ad in ["pipe_ms", "uctan_uca_ms", "otopilot_ms", "yari_ms"]:
            a = np.array([r[ad] for r in sonuc if r[ad] != "" and r["att_hz"] >= 40], float)
            if len(a):
                print(f"{ad:14} medyan {np.median(a):6.1f}  min {a.min():6.1f}  max {a.max():6.1f} ms  (n={len(a)})")
        print("log:", dosya)
    os._exit(0)
