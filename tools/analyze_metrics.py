"""analyze_metrics.py - main.py logunu (logs/track_*.csv) ozetler ve grafik cizer (Ch6, PROJECT.md §6).
Kullanim: python tools/analyze_metrics.py [log.csv ...]   (dosya verilmezse en yeni track_*.csv)
Cikti: ekrana ozet, reports/<log_adi>_*.png, reports/ozet.csv'ye bir satir.
Saatler: t0..t3 duvar saati (monotonic), stamp/sim_now sim zamani (D-010)."""
import csv, glob, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")              # pencere acma, sadece dosyaya ciz
import matplotlib.pyplot as plt

BANT = 0.2


def oku(yol):
    with open(yol) as f:
        r = list(csv.DictReader(f))
    def kol(ad, tip=float):
        return np.array([tip(x[ad]) if x.get(ad) not in ("", None) else np.nan for x in r])
    d = {k: kol(k) for k in ["stamp", "ex", "ey", "vx", "yaw_rate", "alt", "det_ms",
                             "t0", "t1", "t2", "t3", "sim_now", "rtf"]}
    d["bulundu"] = kol("bulundu", int).astype(bool)
    d["durum"] = np.array([x["durum"] for x in r])
    return d


def pct(a):
    a = a[~np.isnan(a)]
    return (np.percentile(a, 50), np.percentile(a, 95), a.max()) if len(a) else (np.nan,) * 3


def bosluklar(bulundu, stamp):
    """Tespitin olmadigi ardisik kare gruplari: [(baslangic_s, kare_sayisi)]"""
    out, bas = [], None
    for i, b in enumerate(bulundu):
        if not b and bas is None:
            bas = i
        elif b and bas is not None:
            out.append((stamp[bas], i - bas)); bas = None
    if bas is not None:
        out.append((stamp[bas], len(bulundu) - bas))
    return out


def en_uzun_takip(durum, stamp):
    best, bas = 0.0, None
    for s, d in zip(stamp, durum):
        if d != "KAYIP":
            bas = s if bas is None else bas
            best = max(best, s - bas)
        else:
            bas = None
    return best


def analiz(yol):
    d = oku(yol)
    ad = os.path.splitext(os.path.basename(yol))[0]
    n = len(d["stamp"])
    if n == 0 or np.all(np.isnan(d["t0"])):
        print(f"{yol}: t0-t3 kolonlari yok (Ch5 logu?), atlandi"); return None
    s0 = d["stamp"][0]
    t = d["stamp"] - s0                                # sim zamani, 0'dan
    sure_wall = d["t3"][-1] - d["t0"][0]
    sure_sim = d["stamp"][-1] - s0
    fps_isleme = n / sure_wall
    dstamp = np.diff(d["stamp"])
    fps_kamera = 1.0 / np.median(dstamp[dstamp > 0])
    atlanan = int(np.sum(np.round(dstamp[dstamp > 0] * fps_kamera) - 1))   # islenmeden gecen kare
    bekleme = (d["t1"] - d["t0"]) * 1000               # kare geldi -> dongu aldi
    cikarim = (d["t2"] - d["t1"]) * 1000               # YOLO
    kontrol = (d["t3"] - d["t2"]) * 1000               # controller + MAVLink gonderimi
    pipe = (d["t3"] - d["t0"]) * 1000                  # toplam (PROJECT §6.1)
    yas = (d["sim_now"] - d["stamp"]) * 1000           # tasima yasi (sim), /stats ~ kaba
    rtf = d["rtf"]
    tespit = 100 * d["bulundu"].mean()
    bantta = 100 * np.mean(d["bulundu"] & (np.abs(d["ex"]) <= BANT) & (np.abs(d["ey"]) <= BANT))
    gap = bosluklar(d["bulundu"], d["stamp"])
    kayip = [round(float(s - s0), 1) for s, k in gap if k >= 30]
    k1 = en_uzun_takip(d["durum"], d["stamp"])

    print(f"\n=== {ad} ===")
    print(f"kare {n}  sure sim {sure_sim:.1f} s / duvar {sure_wall:.1f} s")
    print(f"FPS isleme (duvar) {fps_isleme:.1f}   kamera (sim stamp) {fps_kamera:.1f}   atlanan kare {atlanan}")
    for ad_, a in [("bekleme t1-t0", bekleme), ("cikarim t2-t1", cikarim),
                   ("kontrol t3-t2", kontrol), ("PIPELINE t3-t0", pipe), ("tasima yasi (sim)", yas)]:
        p50, p95, mx = pct(a)
        print(f"  {ad_:18} p50 {p50:6.1f}  p95 {p95:6.1f}  max {mx:6.1f} ms")
    r = rtf[~np.isnan(rtf)]
    print(f"RTF ortalama {r.mean():.3f}  min {r.min():.3f}" if len(r) else "RTF yok")
    print(f"tespit %{tespit:.1f}  bantta (K2) %{bantta:.1f}  en uzun takip (K1) {k1:.1f} s")
    kisa = [k for _, k in gap if k < 30]
    print(f"tespit bosluklari: {len(gap)} adet, kisa (<30 kare) {len(kisa)}, "
          f"en uzun kisa {max(kisa) if kisa else 0} kare")
    if kayip:
        print(f"KAYIP (>=30 kare) baslangiclari (sn): {kayip}")
    for s, k in gap:
        if k >= 10:
            i = int(np.searchsorted(d["stamp"], s)) - 1          # bosluktan onceki son tespit
            onceki = f"ex {d['ex'][i]:+.2f} ey {d['ey'][i]:+.2f}" if i >= 0 and d["bulundu"][i] else "-"
            print(f"  bosluk {s - s0:6.1f} s, {k:3d} kare; son goruldugu yer: {onceki}")

    os.makedirs("reports", exist_ok=True)
    fig, ax = plt.subplots(4, 1, figsize=(11, 11), sharex=True)
    ax[0].plot(t, d["ex"], ".", ms=2, label="ex (yatay)")
    ax[0].plot(t, d["ey"], ".", ms=2, label="ey (dikey)")
    ax[0].axhspan(-BANT, BANT, color="c", alpha=0.15, label="±%20 bant")
    for s, k in gap:
        ax[0].axvspan(s - s0, s - s0 + k / fps_kamera, color="r" if k >= 30 else "orange", alpha=0.3)
    ax[0].set_ylabel("norm. hata"); ax[0].legend(loc="upper right", fontsize=8)
    ax[0].set_title(f"{ad}  (turuncu: kisa bosluk, kirmizi: KAYIP)")
    ax[1].plot(t, d["yaw_rate"], label="yaw_rate (rad/s)")
    ax[1].plot(t, d["vx"], label="vx (m/s)")
    ax[1].set_ylabel("komut"); ax[1].legend(loc="upper right", fontsize=8)
    ax[2].plot(t, pipe, ".", ms=2, label="pipeline t3-t0")
    ax[2].plot(t, cikarim, ".", ms=2, label="YOLO t2-t1")
    ax[2].set_ylabel("ms"); ax[2].legend(loc="upper right", fontsize=8)
    ax[3].plot(t, rtf, label="RTF"); ax[3].set_ylabel("RTF"); ax[3].set_xlabel("sim zamani (s)")
    ax[3].set_ylim(0.8, 1.1)
    fig.tight_layout(); fig.savefig(f"reports/{ad}_zaman.png", dpi=110); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(pipe[~np.isnan(pipe)], bins=60)
    p50, p95, _ = pct(pipe)
    ax.axvline(p50, color="g", label=f"p50 {p50:.1f} ms"); ax.axvline(p95, color="r", label=f"p95 {p95:.1f} ms")
    ax.set_xlabel("pipeline gecikmesi t3-t0 (ms, duvar saati)"); ax.set_ylabel("kare"); ax.legend()
    fig.tight_layout(); fig.savefig(f"reports/{ad}_gecikme_hist.png", dpi=110); plt.close(fig)

    satir = dict(log=ad, kare=n, fps_isleme=round(fps_isleme, 1), fps_kamera=round(fps_kamera, 1),
                 atlanan=atlanan, yolo_p50=round(pct(cikarim)[0], 1), yolo_p95=round(pct(cikarim)[1], 1),
                 pipe_p50=round(p50, 1), pipe_p95=round(p95, 1), yas_p50=round(pct(yas)[0], 1),
                 rtf_ort=round(r.mean(), 3) if len(r) else "", rtf_min=round(r.min(), 3) if len(r) else "",
                 tespit=round(tespit, 1), bantta=round(bantta, 1), k1_s=round(k1, 1), kayip_sayisi=len(kayip))
    yeni = not os.path.exists("reports/ozet.csv")
    with open("reports/ozet.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satir))
        if yeni:
            w.writeheader()
        w.writerow(satir)
    print(f"grafikler: reports/{ad}_zaman.png, reports/{ad}_gecikme_hist.png  (+ reports/ozet.csv)")
    return satir


if __name__ == "__main__":
    yollar = sys.argv[1:] or sorted(glob.glob("logs/track_*.csv"))[-1:]
    if not yollar:
        sys.exit("logs/track_*.csv bulunamadi (mvp klasorunde misin?)")
    for y in yollar:
        analiz(y)
