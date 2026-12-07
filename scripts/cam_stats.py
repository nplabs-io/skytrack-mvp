"""cam_stats.py - Kamera olcumu (pencere yok). Kullanim: python cam_stats.py [saniye]
Her saniye: sim FPS, duvar FPS, RTF, kare yasi (stamp ile /clock farki), RAM."""
import sys, time
sys.path.insert(0, "/data/robotics/mvp/src")
from camera import Camera
from sim_clock import SimClock

DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 60


def rss_mb():
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS"):
                return int(line.split()[1]) / 1024
    return 0.0


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p / 100 * len(xs)))] if xs else float("nan")


cam, clk = Camera(), SimClock()
while cam.latest()[0] is None or clk.now()[0] is None:
    time.sleep(0.1)
print(f"basladi, {DUR:.0f} sn olculecek. info={cam.info}")

_, s0, _, n0 = cam.latest()
c0, w0 = clk.now()[0], time.monotonic()
start_w, start_n, start_s, start_c = w0, n0, s0, c0
rss0 = rss_mb()
sim_fps, wall_fps, rtfs, lags = [], [], [], []
while time.monotonic() - start_w < DUR:
    time.sleep(1.0)
    _, s, fw, n = cam.latest()
    c, w = clk.now()[0], time.monotonic()
    dn = n - n0
    sf = dn / (s - s0) if s > s0 else 0.0
    wf = dn / (w - w0)
    rtf = (c - c0) / (w - w0)
    lag = (c - s) * 1000  # kare stamp'i ile simdiki sim zamani farki (ms)
    sim_fps.append(sf); wall_fps.append(wf); rtfs.append(rtf); lags.append(lag)
    print(f"t={w-start_w:5.0f}s  sim_fps={sf:5.1f}  duvar_fps={wf:5.1f}  "
          f"RTF={rtf:5.3f}  stamp_gecikme={lag:6.1f} ms  RAM={rss_mb():6.1f} MB")
    s0, c0, w0, n0 = s, c, w, n

_, s, _, n = cam.latest()
c, w = clk.now()[0], time.monotonic()
print("\n=== OZET ===")
print(f"sure={w-start_w:.0f}s kare={n-start_n} "
      f"sim_fps_ort={(n-start_n)/(s-start_s):.2f} duvar_fps_ort={(n-start_n)/(w-start_w):.2f} "
      f"RTF_ort={(c-start_c)/(w-start_w):.3f}")
print(f"duvar_fps p50={pct(wall_fps,50):.1f} p5={pct(wall_fps,5):.1f}  "
      f"stamp_gecikme p50={pct(lags,50):.1f} p95={pct(lags,95):.1f} ms")
print(f"RAM basta={rss0:.1f} MB sonda={rss_mb():.1f} MB fark={rss_mb()-rss0:+.1f} MB")
print(f"step_ok={cam.info['step_ok']}")
