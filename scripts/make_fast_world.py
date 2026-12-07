"""make_fast_world.py - track_world.sdf'ten hizli yuruyen insan dunyasi uretir (Ch6 senaryo 'hizli').
Yurume rotasindaki <time> degerleri bolunur: 2 -> 2 m/s (tur 13 sn). Orijinal dosya degismez.
Kullanim: python scripts/make_fast_world.py [kat=2]"""
import re, sys
kat = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
s = open("worlds/track_world.sdf").read()
yeni, n = re.subn(r"<time>([0-9.]+)</time>", lambda m: f"<time>{float(m.group(1)) / kat:g}</time>", s)
open("worlds/track_world_fast.sdf", "w").write(yeni)
print(f"worlds/track_world_fast.sdf yazildi: {n} waypoint, hiz x{kat:g}")
