"""fault.py - Ariza enjeksiyonu (Ch6 saglamlastirma). main.py takip ederken AYRI surec olarak calisir.
Drone 5 m'yi gecince <bas> sn bekler, ariza <sure> sn surer, sonra geri alir.
  gps    : SITL GPS'ini kaydirir (SIM_GPS1_GLTCH_X/Y, birimi DERECE; 1e-5 derece ~ 1.1 m)
  ruzgar : Gazebo'da drone govdesine sabit yatay kuvvet (ApplyLinkWrench sistemi, persistent topic)
MAVLink: MAVProxy'nin 14550 cikisini dinler (main.py 14560'i kullaniyor). Hareket komutu VERMEZ, sadece parametre.
Kullanim: python tools/fault.py gps [bas=20] [sure=10] [metre=5]
          python tools/fault.py ruzgar [bas=20] [sure=15] [newton=3]"""
import subprocess, sys, time
from pymavlink import mavutil

TUR = sys.argv[1] if len(sys.argv) > 1 else "gps"
BAS = float(sys.argv[2]) if len(sys.argv) > 2 else 20
SURE = float(sys.argv[3]) if len(sys.argv) > 3 else (10 if TUR == "gps" else 15)
BUYUK = float(sys.argv[4]) if len(sys.argv) > 4 else (5 if TUR == "gps" else 3)
DUNYA = "iris_runway"
LINK = "iris_with_gimbal::iris_with_standoffs::base_link"   # ch6: gz model ile dogrula

m = mavutil.mavlink_connection("udpin:127.0.0.1:14550", source_system=251)
m.wait_heartbeat(timeout=15)
print(f"[fault] baglandi, {TUR} bekliyor: drone 5 m ustune ciksin")


def irtifa():
    g = m.recv_match(type="GLOBAL_POSITION_INT", blocking=True, timeout=1)
    return g.relative_alt / 1000 if g else None


def param(ad, deger):
    for _ in range(5):
        m.mav.param_set_send(m.target_system, m.target_component, ad.encode(), deger,
                             mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
        t = time.monotonic()
        while time.monotonic() - t < 1.0:
            p = m.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.3)
            if p and p.param_id == ad and abs(p.param_value - deger) < 1e-9 + abs(deger) * 1e-3:
                print(f"[fault] {ad} = {p.param_value:g}")
                return True
    print(f"[fault] UYARI: {ad} ayarlanamadi"); return False


def gz_pub(topic, tip, payload):
    r = subprocess.run(["gz", "topic", "-t", topic, "-m", tip, "-p", payload], capture_output=True, text=True)
    print(f"[fault] gz {topic}: {'tamam' if r.returncode == 0 else r.stderr.strip()}")


t0 = time.monotonic()
while True:
    a = irtifa()
    if a is not None and a > 5.0:
        break
    if time.monotonic() - t0 > 120:
        sys.exit("[fault] drone kalkmadi, cikiyorum")
print(f"[fault] drone havada, {BAS:.0f} sn sonra ariza"); time.sleep(BAS)

derece = BUYUK / 111000.0
t_bas = time.monotonic()
if TUR == "gps":
    print(f">>> ARIZA BASLADI: GPS {BUYUK:g} m kuzeydogu kaydi ({derece:.6f} derece), {SURE:.0f} sn  [mono {t_bas:.2f}]")
    param("SIM_GPS1_GLTCH_X", derece); param("SIM_GPS1_GLTCH_Y", derece)
else:
    print(f">>> ARIZA BASLADI: ruzgar {BUYUK:g} N (dogu yonu), {SURE:.0f} sn  [mono {t_bas:.2f}]")
    gz_pub(f"/world/{DUNYA}/wrench/persistent", "gz.msgs.EntityWrench",
           f"entity: {{name: '{LINK}', type: LINK}}, wrench: {{force: {{x: 0, y: {BUYUK}, z: 0}}}}")
time.sleep(SURE)
t_bit = time.monotonic()
if TUR == "gps":
    param("SIM_GPS1_GLTCH_X", 0.0); param("SIM_GPS1_GLTCH_Y", 0.0)
else:
    gz_pub(f"/world/{DUNYA}/wrench/clear", "gz.msgs.Entity", f"name: '{LINK}', type: LINK")
print(f">>> ARIZA BITTI ({t_bit - t_bas:.1f} sn)  [mono {t_bit:.2f}]")
with open("logs/fault_last.txt", "a") as f:
    f.write(f"{time.strftime('%Y%m%d_%H%M%S')} {TUR} buyukluk={BUYUK} bas_mono={t_bas:.3f} bit_mono={t_bit:.3f}\n")
