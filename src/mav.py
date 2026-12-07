"""mav.py - ArduPilot GUIDED arayuzu (pymavlink). Frame 9, type_mask 1479 (D-007)."""
import time
from pymavlink import mavutil

FRAME_BODY = mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED  # = 9
TYPE_MASK_VEL_YAWRATE = 1479  # sadece vx,vy,vz + yaw_rate kullanilir


class Mav:
    def __init__(self, url="udpin:127.0.0.1:14560", timeout=15):
        self.m = mavutil.mavlink_connection(url, source_system=250)
        self.last = {}
        t0 = time.time()
        while time.time() - t0 < timeout:
            hb = self.m.recv_match(type="HEARTBEAT", blocking=True, timeout=1)
            if hb and hb.autopilot != mavutil.mavlink.MAV_AUTOPILOT_INVALID:
                self.sys = hb.get_srcSystem()
                self.comp = hb.get_srcComponent() or 1
                print(f"[mav] heartbeat: sys={self.sys} comp={hb.get_srcComponent()} mod={self.m.flightmode}")
                return
        raise RuntimeError("heartbeat yok: SITL acik mi, --out udp:127.0.0.1:14560 var mi?")

    def update(self):
        while True:
            msg = self.m.recv_match(blocking=False)
            if msg is None:
                return
            t = msg.get_type()
            self.last[t] = msg
            if t == "STATUSTEXT":
                print(f"[ardupilot] {msg.text}")

    def alt(self):
        g = self.last.get("GLOBAL_POSITION_INT")
        return g.relative_alt / 1000.0 if g else None

    def local(self):
        p = self.last.get("LOCAL_POSITION_NED")
        return (p.x, p.y, p.z, p.vx, p.vy, p.vz) if p else None

    def yaw(self):
        a = self.last.get("ATTITUDE")
        return a.yaw if a else None

    def armed(self):
        return bool(self.m.motors_armed())

    def _cmd(self, command, *params):
        p = list(params) + [0] * (7 - len(params))
        self.m.mav.command_long_send(self.sys, self.comp, command, 0, *p)

    def set_mode(self, name, timeout=10):
        mode_id = self.m.mode_mapping()[name]
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.m.set_mode(mode_id)
            for _ in range(10):
                self.update()
                if self.m.flightmode == name:
                    print(f"[mav] mod: {name}")
                    return
                time.sleep(0.1)
        raise RuntimeError(f"mod {name} olmadi (simdi: {self.m.flightmode})")

    def arm(self, timeout=60):
        t0 = time.time()
        while time.time() - t0 < timeout:
            self._cmd(mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 1)
            for _ in range(30):
                self.update()
                if self.armed():
                    print("[mav] ARM oldu")
                    return
                time.sleep(0.1)
        raise RuntimeError("arm olmadi, [ardupilot] satirlarina bak")

    def takeoff(self, alt=5.0, timeout=30):
        self._cmd(mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, alt)
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.update()
            a = self.alt()
            if a is not None and a >= 0.95 * alt:
                print(f"[mav] irtifa {a:.2f} m, kalkis tamam")
                return
            time.sleep(0.1)
        raise RuntimeError(f"kalkis bitmedi (irtifa: {self.alt()})")

    def vel_body(self, vx, vy, vz, yaw_rate):
        """vx ileri, vy sag, vz ASAGI (m/s); yaw_rate rad/s, + = saat yonu."""
        self.m.mav.set_position_target_local_ned_send(
            0, self.sys, self.comp, FRAME_BODY, TYPE_MASK_VEL_YAWRATE,
            0, 0, 0, vx, vy, vz, 0, 0, 0, 0, yaw_rate)

    def land(self):
        self.set_mode("LAND")

    def goto_local(self, x, y, z_down, timeout=25, tol=0.7):
        """LOCAL_NED konumuna git (x kuzey, y dogu, z ASAGI; ev = 0,0). Ch6: kosular arasi eve donus."""
        mask = 0b110111111000   # sadece konum
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.m.mav.set_position_target_local_ned_send(
                0, self.sys, self.comp, mavutil.mavlink.MAV_FRAME_LOCAL_NED, mask,
                x, y, z_down, 0, 0, 0, 0, 0, 0, 0, 0)
            self.update()
            p = self.local()
            if p and ((p[0] - x) ** 2 + (p[1] - y) ** 2) ** 0.5 < tol:
                print(f"[mav] eve donuldu ({p[0]:.1f}, {p[1]:.1f})")
                return True
            time.sleep(0.2)
        print("[mav] eve donus zaman asimi")
        return False

    def wait_disarm(self, timeout=40):
        """LAND sonrasi motorlar durana kadar bekle (bir sonraki kosu temiz baslasin)."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.update()
            if not self.armed():
                print("[mav] indi, motorlar durdu")
                return True
            time.sleep(0.2)
        print("[mav] UYARI: disarm olmadi")
        return False

    def gimbal_pitch(self, deg):
        """Gimbal'i eger. deg: 0 = duz ileri, -45 = 45 derece asagi, -90 = tam asagi.
        MAV_CMD_DO_MOUNT_CONTROL, mod 2 = MAVLINK_TARGETING (RC'yi dinlemeyi birakir)."""
        self._cmd(mavutil.mavlink.MAV_CMD_DO_MOUNT_CONTROL,
                  deg, 0, 0, 0, 0, 0, mavutil.mavlink.MAV_MOUNT_MODE_MAVLINK_TARGETING)
        print(f"[mav] gimbal pitch {deg} derece istendi")
