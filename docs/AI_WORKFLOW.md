# AI_WORKFLOW.md — Bu projede AI ile nasıl çalışılır

> AI bu projede üç rol üstlenir: **araştırma asistanı**, **kod yazıcı** ve **denetçi**.
> Karar veren ve son testi yapan **sensin**.

---

## 1. Rol dağılımı

| Sen | AI |
|---|---|
| Hedefi ve kapsamı belirlersin | Seçenek ve gerekçe sunar |
| Komutları kendi makinende çalıştırırsın | Komutların ne yaptığını açıklar |
| Test eder, sonucu gözlemlersin | Sonucu ve logu yorumlar |
| Karar verirsin ve `DECISIONS.md`'ye yazarsın | Karar metnini taslak olarak hazırlar |
| Kavramı kendi cümlelerinle anlatabilirsin | Kavramı öğretir ve seni sınar |

**Kural:** AI'ın söylediği hiçbir şey test edilmeden "doğru" kabul edilmez. Özellikle sürüm numaraları, API adları, parametre adları ve sayısal değerler.

---

## 2. Oturum ritüeli

### Başlangıç (her yeni sohbet)

1. AI projesinde son hali yüklü olmalı: `PROJECT.md`, `HANDOFF.md`, `DECISIONS.md`, `ISSUES.md`, `AI_WORKFLOW.md`.
2. İlk mesaj olarak **Şablon 1**'i gönder.
3. AI önce HANDOFF'u özetler ve bugünkü planı 3–5 adım olarak önerir. **Sen onaylamadan uygulamaya geçilmez.**

### Bitiş (her sohbetin sonu)

**Şablon 7**'yi gönder. AI dosya işlemleri tablosunu ve güncel `HANDOFF.md`'yi verir (`PROJECT.md` §9.2).

### Ne zaman yeni sohbet açılır?

- Bir bölüm bitince
- Sohbet çok uzadığında (AI eski ayrıntıları karıştırmaya başlarsa)
- Konu tamamen değiştiğinde (ör. kurulumdan kontrol ayarına geçerken)

Yeni sohbet açmadan önce mutlaka HANDOFF güncellenir.

---

## 3. Görev protokolü (AI'dan her görevde beklenen)

1. **Önce mevcut durumu iste.** AI senin makineni göremez. Gerekli komut çıktılarını (`git status`, sürümler, ilgili dosya) önce senden istemeli.
2. **Değişiklikten önce plan.** Ne yapılacağını, hangi dosyaya dokunulacağını ve neden yapılacağını kısaca açıklamalı.
3. **Küçük ve test edilebilir adımlar.** Tek seferde bir modül veya bir değişiklik. Her adımın sonunda nasıl test edileceği yazılmalı.
4. **Uydurma yok.** Bilmediği API, parametre veya sürüm bilgisi için "emin değilim, şu komutla doğrula" demeli.
5. **Kaynak göster.** Sürüm, API veya parametre iddiaları için resmi doküman linki vermeli.
6. **Sonucu değerlendir.** Test çıktısını ve logu okuyup beklenenle karşılaştırmalı.
7. **Rapor ver.** Hangi dosyayı neden değiştirdiğini listelemeli.

---

## 4. Doğrulama kuralları

| Bilgi türü | Nasıl doğrulanır |
|---|---|
| Sürüm numarası, "en güncel" iddiası | Resmi sürüm sayfası veya `git tag`, `apt policy <paket>` |
| API / fonksiyon adı | Resmi doküman + `python -c "import x; help(x.y)"` veya `dir()` |
| ArduPilot parametresi | MAVProxy'de `param show <AD>` |
| MAVLink alan sırası / anlamı | ArduPilot veya mavlink.io mesaj sayfası |
| Topic adı | `gz topic -l` |
| Sayısal ayar (kazanç, eşik) | **Doğrulanmaz, denenir.** Başlangıç değeri sayılır, sonuç `EXPERIMENTS.csv`'ye yazılır |
| "Bu hata şundan kaynaklanıyor" | En az bir gözlemle (log satırı, test) desteklenmeli |

**Çapraz kontrol:** Önemli bir kararda (ör. otopilot değiştirmek) AI'a karşı tarafın en güçlü argümanını sor (Şablon 6).

---

## 5. Hata logu nasıl verilir

Kötü: *"Gazebo açılmıyor, ne yapayım?"*

İyi:
```
Ortam: Ubuntu 24.04, Xorg oturumu, sürücü 5xx, Gazebo Harmonic 8.x, Copter-4.7.x
Bölüm: Ch1, adım 6
Çalıştırdığım komut: gz sim -v4 -r iris_runway.sdf
Beklenen: Drone pistte görünmeli
Olan: Pencere açılıp kapanıyor
İlk hata satırı ve son 40 satır:
<log>
Denediklerim: QT_QPA_PLATFORM=xcb → değişmedi
```

İpuçları:
- Logun **ilk** hata satırı genellikle sondakinden daha değerlidir.
- Çok uzun logları `| tail -n 60` veya `2>&1 | tee log.txt` ile kaydedip ilgili kısmı ver.
- Ekran görüntüsü, görsel sorunlarda (render, renk, actor) çok işe yarar.

---

## 6. Anti-pattern'ler (yapma)

- **"Bütün kodu yaz."** Tek seferde 300 satır kod alıp çalıştırmak. Hata çıkınca nerede olduğunu bilemezsin.
- **Kör düzeltme döngüsü.** AI aynı hatayı 3 kez çözemezse dur. Kök nedeni sor (Şablon 2'nin "kök neden" kısmı) veya konuyu ISSUES'a yazıp ara ver.
- **Kapsam kayması.** "Şunu da ekleyelim mi?" sorusuna AI evet derse bile önce `PROJECT.md` §1.3 kontrol edilir. Yeni fikir §13'e yazılır.
- **Anlamadan kabul.** Bir kavramı (ör. frame 9) kendi cümlenle 3 satırda anlatamıyorsan devam etme. Şablon 5'i kullan.
- **İki gerçeklik.** AI projesinde eski HANDOFF ile yenisinin bir arada durması.
- **Ham kişisel veri veya anahtar paylaşmak.** Token, şifre ve API anahtarları loglardan silinir.

---

## 7. Prompt şablonları

### Şablon 1 — Oturum başlatma
```
HANDOFF.md'yi oku ve durumu 3 satırda özetle.
Bugünkü hedef: <Ch? / görev>.
Elimdeki süre: <x saat>.
Önce 3–5 adımlık plan öner, ben onaylamadan uygulamaya geçme.
Bilmediğin bir sürüm/API bilgisi varsa uydurma, doğrulama komutu ver.
```

### Şablon 2 — Hata çözme
```
Bölüm/adım: <Ch?, adım ?>
Komut: <...>
Beklenen: <...>
Olan: <...>
Log (ilk hata + son 40 satır):
<...>
Denediklerim: <...>

İstediğim:
1) En olası 3 neden, olasılık sırasıyla ve her biri için hangi gözlemin bunu desteklediği
2) Her biri için ayırt edici bir test komutu
3) Henüz çözüm önerme; önce testleri çalıştırayım.
```

### Şablon 3 — Kod inceleme
```
Bu <dosya> için kod inceleme yap. Kod yazma, sadece bul:
- Mantık hataları (işaret, birim, eksen çerçevesi)
- Thread güvenliği
- Zaman ölçümü hataları (sim vs wall)
- Hata durumunda güvenli davranış (hedef kaybı, bağlantı kopması)
Her bulguyu "neden sorun / nasıl test edilir" ile ver, önem sırasıyla.
<kod>
```

### Şablon 4 — "Bu bilgi güncel mi?"
```
Şu iddiayı doğrula: "<iddia>"
- Resmi kaynak linki ver.
- Kaynakta hangi sürüm/tarih geçiyor?
- Emin değilsen bunu açıkça söyle ve benim çalıştırabileceğim bir doğrulama komutu ver.
```

### Şablon 5 — Kavram öğrenme
```
<kavram>'ı bana öğret:
1) Tek paragraf sezgisel açıklama
2) Bu projede nerede karşıma çıkacak
3) Yanlış anlaşılırsa hangi hatayı görürüm
4) Sonra bana 3 soru sor, cevaplarımı düzelt.
Formülleri düzgün dizilmiş (kesirler alt alta) yaz.
```

### Şablon 6 — Tasarım kararı
```
Karar: <A mı B mi>
Bağlam: <kısıtlar>
İstediğim:
- Her seçeneğin bu proje için en güçlü 3 argümanı
- Hangi bilgiyi bilmediğimiz için kararın riskli olduğu
- Kararı geri almanın maliyeti
- Önerin ve DECISIONS.md için 3 satırlık kayıt taslağı
```

### Şablon 7 — Sohbet kapanışı
```
Sohbeti kapatıyoruz. Şunları ver:
1) Dosya işlemleri tablosu (Güncelle / Ekle / Arşivle + neden)
2) HANDOFF.md'nin tam yeni hali
3) Varsa ISSUES.md ve DECISIONS.md'ye eklenecek satırlar
4) EXPERIMENTS.csv'ye eklenecek satırlar (varsa)
Silme/arşivleme için onayımı iste.
```

### Şablon 8 — Sonuç yorumlama
```
EXPERIMENTS.csv özeti aşağıda.
- Bu verilerden çıkarılabilecek 3 sonuç
- Bu verilerden çıkarmak YANLIŞ olacak 2 sonuç (ör. RTF etkisi)
- Bir sonraki deney için tek değişkenli öneri
<csv>
```

---

## 8. Ne zaman AI'sız çalışmalı

- **İlk gözlem:** Simülasyonda drone'un nasıl davrandığını önce kendin izle ve not al.
- **PID ayarı:** AI değer önerir ama salınımı izleyen ve karar veren sensin.
- **Bölüm sonu öz-test:** İlgili kavramları (`PROJECT.md` §4) AI'a bakmadan kendine anlat. Takıldığın yer, Şablon 5'in konusu olur.

---

## 9. Kodlama ajanı kullanırsan (opsiyonel)

Repoda doğrudan çalışan bir AI kodlama aracı kullanırsan (ör. Claude Code), repo köküne kısa bir `CLAUDE.md` koy:
- `docs/` altındaki dosyaları okumasını,
- §3 görev protokolüne uymasını,
- `config/params.yaml` dışında sabit değer gömmemesini,
- her değişiklikten sonra `tests/` çalıştırmasını,
- `docs/HANDOFF.md`'yi oturum sonunda güncellemesini söyle.
