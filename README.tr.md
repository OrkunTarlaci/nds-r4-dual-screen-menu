# Nintendo DS — Dual Screen Edition (R4 kartı için özel menü)

**[English](README.md) | Türkçe**

Klasik R4 türü flash kartlar için, iki ekranlı, 3B kartuş görünümlü bir oyun menüsü.
NDS oyunlarını kartın kendi yazılımıyla (YSMenu), GBA oyunlarını **GBARunner2**, GB/GBC oyunlarını **GameYob** ile açar.

> **Bu projeyi her yapay zekâ kod yardımcısı kurabilir ve geliştirebilir:** **OpenAI Codex**, **Claude Code**, Gemini CLI, Cursor,
> GitHub Copilot, Windsurf ve diğerleri. Bir yapay zekâyla birlikte yapıldı ama tek birine bağlı değil. Klasörü kullandığınız
> yardımcıda açıp şunu yazın: *"AGENTS.md dosyasını oku, 0. adımı yap, sonra bu menüyü kartıma kur."*

![Menüdeki sahneler, emülatörde test kartıyla çekildi](docs/img/scenes.png)

| Ne yapmak istiyorum? | Nereye bakmalıyım? |
|---|---|
| Menüyü kartıma kurmak | [Yapay zekâ ile kurulum](#yapay-zekâ-ile-kurulum-kullanıcı-için) |
| Menüyü **DSi'de flash kart olmadan** kullanmak (TWiLight Menu++, DSi alacakaranlık) | **[docs/DSI_TWILIGHT.tr.md](docs/DSI_TWILIGHT.tr.md)** |
| 3D modeli olmayan oyuna **animasyonlu 3D karakter** eklemek | **[docs/ADD_3D_MODELS.tr.md](docs/ADD_3D_MODELS.tr.md)** |
| Test için hangi programlar gerekli, nereden iner | **[docs/TEST_TOOLS.tr.md](docs/TEST_TOOLS.tr.md)** |
| Hazır karakterleri kullanmak | [scenes/](scenes/README.md) (kopyala, bitti) |
| 3D modellerin kendisini almak | [models/](models/CREDITS.md) (yapan kişiler ve lisanslarıyla) |
| Kod, karakter, test ya da çeviriyle **katkıda bulunmak** | **[CONTRIBUTING.tr.md](CONTRIBUTING.tr.md)** |
| Yapay zekâmı burada çalıştırmak | [AGENTS.md](AGENTS.md) (Codex, Cursor, Copilot ve diğerleri kendisi okur; `CLAUDE.md` ve `GEMINI.md` ona yönlendirir) |

---

## İçindekiler

1. [Neler var](#neler-var)
2. [Önemli uyarılar](#önemli-uyarılar)
3. [Yapay zekâ ile kurulum (kullanıcı için)](#yapay-zekâ-ile-kurulum-kullanıcı-için)
4. [Yapay zekâ için talimatlar](#yapay-zekâ-için-talimatlar)
5. [Nasıl çalışıyor (mimari)](#nasıl-çalışıyor-mimari)
6. [SD karttaki klasör yapısı ve dosya adları](#sd-karttaki-klasör-yapısı-ve-dosya-adları)
7. [Oyun ekleme ve resimler](#oyun-ekleme-ve-resimler)
8. [Menü dilini değiştirme](#menü-dilini-değiştirme)
9. [Derleme ortamı](#derleme-ortamı)
10. [melonDS ile test](#melonds-ile-test)
11. [Kontroller](#kontroller)
12. [Sorun giderme ve öğrendiklerimiz](#sorun-giderme-ve-öğrendiklerimiz)
13. [Kaynak dosyalar](#kaynak-dosyalar)
14. [Katkıda bulunma](#katkıda-bulunma)
15. [Teşekkür ve lisanslar](#teşekkür-ve-lisanslar)

---

## Neler var

- **Alt ekran (dokunmatik):** 3B kartuş halkası. DS kartları gerçek DS oyun kartı gibi görünür.
  - Etiket gerçek kart fotoğrafından gelir: NINTENDO DS bandı, ESRB, Nintendo mührü, `NTR-XXXX-USA` kodu.
  - Fotoğrafı bulunamayan oyunlar için aynı düzende, kapak resminden kart üretilir.
  - GBA kartuşları gri GBA kabuğunda, GB kartuşları Game Boy kabuğunda durur.
  - Kartuşlar yerde yansır, seçilen kart hafifçe süzülür.
- **Üst ekran (vitrin):** Seçili oyunun simgesi, adı, yayıncısı ve kayıt durumu, arka planda kapağın bulanık hali.
  Oyun değişince yumuşak geçiş olur.
- **3D karakterler:** Birçok NDS oyununun kartuşunun yanında kendi animasyonlu sahnesi vardır. Karakter gelir, beklerken hareket
  eder, dokununca tepki verir.
  - Depoda 20 sahne hazır gelir; aralarında Giratina, Black Kyurem, Ho-Oh, Reshiram, Pikachu, Mario, Donkey Kong, Sonic, Kirby,
    Link ve Woody var.
  - **Oyununuz listede yok mu?** Ücretsiz bir 3D model bulup yapay zekânıza verin: [docs/ADD_3D_MODELS.tr.md](docs/ADD_3D_MODELS.tr.md).
    Animasyonu olan model onu oynatır, iskeleti olmayana iskelet eklenir; yani sonuç her zaman hareketlidir.
- **Bölümler:** `NDS`, `GBA`, `GB`. L/R tuşları veya dokunarak geçilir.
- **Açılış:** 4 saniyelik "Nintendo DS" animasyonu. Kart bu sırada okunur, beyaz bekleme ekranı yok.
- **Parlaklık:** DS Lite'ın 4 gerçek arka ışık seviyesi (SELECT küçük bir panel açar).
  - Seviye güç yongasına yazılır ve `YSMenu.ini` içinde `BRIGHT` olarak saklanır; bu yüzden oyunlarda da aynı
    kalması beklenir (her konsol / oyunda henüz doğrulanmadı).
  - İlk nesil DS'te parlaklık ayarı yoktur; panel bunu yazar.
- **Son oyun:** Menü, en son açılan oyunda başlar. Bu bilgi YSMenu'nün kendi `AUTO_BOOT` satırından okunur; menü karta
  ayrı bir dosya yazmaz.
- **Performans:** Her kare 16,7 ms'nin altında, 60 FPS.
  - Üst ekran sayfası 8 parçaya bölünüp birkaç kareye yayılır.
  - Yazılar ve arka plan ayrı ayrı geçiş yapar; ekrana yalnızca değişen satırlar kopyalanır.
  - Resimler menü boştayken arka planda yüklenir.

## Önemli uyarılar

- **Bu depoda oyun yok.** ROM, kayıt dosyası (`.sav`), kapak/kart resmi ve kartın orijinal yazılımı **bulunmaz ve
  eklenmemelidir.** Herkes kendi kartının yazılımını ve kendi yedeklediği oyunları kullanır.
- **SD karta yazmadan önce mutlaka tam yedek alın.** `tools/sd/raw_backup.py` sektör sektör yedek alır.
- **Ucuz/bozuk USB kart okuyucular SD kartı bozabilir.** Bu projede bir okuyucu, karta veri yerine kendi USB paketini
  ("USBS/USBC") yazıp bir klasörü ve dosya tablosunu bozdu. Sağlam bir okuyucu kullanın.
- Windows *"Bu sürücüyü tarayıp onarmak ister misiniz?"* diye sorarsa **onarmayın.** Onarım (chkdsk) kayıt dosyalarını
  silebilir. Önce yedek alın, sonra yapay zekâ yardımcınıza inceletin.

---

## Yapay zekâ ile kurulum (kullanıcı için)

1. Dosya okuyup komut çalıştırabilen bir yapay zekâ yardımcısı kurun: **OpenAI Codex**, **Claude Code**, Gemini CLI, Cursor...
   Hangisini kullanıyorsanız o olur.
2. Bu depoyu indirin (yeşil **Code** düğmesi → *Download ZIP*) ve klasörü yardımcınızda açın.
3. Önce test programlarını kurdurun:
   > AGENTS.md dosyasını oku ve 0. adımı yap. Neyin eksik olduğunu ve nereden indirileceğini söyle, ben evet deyince kur.

   Bu programların ne olduğu ve elle nasıl kurulacağı: [docs/TEST_TOOLS.tr.md](docs/TEST_TOOLS.tr.md).
4. SD kartı **sağlam bir kart okuyucuyla** bilgisayara takın.
5. Sonra şunu yazın:
   > README.tr.md dosyasını oku ve bu menüyü benim kartıma kur.
6. Size sorular soracak (aşağıda listelendi). Cevaplayın; gerisini o yapar, her adımda size gösterir ve
   onayınızı alır.

Yardımcınız sormadan iş yapar veya yedeği atlamak isterse durdurun, [güvenlik kurallarını](#1-güvenlik-kuralları-her-zaman) gösterin.

Hazırlamanız gerekenler:
- Kartın üzerinde yazan **tam model adı**. Bir fotoğraf da çekebilirsiniz.
- Kartın **şu anki çalışan yazılımı** (SD kartın kökündeki dosyalar). Kart zaten çalışıyorsa bunlar SD kartta vardır.
- Konsol modeli (DS, DS Lite, DSi, 3DS).
- Menünün hangi dilde olmasını istediğiniz.

---

## Yapay zekâ için talimatlar

> Bu bölüm, bu depoyu açan yapay zekâ yardımcısı içindir (Codex, Claude, Gemini, Cursor...). Önce [AGENTS.md](AGENTS.md)
> dosyasını oku ve **0. adımı yap: test programlarını kur**. Sonra, kullanıcı bir şey yazmadıysa bile bu adımları izle.

### 0. Başlamadan önce kullanıcıya sor

Bunları tek tek, sade bir dille sor. Kullanıcı teknik olmayabilir; her sorunun neden önemli olduğunu bir cümleyle
açıkla. Cevapları bir yere not et.

1. **Menü dili.** Hangi dilde olsun: Türkçe, İngilizce, başka? Şu anki metinler Türkçe;
   [Menü dilini değiştirme](#menü-dilini-değiştirme) bölümüne bak.
2. **Konsol modeli.** Nintendo DS (ilk model), DS Lite, DSi veya 3DS?
   - Menü DS ve DS Lite için yazıldı.
   - Kendi SD kartında TWiLight Menu++ olan DSi (flash kart yok): aşağıdaki adımlar yerine
     [docs/DSI_TWILIGHT.tr.md](docs/DSI_TWILIGHT.tr.md) kullanılır.
   - DSi/3DS'te flash kart DS modunda çalışır. Parlaklık ve arka ışık farklı davranabilir; kurulum öncesi bunu belirt.
3. **Kartın modeli.** Kartın üzerinde tam olarak ne yazıyor? Fotoğraf iste. Örnek: "R4 Upgrade Revolution for DS
   (NDSL/NDS)", "R4i Gold 3DS", "R4i-SDHC", "Acekard 2i", "DSTT".
   - Etiket kartın gerçek donanımını göstermeyebilir; aynı etiketli klonlar farklı çekirdek kullanır.
   - SD kartın kökündeki dosyalara bakarak hangi yazılımı (çekirdeği) çalıştırdığını belirle:
     - `R4.dat` + `TTMenu/` + `TTMenu.dat` → YSMenu tabanlı.
     - `_wfwd/` → Wood R4.
     - `__rpg/` → AKAIO.
     - `_DS_MENU.DAT` → orijinal R4 çekirdeği.
4. **Kartın çalışan orijinal yazılımı var mı?**
   - Kart şu an normal menüsüyle açılıyor mu? Bu kurulum o yazılımın **üzerine** yapılır. NDS oyunları hâlâ o yazılımla
     açılır, menümüz onun önüne geçer.
   - Yoksa ya da kart boşsa: modele uygun çekirdeği kullanıcıyla birlikte bul (kart üreticisinin sitesi veya bilinen
     arşivler). Kullanıcının indirmesini ve onaylamasını iste.
5. **SD kart.** Boyutu kaç GB, dosya sistemi ne? FAT32 olmalı. Kartta kayıtlı oyun ilerlemesi var mı? Varsa önce yedek.
6. **Kart okuyucu.** Kart hangi okuyucuyla takılı? Bilinmeyen/ucuz bir okuyucuysa riski anlat.
   [Sorun giderme](#sorun-giderme-ve-öğrendiklerimiz) bölümüne bak.
7. **Oyunlar.** NDS, GBA, GB/GBC oyunları hangi klasörlerde? Kullanıcı numaralı düzen istiyor mu
   (`0001 - Oyun Adı.nds`)? Dosyaları yeniden adlandırma önerisini mutlaka onaya sun; `.sav` dosyalarını da birlikte
   adlandır.
8. **Görünüm tercihleri.** Mevcut tasarım (gerçek kart görünümü, koyu tema) tamam mı, istediği değişiklik var mı?

### 1. Güvenlik kuralları (her zaman)

- **İlk iş tam ham yedek:**
  ```
  set SD_DRIVE=F:
  python tools/sd/raw_backup.py kart_yedek.img
  ```
  Okuyucu takılırsa araç bekleyip yeniden dener. Yedek bitmeden karta yazma.
- ROM'lara ve `.sav` dosyalarına **asla** içerik yazma. Yalnızca, kullanıcı onaylarsa, yeniden adlandırma yap.
  Yeniden adlandırmayı iki aşamada yap (önce geçici ad), böylece ad çakışması olmaz.
- Büyük oyun dosyalarını gereksiz yere açma. Oyun kodunu ROM başlığının ilk 16 baytından oku (`0x0C`, 4 bayt).
- Karta yazdıktan sonra **Windows önbelleğini atlayarak** doğrula: `python tools/sd/verify_card.py <kart_yolu> <yerel_dosya> ...`.
  Bu araç dosya içeriğini, iki FAT kopyasının eşliğini, tüm dosya zincirlerini ve okuyucu paketi izlerini kontrol eder.
  Windows'un `Get-FileHash` sonucu önbellekten gelebilir, tek başına yetmez.
- Yazdıktan sonra `Write-VolumeCache -DriveLetter F` ile önbelleği boşalt ve kullanıcıya "Güvenle Kaldır" dedir.
- Karta yazmadan önce kullanıcıya ne yazacağını söyle. Kullanıcı açıkça "sormadan yaz" demediyse onay al.
- `chkdsk` veya Windows onarımı çalıştırma. Sorun varsa önce yedek al, yedeğin üzerinde incele.

### 2. Kartın açılış zincirini kur

Bu proje için seçilen yol (YSMenu tabanlı R4 klonu):

```
DS açılır → kart, SD kökündeki R4.dat'ı çalıştırır
          → R4.dat = TWiLight Menu++ "Autoboot" dosyası (kartın modeline uygun olanı)
          → fat:/_nds/TWiLightMenu/main.srldr çalışır = BU MENÜ
NDS oyunu seçilince:
          → menü, TTMenu/YSMenu.ini içindeki AUTO_BOOT satırını yerinde değiştirir
          → fat:/_macro/ysmenu.dat (kartın ORİJİNAL R4.dat dosyası = YSMenu çekirdeği) çalıştırılır
          → YSMenu, AUTO_BOOT'taki oyunu doğrudan açar
```

Adımlar:
1. Kartın **orijinal** kök `R4.dat` dosyasını `/_macro/ysmenu.dat` olarak kopyala. Bu, YSMenu çekirdeğinin kendisi.
   Orijinali ayrıca yedekle.
2. TWiLight Menu++ sürümündeki `Autoboot/<kart modeli>/` klasöründen uygun `R4.dat` dosyasını (ve varsa yanındaki
   dosyaları) SD köküne koy.
   - Bu projede `Autoboot/R4i-SDHC/` dosyaları çalıştı.
   - Farklı kartta önce TWiLight'ın "Flashcard users" belgelerinde kartı ara. Doğru dosyayı kullanıcıyla birlikte seç.
3. `TTMenu/YSMenu.ini` sonuna **bir kez** bu satırı ekle: `;MACRO_PAD` + 300 boşluk + CRLF.
   - Menü `AUTO_BOOT` değerini değiştirirken dosya boyunu sabit tutmak için fazlalığı bu satırdan alır. Böylece dosya
     yerinde (`r+b`) yazılır, dosya tablosuna (FAT) dokunulmaz.
   - `YSMenu.ini` içinde `AUTO_BOOT=` satırı yoksa önce kullanıcıyla birlikte ekle.
4. Menüyü derle ve `main.srldr` olarak kopyala: `/_nds/TWiLightMenu/main.srldr`.
5. GBA için `/_nds/GBARunner2_arm7dldi_ds.nds`. GBARunner2'nin DS (arm7 DLDI) sürümü, ayrıca GBA BIOS gerekir; bkz.
   GBARunner2 belgeleri.
6. GB/GBC için `/_nds/TWiLightMenu/emulators/gameyob.nds` (TWiLight Menu++ paketinden).

**Kart YSMenu tabanlı değilse:** NDS oyunlarını açma yolu farklı olur. Seçenekler:
- kartın kendi çekirdeğinin bir "otomatik başlat" ayarı;
- TWiLight Menu++'ın nds-bootstrap'i;
- çekirdeğin argv ile ROM yolunu kabul etmesi.

Kullanıcının kartında deneyerek belirle. `launchGame()` ve `setAutoBoot()` fonksiyonlarını buna göre uyarla.
Ayarlar `source/_part1.txt` başındaki `#define`'larda:

```c
#define NDS_DIR         "fat:/01 - Games"
#define GBA_DIR         "fat:/GBA/gba"
#define GB_DIR          "fat:/GB"
#define GB_DIR2         "fat:/GBA"      // GBA klasöründeki .gb/.gbc dosyaları da listelenir
#define LABEL_DIR       "fat:/_macro/labels"
#define YSMENU_KERNEL   "fat:/_macro/ysmenu.dat"
#define YSMENU_INI      "fat:/TTMenu/YSMenu.ini"
#define GBAR2_A7        "fat:/_nds/GBARunner2_arm7dldi_ds.nds"
#define GAMEYOB         "fat:/_nds/TWiLightMenu/emulators/gameyob.nds"
```

### 3. Resimleri üret, derle, test et, kur

**Önce iki şablon resmi hazırla.** Telif nedeniyle depoda yoklar ama `make_assets.py` için şart:

| Dosya | Ne | Nereden |
|---|---|---|
| `tools/carts/AD3P.png` | DS kart kabuğu ve beyaz "NINTENDO DS" bandı şablonu (Nintendogs kartı) | `https://art.gametdb.com/ds/cart/EN/AD3P.png` |
| `tools/photos/gba_cart.png` | GBA kartuş kabuğu (etiket alanı kesilip atılır, herhangi bir GBA oyunu olur) | Kullanıcının kendi çektiği düz, önden fotoğraf veya kullanıcının onayladığı bir ürün fotoğrafı (~400×240, beyaz zemin) |

İndirmeden önce kullanıcıdan izin al. Fotoğrafsız ilk deneme için `python tools/test/placeholder_art.py` sade kartuşlar çizer; gerçek
resimleri koymadan önce `tools/carts/AD3P.png` ve `tools/photos/gba_cart.png` dosyalarını sil.

Sırayla (Windows, proje kökünde; `F:` kullanıcının SD sürücüsü):

```
python tools/make_assets.py . "F:/GBA/gba;F:/GB"            # yazı tipleri, kabuklar, GBA/GB etiketleri -> source/assets.c/.h
python tools/nds_labels.py . "F:/01 - Games"                 # NDS kart etiketleri -> sdroot/_macro/labels
python tools/hero.py . "F:/01 - Games" "F:/GBA/gba" "F:/GB"  # eski üst ekran arka planları (.bgb, yedek)
python tools/card_faces.py . "F:/01 - Games" "F:/GBA/gba;F:/GBA;F:/GB"  # net kartuş yüzleri (.crd) + arka planlar (.bg2)
python tools/assemble_dual.py                                # source/*.txt parçaları -> source/main.c
wsl bash ./build.sh                                          # BlocksDS ile derle -> dualDS.nds (Linux/macOS: bash ./build.sh)
```

Sonra:
- melonDS'te test et ([melonDS ile test](#melonds-ile-test)), ekran görüntüsünü kullanıcıya göster, onay al.
- Kur:
  - `dualDS.nds` → `SD:/_nds/TWiLightMenu/main.srldr`
  - `sdroot/_macro/labels/*` → `SD:/_macro/labels/`
  - `sdroot/_macro/hero/*.bg2` → `SD:/_macro/hero/`
  - `sdroot/_macro/cards/*.crd` → `SD:/_macro/cards/`
  - `scenes/*.scn` (hazır karakterler) ve `sdroot/_macro/scenes/*.scn` (kendi ekledikleriniz) → `SD:/_macro/scenes/`
- `tools/sd/verify_card.py` ile doğrula.

### 4. Çalışma tarzı (bu projede iyi sonuç verdi)

- Kullanıcıya her görsel değişikliği **önce göster**: melonDS ekran görüntüsü veya önizleme PNG'si.
- Tasarımda kullanıcı beğenmezse 3–4 seçenek üret, yan yana göster, seçtir.
- Performansı ölç, tahmin etme: `tools/test/make_bench.py` kare sürelerini ekrana yazan bir kopya hazırlar.
- Karta sadece değişen dosyaları yaz. Her yazımdan sonra ham okuma ile doğrula.

---

## Nasıl çalışıyor (mimari)

| Parça | Görev |
|---|---|
| **Alt ekran** (ana motor, 3B) | Kartuş halkası: GL2D + videoGL. Her kartuş = kabuk dokusu + etiket dokusu. `lcdMainOnBottom()` ile 3B motor alt ekranda. |
| **Üst ekran** (alt motor, 16 bit bitmap) | Vitrin sayfası işlemcide çizilir (`fb[]`). Yeni sayfa ikinci bir katmanda 8 aşamada çizilir, sonra eriyen arka planın üstünde kayarak gelir. |
| **NDS başlatma** | `YSMenu.ini` → `AUTO_BOOT` yerinde güncellenir, `ysmenu.dat` (kartın orijinal çekirdeği) `runNdsFile` ile çalışır. |
| **GBA / GB başlatma** | `runNdsFile(emülatör, {emülatör, rom})`: GBARunner2 / GameYob ROM yolunu argv'den alır. |
| **Açılış** | Ekranlar anında siyaha çekilir. Kart okuma (`bootWork`) açılış animasyonunun karelerine dağıtılır: dosya listesi → her karede 2 oyunun başlığı/simgesi → her karede 2 etiket. |
| **Bellek** | Dokular için VRAM A+B+D = 384 KB. Yazı tipleri ve kabuklar ~177 KB. NDS etiketi 64×64 (4 KB), GBA/GB etiketi 128×64 (8 KB). En fazla `MAX_LABELS` (48) etiket. Kalan yer 3 net 256×128 yüz içindir (ortadaki ve iki komşusu); her VBlank'te 8 KB yüklenir. |
| **Okunan dosyalar** | Menü karta **hiç yazmaz**. Tek istisna `YSMenu.ini` içindeki `AUTO_BOOT` ve `BRIGHT` değerleri; onlar da aynı boyutta, yerinde yazılır. |

Dosya biçimleri:
- **`.lbl`:** 512 bayt palet (256 × RGB15) + 8192 bayt piksel (128×64, satır uzunluğu 128). NDS'de sol üst 64×64 kullanılır.
- **`.bg2`:** 128×96 RGB15 bulanık, karartılmış, noktalanmış arka plan; ekranda 2 kat, yumuşatılarak büyütülür.
- **`.bgb`:** eski arka plan biçimi; `.bg2` yoksa kullanılır.
- **`.crd`:** net kartuş yüzü: 512 bayt palet + 256×128 piksel. İsteğe bağlı; yoksa `.lbl` etiketi kullanılır.
- **`.scn`:** animasyonlu 3D karakter: doku, iskelet, hareketler, üçgen şeritleri. En çok 600 KB. `tools/cast.py` ve
  `tools/add_model.py` yazar.
- **`.hrb`:** Eski sürümden kalma büyük kapak; artık okunmuyor.

## SD karttaki klasör yapısı ve dosya adları

```
SD:/
├── R4.dat                       # TWiLight Autoboot (menüyü açar)
├── TTMenu.dat, TTMenu/          # kartın YSMenu dosyaları (YSMenu.ini burada)
├── 01 - Games/                  # NDS oyunları
│   ├── 0002 - Pokemon Platinum Version.nds
│   ├── 0002 - Pokemon Platinum Version.sav
│   └── ...
├── GBA/gba/                     # GBA oyunları
│   ├── 0000-------Pokemon----------.gba   # "---" içeren dosya = bölüm ayırıcısı (oyun değil)
│   ├── 0001- Pokemon Fire Red Version.gba
│   └── ...
├── GB/                          # GB / GBC oyunları
│   └── Tetris.gb
├── _macro/
│   ├── ysmenu.dat               # kartın orijinal R4.dat'ı (YSMenu çekirdeği)
│   ├── labels/                  # kartuş etiketleri (.lbl)
│   ├── cards/                   # net kartuş yüzleri (.crd)
│   ├── scenes/                  # animasyonlu 3D karakterler (.scn)
│   └── hero/                    # üst ekran arka planları (.bg2, .bgb)
└── _nds/
    ├── GBARunner2_arm7dldi_ds.nds
    └── TWiLightMenu/
        ├── main.srldr           # BU MENÜ (dualDS.nds)
        └── emulators/gameyob.nds
```

Kurallar:
- **Sıralama dosya adına göredir.** Numaralı adlar (`0001 - …`) düzeni sağlar. Aynı seriden oyunları yan yana numarala
  (ör. tüm Pokémon'lar 0002–0006).
- **Görünen ad:** NDS'de oyunun kendi başlığından (ROM banner'ı), GBA/GB'de dosya adından gelir. Dosya adındaki baştaki
  numara ve tireler atılır.
- **Etiket eşleşmesi:**
  - NDS etiketi dosya adının kendisiyle eşleşir: `0011 - Mario Kart DS.nds` → `0011 - Mario Kart DS.lbl`.
  - GBA/GB etiketi temizlenmiş adla eşleşir: `0001- Pokemon Fire Red Version.gba` → `Pokemon Fire Red Version.lbl`.
- **Oyun dosyasını yeniden adlandırınca** aynı adlı `.sav`, `.lbl` ve `.bgb` dosyalarını da adlandır. Ayrıca
  `tools/nds_codes.json`'u ve `YSMenu.ini`'deki `AUTO_BOOT`'u (aynı uzunlukta kalacak şekilde) güncelle.

## Oyun ekleme ve resimler

### NDS oyunu

1. ROM'u `01 - Games/` klasörüne numaralı adla koy.
2. Oyun kodunu bul. ROM başlığında `0x0C` konumundaki 4 harf (ör. `AMCE`). Yapay zekâ bunu yalnızca ilk 16 baytı okuyarak
   yapar.
3. `tools/nds_codes.json` dosyasına ekle: `"0011 - Mario Kart DS.nds": "AMCE"`.
4. Resimleri indir (GameTDB):
   - **Gerçek kart fotoğrafı:** `https://art.gametdb.com/ds/cart/US/<KOD>.png` → `tools/carts/<KOD>.png`
   - **Kapak:** `https://art.gametdb.com/ds/coverM/US/<KOD>.jpg` → `tools/covers/<KOD>.jpg`
   - `US` yoksa `EN`, `EU` dene. Kodun son harfi bölgedir: `E` ABD, `P` Avrupa, `J` Japonya.
5. `python tools/nds_labels.py . "F:/01 - Games"` ve `python tools/hero.py ...` çalıştır.

Nasıl seçilir:
- `tools/carts/<KOD>.png` **varsa** etiket gerçek kart fotoğrafından kesilir. Bu en iyi sonuçtur.
- **Yoksa** etiket aynı düzenle üretilir: üst beyaz bant ve logo, kapak resmi, ESRB / Nintendo / mühür, `NTR-KOD-USA`.
- Logosu kapağın altında olan oyunlarda (logo ESRB/mührün altında kalıyorsa) kodu `nds_labels.py` içindeki `FIT` ve
  `BOTTOM` kümelerine ekle. Resim küçültülüp yukarı alınır, yanlar bulanık arka planla dolar.
- Önizleme için `python tools/preview_all.py .` → `tools/_all.png`. Kullanıcıya bunu göster.

### Oyuna 3D karakter

Hazır olanları [scenes/](scenes/README.md) klasöründen kopyalayın veya ücretsiz bir model ekleyin:
[docs/ADD_3D_MODELS.tr.md](docs/ADD_3D_MODELS.tr.md). Kısası: `python tools/add_model.py add model.glb --name yoshi --code AYW --theme hills`.

### GBA / GB oyunu

Etiketler kartuş **fotoğraflarından** yapılır. `tools/make_assets.py` içindeki `PHOTO` sözlüğüne bir satır ekle:

```python
"mario kart super circuit": ("photos/8.png", ("compose", 60, 30, 408, 138, 1.04, 175, 135, 345, 200), [...]),
"tetris": ("tetris_cart_photo.png", ("crop", 72, 122, 268, 306), []),
```

- **Anahtar:** Oyunun temizlenmiş adının başı, küçük harf.
- **Kırpma modları:**
  - `crop`: doğrudan kırpar.
  - `fit`: resmin tamamını sığdırır.
  - `focus`: bir odak kutusunun çevresinden alır.
  - `compose`: logoyu temiz bir zemin üzerine yerleştirir.
- **Silme listesi:** ESRB, mühür gibi küçük artıkları çevredeki renkle örter.
- **Fotoğraf yoksa** `ART` sözlüğüne renk ve başlık verilerek çizim etiket üretilir.
- Sonra `python tools/make_assets.py . "F:/GBA/gba;F:/GB"` ve `hero.py` çalıştır, menüyü yeniden derle (GBA/GB kabukları
  `assets.c` içinde).

Kullanıcı kendi kartuşunun fotoğrafını çekebilir: düz, iyi ışıkta, etiket tam görünecek şekilde. Yapay zekâ kırpma
koordinatlarını fotoğrafa bakarak ayarlar ve önizlemeyi gösterir.

## Menü dilini değiştirme

Metinler kodun içinde:
- `source/_ui_dual.txt`: bölüm adları (`tabLong`), ipuçları, uyarılar, "Kayıt var", gün/ay adları (`gun[]`, `ay[]`).
- `source/_part3.txt`: açılış ve hata ekranları.

`grep` ile Türkçe karakter içeren dizgileri bul (`çğıöşü`); çeviri listesini kullanıcıya onaylat.

Yazı tipi yalnızca `tools/make_assets.py` içindeki `CHARS` listesindeki karakterleri içerir:

```python
CHARS = [chr(c) for c in range(32, 127)] + list("ÇĞİÖŞÜçğıöşü•éÉèêëáàâäíìîïóòôúùûñ™®©")
```

- Yeni dilin özel harflerini (ör. `ßäöü`, `ąęłńśźż`, `ãõç`) buraya ekle ve `make_assets.py`'yi yeniden çalıştır.
- Japonca/Çince gibi büyük karakter setleri bu bitmap yazı tipi yöntemine sığmaz. Kullanıcıya söyle.
- Bitmap yazı tipi Windows'taki Segoe UI'dan üretilir (`C:/Windows/Fonts`). Linux/macOS'ta açık bir yazı tipiyle
  (ör. Noto Sans) değiştir.

## Derleme ortamı

Bütün programlar, indirme adresleri ve adım adım kurulum: **[docs/TEST_TOOLS.tr.md](docs/TEST_TOOLS.tr.md)**.
Bu bilgisayarda ne eksik: `python tools/test/check_tools.py`.

- **BlocksDS** (Windows'ta WSL/Ubuntu içinde): `/opt/blocksds/core`, araç zinciri `/opt/wonderful`.
- **Python 3.10+** ve `python -m pip install -r requirements.txt`. Menünün kendisi yalnız Pillow ve NumPy ister; diğer paketler 3D
  araçları içindir.
- `build.sh`:
  - Kullanım: `build.sh [ad]` (varsayılan ad `dualDS`).
  - Projeyi kendine ait geçici bir klasöre kopyalar.
  - `bootloader/` (nds-bootloader, GPL) derler ve `load.bin`'i C dizisine çevirir.
  - `arm7/` ve ana programı derler.
  - `dualDS.nds`'i proje köküne koyar.
- `source/main.c` elle düzenlenmez. `tools/assemble_dual.py` onu `source/_*.txt` parçalarından üretir ve `models/custom/` içindeki
  karakterleri ekler.
- `source/assets.c/.h` da üretilen dosyalardır (`make_assets.py`).

## melonDS ile test

Oyun ve SD kart gerekmez. Ayrıntılı anlatım: [docs/TEST_TOOLS.tr.md](docs/TEST_TOOLS.tr.md).

```
python tools/test/make_test_card.py       # sahte oyunlu, sahte SD kart
python tools/test/run_menu.py             # melonDS'i açar, resimleri test_shots/ içine koyar
python tools/test/run_menu.py --keep      # aynısı, ama melonDS açık kalır; tıklayıp gezebilirsiniz
python tools/test/make_bench.py 0         # menünün kare sürelerini ölçen kopyası
```

- Henüz kartuş resmi yoksa `tools/test/placeholder_art.py` sade kartuşlar çizer. Gerçek kart için kendi resimlerinizi kullanın.
- Oyun başlatmak kartın kendi yazılımını ister; bu yüzden yalnız gerçek cihazda denenebilir.

## Kontroller

| Tuş / dokunma | İşlev |
|---|---|
| ◀ ▶ (veya parmakla kaydırma) | Oyun seç |
| A / ortadaki karta dokun | Oyunu başlat |
| L / R / üstteki sekmeler | NDS – GBA – GB bölümü |
| START | YSMenu'yü aç (kartın kendi menüsü) |
| SELECT | Parlaklık paneli (◀ ▶ veya dokunarak değişir; SELECT / A / B kapatır) |

## Sorun giderme ve öğrendiklerimiz

- **`fat:/_nds/TWiLightMenu/main.srldr not found`:** Dosya kayıp ya da klasör kaydı bozuk.
  1. `raw_backup.py` ile yedek al.
  2. `verify_card.py` ile incele.
  - Bu projede bozuk bir okuyucu, klasörün dizin kümesine ve FAT'ın iki sektörüne USB paketi ("USBS…") yazmıştı.
  - Çözüm: ezilen FAT sektörleri bitişik dosya zincirlerinden yeniden hesaplandı, dizin boş bir dizin olarak yeniden
    yazıldı, dosyalar tekrar kopyalandı, iki FAT kopyası eşitlendi, sahipsiz kümeler boşaltıldı.
  - Hepsi önce yedeğin kopyasında denendi, sonra karta uygulandı.
- **Okuyucu büyük okumalarda hata veriyor (errno 22):** 64 KB parçalarla oku, hata olunca bekle ve aygıtı yeniden aç
  (`raw_backup.py` bunu yapar).
- **Windows "Warning / Dirty" diyor:** Açılış sektöründeki `0x41` baytının kirli bayrağı. Kart doğrulandıktan sonra
  temizlenebilir. Rastgele chkdsk çalıştırma.
- **Menü takılıyor / kasıyor:** Kare süresini `tools/test/make_bench.py` ile ölç. Sık nedenler:
  - üst ekranın tek karede çizilmesi;
  - piksel başına yavaş renk karıştırma;
  - açılışta çok dosya okuma.
- **Etiketler bazı oyunlarda boş:** VRAM dolmuş olabilir. Etiket sayısını ve `MAX_LABELS`'ı kontrol et.
- **Yeni oyunun etiketi yok:** `nds_codes.json`'a eklendi mi? Etiket adı oyun dosyasının adıyla birebir aynı mı?

## Kaynak dosyalar

| Dosya | İçerik |
|---|---|
| `source/_part1.txt` | Ayarlar, renkler, `Game` yapısı |
| `source/_io_dual.txt` | Kart okuma: oyun tarama, NDS başlığı, etiket ve arka plan yükleme |
| `source/_part3.txt` | 3B kartuş çizimi, zemin/yansıma, açılış animasyonu |
| `source/_boss.txt`, `source/_gira.txt` | Pokémon Platinum için özel 3B sahne: Giratina gölgesinden yükselir. Model: [Giratina](https://sketchfab.com/3d-models/giratina-9cb181a7b6ff4c9cb94e5757315f2806), [nguyenlouis32](https://sketchfab.com/nguyenlouis32), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (sadeleştirildi, dokusu yeniden işlendi; dosyanın kendi iskeleti kullanılır; animasyonu olmadığı için hareketler `tools/golge.py` içinde yazıldı). |
| `tools/glbclip.py` (`dense`) | Donkey Kong sahnesi. Model: [Donkey Kong](https://sketchfab.com/3d-models/donkey-kong-6c5b343d60cd47e1b3075c58793f01de), [Maneo](https://sketchfab.com/Majroeo), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (2 milyon üçgenden yaklaşık 1.750'ye indirildi, dokusu yeniden işlendi; dosyada iskelet olmadığı için iskeleti ve goril hareketleri `tools/goril.py` ile yapıldı). |
| `source/_hooh.txt`, `tools/hooh.py` | Pokémon HeartGold için özel 3B sahne; `source/hooh.h` dosyasını üretir (model bu projede kodla yapıldı). `tools/mesh.py` iki modelin ortak araçlarını içerir |
| `source/_glb.txt`, `tools/glb2nds.py` | Hazır bir GLB modelini Pokémon Black'in yanında gösterir. Betik modeli sadeleştirir, renklerini `source/reshiram.h` dosyasına işler ve dosyanın kendi iskelet ağırlıklarını korur; kanat, baş, çene ve kuyruk hareketi bunlarla yapılır. Model: [Reshiram](https://sketchfab.com/3d-models/reshiram-d4736ce401024480a600d878907e5755) - [nguyenlouis32](https://sketchfab.com/nguyenlouis32), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/); DS için sadeleştirildi |
| `source/_pika.txt`, `tools/glb2nds.py` (skin), `tools/gltfanim.py`, `tools/pikachu_anim.py` | Hazır bir GLB modelini Pokémon Mystery Dungeon'un yanında gösterir. `skin` kipinde betik dosyanın kendi iskeletini ve 'Idle' ile 'Jump' animasyonlarını (kemik matrisleri, saniyede 30) taşır, dokulu yüzü renkli üçgenlere çevirir ve ışığı işler; baş hareketini menü baş kemiğine ekler. Model: [Pikachu](https://sketchfab.com/3d-models/pikachu-37c740f674cd4719a1d1d2970bbe8c30) - [Raghav Gupta](https://sketchfab.com/raghav-wd), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/); DS için sadeleştirildi |
| `source/_link.txt`, `source/_st.txt`, `tools/zelda.py` | Öteki karakterlerle aynı motoru kullanan Zelda sahneleri. Phantom Hourglass: Link sahilde koşar, takla atar, kartuşa bakar, kılıç savurur. Spirit Tracks: makinist Link Ruh Treni'yle gelir, fren yapar, el sallar; dokununca düdük çalar ve top vagonu ateş eder. **Spirit Tracks modelleri depoda yoktur** (lisansları izin vermiyor), bkz. [models/CREDITS.md](models/CREDITS.md). |
| `tools/glbclip.py` | Pokémon Black 2'nin Black'ten ayrı, kendi sahnesi vardır: kutup ışığı, buz dağları ve kar altında Black Kyurem; dokununca kükrer, yerden buzlar fışkırır. Ağ, doku ve animasyonlar model dosyasının kendisindendir; DS için 20 kemiğe indirilir. Model: [Black Kyurem](https://sketchfab.com/3d-models/black-kyurem-1d41e1a1d3e24b3b8789e659f994c237), [Mariokart07](https://sketchfab.com/Mariokart07), [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) (sadeleştirildi, dokusu yeniden işlendi). Karakter Nintendo / Game Freak'e aittir. |
| `source/_ch.txt`, `tools/cast.py`, `tools/castsrc.py`, `tools/charrig.py`, `tools/chartex.py` | Karakter sahneleri. Modeller gerçek dokularını korur (ortam gölgesiyle 256x128, 256 renkli tek dokuya aktarılır); iskelet ve ışık 3B donanımda çalışır (matris yığını, üçgen şeritleri, DMA), kenar yumuşatma ve dış çizgi de donanımdandır. `python tools/cast.py all` her sahne için bir `sdroot/_macro/scenes/<ad>.scn` yazar; menü bunu oyun seçilince karttan okur. Gereken paketler `requirements.txt` içinde, kaynak modeller `models/` klasöründedir. |
| `tools/add_model.py`, `tools/glbany.py` | Ücretsiz bir GLB modelini animasyonlu karakter olarak ekler: animasyonlarını bulur, eksik olanı yazar, iskeleti yoksa ekler. Kılavuz: [docs/ADD_3D_MODELS.tr.md](docs/ADD_3D_MODELS.tr.md) |
| `tools/test/` | Test araçları: eksik programlar, test kartı, emülatör resimleri, hız. Kılavuz: [docs/TEST_TOOLS.tr.md](docs/TEST_TOOLS.tr.md) |
| `models/`, `scenes/` | Kaynak modeller ve bitmiş sahneler. Yapan kişiler ve lisanslar: [models/CREDITS.md](models/CREDITS.md) |
| `source/_ui_dual.txt` | Üst ekran vitrini, menü döngüsü, oyun başlatma, `main()` |
| `tools/make_assets.py` | Yazı tipleri, logo, kartuş kabukları, GBA/GB etiketleri |
| `tools/nds_labels.py` | NDS kart etiketleri (gerçek kart fotoğrafı veya kapaktan) |
| `tools/card_faces.py` | Net kartuş yüzleri ve üst ekran arka planları |
| `tools/hero.py` | Eski üst ekran arka planları (yedek) |
| `tools/assemble_dual.py` | Parçaları `main.c`'de birleştirir |
| `tools/preview_all.py` | Tüm NDS kartlarının önizleme tablosu |
| `tools/sd/raw_backup.py` | SD kartın ham yedeği (salt okunur) |
| `tools/sd/verify_card.py` | Karttan ham okuyarak doğrulama |
| `bootloader/`, `arm7/` | NDS dosyası başlatıcı (nds-bootloader) ve ARM7 kodu |

## Katkıda bulunma

Katkılara açığız: hata bildirimleri, gerçek cihaz sonuçları, yeni 3D karakterler, çeviriler ve kod.
[CONTRIBUTING.tr.md](CONTRIBUTING.tr.md) dosyasını oku, [Discussions](../../discussions)'da sor ya da
[`good first issue`](../../issues?q=is%3Aopen+label%3A%22good+first+issue%22) etiketli bir iş seç.

## Teşekkür ve lisanslar

- [BlocksDS](https://github.com/blocksds/sdk): NDS geliştirme ortamı.
- [TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu): Autoboot dosyaları, GameYob paketi, nds-bootloader.
- [GBARunner2](https://github.com/Gericom/GBARunner2): DS'te GBA oyunları.
- GameYob: GB/GBC emülatörü.
- YSMenu: kartın çekirdeği. Bu depoda **yer almaz**, kullanıcının kendi kartından gelir.
- [GameTDB](https://www.gametdb.com): kapak ve kart görselleri. Görseller kullanıcı tarafından indirilir, bu depoda
  yer almaz.
- **3D modeller:** Sketchfab'daki kişiler yaptı, CC BY 4.0 ile paylaştı. Hepsinin adı, bağlantısı ve yapılan değişiklikler
  [models/CREDITS.md](models/CREDITS.md) dosyasındadır. Karakterler kendi sahiplerine aittir.
- [melonDS](https://melonds.kuribo64.net/): testte kullanılan emülatör (depoda yok).
- `bootloader/` ve `COPYING`: GNU GPL v2.

Nintendo, Nintendo DS, Game Boy ve oyun adları sahiplerinin ticari markalarıdır. Bu proje Nintendo ile bağlantılı
değildir. Sadece yasal olarak sahip olduğunuz oyunların yedekleriyle kullanın.
