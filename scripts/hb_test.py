from pymavlink import mavutil

m = mavutil.mavlink_connection("udpin:127.0.0.1:14560")
hb = m.wait_heartbeat(timeout=10)
if hb is None:
    raise SystemExit("HATA: 10 sn icinde heartbeat gelmedi")
print("heartbeat OK  sys:", m.target_system, "comp:", m.target_component, "mod:", m.flightmode)

for _ in range(5):
    msg = m.recv_match(type="GLOBAL_POSITION_INT", blocking=True, timeout=5)
    print("irtifa (m):", msg.relative_alt / 1000 if msg else "mesaj yok")
