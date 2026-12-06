# PROJECT.md — Simülasyonda YOLO ile Hedef Takip Eden Drone (MVP)

> **Sahibi:** Bekir Aksekili · **Başlangıç:** Aralık 2026 · **Çalışma alanı:** `/data/robotics`
> **Bu belge:** Projenin ana rehberi. Kapsam, mimari, kavramlar, bölüm planı ve dosya haritası burada. Durum bilgisi burada değil, `HANDOFF.md`'de tutulur.

---

## İçindekiler

0. Bu belge nasıl kullanılır
1. Proje özeti ve kapsam
2. Teknik yığın ve doğrulama durumu
3. Mimari
4. Simülasyon okuryazarlığı (kavramlar)
5. Kontrol yaklaşımı
6. Ölçüm metodolojisi
7. Bölüm (chapter) planı
8. Kod mimarisi (dosya görevleri)
9. Dosya haritası ve sohbet sonu protokolü
10. Risk listesi
11. Portföy çıktıları
12. Kavram sözlüğü
13. Sonraki adımlar (MVP dışı)
14. Kaynaklar

---

## 0. Bu belge nasıl kullanılır

- **Her yeni AI sohbetinde** projeye şu dosyalar yüklü olmalı: `PROJECT.md`, `HANDOFF.md`, `DECISIONS.md`, `ISSUES.md`, `AI_WORKFLOW.md`. İlk mesajın: *"HANDOFF.md'yi oku, bugünkü hedef: …"*
- **PROJECT.md nadiren değişir.** Kapsam veya mimari değişirse güncellenir ve değişiklik `DECISIONS.md`'ye yazılır.
- **Durum, yani nerede kaldığın, `HANDOFF.md`'dedir.** Hatalar `ISSUES.md`'ye, ölçümler `EXPERIMENTS.csv`'ye gider.
- **Kod bu belgede yok.** Kod, repoda (`/data/robotics/mvp`) yaşar. Burada sadece hangi dosyanın ne yaptığı anlatılır.

---

## 1. Proje özeti ve kapsam

### 1.1 Amaç

Simülasyonda bir multikopter kalkar. Kamerasından gelen görüntüde YOLO modelin bir hedefi (insan veya araç) tespit eder. Python kodu, hedefi görüntünün ortasında tutacak hız komutlarını MAVLink üzerinden gönderir ve drone hareket eden hedefi takip eder. Sonunda ekran kaydı, FPS ve uçtan uca gecikme ölçümü teslim edilir.

### 1.2 Kapsam içi

- ArduPilot SITL + Gazebo Harmonic üzerinde kameralı multikopter
- Kamera görüntüsünün ROS 2 kullanılmadan Python'a (NumPy/OpenCV) alınması
- YOLO ile tespit (GPU, önce hazır model, sonra kendi modelin veya TensorRT motorun)
- Hareketli hedef: önce yürüyen insan (actor), sonra hareketli araç
- P/PID tabanlı görsel takip (yaw hızı + ileri hız, irtifa sabit)
- FPS, pipeline gecikmesi, RTF ve uçtan uca gecikme ölçümü
- Demo videosu ve kısa teknik rapor

### 1.3 Kapsam dışı

Engelden kaçınma, sürü, gerçek donanım, ROS 2, SLAM/haritalama, çoklu hedef takibi (ByteTrack vb.), aktif gimbal kontrol algoritması. Bunlar §13'te liste olarak bekler.

### 1.4 Başarı kriterleri (MVP "bitti" tanımı)

| # | Kriter | Ölçü |
|---|---|---|
| K1 | Drone Python'dan kalkıp yürüyen insanı takip ediyor | ≥ 60 sn kesintisiz |
| K2 | Hedef görüntü merkezine yakın tutuluyor | Karelerin ≥ %80'inde hedef merkezi ±%20 bandında |
| K3 | Hedef kaybında güvenli davranış | Hedef yokken drone asılı kalıyor (hover), sürüklenmiyor |
| K4 | Ölçümler raporlanmış | İşleme FPS, p50/p95 pipeline gecikmesi, ortalama RTF, basamak testiyle uçtan uca gecikme |
| K5 | Tekrarlanabilirlik | Tek komutla başlatma, README'deki adımlarla sıfırdan kurulum |
| K6 | Demo | Gazebo + YOLO/HUD penceresi yan yana, 1080p video |

---

## 2. Teknik yığın ve doğrulama durumu

| Katman | Seçim | Durum |
|---|---|---|
| OS | Ubuntu 24.04, **"Ubuntu on Xorg"** oturumu | Kabul |
| GPU sürücüsü | `ubuntu-drivers`'ın önerdiği sürüm | Ch1'de doğrulanacak |
| Otopilot | **ArduPilot ArduCopter 4.7.x** (en güncel `Copter-4.7*` etiketi) | Ch1'de doğrulanacak |
| Simülatör | **Gazebo Harmonic** (gz-sim 8) | Ch1'de doğrulanacak |
| Köprü | `ArduPilot/ardupilot_gazebo` (`GZ_VERSION=harmonic`) | Ch1'de doğrulanacak (24.04 resmi dokümanda yazmıyor) |
| ROS 2 | **Kullanılmıyor** | Kabul |
| Kamera → Python | `python3-gz-transport13` + `python3-gz-msgs10` (apt, OSRF deposu) | Ch3'te doğrulanacak |
| MAVLink | `pymavlink`, GUIDED modu, `SET_POSITION_TARGET_LOCAL_NED` | Ch2'de doğrulanacak |
| Tespit | `ultralytics` YOLO (önce `yolo11n.pt`), sonra ONNX/TensorRT | Ch4 |
| Kayıt | OBS Studio + `cv2.VideoWriter` | Ch6–7 |

**Önemli:** Bu kombinasyon araştırmayla seçildi ama makinende henüz denenmedi. "Doğrulanacak" yazan her satır, ilgili bölümün testinden geçene kadar varsayımdır.

### 2.1 B planı: PX4'e geçiş kuralı

Ch1'de **2 gün** içinde şu ikisi sağlanamazsa PX4 + MAVSDK'ye geçilir:
1. `ardupilot_gazebo` eklentisi derlenip `iris_runway.sdf` içinde yükleniyor,
2. MAVProxy'den `takeoff 5` ile drone kalkıyor.

PX4'te değişen tek şey MAVLink çıkış katmanıdır (`mav.py` yerine MAVSDK). Kamera, tespit ve kontrol kodu aynı kalır. PX4 tarafında iki not:
- MAVSDK v4 ile PyPI'daki `mavsdk` paketi yeni bir yerel bağlamaya geçti. Eski `from mavsdk import System` örnekleri için `mavsdk-grpc` paketi gerekir.
- MAVSDK'de yaw hızı derece/s, pymavlink'te rad/s birimindedir.

---

## 3. Mimari

### 3.1 Akış (tek paragraf)

Gazebo Harmonic fiziği ve kamerayı simüle eder. `ardupilot_gazebo` eklentisi motor ve sensör verisini JSON üzerinden ArduCopter SITL ile **lockstep** olarak paylaşır. Python süreci iki kanaldan bağlanır:
1. **gz-transport** ile kamera topic'ine abone olur. Her kare sim zaman damgasıyla birlikte, eski kareyi ezen tek yuvalı bir tampona yazılır.
2. Ana döngü en son kareyi alır, YOLO ile hedefi bulur ve normalize piksel hatasını P/PID ile gövde eksenli ileri hız ve yaw hızına çevirir. Bunu **pymavlink** ile MAVProxy'nin açtığı UDP portu üzerinden ArduCopter'a gönderir.

ArduPilot kendi iç kontrolcüleriyle motorları sürer, drone hareket eder, görüntü değişir ve döngü kapanır. Her aşamada zaman damgası alınır.

### 3.2 Şema

```
┌──────────────── Gazebo Harmonic (gz sim) ─────────────────┐
│  iris_with_gimbal ──kamera──► gz.msgs.Image (sim stamp)    │
│  actor (yürüyen insan) / hareketli araç                    │
│        ▲ motor komutları     │ IMU/GPS (JSON, lockstep)    │
└────────┼─────────────────────┼─────────────────────────────┘
         │                     ▼
   ┌─────┴───────────────────────────┐   UDP 14560 (--out)
   │ ArduCopter SITL + MAVProxy      │◄──────────────────────┐
   └─────────────────────────────────┘                       │
                                                             │ SET_POSITION_TARGET_LOCAL_NED
 gz-transport (Python bağlaması)                             │ (GUIDED, BODY_OFFSET_NED)
         │                                                   │
         ▼                                                   │
 [t0] kare geldi ─► [t1] YOLO ─► [t2] PID ─► [t3] pymavlink.send
```

### 3.3 Tasarım ilkeleri

- **Son kare tamponu (latest-frame buffer).** Kuyruk (FIFO) kullanılmaz. Çıkarım yavaşlarsa eski kareler birikmez, kontrolcü her zaman en taze kareye tepki verir.
- **Geri çağrı (callback) hafif olmalı.** gz-transport geri çağrıları ayrı bir iş parçacığında çalışır. İçinde sadece kopyalama ve kilit işlemi yapılır. YOLO, PID ve `imshow` ana iş parçacığında çalışır.
- **Parametreler koddan ayrı tutulur.** Kazançlar, topic adları ve portlar `config/params.yaml`'da durur.
- **Otopilottan bağımsız çekirdek.** `camera`, `detector`, `controller` ve `metrics` modülleri ArduPilot/PX4'ten habersizdir. Sadece `mav.py` otopilota özgüdür.

---

## 4. Simülasyon okuryazarlığı (kavramlar)

> Amaç kod yazmak değil. Bir şey bozulduğunda **hangi bileşene bakacağını** bilmek.

### 4.1 Bileşenler ve görevleri

| Bileşen | Ne yapar | Ne yapmaz |
|---|---|---|
| **Gazebo (gz sim)** | Fizik (yerçekimi, itki, çarpışma), render, sensörler (kamera, IMU) | Drone'u uçurmaz, karar vermez |
| **ardupilot_gazebo eklentisi** | Gazebo ile ArduPilot arasında köprüdür. Sensör verisini gönderir, motor PWM'lerini alıp itkiye çevirir | Kamera görüntüsünü ArduPilot'a taşımaz |
| **ArduCopter SITL** | Gerçek uçuş kontrol yazılımının PC'de çalışan hali. EKF, mod mantığı, konum/hız/tutum kontrolcüleri | Görüntü görmez |
| **MAVProxy** | Konsol (yer istasyonu, GCS) ve MAVLink yönlendirici. Mesajları birden fazla porta dağıtır | Uçuş kontrolü yapmaz |
| **Senin Python sürecin** | Görüntüyü alır, hedefi bulur, hız komutu üretir | Motorlara doğrudan dokunmaz, sadece hedef hız ister |

**Kilit fikir:** Sen drone'u "uçurmuyorsun". ArduPilot'a "şu hızla git" diyorsun, gerisini o yapıyor. Gerçek donanımda da yapı aynıdır, Gazebo'nun yerini gerçek dünya alır.

### 4.2 Lockstep

Gazebo ve ArduPilot adım adım birlikte ilerler. Biri yetişemezse diğeri bekler. Sonuç: laptop yavaşlarsa simülasyon "ağır çekime" girer ama fizik bozulmaz. Bedeli şudur: sim zamanı ile gerçek zaman ayrışır (bkz. §4.3).

### 4.3 Üç zaman kavramı

- **Sim zamanı (simulation time):** Simülasyonun içindeki saat. Gazebo `/clock` ve görüntü mesajının `header.stamp` alanı bu saati kullanır.
- **Duvar saati (wall-clock):** Gerçek dünya saati. Python'da `time.perf_counter()` ile ölçülür.
- **RTF (Real Time Factor):** İkisinin oranı.

$$
\text{RTF} = \dfrac{\Delta t_{\text{sim}}}{\Delta t_{\text{wall}}}
$$

RTF = 1 gerçek zaman demektir. RTF = 0,6 ise gerçekte geçen 1 saniyede simülasyonda 0,6 saniye geçer. Bu yüzden:
- Edge AI performansı (YOLO ne kadar hızlı?) **duvar saatiyle** ölçülür.
- Kontrol açısından gecikme (drone ne kadar eski bir kareye göre karar verdi?) **sim zamanıyla** yorumlanır.
- PID'deki $\Delta t$ **sim zamanından** alınır. Duvar saati kullanılırsa RTF < 1 iken türev ve integral terimleri bozulur.

### 4.4 MAVLink

- Hafif bir **mesaj protokolüdür**. Otopilot ile yer istasyonu ve görev bilgisayarı arasındaki ortak dil budur.
- Her katılımcının bir **system id** ve **component id** değeri vardır.
- **HEARTBEAT** saniyede 1 kez gönderilir ve "buradayım, modum şu, arm durumum şu" bilgisini taşır. Bağlantının ilk testi heartbeat görmektir.
- Senin kullanacağın mesajlar:

| Mesaj | Yön | Ne için |
|---|---|---|
| `HEARTBEAT` | ↔ | Bağlantı ve mod/arm durumu |
| `COMMAND_LONG` (`MAV_CMD_NAV_TAKEOFF`, arm vb.) | → otopilot | Tek seferlik komutlar |
| `SET_POSITION_TARGET_LOCAL_NED` | → otopilot | Sürekli hız komutu (takip burada) |
| `ATTITUDE` | ← otopilot | Açı ve açısal hızlar (yaw hızı ölçümü) |
| `GLOBAL_POSITION_INT` / `LOCAL_POSITION_NED` | ← otopilot | Konum, irtifa, hız |
| `STATUSTEXT` | ← otopilot | Pre-arm hataları ve uyarılar (ilk bakılacak yer) |

- **Portlar:** MAVProxy varsayılan olarak 14550'ye yayın yapar. Python için `--out udp:127.0.0.1:14560` ile ayrı bir çıkış açarız, böylece Python ile QGC/MAVProxy birbirini engellemez.

### 4.5 Uçuş modları ve arm

- **STABILIZE:** Manuel mod, otonom değildir.
- **GUIDED:** Dışarıdan (senin Python kodundan) gelen konum/hız hedeflerini izler. **Bu projenin modu budur.**
- **LAND / RTL:** İniş / eve dönüş. Acil durumda MAVProxy'den elle verilebilir.
- **Arm:** Motorları devreye almak. Önce **pre-arm kontrolleri** geçmelidir: EKF hazır olmalı ve GPS kilidi alınmış olmalı. SITL açıldıktan sonra genellikle 10–30 sn beklemek gerekir. Arm reddedilirse sebep `STATUSTEXT`'te yazar.
- **Sıra:** GUIDED → arm → takeoff → (irtifaya ulaş) → hız komutları → LAND.

### 4.6 Koordinat sistemleri

- **NED (North-East-Down):** Dünyaya sabit eksenler. Kuzey, doğu ve aşağı yönleri pozitiftir. Dikkat: yukarı çıkmak için $v_z$ **negatif** olmalıdır.
- **BODY / `MAV_FRAME_BODY_OFFSET_NED` (frame 9):** Drone'un burnuna göredir. $v_x$ ileri, $v_y$ sağ, $v_z$ aşağı yöndür. Takipte bu çerçeve kullanılır, çünkü "hedef sağda, sağa dön" mantığı gövdeye göre kurulur.
- **Yaw işareti:** Yukarıdan bakınca saat yönünde dönüş pozitiftir.
- **Görüntü koordinatları:** $u$ sağa, $v$ **aşağı** doğru artar ve $(0,0)$ sol üst köşedir.

### 4.7 `type_mask` mantığı

`SET_POSITION_TARGET_LOCAL_NED` mesajında konum, hız, ivme, yaw ve yaw hızı alanlarının hepsi vardır. `type_mask` hangi alanların **yok sayılacağını** bit bit söyler.
- Sadece hız: `3527`
- **Hız + yaw hızı: `1479`** ← bu projede kullanılan değer

Bu değerleri ezberleme. Ne anlama geldiklerini bil ve kaynağını ArduPilot "Copter Commands in Guided Mode" sayfasından doğrula.

### 4.8 Komut kesilirse ne olur? (`GUID_TIMEOUT`)

GUIDED modda hız komutu bir süre gelmezse ArduPilot drone'u yavaşlatıp durdurur. Bu süre `GUID_TIMEOUT` parametresiyle belirlenir, varsayılanı yaklaşık 3 sn'dir. Bu bir **emniyet ağıdır, tasarım değildir**. Kodun hedef yokken bile her karede komut (gerekirse sıfır hız) göndermelidir.
> 4.7'de birçok parametrenin adı ve birimi değişti. `GUID_TIMEOUT`'un adını ve değerini Ch2'de `param show GUID*` ile doğrula.

### 4.9 Kamera sensörü

- Gazebo kamerası görüntüyü bir **topic** üzerinden `gz.msgs.Image` mesajı olarak yayınlar. Topic adını tahmin etme, `gz topic -l` ile listele.
- Mesaj içeriği: `width`, `height`, `step` (bir satırın bayt sayısı), `pixel_format_type`, `data` (ham baytlar), `header.stamp` (sim zamanı).
- **`step` neden önemli:** Satır sonunda dolgu baytları olabilir. `step` hesaba katılmadan yapılan reshape görüntüyü kaydırır.
- **`update_rate`:** Kameranın sim zamanındaki kare hızıdır. Stok gimbal kamerası yaklaşık 10 Hz'dir, takip için düşük kalır. Hedef 30 Hz.
- **Gerçekte ulaşılan FPS:** `update_rate × RTF` değerini aşamaz.
- **Kamera açısı:** COCO ile eğitilmiş modeller insanı tam tepeden zor tanır. Kamera 30–45° öne-aşağı eğik, irtifa 8–10 m olacak şekilde başla.

### 4.10 Actor (yürüyen insan)

Gazebo'nun `<actor>` öğesi, iskelet animasyonlu bir insanı belirlenen noktalar (waypoint) arasında yürütür. Fizikten etkilenmez, açık döngüdür. Hedef olarak idealdir, çünkü hızı ve rotası tekrarlanabilir. `<animation name>` ile `<trajectory type>` aynı olmazsa bacaklar hareket etmez. Mesh ilk açılışta internetten (Fuel) indirilir.

### 4.11 EKF (bir paragraf)

ArduPilot IMU, GPS, barometre ve pusula verilerini birleştirerek konumunu ve hızını **kestirir**. Bu kestiriciye EKF denir. "EKF hazır değil" uyarısı varsa arm olmaz. SITL'de genellikle beklemek yeter.

### 4.12 Sorun çıkınca hangi bileşene bakmalı?

| Belirti | İlk bakılacak bileşen | İlk komut/gözlem |
|---|---|---|
| Gazebo açılmıyor veya siyah ekran | Sürücü, Wayland/X11, GPU | `nvidia-smi`, `glxinfo -B`, oturum türü |
| Gazebo çok yavaş, RTF düşük | Render iGPU'da veya yazılımsal | `nvidia-smi`'de `gz` süreci var mı? |
| Drone Gazebo'da duruyor, SITL "no JSON" diyor | Eklenti / plugin path | `gz sim -v4` çıktısında `ArduPilotPlugin` |
| Arm reddediliyor | ArduPilot pre-arm | MAVProxy'de `STATUSTEXT` mesajları |
| Python heartbeat alamıyor | MAVProxy `--out` portu | Port ve `udpin`/`udpout` eşleşmesi |
| Komut gidiyor ama drone yanlış yöne gidiyor | Çerçeve / işaret | Frame 9 mu? $v_z$ işareti? Yaw işareti? |
| Python'a kare gelmiyor | Topic adı, gz bağlaması, simülasyon duraklatılmış mı | `gz topic -l`, `gz topic -e -t … -n 1` |
| Görüntü kaymış/bozuk | `step` / piksel formatı | `width*3 == step` mi? |
| Takip salınım yapıyor | Kazanç / gecikme | Kazancı düşür, gecikme metriğine bak |
| Drone birden duruyor | `GUID_TIMEOUT`, döngü takıldı | Komut gönderim sıklığı logu |

---

## 5. Kontrol yaklaşımı

**Strateji:** Kamera öne-aşağı eğik. Yatay hata **yaw hızıyla**, dikey hata (mesafenin vekili) **ileri hızla** kapatılır. İrtifa sabit tutulur.

### 5.1 Normalize piksel hatası

Kutu merkezi $(u_c, v_c)$, görüntü boyutu $W \times H$:

$$
e_x = \dfrac{u_c - \dfrac{W}{2}}{\dfrac{W}{2}}, \qquad
e_y = \dfrac{v_c - \dfrac{H}{2}}{\dfrac{H}{2}}, \qquad
e_x,\, e_y \in [-1,\, 1]
$$

Normalizasyon sayesinde kazançlar çözünürlükten bağımsız olur.

### 5.2 Ölü bant (deadband)

$$
\tilde{e} =
\begin{cases}
0, & |e| < \delta \\[6pt]
\dfrac{e - \operatorname{sign}(e)\,\delta}{1 - \delta}, & |e| \ge \delta
\end{cases}
\qquad \delta \approx 0{,}05
$$

### 5.3 Ayrık PID (Δt sim zamanından)

$$
u_k = K_p\,\tilde{e}_k \;+\; K_i \sum_{j=0}^{k} \tilde{e}_j\,\Delta t_j \;+\; K_d\,\dfrac{\tilde{e}_k - \tilde{e}_{k-1}}{\Delta t_k}
$$

- İntegral sınırlandırılır (anti-windup).
- Türev, bbox titremesine karşı filtrelenmiş hata üzerinden alınabilir.

### 5.4 Çıkışlar ve doyma (saturasyon)

$$
\dot{\psi}_{\text{cmd}} = \operatorname{sat}\!\left(u^{(x)},\ \dot{\psi}_{\max}\right), \qquad
v_{x,\text{cmd}} = \operatorname{sat}\!\left(-\,u^{(y)},\ v_{\max}\right)
$$

$$
\operatorname{sat}(u, m) = \max\!\big(-m,\ \min(m,\, u)\big)
$$

**Eksi işaretin nedeni:** Kamera aşağı eğikken hedef görüntünün altına kayarsa ($e_y > 0$) hedef yaklaşmış demektir, drone geri çekilmelidir.

**Başlangıç değerleri** (ayar başlangıcıdır, doğru değer değildir):

$$
K_p^{(x)} \approx 0{,}8\ \tfrac{\text{rad/s}}{1}, \quad
K_p^{(y)} \approx 1{,}5\ \tfrac{\text{m/s}}{1}, \quad
\dot{\psi}_{\max} = 0{,}8\ \text{rad/s}, \quad
v_{\max} = 3\ \text{m/s}, \quad
K_i = K_d = 0
$$

### 5.5 İrtifa tutma

$$
v_{z,\text{cmd}} = \operatorname{sat}\!\big(K_h\,(h - h_{\text{ref}}),\ 1\ \text{m/s}\big), \qquad h_{\text{ref}} \approx 8\ \text{m}
$$

### 5.6 Ayar sırası

1. Sadece P. Önce yaw ekseni, ileri hız kapalı.
2. Sonra ileri hız eklenir.
3. Aşım (overshoot) veya salınım varsa $K_d$ eklenir.
4. Hızlı hedefte kalıcı gecikme varsa küçük bir $K_i$ eklenir.
5. Her ayar değişikliği `EXPERIMENTS.csv`'ye bir satır olarak yazılır.

### 5.7 Hedef kaybı

$N$ kare (örneğin 15) boyunca tespit yoksa sıfır hız gönderilir (hover) ve PID durumu sıfırlanır. İlk testlerde hedef hızı, $v_{\max}$'ın yarısını geçmemelidir.

---

## 6. Ölçüm metodolojisi

### 6.1 Metrikler

| Metrik | Saat | Tanım |
|---|---|---|
| İşleme FPS | duvar | Pencere içinde işlenen benzersiz kare sayısı |
| Kamera FPS (sim) | sim | Ardışık `header.stamp` farklarının tersi |
| Çıkarım süresi | duvar | $t_1 - t_0$ |
| Pipeline gecikmesi | duvar | $t_3 - t_0$ (kare geldi → komut gönderildi) |
| Taşıma yaşı | sim | $t_{\text{sim,şimdi}} - \text{stamp}$ |
| Uçtan uca (görüntü → hareket) | sim | Basamak testi (§6.3) |
| Takip başarısı | — | Hedefin merkez bandında olduğu karelerin oranı |
| Ortalama RTF | — | Koşu boyunca |

### 6.2 Formüller

$$
\text{FPS}_{\text{işleme}} = \dfrac{N_{\text{kare}}}{T_{\text{wall}}}, \qquad
L_{\text{pipeline}} = t_3 - t_0, \qquad
\text{Takip başarısı} = \dfrac{N_{\text{bantta}}}{N_{\text{tespit}}} \times 100
$$

Raporlarda **ortalama yerine medyan (p50) ve p95** kullanılır. p95, gecikmelerin %95'inin altında kaldığı değerdir ve takılmaları gösterir.

### 6.3 Basamak testi (uçtan uca gecikme)

1. Drone hover'da, hedef merkezdeyken hedefi aniden yana taşı (`set_pose`) veya kontrolcüye yapay bir $e_x$ basamağı ver.
2. Sim zamanında üç an kaydedilir:
   - (1) değişikliği içeren ilk karenin `stamp`'i,
   - (2) komutun gönderildiği an,
   - (3) telemetride `ATTITUDE.yawspeed`'in eşiği geçtiği an.
3. **Uçtan uca gecikme** = (3) − (1). Otopilot + dinamik tepki = (3) − (2).

### 6.4 Ölçüm kuralları

- Zaman damgaları monotonik saatten alınır (`perf_counter`). `time.time()` kullanılmaz.
- **Temiz ölçümler ekran kaydı kapalıyken** yapılır. Kayıt, ayrı bir demo koşusunda alınır.
- Her koşu için GUI açık/kapalı, kayıt açık/kapalı, model ve hassasiyet (FP32/FP16) `EXPERIMENTS.csv`'ye yazılır.
- Her senaryo en az **3 koşu** ile tekrarlanır.
- İlk gün doğrula: `Image.header.stamp` gerçekten sim zamanı mı? `/clock` ile karşılaştır.

---

## 7. Bölüm (chapter) planı

> Bölümler sıralıdır. Süreler tahminidir. Toplam yaklaşık 5–6 hafta.
> Her bölümün yapısı: **Öğreneceklerin · Mühendislik amacı · İşler · AI kullanımı · Doğrulama testleri · Bitti kriteri · Başarısız olursa**

---

### Ch0 — Proje iskeleti (≈ 0,5 gün)

- **Öğreneceklerin:** Proje dosya düzeni, git ile küçük commit alışkanlığı.
- **Mühendislik amacı:** Kod yazmadan önce kayıt sistemini kurmak.
- **İşler:**
  - `/data`'nın ext4 olduğunu doğrula (`df -T /data`).
  - `/data/robotics/mvp` klasör yapısını oluştur (§8), git başlat, `.gitignore` ekle (logs, videos, modeller).
  - Bu 6 dokümanı repoya `docs/` altında koy ve AI projesine yükle.
- **AI kullanımı:** `.gitignore` ve klasör yapısı kontrolü.
- **Doğrulama:** `git log`'da ilk commit var. Dosyalar AI projesinde yüklü.
- **Bitti:** Repo var, dokümanlar yerinde.
- **Başarısız olursa:** `/data` ext4 değilse çalışma alanını Ubuntu kök diskine taşı ve kararı `DECISIONS.md`'ye yaz.

---

### Ch1 — Ortam ve uyumluluk testi (≈ 3–5 gün)

- **Öğreneceklerin:** NVIDIA/Optimus, X11 ve Wayland farkı, OSRF deposu, ArduPilot derleme (waf), Gazebo eklenti yolları, SITL + MAVProxy başlatma.
- **Mühendislik amacı:** Seçilen yığının bu laptopta **gerçekten** çalıştığını kanıtlamak (§2'deki "doğrulanacak" satırları).
- **İşler:**
  1. Sürücü (`ubuntu-drivers`), Secure Boot/MOK, "Ubuntu on Xorg" oturumu.
  2. Gazebo Harmonic + `python3-gz-transport13` + `python3-gz-msgs10` (OSRF deposu).
  3. `gz sim shapes.sdf` dGPU'da açılıyor (PRIME offload değişkenleri).
  4. ArduPilot klonla → en güncel `Copter-4.7*` etiketi → `install-prereqs-ubuntu.sh` → `./waf configure --board sitl && ./waf copter`.
  5. `ardupilot_gazebo` derle (`GZ_VERSION=harmonic`), `GZ_SIM_SYSTEM_PLUGIN_PATH` ve `GZ_SIM_RESOURCE_PATH` ayarla.
  6. `gz sim -v4 -r iris_runway.sdf` + `sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --console --map`.
  7. MAVProxy: `mode guided` → `arm throttle` → `takeoff 5`.
- **AI kullanımı:** Hata logu analizi (`AI_WORKFLOW.md` → Şablon 2). Her kurulum komutunu çalıştırmadan önce "bu komut ne yapıyor, geri alınabilir mi?" diye sor. Sürüm bilgilerini resmi kaynaktan doğrulat.
- **Doğrulama testleri:**
  - [ ] `nvidia-smi` RTX 4070'i gösteriyor
  - [ ] `glxinfo -B` renderer olarak NVIDIA'yı gösteriyor (PRIME ile)
  - [ ] Gazebo açıkken `nvidia-smi`'de `gz` süreci görünüyor
  - [ ] `gz sim -v4` çıktısında ArduPilotPlugin yüklendi
  - [ ] Drone 5 m'ye kalkıp asılı kalıyor, `mode land` ile iniyor
  - [ ] Gazebo GUI'de RTF ≈ 1 (kaydet)
  - [ ] Hangi sürümlerin kurulduğu `DECISIONS.md`'ye yazıldı (sürücü, Gazebo, Copter etiketi, eklenti commit'i)
- **Bitti:** Yukarıdaki tüm kutular işaretli.
- **Başarısız olursa:**
  - Eklenti derlenmezse önce `master` dalını dene.
  - 4.7 parametre adları `.parm` dosyasıyla uyumsuzsa uyarıları oku, `ISSUES.md`'ye yaz.
  - **2 gün sınırı aşılırsa PX4'e geç** (§2.1) ve kararı `DECISIONS.md`'ye yaz.

---

### Ch2 — Python ↔ MAVLink (≈ 3–4 gün)

- **Öğreneceklerin:** Heartbeat, mod değiştirme, arm/takeoff akışı, `SET_POSITION_TARGET_LOCAL_NED`, frame 9, `type_mask`, `GUID_TIMEOUT`, telemetri okuma.
- **Mühendislik amacı:** Görüntüden bağımsız olarak, Python'dan gönderilen hız komutlarının **beklenen yönde ve birimde** çalıştığını kanıtlamak.
- **İşler:** `mav.py` (bağlan, GUIDED, arm, takeoff, `vel_body`, telemetri). `--out udp:127.0.0.1:14560` ile ayrı port.
- **AI kullanımı:** pymavlink mesaj alanlarının sırasını ve anlamını açıklatıp ArduPilot dokümanından doğrulat. `mav.py` için kod incelemesi (Şablon 3).
- **Doğrulama testleri (her biri 5 sn, Gazebo'da gözle + telemetriyle):**
  - [ ] $v_x = +1$ m/s → drone ileri (burnun yönüne) gidiyor
  - [ ] $v_y = +1$ m/s → sağa gidiyor
  - [ ] $v_z = -0{,}5$ m/s → **yükseliyor**
  - [ ] $\dot{\psi} = +0{,}3$ rad/s → yukarıdan bakınca saat yönünde dönüyor
  - [ ] Komut kesilince drone `GUID_TIMEOUT` süresi içinde duruyor
  - [ ] Komutlar ≥ 10 Hz gönderilebiliyor
- **Bitti:** Tüm yön testleri geçti, sonuçlar `EXPERIMENTS.csv`'de (senaryo: `cmd_sign_test`).
- **Başarısız olursa:** Yön tersse önce frame'e bak (9 mu, 1 mi?), sonra işaret kuralına (§4.6). Heartbeat gelmiyorsa `udpin`/`udpout` ve port eşleşmesini kontrol et.

---

### Ch3 — Kamera → Python (≈ 3–4 gün)

- **Öğreneceklerin:** gz topic sistemi, `Image` mesajı, `step`, iş parçacığı ve kilit, son kare tamponu, sim/duvar FPS farkı.
- **Mühendislik amacı:** Görüntünün doğru, taze ve ölçülebilir şekilde Python'a ulaşması.
- **İşler:**
  1. `gz topic -l` ile kamera topic'ini bul ve `config`'e yaz.
  2. `camera.py`: abone ol, `step`'e göre çöz, RGB→BGR, sim stamp ve duvar saati damgası, son kare tamponu.
  3. Gimbal kamerasının `update_rate` değerini 30'a çıkar (model SDF'inin kopyası üzerinde).
  4. Gimbal'ı 30–45° aşağı eğ (MAVProxy `rc 7 …` veya mount komutu, Ch1'de denenen yöntem).
  5. `sim_clock.py`: `/clock` aboneliği.
- **AI kullanımı:** gz-transport Python API'sini resmi dokümandan doğrulat. "Bu kod hangi iş parçacığında çalışıyor?" sorusunu sor.
- **Doğrulama testleri:**
  - [ ] OpenCV penceresinde canlı görüntü, renkler doğru (insan cildi mavi değil)
  - [ ] `width * 3 == step` kontrolü loglandı, eşit değilse kod yine doğru çözüyor
  - [ ] Kamera sim FPS ≈ 30, duvar FPS ≈ 30 × RTF
  - [ ] `header.stamp` ile `/clock` karşılaştırıldı (stamp sim zamanı mı?)
  - [ ] 10 dk çalışmada RAM artışı yok
- **Bitti:** Kutular işaretli, sonuçlar `EXPERIMENTS.csv`'de (`camera_baseline`).
- **Başarısız olursa:** `ModuleNotFoundError` alırsan venv'i `--system-site-packages` ile oluştur. Protobuf hatası alırsan `PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python` kullan. Mesaj gelmiyorsa simülasyon duraklatılmış mı, UFW açık mı kontrol et.

---

### Ch4 — Hareketli hedef ve tespit (≈ 3–5 gün)

- **Öğreneceklerin:** SDF dünya dosyası, `<actor>`, Fuel modelleri, GPU çıkarımı, kamera açısı ve irtifanın tespite etkisi.
- **Mühendislik amacı:** Hedefin, kontrol için yeterli güvenilirlik ve hızla tespit edilmesi.
- **İşler:**
  1. `iris_runway.sdf` → `worlds/track_world.sdf` kopyası, içine yürüyen actor ekle (yavaş başla, ≈ 1 m/s).
  2. `detector.py`: YOLO (GPU), sadece hedef sınıf, en yüksek güven veya önceki konuma en yakın hedefi seçme.
  3. İrtifa ve kamera açısı taraması: 6/8/10 m × 30°/45°.
  4. (Opsiyonel) kendi modelin veya ONNX/TensorRT FP16 motoru aynı arayüzle.
- **AI kullanımı:** Actor SDF'ini Gazebo Harmonic dokümanıyla karşılaştırt. Tespit başarısızlıklarını, kare görüntüsü ekleyerek analiz ettir.
- **Doğrulama testleri:**
  - [ ] Actor yürüyor (bacaklar hareket ediyor) ve rota tekrar ediyor
  - [ ] Drone sabit hover'dayken insan 60 sn boyunca karelerin ≥ %90'ında tespit ediliyor
  - [ ] Çıkarım p95 < 20 ms (FP32 `yolo11n`, 640 px, referans)
  - [ ] VRAM kullanımı Gazebo + YOLO birlikte < 7 GB
  - [ ] En iyi irtifa/açı kombinasyonu seçildi ve `DECISIONS.md`'ye yazıldı
- **Bitti:** Kutular işaretli, tarama sonuçları `EXPERIMENTS.csv`'de.
- **Başarısız olursa:** Tespit zayıfsa irtifayı düşür, açıyı eğikleştir ve güven eşiğini düşür. Mesh inmiyorsa internet ve VPN'i kontrol et, gerekirse modeli yerel klasöre indir.

---

### Ch5 — Kapalı döngü takip (≈ 5–7 gün)

- **Öğreneceklerin:** Görsel servo (visual servoing), PID ayarı, gecikmenin kararlılığa etkisi, güvenli davranış tasarımı.
- **Mühendislik amacı:** K1–K3 başarı kriterleri.
- **İşler:**
  1. `controller.py` (§5): normalize hata, ölü bant, PID, doyma, işaret eşlemesi.
  2. `main.py`: kare → tespit → kontrol → komut, her karede komut gönderimi.
  3. Ayar sırası (§5.6). Önce yaw tek başına, sonra ileri hız eklenir.
  4. Hedef kaybı davranışı (§5.7).
  5. Birim testleri: `controller` için işaret testleri (hedef sağdaysa yaw > 0 vb.).
- **AI kullanımı:** Salınım veya kaçırma durumlarında log + grafik verip yorum iste. Kazançları sana "doğru değer" olarak değil, "denenecek değer" olarak önermesini iste. Değişiklikler küçük ve tek tek yapılmalı.
- **Doğrulama testleri:**
  - [ ] Birim testleri geçiyor
  - [ ] Yavaş hedef (≤ 1 m/s): ≥ 60 sn takip, karelerin ≥ %80'i bantta
  - [ ] Hedef gizlenince drone hover yapıyor, sürüklenmiyor
  - [ ] İrtifa ±1 m içinde kalıyor
- **Bitti:** K1–K3 sağlandı, en iyi kazançlar `config/params.yaml`'da, gerekçe `DECISIONS.md`'de.
- **Başarısız olursa:** Salınım varsa kazancı yarıya indir ve gecikmeye bak (önce Ch6 ölçümlerinden pipeline gecikmesini al). Hedef kaçıyorsa actor'ı yavaşlat veya $v_{\max}$'ı artır. Kutu titriyorsa ölü bandı veya filtreyi artır.

---

### Ch6 — Ölçüm ve sağlamlaştırma (≈ 4–5 gün)

- **Öğreneceklerin:** Deney tasarımı, dağılım istatistikleri (p50/p95), RTF etkisi, basamak testi.
- **Mühendislik amacı:** K4. Sonuçların savunulabilir olması.
- **İşler:**
  1. `metrics.py` CSV loglaması (her kare için $t_0$–$t_3$, stamp, hata, komut).
  2. `tools/analyze_metrics.py`: p50/p95, FPS, RTF ve grafikler.
  3. `tools/step_test.py`: basamak testi.
  4. Senaryolar: GUI açık/kapalı, FP32/FP16, 640/480 px, yavaş/hızlı hedef. Her biri ×3.
  5. Hareketli araç hedefi (Fuel aracı + `set_pose` döngüsü veya Gazebo `TrajectoryFollower` sistemi; önce dokümandan doğrula).
- **AI kullanımı:** CSV özetini verip "bu sonuçlardan hangi sonucu çıkarmak **yanlış** olur?" diye sor. Grafik kodu yazdırılabilir.
- **Doğrulama testleri:**
  - [ ] Her senaryoda 3 koşu tamamlandı, `EXPERIMENTS.csv` dolu
  - [ ] Basamak testi en az 5 tekrar
  - [ ] Araç senaryosunda en az 1 başarılı 60 sn takip
- **Bitti:** Ölçüm tablosu ve grafikler `reports/` altında.
- **Başarısız olursa:** RTF çok düşükse GUI'yi kapat (`gz sim -s`), kamera çözünürlüğünü düşür. Araç zorsa insan senaryosuyla teslim et, aracı "sonraki adım"a taşı.

---

### Ch7 — Paketleme ve portföy (≈ 2–3 gün)

- **Öğreneceklerin:** Tekrarlanabilir teslim, teknik anlatım.
- **Mühendislik amacı:** K5–K6.
- **İşler:**
  1. `scripts/run_all.sh` (Gazebo + SITL + Python'u sırayla başlatan tek betik).
  2. README: amaç, mimari şeması, kurulum, çalıştırma, sonuç tablosu, sınırlamalar.
  3. Demo videosu (OBS, NVENC, 1080p): Gazebo + YOLO/HUD yan yana. Ayrıca `cv2.VideoWriter` ile bindirmeli MP4.
  4. Kısa teknik rapor (1–2 sayfa): ölçümler ve "ne öğrendim".
  5. Temiz bir sistemde README'yi takip ederek kurulum provası (mümkünse yeni bir kullanıcı hesabında).
- **AI kullanımı:** README'yi "bunu ilk kez gören bir mühendis" gözüyle inceletip eksik adımları buldur.
- **Doğrulama:** README'deki adımlar baştan sona çalışıyor, video izlenebilir.
- **Bitti:** Repo, video ve rapor hazır. §11'deki portföy maddeleri tamam.

---

## 8. Kod mimarisi (dosya görevleri)

```
/data/robotics/
├── ardupilot/                 # ArduPilot kaynak (Copter-4.7.x)
├── ardupilot_gazebo/          # Gazebo eklentisi (derlenmiş)
└── mvp/                       # BU PROJENİN REPOSU
    ├── docs/                  # PROJECT, AI_WORKFLOW, DECISIONS, ISSUES, HANDOFF
    ├── config/params.yaml
    ├── worlds/track_world.sdf
    ├── models/                # (varsa) yerel model kopyaları, ör. 30 Hz kamera
    ├── src/
    │   ├── camera.py
    │   ├── sim_clock.py
    │   ├── detector.py
    │   ├── controller.py
    │   ├── mav.py
    │   ├── metrics.py
    │   └── main.py
    ├── tools/
    │   ├── analyze_metrics.py
    │   ├── step_test.py
    │   └── move_target.py     # (Ch6, araç senaryosu)
    ├── tests/
    │   ├── test_controller.py
    │   └── test_camera_decode.py
    ├── scripts/
    │   ├── env.sh             # ortam değişkenleri (PRIME, GZ yolları, QT)
    │   ├── run_sim.sh         # Gazebo + SITL
    │   └── run_all.sh
    ├── experiments/EXPERIMENTS.csv
    ├── reports/               # grafikler, teknik rapor
    ├── logs/                  # (gitignore) ham CSV logları
    └── videos/                # (gitignore)
```

| Dosya | Görevi | Otopilota bağımlı mı? | Bölüm |
|---|---|---|---|
| `config/params.yaml` | Topic adları, portlar, kazançlar, eşikler, irtifa | Hayır | Ch2+ |
| `worlds/track_world.sdf` | Pist + drone + yürüyen actor | Kısmen (iris modeli) | Ch4 |
| `src/camera.py` | gz-transport aboneliği, `step`'e göre çözme, son kare tamponu, damgalar | Hayır | Ch3 |
| `src/sim_clock.py` | `/clock` aboneliği, anlık sim zamanı | Hayır | Ch3 |
| `src/detector.py` | YOLO sarmalayıcısı (`.pt`/`.onnx`/`.engine` aynı arayüz), hedef seçimi | Hayır | Ch4 |
| `src/controller.py` | Normalize hata, ölü bant, PID, doyma, eksen/işaret eşlemesi | Hayır | Ch5 |
| `src/mav.py` | pymavlink bağlantı, mod/arm/takeoff/land, `vel_body`, telemetri | **Evet** (PX4'te değişen tek dosya) | Ch2 |
| `src/metrics.py` | Kare başına zaman damgaları ve CSV yazımı | Hayır | Ch5–6 |
| `src/main.py` | Ana döngü: kare → tespit → kontrol → komut → log → HUD | Hayır | Ch5 |
| `tools/analyze_metrics.py` | CSV'den p50/p95, FPS, RTF, grafik | Hayır | Ch6 |
| `tools/step_test.py` | Basamak testi ve uçtan uca gecikme | Kısmen | Ch6 |
| `tools/move_target.py` | Aracı `set_pose` ile hareket ettirme | Hayır | Ch6 |
| `tests/test_controller.py` | İşaret ve doyma birim testleri | Hayır | Ch5 |
| `tests/test_camera_decode.py` | Sahte `Image` mesajıyla `step`/renk çözme testi | Hayır | Ch3 |
| `scripts/env.sh` | Tüm ortam değişkenleri tek yerde | — | Ch1 |
| `scripts/run_sim.sh` / `run_all.sh` | Tek komutla başlatma | Evet | Ch1 / Ch7 |

---

## 9. Dosya haritası ve sohbet sonu protokolü

### 9.1 Proje dokümanları

| Dosya | Ne işe yarar | Ne zaman güncellenir | Yaşam süresi |
|---|---|---|---|
| `PROJECT.md` | Ana rehber: kapsam, mimari, kavramlar, bölümler | Kapsam veya mimari değişince (nadiren) | Kalıcı |
| `AI_WORKFLOW.md` | AI ile çalışma kuralları ve prompt şablonları | Yeni bir kalıp işe yarayınca | Kalıcı |
| `DECISIONS.md` | Tarihli teknik kararlar ve gerekçeleri | Her yeni karar veya karar değişikliğinde | Kalıcı |
| `ISSUES.md` | Karşılaşılan hatalar, kök neden, çözüm, harcanan süre | Her çözülen veya açık kalan hatada | Kalıcı. Kapanmış bölümlerin hataları `## Arşiv` başlığına taşınır |
| `EXPERIMENTS.csv` | Her koşunun ayarları ve ölçüm sonuçları | Her deneyde | Kalıcı |
| `HANDOFF.md` | Şu anki durum, yapılanlar, açık sorunlar, sıradaki görev | **Her sohbetin sonunda** | Kalıcı, içeriği her seferinde yenilenir |

İleride geçici dosyalar eklenebilir (örneğin bir bölüme özel kurulum notu). Bunlar bölüm bitince **arşivlenir**: AI projesinden kaldırılır, repoda `docs/archive/` altında kalır.

### 9.2 Sohbet sonu protokolü (zorunlu)

Her sohbetin sonunda AI şu iki şeyi verir:

**1) Dosya işlemleri tablosu**

| İşlem | Dosya | Ne yapılacak / neden |
|---|---|---|
| Güncelle | `HANDOFF.md` | (her zaman) yeni durum |
| Güncelle | `ISSUES.md` | ör. "ISSUE-004 eklendi: …" |
| Güncelle | `DECISIONS.md` | ör. "D-012: kamera 45°" |
| Ekle | `…` | yeni dosya ve gerekçesi |
| Arşivle | `…` | neden artık gerekmediği |

**2) Güncellenmiş dosyaların tam içeriği** (kopyala-yapıştır veya indirilebilir dosya olarak).

**Kurallar:**
- Silme veya arşivleme **senin onayın olmadan yapılmaz**. AI sadece önerir.
- AI projesine her zaman dosyanın **son** hali yüklenir. Eski sürüm kaldırılır, böylece iki farklı HANDOFF bir arada bulunmaz.
- Repo ile AI projesindeki dokümanlar aynı tutulur. Değişiklikler `docs:` önekiyle commit edilir.

---

## 10. Risk listesi

| # | Risk | Olasılık | Etki | Önlem / B planı |
|---|---|---|---|---|
| R1 | `ardupilot_gazebo` 24.04'te derlenmez veya SITL ile bağlanmaz | Orta | Yüksek | `master` dalını dene. 2 gün sınırı aşılırsa PX4 |
| R2 | Copter 4.7 parametre adı değişiklikleri `.parm` dosyalarıyla uyumsuz | Orta | Orta | Uyarıları oku, eklentinin güncel `master`'ı, gerekirse parametreleri elle ayarla |
| R3 | Wayland'da Gazebo GUI çöküyor | Yüksek | Orta | "Ubuntu on Xorg" oturumu, `QT_QPA_PLATFORM=xcb` |
| R4 | Gazebo iGPU veya yazılımsal render'da çalışıyor (düşük RTF) | Yüksek | Yüksek | `__NV_PRIME_RENDER_OFFLOAD=1`, `__GLX_VENDOR_LIBRARY_NAME=nvidia`, `__EGL_VENDOR_LIBRARY_FILENAMES=…10_nvidia.json` veya `prime-select nvidia` |
| R5 | NVIDIA sürücüsü siyah ekran veya modül yüklenmiyor (Secure Boot) | Orta | Yüksek | MOK kaydı, önerilen sürücü, sorunlu sürümü `apt-mark hold` ile sabitleme |
| R6 | 8 GB VRAM yetmiyor (Gazebo + YOLO + OBS) | Orta | Orta | `yolo11n`, FP16, ONNX bellek sınırı, ölçümü kayıt kapalıyken yap |
| R7 | Python 3.12 / venv / Protobuf uyumsuzlukları | Yüksek | Orta | `--system-site-packages`, `venv-ardupilot`, `PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python`, `numpy<2` |
| R8 | COCO modeli insanı tepeden zayıf tespit ediyor | Orta | Orta | Eğik kamera, düşük irtifa, gerekirse kendi modelin |
| R9 | RTF < 1 yüzünden ölçümler yanıltıcı | Yüksek | Orta | İki saat ayrımı (§4.3), GUI kapalı koşular |
| R10 | Kapsam kayması (ByteTrack, gimbal kontrolü, ROS 2 eklemek) | Orta | Yüksek | §1.3'e bak. Yeni fikir §13'e yazılır, MVP bitmeden başlanmaz |
| R11 | Dönem içi zaman yetersizliği (sınavlar) | Yüksek | Orta | Bölümler bağımsız bitirilebilir. HANDOFF sayesinde ara verip devam etmek kolay |
| R12 | AI'ın uydurduğu API/sürüm bilgisi | Orta | Orta | `AI_WORKFLOW.md` doğrulama kuralları |

---

## 11. Portföy çıktıları

- **GitHub reposu:** Temiz README, mimari şema, kurulum, sonuç tablosu, bilinen sınırlamalar.
- **Demo videosu (60–90 sn):** Kalkış → kilitlenme → takip → hedef kaybında hover. Köşede FPS/gecikme HUD'ı.
- **Teknik rapor (1–2 sayfa):** Mimari, ölçüm yöntemi (iki saat ayrımı), p50/p95 tablosu, basamak testi sonucu, sınırlamalar.
- **Karar kaydı:** "Neden ArduPilot, neden ROS 2 yok?" sorularının hazır cevapları (`DECISIONS.md`).
- **Kısa paylaşım (LinkedIn/X):** 1 GIF + 3 cümle (ne yaptın, hangi metrikler, ne öğrendin) + repo linki.
- **Sunum/mülakatta anlatılabilecekler:** Lockstep ve RTF etkisi, son kare tamponu, gövde çerçevesinde görsel servo, uçtan uca gecikmenin nasıl ölçüldüğü.

---

## 12. Kavram sözlüğü

| Terim | Tek satır |
|---|---|
| SITL | Software In The Loop. Uçuş yazılımının PC'de, simüle sensörlerle çalışması |
| Gazebo (gz sim) | Fizik, render ve sensör simülatörü |
| Harmonic | Gazebo'nun LTS sürümü (gz-sim 8) |
| SDF | Gazebo dünya ve model tanım dosyası (XML) |
| Plugin / System | Gazebo'ya davranış ekleyen derlenmiş modül |
| Lockstep | Simülatör ve otopilotun adım adım senkron ilerlemesi |
| RTF | Real Time Factor. Sim zamanının gerçek zamana oranı |
| MAVLink | Otopilot ile yer istasyonu/görev bilgisayarı arasındaki mesaj protokolü |
| MAVProxy | Komut satırı yer istasyonu ve MAVLink yönlendirici |
| pymavlink | MAVLink'in Python kütüphanesi |
| Heartbeat | 1 Hz "buradayım" mesajı |
| GUIDED | Dışarıdan gelen hedefleri izleyen ArduPilot modu |
| Arm | Motorları devreye alma |
| Pre-arm check | Arm öncesi güvenlik kontrolleri |
| EKF | Sensörleri birleştiren konum/hız kestiricisi |
| NED | North-East-Down dünya eksenleri |
| BODY_OFFSET_NED (frame 9) | Drone gövdesine göre eksen çerçevesi |
| type_mask | Hangi setpoint alanlarının yok sayılacağını belirten bit maskesi |
| GUID_TIMEOUT | Komut gelmezse GUIDED'ın duracağı süre |
| gz-transport | Gazebo'nun iç mesajlaşma katmanı (topic tabanlı) |
| Topic | Yayınla/abone ol mesaj kanalı |
| step | Görüntüde bir satırın bayt sayısı |
| Actor | Gazebo'da animasyonlu, fiziksiz hareket eden insan modeli |
| Visual servoing | Görüntü hatasından doğrudan kontrol komutu üretme |
| Deadband | Küçük hataları sıfır sayan bölge |
| Anti-windup | İntegral teriminin şişmesini engelleme |
| p50 / p95 | Değerlerin %50 / %95'inin altında kaldığı eşik |
| PRIME offload | Optimus laptopta bir uygulamayı NVIDIA GPU'da çalıştırma |
| Optimus | iGPU + dGPU'lu hibrit laptop grafik mimarisi |

---

## 13. Sonraki adımlar (MVP dışı)

- YOLO + ByteTrack ile ID tabanlı kilitlenme
- Kutu boyutundan mesafe kestirimi, sabit takip mesafesi
- Aktif gimbal kontrolü
- Aynı kodu Jetson + Pixhawk (ArduPilot) ile HIL/gerçek donanıma taşımak
- PX4 + MAVSDK ile aynı MVP (karşılaştırma)
- ROS 2 Jazzy entegrasyonu

---

## 14. Kaynaklar

**ArduPilot**
- SITL + Gazebo: https://ardupilot.org/dev/docs/sitl-with-gazebo.html
- Guided modu komutları ve `type_mask`: https://ardupilot.org/dev/docs/copter-commands-in-guided-mode.html
- Guided modu (`GUID_TIMEOUT`): https://ardupilot.org/copter/docs/ac2_guidedmode.html
- Gazebo eklentisi: https://github.com/ArduPilot/ardupilot_gazebo
- pymavlink: https://github.com/ArduPilot/pymavlink
- Copter-4.7.0 sürüm notları (parametre değişiklikleri): https://discuss.ardupilot.org/t/copter-4-7-0-released/144650

**Gazebo**
- Harmonic kurulum: https://gazebosim.org/docs/harmonic/install_ubuntu/
- Actors: https://gazebosim.org/docs/harmonic/actors/
- gz-transport Python: https://gazebosim.org/api/transport/13/python.html
- Sorun giderme (Wayland/NVIDIA): https://gazebosim.org/docs/latest/troubleshooting/

**PX4 (B planı)**
- Gazebo simülasyonu: https://docs.px4.io/main/en/sim_gazebo_gz/
- Offboard: https://docs.px4.io/main/en/flight_modes/offboard
- MAVSDK v4 Python geçiş rehberi: https://mavsdk.mavlink.io/main/en/python/migration.html

**Benzer projeler (referans, kopyalama değil)**
- https://github.com/MadakiElisha/Tracker (ArduPilot + Harmonic + YOLO + pymavlink)
- https://github.com/kenilkalathiya/drone-security-inspection (ROS'suz gz-transport kamera)
- https://github.com/Baharuz/qr-drone-landing (Ubuntu 24.04 + gz-transport13)
- https://github.com/busrayanal/ArduPilot-Gazebo-Multi-Drone-Sim (24.04 + RTX laptop)

> Not: Benzer projelerin kurulum adımları eski sürümlere (Garden, Humble, 22.04) dayanıyor olabilir. Komutları kopyalamadan önce sürümlerini kontrol et.
