"""Controller isaret / doyma / kayip testleri. Calistir: python tests/test_controller.py"""
import sys
sys.path.insert(0, "/data/robotics/mvp/src")
from controller import Controller, deadband, norm_error, sat

W, H = 640, 480


def hedef(cx, cy):
    return {"cx": cx, "cy": cy}


def test_merkez_sifir():
    vx, vz, yr, d = Controller().update(hedef(320, 240), W, H, 0.0)
    assert vx == 0 and yr == 0 and d == "TAKIP"


def test_sagda_saga_don():
    _, _, yr, _ = Controller().update(hedef(600, 240), W, H, 0.0)
    assert yr > 0


def test_solda_sola_don():
    _, _, yr, _ = Controller().update(hedef(40, 240), W, H, 0.0)
    assert yr < 0


def test_ustte_uzak_ileri_git():
    vx, _, _, _ = Controller().update(hedef(320, 20), W, H, 0.0)
    assert vx > 0


def test_altta_yakin_geri_cekil():
    vx, _, _, _ = Controller().update(hedef(320, 460), W, H, 0.0)
    assert vx < 0


def test_ileri_kapali():
    vx, _, _, _ = Controller(fwd_on=False).update(hedef(320, 20), W, H, 0.0)
    assert vx == 0


def test_doyma():
    c = Controller(kp_yaw=100, kp_fwd=100)
    vx, _, yr, _ = c.update(hedef(640, 0), W, H, 0.0)
    assert yr == c.yaw_max and vx == c.v_max


def test_olu_bant():
    assert deadband(0.03, 0.05) == 0.0
    assert abs(deadband(1.0, 0.05) - 1.0) < 1e-9
    assert abs(deadband(-1.0, 0.05) + 1.0) < 1e-9
    assert deadband(0.06, 0.05) > 0


def test_normalize():
    assert norm_error(320, 240, W, H) == (0.0, 0.0)
    assert norm_error(640, 480, W, H) == (1.0, 1.0)
    assert norm_error(0, 0, W, H) == (-1.0, -1.0)


def test_irtifa():
    c = Controller(h_ref=6.0)
    assert c.altitude(5.0) < 0      # alcak -> yukari (vz asagi +)
    assert c.altitude(7.0) > 0      # yuksek -> asagi
    assert c.altitude(20.0) == c.vz_max
    assert c.altitude(None) == 0.0


def test_kisa_kopma_son_komut():
    c = Controller()
    _, _, yr0, _ = c.update(hedef(600, 240), W, H, 0.0)
    _, _, yr, d = c.update(None, W, H, 0.033)
    assert d == "ARA" and 0 < yr < yr0          # ayni yon, ama kuculmus (Ch6)


def test_ara_sonumleniyor():
    c = Controller(lost_frames=30)
    vx0, _, yr0, _ = c.update(hedef(600, 20), W, H, 0.0)
    for k in range(29):
        vx, _, yr, d = c.update(None, W, H, 0.033 * (k + 1))
    assert d == "ARA" and abs(yr) < 0.1 * abs(yr0) and abs(vx) < 0.1 * abs(vx0)


def test_kayip_hover():
    c = Controller(lost_frames=15)
    c.update(hedef(600, 20), W, H, 0.0)
    for k in range(15):
        vx, _, yr, d = c.update(None, W, H, 0.033 * (k + 1))
    assert d == "KAYIP" and vx == 0 and yr == 0
    assert c.pid_yaw.i == 0 and c.pid_yaw.prev is None


def test_integral_sinirli():
    c = Controller(ki_yaw=1.0)
    for k in range(1000):
        c.update(hedef(640, 240), W, H, k * 0.1)
    assert abs(c.pid_yaw.i) <= c.pid_yaw.i_max


if __name__ == "__main__":
    testler = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    for ad, f in testler:
        f()
        print(f"GECTI  {ad}")
    print(f"TUMU GECTI: {len(testler)} test")
