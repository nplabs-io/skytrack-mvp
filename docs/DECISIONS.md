# DECISIONS.md — Karar kaydı

> **Ne işe yarar:** "Neden böyle yaptık?" sorusunun tek yerdeki cevabı. Aynı tartışmayı tekrar etmeni önler. Demo ve mülakatta hazır gerekçe olur.
> **Kural:** Karar değişirse eski satır silinmez. Durumu `Değiştirildi → D-0xx` yapılır ve yeni karar eklenir.
> **Durum değerleri:** `Kabul` · `Doğrulanacak (Ch?)` · `Doğrulandı` · `Değiştirildi → D-0xx`

---

| ID | Tarih | Karar | Gerekçe | Alternatif | Durum |
|---|---|---|---|---|---|
| D-001 | 2026-12-02 | Otopilot: **ArduPilot SITL** | GUIDED + hız komutu affedici (komut kesilince durur), hazır gimbal kameralı Iris modeli, pymavlink için çok sayıda örnek. TEKNOFEST İHA takımlarında Pixhawk + ArduPilot sık görülüyor (incelenen raporlara dayalı nitel gözlem, istatistik değil) | PX4 + MAVSDK: 24.04 resmi desteği daha net, kurulumu daha kolay | Doğrulanacak (Ch1) |
| D-002 | 2026-12-02 | B planı: Ch1'de 2 gün içinde eklenti + kalkış olmazsa **PX4'e geç** | Kurulumda takılıp haftalar kaybetmemek. Çekirdek kod otopilottan bağımsız | Sorunu çözene kadar ısrar etmek | Kabul |
| D-003 | 2026-12-03 | Sürüm: **ArduCopter 4.7.x** (en güncel `Copter-4.7*` etiketi) | 4.7 kararlı sürüm. 4.6.3 bilgisi eskiydi | 4.6.3, `master` | Doğrulanacak (Ch1) |
| D-004 | 2026-12-02 | Simülatör: **Gazebo Harmonic** | LTS. Hem ArduPilot eklentisi hem PX4 tarafından önerilen sürüm | Garden (desteği bitti), Classic (desteği bitti), Ionic, Jetty | Doğrulanacak (Ch1) |
| D-005 | 2026-12-02 | **ROS 2 kullanılmıyor** | MVP için gereksiz bağımlılık. Kamera gz-transport ile doğrudan alınabiliyor | ROS 2 Jazzy + ros_gz_bridge | Kabul |
| D-006 | 2026-12-02 | Kamera → Python: **gz-transport Python bağlaması** | Sıkıştırma/kod çözme gecikmesi yok, sim zaman damgası korunuyor | GStreamer UDP 5600 (sadece QGC'de izlemek için) | Doğrulanacak (Ch3) |
| D-007 | 2026-12-02 | MAVLink: **pymavlink**, GUIDED, `SET_POSITION_TARGET_LOCAL_NED`, frame 9 (`BODY_OFFSET_NED`), `type_mask=1479` | Gövdeye göre hız + yaw hızı. ArduPilot dokümanındaki örnekle uyumlu | MAVProxy modülü, DroneKit (bakımı yapılmıyor) | Doğrulanacak (Ch2) |
| D-008 | 2026-12-02 | Kontrol: eğik kamera, **yaw hızı + ileri hız**, irtifa sabit | Hedef yönü yaw ile, mesafe ileri hızla kapatılıyor. Basit ve stabil | Yanal hız (aşağı bakan kamera), gimbal kontrolü | Kabul |
| D-009 | 2026-12-02 | Hedef: önce **yürüyen insan (actor)**, araç Ch6'da | Actor plugin gerektirmez, tekrarlanabilir, COCO "person" sınıfı hazır | Önce araç | Kabul |
| D-010 | 2026-12-02 | Ölçüm: **iki saat ayrımı** (duvar saati = AI performansı, sim zamanı = kontrol yorumu), p50/p95 raporlama | Lockstep altında RTF < 1 iken tek saat yanıltır | Sadece duvar saati | Kabul |
| D-011 | 2026-12-03 | Dokümantasyon: **ana plan + destek dosyaları** (PROJECT, AI_WORKFLOW, DECISIONS, ISSUES, EXPERIMENTS, HANDOFF), her sohbet sonunda dosya işlemleri tablosu | Sadece değişen dosya güncellenir, yeni sohbete geçiş kolaylaşır | Tek büyük md | Kabul |

---

## Ch1 sonunda doldurulacak: kurulu sürümler

| Bileşen | Sürüm / commit | Nasıl öğrenildi |
|---|---|---|
| NVIDIA sürücüsü | | `nvidia-smi` |
| Gazebo | | `gz sim --version` |
| ArduPilot | | `git describe --tags` |
| ardupilot_gazebo | | `git rev-parse --short HEAD` |
| pymavlink | | `pip show pymavlink` |
| ultralytics / torch | | `pip show` |
