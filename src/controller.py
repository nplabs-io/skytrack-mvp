"""controller.py - Piksel hatasindan hiz komutu (PROJECT.md §5).
Yatay hata -> yaw hizi, dikey hata -> ileri hiz, irtifa sabit. dt sim zamanindan."""
import math


def norm_error(cx, cy, w, h):
    """Kutu merkezi -> (ex, ey), ikisi de -1..1. ex>0: hedef sagda, ey>0: hedef asagida."""
    return (cx - w / 2) / (w / 2), (cy - h / 2) / (h / 2)


def deadband(e, d):
    """|e| < d ise 0, degilse 0..1 araligina yeniden olcekle (sicrama yok)."""
    if abs(e) < d:
        return 0.0
    return (e - math.copysign(d, e)) / (1 - d)


def sat(u, m):
    return max(-m, min(m, u))


class PID:
    def __init__(self, kp, ki=0.0, kd=0.0, i_max=0.5):
        self.kp, self.ki, self.kd, self.i_max = kp, ki, kd, i_max
        self.reset()

    def reset(self):
        self.i, self.prev = 0.0, None

    def step(self, e, dt):
        if dt is None or dt <= 0:   # ilk kare veya ayni stamp: sadece P
            self.prev = e
            return self.kp * e
        self.i = sat(self.i + e * dt, self.i_max)   # anti-windup
        d = 0.0 if self.prev is None else (e - self.prev) / dt
        self.prev = e
        return self.kp * e + self.ki * self.i + self.kd * d


class Controller:
    """update(...) -> (vx, vz, yaw_rate, durum). Isaretler mav.vel_body ile ayni:
    vx + ileri, vz + ASAGI, yaw_rate + saat yonu (saga don)."""

    def __init__(self, kp_yaw=0.8, kp_fwd=1.5, ki_yaw=0.0, kd_yaw=0.0, ki_fwd=0.0, kd_fwd=0.0,
                 yaw_max=0.8, v_max=3.0, dead=0.05, fwd_on=True, lost_frames=15,
                 h_ref=6.0, kh=0.5, vz_max=1.0, ara_sonum=0.9):
        self.pid_yaw = PID(kp_yaw, ki_yaw, kd_yaw)
        self.pid_fwd = PID(kp_fwd, ki_fwd, kd_fwd)
        self.yaw_max, self.v_max, self.dead = yaw_max, v_max, dead
        self.fwd_on, self.lost_frames = fwd_on, lost_frames
        self.h_ref, self.kh, self.vz_max = h_ref, kh, vz_max
        self.ara_sonum = ara_sonum   # ARA'da her kare son komut bu oranla kuculur (Ch6)
        self.miss, self.t_prev = 0, None
        self.last = (0.0, 0.0)   # son (vx, yaw_rate)

    def altitude(self, alt):
        """vz (asagi +). Alcaksa negatif (yukari cik). alt None ise 0."""
        if alt is None:
            return 0.0
        return sat(self.kh * (alt - self.h_ref), self.vz_max)

    def update(self, target, w, h, t, alt=None):
        """target: detector hedef dict'i (cx, cy) veya None. t: kare sim zamani (sn)."""
        vz = self.altitude(alt)
        if target is None:
            self.miss += 1
            if self.miss >= self.lost_frames:          # §5.7: hedef kayip -> hover
                self.pid_yaw.reset(); self.pid_fwd.reset()
                self.t_prev, self.last = None, (0.0, 0.0)
                return 0.0, vz, 0.0, "KAYIP"
            k = self.ara_sonum ** self.miss              # kisa kopma: son komutu SONDUREREK tut
            vx, yr = self.last                           # (0.9: 5 kare %59, 18 kare %15, 30 kare %4)
            return vx * k, vz, yr * k, "ARA"
        self.miss = 0
        dt = None if self.t_prev is None else t - self.t_prev
        self.t_prev = t
        ex, ey = norm_error(target["cx"], target["cy"], w, h)
        ex, ey = deadband(ex, self.dead), deadband(ey, self.dead)
        yr = sat(self.pid_yaw.step(ex, dt), self.yaw_max)
        vx = sat(-self.pid_fwd.step(ey, dt), self.v_max) if self.fwd_on else 0.0
        self.last = (vx, yr)
        return vx, vz, yr, "TAKIP"
