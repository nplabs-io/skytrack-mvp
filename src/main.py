"""main.py - Kapali dongu takip (Ch5, Ch6: olcum t0-t3 + RTF): kare -> YOLO -> controller -> vel_body -> log.
Kullanim: python src/main.py [sure_sn=90] [ileri=0|1] [kp_yaw=0.8] [kp_fwd=1.5] [kd_yaw=0] [kayip_sn=0] [senaryo=""]
senaryo: log adina eklenir (ornek: normal, gui0, hizli). Bitiste eve (0,0) doner, iner, motor durana kadar bekler.
kayip_sn > 0: o saniyede gimbal 10 sn +40 dereceye (gokyuzu) kalkar (hedef kaybi testi, K3), sonra geri doner.
Tuslar: q veya Ctrl+C = bitir ve LAND."""
import csv, os, sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
import cv2
import numpy as np
from camera import Camera
from controller import Controller, norm_error
from detector import Detector
from mav import Mav
from metrics import SimStats

SURE = float(sys.argv[1]) if len(sys.argv) > 1 else 90
ILERI = (sys.argv[2] == "1") if len(sys.argv) > 2 else False
KP_YAW = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
KP_FWD = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5
KD_YAW = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
KAYIP_SN = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
SENARYO = sys.argv[7] if len(sys.argv) > 7 else ""
HEDEF = sys.argv[8] if len(sys.argv) > 8 else "person"   # person | car (COCO 0 | 2)
KAYIP_SURE = 10.0
ALT, GIMBAL, BANT = 6.0, -30.0, 0.2     # D-014; K2 bandi +-%20
KAYIP_KARE = 30                         # 1 sn; kose kayiplari en fazla 18 kare (D-015)

ctl = Controller(kp_yaw=KP_YAW, kp_fwd=KP_FWD, kd_yaw=KD_YAW, fwd_on=ILERI, h_ref=ALT, lost_frames=KAYIP_KARE)
det = Detector(cls={"car": 2, "arac": [2, 4, 7]}.get(HEDEF, 0))   # arac = car+airplane+truck (ch6-018)
cam = Camera()
stats = SimStats()
mav = Mav()
mav.set_mode("GUIDED")
mav.arm()
mav.takeoff(ALT)
mav.gimbal_pitch(GIMBAL)
t0 = time.monotonic()
while time.monotonic() - t0 < 3:          # gimbal otursun
    mav.vel_body(0, 0, 0, 0); mav.update(); time.sleep(0.1)

os.makedirs("logs", exist_ok=True)
etiket = f"yaw{KP_YAW}_fwd{KP_FWD if ILERI else 0}_kd{KD_YAW}" + (f"_{SENARYO}" if SENARYO else "")
dosya = time.strftime(f"logs/track_%Y%m%d_%H%M%S_{etiket}.csv")
f = open(dosya, "w", newline="")
log = csv.writer(f)
log.writerow(["wall", "stamp", "bulundu", "cx", "cy", "ex", "ey", "vx", "vz", "yaw_rate",
              "durum", "alt", "yaw", "det_ms", "t0", "t1", "t2", "t3", "sim_now", "rtf"])
print(f">>> TAKIP basladi: {SURE:.0f} sn, ileri={'acik' if ILERI else 'kapali'}, "
      f"kp_yaw={KP_YAW} kp_fwd={KP_FWD} kd_yaw={KD_YAW}. Bitirmek: q veya Ctrl+C")

last, prev, kare, bulunan, bantta = -1, None, 0, 0, 0
t_basla, t_kare, t_print = time.monotonic(), time.monotonic(), 0
alts, takip_bas, en_uzun = [], None, 0.0
pipe_ms, rtfs = [], []           # Ch6: t3-t0 (ms) ve RTF ozet icin
gimbal_durum = "normal"          # normal -> asagi -> geri
kayip_bas_pos, kayip_suruk = None, []   # KAYIP sirasinda yatay kayma (m)
try:
    while time.monotonic() - t_basla < SURE:
        mav.update()
        t_ucus = time.monotonic() - t_basla
        if KAYIP_SN > 0 and gimbal_durum == "normal" and t_ucus > KAYIP_SN:
            mav.gimbal_pitch(40); gimbal_durum = "asagi"
            print(">>> KAYIP TESTI: kamera yukari (+40, gokyuzu), hedef gorunmeyecek")
        elif gimbal_durum == "asagi" and t_ucus > KAYIP_SN + KAYIP_SURE:
            mav.gimbal_pitch(GIMBAL); gimbal_durum = "geri"
            print(">>> KAYIP TESTI bitti: kamera geri (-30)")
        frame, stamp, wall, n = cam.latest()
        if frame is None or n == last:
            if time.monotonic() - t_kare > 0.5:   # kamera durduysa: hover
                mav.vel_body(0, 0, 0, 0)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
            continue
        t1 = time.monotonic()            # t0 = wall (kare geldi), t1 = dongu aldi
        last, t_kare = n, t1
        h, w = frame.shape[:2]
        hedef, _, ms = det.detect(frame, prev)
        t2 = time.monotonic()            # YOLO bitti
        alt = mav.alt()
        ctl.fwd_on = ILERI and gimbal_durum != "asagi"   # "yukarida = uzak" sadece -30 derecede gecerli
        vx, vz, yr, durum = ctl.update(hedef, w, h, stamp, alt)
        mav.vel_body(vx, 0, vz, yr)
        t3 = time.monotonic()            # komut gonderildi
        sim_now, rtf = stats.get()
        pipe_ms.append((t3 - wall) * 1000)
        if rtf is not None:
            rtfs.append(rtf)
        kare += 1
        if alt is not None:
            alts.append(alt)
        ex = ey = ""
        if hedef:
            bulunan += 1
            prev = (hedef["cx"], hedef["cy"])
            ex, ey = norm_error(hedef["cx"], hedef["cy"], w, h)
            if abs(ex) <= BANT and abs(ey) <= BANT:
                bantta += 1
        else:
            prev = None
        # en uzun kesintisiz takip (KAYIP olmadan), sim zamaniyla
        if durum != "KAYIP":
            takip_bas = stamp if takip_bas is None else takip_bas
            en_uzun = max(en_uzun, stamp - takip_bas)
        else:
            takip_bas = None
        pos = mav.local()
        if durum == "KAYIP" and pos:
            if kayip_bas_pos is None:
                kayip_bas_pos = pos
                kayip_suruk.append(0.0)
            d = ((pos[0] - kayip_bas_pos[0]) ** 2 + (pos[1] - kayip_bas_pos[1]) ** 2) ** 0.5
            kayip_suruk[-1] = max(kayip_suruk[-1], d)
        elif durum != "KAYIP":
            kayip_bas_pos = None
        log.writerow([f"{wall:.3f}", f"{stamp:.3f}", int(bool(hedef)),
                      f"{hedef['cx']:.1f}" if hedef else "", f"{hedef['cy']:.1f}" if hedef else "",
                      f"{ex:.3f}" if hedef else "", f"{ey:.3f}" if hedef else "",
                      f"{vx:.3f}", f"{vz:.3f}", f"{yr:.3f}", durum,
                      f"{alt:.2f}" if alt is not None else "", f"{mav.yaw() or 0:.3f}", f"{ms:.1f}",
                      f"{wall:.4f}", f"{t1:.4f}", f"{t2:.4f}", f"{t3:.4f}",
                      f"{sim_now:.3f}" if sim_now is not None else "", f"{rtf:.3f}" if rtf is not None else ""])
        # ekran
        bx, by = int(BANT * w / 2), int(BANT * h / 2)
        cv2.rectangle(frame, (w // 2 - bx, h // 2 - by), (w // 2 + bx, h // 2 + by), (255, 255, 0), 1)
        if hedef:
            x1, y1, x2, y2 = hedef["box"]
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.circle(frame, (int(hedef["cx"]), int(hedef["cy"])), 4, (0, 0, 255), -1)
        renk = {"TAKIP": (0, 255, 0), "ARA": (0, 255, 255), "KAYIP": (0, 0, 255)}[durum]
        cv2.putText(frame, f"{durum} vx {vx:+.2f} yaw {yr:+.2f} alt {alt or 0:.1f}", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
        cv2.putText(frame, f"bant %{100*bantta/kare:.0f}  tespit %{100*bulunan/kare:.0f}  "
                    f"en uzun {en_uzun:.0f} s", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow("takip", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        if time.monotonic() - t_print > 2:
            t_print = time.monotonic()
            print(f"{durum:5} vx {vx:+.2f} yaw {yr:+.2f} alt {alt or 0:.2f}  "
                  f"bant %{100*bantta/kare:.0f} tespit %{100*bulunan/kare:.0f} en uzun {en_uzun:.0f} s")
except KeyboardInterrupt:
    print("\nCtrl+C")
finally:
    sure_wall = time.monotonic() - t_basla   # takip suresi (eve donus/inis haric)
    mav.vel_body(0, 0, 0, 0)
    f.close()
    cv2.destroyAllWindows()
    mav.goto_local(0, 0, -ALT)       # Ch6: her kosu ayni yerden baslasin
    mav.land()
    mav.wait_disarm()
    a = np.array(alts) if alts else np.array([0.0])
    k = max(kare, 1)
    print(f"\n=== TAKIP OZETI ({etiket}) ===")
    print(f"kare {kare}  tespit %{100*bulunan/k:.1f}  bantta (K2, +-%20) %{100*bantta/k:.1f}")
    print(f"en uzun kesintisiz takip (K1) {en_uzun:.1f} s")
    print(f"irtifa min {a.min():.2f} max {a.max():.2f} m (hedef {ALT} +-1)")
    if kayip_suruk:
        print(f"KAYIP donemleri (K3): {len(kayip_suruk)}, en buyuk yatay kayma {max(kayip_suruk):.2f} m")
    else:
        print("KAYIP donemi yok")
    if pipe_ms:
        p = np.array(pipe_ms)
        print(f"pipeline t3-t0 p50 {np.percentile(p, 50):.1f} ms  p95 {np.percentile(p, 95):.1f} ms  "
              f"islenen FPS {kare / sure_wall:.1f}")
    if rtfs:
        print(f"RTF ortalama {np.mean(rtfs):.3f}  min {np.min(rtfs):.3f}")
    print("log:", dosya)
    os._exit(0)   # gz-transport is parcaciklari "terminate called" hatasi vermesin
