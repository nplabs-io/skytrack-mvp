# HANDOFF.md — Güncel durum

> **Ne işe yarar:** Yeni bir sohbete (veya aradan bir hafta sonra kendine) "nerede kaldık?" sorusunun 1 dakikalık cevabı.
> **Kural:** Her sohbetin sonunda bu dosyanın **tamamı** yeniden yazılır. Eskisi AI projesinden kaldırılır.

---

**Son güncelleme:** 2026-12-03
**Aktif bölüm:** Ch0 (başlanmadı)
**Genel ilerleme:** Planlama tamamlandı, kurulum başlamadı.

## Tamamlananlar

- Araştırma yapıldı ve üç rapor karşılaştırıldı.
- Yığın seçildi: ArduPilot Copter 4.7.x + Gazebo Harmonic + ardupilot_gazebo + pymavlink + gz-transport Python, ROS 2 yok. B planı PX4 (D-001 … D-011).
- Proje dokümantasyonu oluşturuldu.

## Açık sorunlar / belirsizlikler

- ArduPilot + Harmonic + 24.04 kombinasyonu bu laptopta denenmedi (Ch1'de doğrulanacak).
- Copter 4.7 parametre adı değişiklikleri `gazebo-iris-gimbal.parm` ile uyumlu mu, bilinmiyor.
- Gimbal kamerasının çözünürlüğü ve aşağı eğme yöntemi (`rc 7` mi, mount komutu mu) doğrulanmadı.
- Secure Boot durumu ve kurulu NVIDIA sürücüsü kontrol edilmedi.

## Sıradaki görev

1. **Ch0:** `df -T /data` ile ext4 kontrolü, `/data/robotics/mvp` repo iskeleti, git init, dokümanları `docs/` altına koy.
2. **Ch1 adım 1–3:** Sürücü/oturum kontrolü, Gazebo Harmonic kurulumu, `gz sim shapes.sdf` dGPU testi.

## Bir sonraki sohbete ilk mesaj

```
HANDOFF.md'yi oku. Bugün Ch0'ı bitirip Ch1'in 1–3. adımlarına başlayacağım.
Elimdeki süre: <x saat>. Önce adım adım plan ver, onayımı bekle.
```

## Not defteri (geçici, kısa)

- _(gözlemler buraya, bölüm bitince ISSUES veya DECISIONS'a taşınır)_
