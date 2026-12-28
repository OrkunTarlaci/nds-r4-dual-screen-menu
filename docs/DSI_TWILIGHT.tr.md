# Nintendo DSi - TWiLight Menu++ (DSi alacakaranlık)

**[English](DSI_TWILIGHT.md) | Türkçe**

Bu sürüm DSi'de **flash kart olmadan** çalışır. Konsol, kendi SD kart yuvasından
[TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu) ile açılır; TWiLight'ın "R4" temasının yerine bizim iki ekranlı 3D
menümüz gelir. TWiLight kurulu kalır ve oyunları yine o başlatır. Kayıtlar ve oyun ayarları yerinde durur.

## Durum

| | Sonuç |
|---|---|
| Gerçek DSi'de menü, 3D kartuşlar ve karakterler | çalışıyor |
| Gerçek DSi'de DS oyunu açma | çalışıyor |
| GBA (GBARunner2) ve GB/GBC (GameYob) | desteği var. GameYob melonDS'te denendi; **GBA açma henüz doğrulanmadı** |
| 3DS ve flash karttaki TWiLight | kodu var, **konsolda denenmedi** |

TWiLight Menu++ v27.7.1 ile yapıldı ve denendi.

## Gerekenler

- TWiLight Menu++'ı **Unlaunch** ile açabilen bir DSi. Sizinki henüz böyle değilse önce <https://dsi.cfw.guide/> rehberini uygulayın.
- O rehberde alınan NAND yedeği. Dosyanın **0 bayt olmadığına** bakın. Bu menü NAND'a dokunmaz ama o yedek yine de lazım.
- Derleme programları: [TEST_TOOLS.tr.md](TEST_TOOLS.tr.md).
- Kendi oyun yedekleriniz. Burada oyun veya kapak resmi yoktur.

## SD karttaki klasörler

```
SD:/
├── BOOT.NDS                       # TWiLight Menu++ (dokunmayın)
├── roms/NDS/                      # DS oyunları, kayıtlar roms/NDS/saves/ içinde
├── roms/GBA/                      # GBA oyunları
├── roms/GB/  roms/GBC/            # Game Boy oyunları
├── _macro/                        # bu menünün resimleri
│   ├── labels/  cards/  hero/
│   └── scenes/                    # animasyonlu 3D karakterler
└── _nds/TWiLightMenu/
    ├── r4menu.srldr               # BU MENÜ
    └── settings.ini               # THEME = 2
```

Klasör adları `source/_part1.txt` başında, `#ifdef TWILIGHT` altındadır. Alt klasörler aranmaz.

## Kurulum

Örneklerde SD kart `E:` sürücüsüdür.

1. `_nds/TWiLightMenu/r4menu.srldr`, `_nds/TWiLightMenu/settings.ini` dosyalarını ve kayıtlarınızı bilgisayara yedekleyin.
2. Resimleri hazırlayın. Gereken iki şablon resim [README](../README.tr.md) içinde anlatılıyor; ilk deneme için
   `python tools/test/placeholder_art.py` sade resimler çizer.
   ```
   python tools/make_assets.py . "E:/roms/GBA;E:/roms/GB"
   python tools/nds_labels.py . "E:/roms/NDS"
   python tools/card_faces.py . "E:/roms/NDS" "E:/roms/GBA;E:/roms/GB"
   ```
3. Derleyin:
   ```
   python tools/assemble_dual.py
   wsl bash ./build.sh dualDSi "-DTWILIGHT"      (Linux/macOS: "wsl" olmadan)
   ```
4. Karta kopyalayın:
   - `dualDSi.nds` → `E:/_nds/TWiLightMenu/r4menu.srldr`
   - `sdroot/_macro/*` → `E:/_macro/`
   - `scenes/*.scn` → `E:/_macro/scenes/`
5. `E:/_nds/TWiLightMenu/settings.ini` içindeki `THEME = ...` satırını `THEME = 2` yapın. Dosyada başka hiçbir şeyi değiştirmeyin.
   R4 temasını TWiLight ayarlarından da seçebilirsiniz.
6. Dosyaları geri okuyup karşılaştırın ve kartı güvenle çıkarın.

TWiLight'ı güncellerseniz `r4menu.srldr` dosyasını yeniden kopyalayın; güncelleme onun üstüne yazar.

## Kontroller

| Tuş / dokunma | İş |
|---|---|
| ◀ ▶ veya kaydırma | Oyun seç |
| A veya ortadaki kartuşa dokunma | Oyunu aç |
| L / R veya sekmeler | NDS, GBA, GB |
| SELECT | TWiLight ayarları |
| START | TWiLight'ın kendi DSi menüsü |

Oyun açılırken ekranlar kısa süre kararır. Konsol o anda yeniden başlar; TWiLight da aynı yöntemi kullanır.

## Eski görünüme dönme

TWiLight açılırken **SELECT** tuşunu basılı tutun. Ayarlar gelir; **Theme** satırından başka bir tema seçin. Menüyü tamamen
kaldırmak için yedeklediğiniz `r4menu.srldr` dosyasını geri koyun.

## Nasıl yapıldı

```
Unlaunch → BOOT.NDS → main.srldr (TWiLight) → THEME = 2 → r4menu.srldr = BU MENÜ
A'ya basınca → menü seçimi settings.ini dosyasına yazar
             → Unlaunch üzerinden sıcak yeniden başlatma, main.srldr açılır
             → TWiLight "son oynanan" oyunu nds-bootstrap ile başlatır
```

- TWiLight hangi menüyü açacağına `THEME` değeriyle karar verir. 2 ve 6 `r4menu.srldr` dosyasını açar; tek dosyayı değiştirmek yeter.
- **Seçim** `[SRLOADER]` bölümüne yazılır: `ROM_PATH`, `LAUNCH_TYPE`, `HOMEBREW_BOOTSTRAP`, `HOMEBREW_ARG`, `PREVIOUS_USED_DEVICE`,
  `SLOT1_LAUNCHED`. Diğer satırlar aynen kalır.

  | Ne | `LAUNCH_TYPE` | Not |
  |---|---|---|
  | DS oyunu | 1 | `HOMEBREW_BOOTSTRAP = 0` |
  | Ev yapımı `.nds`, TWiLight ayarları, TWiLight'ın DSi menüsü | 2 | doğrudan başlar |
  | DSi'de GBA | 1 | `HOMEBREW_BOOTSTRAP = 1`; oyun yolu GBARunner2 için `nds-bootstrap.ini` dosyasına yazılır |
  | Flash kartta GBA | 17 | |
  | GB / GBC | 5 | GameYob |
- **"Son oyunu başlat" isteği:** `0x02000000` adresinde 0. ve 3. bitler, `0x02000004` adresinde `RSET`.
- **Yeniden başlatma:** Unlaunch'ın `0x02000800` adresindeki `AutoLoadInfo` bloğu (UTF-16 yol, CRC16). Ardından ARM7 güç çipinin `0x70`
  ve `0x11` yazmaçlarına yazar.
- **Bellek:** TWiLight `0x02000000`-`0x02003FFF` arasında veri tutar; bu yüzden `build.sh` bu sürümü `0x02004000` adresine yerleştirir.
- **DSi'de SD karta erişmek için kesmeler açık olmalı.** Dosya işlerini `irqDisable()` öncesinde bitirin, yoksa konsol donar.
- Son seçilen oyun `/_macro/last.txt` dosyasında tutulur.

Kodlar: `source/_ui_dual.txt` (`TWILIGHT` diye arayın), `source/_io_dual.txt`, `arm7/source/main.c`.

## Test

melonDS, DS kipinde menüyü gösterir ve DLDI SD kart imajıyla TWiLight'a geçişi de dener. Unlaunch üzerinden yeniden başlatmayı ve
DSi'nin kendi SD yuvasını deneyemez; bunlar için gerçek konsol gerekir.

- `BOOT.NDS`, DS kipinde "There is no SD card inserted" der. Bu normaldir; doğrudan `dualDSi.nds` dosyasını açın.
- Test kartını yaklaşık 128 MB altında tutun. BlocksDS `mkfatimg` burada daha büyük klasörlerde çöktü.

## Yapay zekâ için

- [Güvenlik kurallarına](../README.tr.md) uy, karta yazmadan önce sor.
- Önce şunları sor: Bu DSi'de TWiLight bugün açılıyor mu? Hangi sürüm? NAND yedeği var mı, 0 bayttan büyük mü?
- Bu menü için NAND'a, `BOOT.NDS`'ye, ROM'lara ve kayıtlara asla yazma.
- `settings.ini` içinde yalnız `THEME` satırını değiştir, CRLF satır sonlarını koru. Windows'ta GNU `sed` hepsini değiştirebilir.
