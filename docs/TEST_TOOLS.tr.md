# Derleme ve test için gereken programlar

**[English](TEST_TOOLS.md) | Türkçe**

Buradaki her şey ücretsizdir. Kurulumu yapay zekâ yardımcınıza (Codex, Claude Code, Gemini CLI, Cursor...) yaptırabilirsiniz: klasörü
açıp *"AGENTS.md dosyasını oku ve 0. adımı yap"* deyin. Kendiniz yapmak isterseniz bu sayfayı izleyin.

## Hepsi bir arada

| Program | Ne işe yarar | Gerekli mi? | Resmî indirme adresi |
|---|---|---|---|
| **Python 3.10+** | `tools/` klasöründeki bütün araçları çalıştırır | evet | <https://www.python.org/downloads/> |
| **Python paketleri** | 3D modeli okur, küçültür, boyar | evet | aşağıdaki tek komutla kurulur |
| **WSL + Ubuntu** | Windows içinde küçük bir Linux; derleyici orada çalışır | yalnız Windows'ta | <https://learn.microsoft.com/windows/wsl/install> |
| **BlocksDS** | kaynak kodu `dualDS.nds` dosyasına çevirir | evet | <https://blocksds.skylyrac.net/docs/setup/> |
| **melonDS** | Nintendo DS emülatörü: menüyü bilgisayarda gösterir | test için evet | <https://melonds.kuribo64.net/downloads.php> |
| **Git** | projeyi indirir ve günceller | işe yarar | <https://git-scm.com/downloads> |
| **Blender** | `.fbx` / `.blend` açar, bozuk modeli onarır | bazen | <https://www.blender.org/download/> |

Test için **oyun, BIOS dosyası, R4 kartı veya SD kart gerekmez.**

> Yalnız yukarıdaki adreslerden indirin. "Program indirme" siteleri çoğu zaman yanında istenmeyen şeyler de kurar.

Bilgisayarınızda ne eksik?

```
python tools/test/check_tools.py
```

Hiçbir şeyi değiştirmez, yalnızca `OK` (var) veya `MISSING` (eksik) yazar.

---

## 1. Python

- **Windows:** <https://www.python.org/downloads/> adresinden kurucuyu indirin. İlk sayfada **"Add python.exe to PATH"** kutusunu işaretleyin, sonra *Install Now*.
- **Linux:** `sudo apt install python3 python3-pip python3-venv`
- **macOS:** aynı sayfadaki kurucu.

Sonra proje klasöründe:

```
python -m pip install -r requirements.txt
```

Yeni Linux ve macOS sürümlerinde pip "externally managed environment" deyip kurmayabilir. O zaman projeye özel ortam açın:

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Bir paket kurulmuyorsa Python sürümünüz çok yeni olabilir. Proje 3.13 ile denendi.

## 2. WSL (yalnız Windows)

1. Başlat düğmesine sağ tıklayın → **Terminal (Yönetici)**.
2. Yazın: `wsl --install -d Ubuntu`
3. Bilgisayarı yeniden başlatın. Ubuntu açılıp kullanıcı adı ve parola ister. İkisini de siz seçin ve unutmayın.

## 3. BlocksDS (derleyici)

Windows'ta bunu **Ubuntu penceresinin içinde**, Linux'ta normal terminalde yapın.

1. <https://wonderful.asie.pl/wiki/doku.php?id=getting_started> sayfasının *Linux* bölümünden **Installer script** dosyasını (`wf-installer.sh`) indirin.
   Windows'taki İndirilenler klasörü Ubuntu'da `/mnt/c/Users/<adınız>/Downloads` konumundadır.
2. Dosyanın bulunduğu klasörde çalıştırın, sorularını yanıtlayın (klasör `/opt/wonderful` kalsın):
   ```
   chmod +x wf-installer.sh && ./wf-installer.sh
   ```
3. DS derleyicisini kurun:
   ```
   export PATH=/opt/wonderful/bin:$PATH
   wf-pacman -Syu wf-tools
   wf-config repo enable blocksds
   wf-pacman -Syu
   wf-pacman -S blocksds-toolchain
   sudo apt install make
   ```
4. Derleme, BlocksDS'i `/opt/blocksds/core` konumunda arar. Bu klasör yoksa:
   ```
   sudo mkdir -p /opt/blocksds
   sudo ln -s /opt/wonderful/thirdparty/blocksds/core /opt/blocksds/core
   ```

Resmî sayfada farklı bir şey yazıyorsa doğrusu odur: <https://blocksds.skylyrac.net/docs/setup/linux/>.
macOS'ta aynı sayfaların *macOS* bölümünü izleyin (biz denemedik).

## 4. melonDS (emülatör)

1. <https://melonds.kuribo64.net/downloads.php> sayfasını açın.
2. Sisteminize uygun dosyayı alın: *Windows x64*, *Linux AppImage x64* veya *macOS Universal*.
3. Bu projenin içinde `test_tools` adında bir klasör açıp oraya çıkarın (Linux'ta AppImage'a `chmod +x` verin).
   macOS'ta melonDS'i *Uygulamalar* klasörüne taşıyın.
4. Ayar yapmanız gerekmez. `tools/test/run_menu.py` kendi ayarını kendisi hazırlar, sizinkilere dokunmaz.

melonDS başka yerde zaten varsa araçlara söyleyin: PowerShell'de `$env:MELONDS = "D:\melonDS\melonDS.exe"`, Linux'ta `export MELONDS=/yol/melonDS`.

## 5. Blender (yalnız gerekirse)

Model `.fbx`, `.blend`, `.max` veya sıkıştırılmış `.glb` ise gerekir: dosyayı açın, **File → Export → glTF 2.0 (.glb)** deyin; *Animation* ve *Skinning* işaretli, *Compression* kapalı olsun.

---

## İlk test (yaklaşık 5 dakika, oyun gerekmez)

Proje klasöründe:

```
python tools/test/placeholder_art.py      # çizilmiş sade kartuşlar; henüz fotoğraf gerekmez
python tools/make_assets.py .             # yazı tipleri, logo, kartuş gövdeleri
python tools/assemble_dual.py             # kaynak parçalarını birleştirir
wsl bash ./build.sh                       # dualDS.nds dosyasını üretir   (Linux/macOS: bash ./build.sh)
python tools/test/make_test_card.py       # sahte oyunlu, sahte SD kart
python tools/test/run_menu.py             # melonDS'i açar, resim çeker
```

Resimler `test_shots/` klasöründedir. Şuna benzemeli (renkli kareler sahte oyunlardır):

![melonDS'te test kartı](img/test_card.png)

`make_assets.py`, `C:/Windows/Fonts` içindeki Windows yazı tiplerini kullanır. Linux/macOS'ta dosyanın başındaki `FD` değerini benzer yazı tiplerinin klasörüne çevirin ve yazı tipi adlarını değiştirin (örneğin Noto Sans).

### Test araçları ne yapar?

| Araç | Ne yapar |
|---|---|
| `tools/test/check_tools.py` | eksik programları listeler |
| `tools/test/placeholder_art.py` | sade kartuş çizer; kendi resimlerinizin üzerine asla yazmaz |
| `tools/test/make_test_card.py` | `test_card/` klasörünü yapar. Her sahte "oyunda" yalnızca kod, ad ve simge vardır. `make_test_card.py AYW` yalnız o oyunu gösterir |
| `tools/test/run_menu.py` | menüyü başlatır, resim çeker. `--times 9,10,11` saniyeleri seçer, `--keep` melonDS'i açık bırakır (tıklayıp gezebilirsiniz) |
| `tools/test/make_bench.py` | içinde kronometre olan bir kopya hazırlar |

### Hız ölçümü

```
python tools/test/make_bench.py 0                                 # 0-7 arası oyunlar; 8-15 için 8, 16-23 için 16
wsl bash ./bench_build/build.sh bench
copy bench_build\bench.nds .                                      # Linux/macOS: cp bench_build/bench.nds .
python tools/test/run_menu.py --rom bench.nds --fast --times 20,40
```

Her oyun için bir satır çıkar, örneğin `1: 1100/3044 k0 62-104 h2490`:

| Parça | Anlamı | İyi değer |
|---|---|---|
| `1` | oyunun listedeki sırası | |
| `1100/3044` | karedeki çokgen / köşe sayısı | 2048 / 6144 altında |
| `k0` | kaçan kare | **0 olmalı** |
| `62-104` | ortalama ve en yavaş kare, milisaniyenin onda biri (6,2 ve 10,4 ms) | en yavaş 160 altında |
| `h2490` | boş bellek (KB) | 300 üstünde |

Test kartında neredeyse hiç resim yoktur; bu yüzden boş bellek, oyun dolu gerçek karttakinden çok daha fazla görünür.

## Emülatörün söyleyemeyeceği şeyler

- melonDS gerçek DS'e yakındır ama gerçek cihaz biraz daha yavaş olabilir. Sınırların belirgin altında kalın.
- Sahte oyunlar açılmaz; gerçek oyunların açılması da R4 kartınıza bağlıdır. **Bunu yalnız gerçek cihaz gösterir.**

## Sık karşılaşılan sorunlar

| Sorun | Çözüm |
|---|---|
| `python` bulunamadı | Python'u "Add to PATH" işaretli olarak yeniden kurun, yeni terminal açın; Linux/macOS'ta `python3` yazın |
| `ROM was not loaded` | araç kendisi üç kez dener; olmazsa yeniden çalıştırın |
| melonDS'te yalnız beyaz veya siyah ekran | bekleyin, menü yaklaşık 4 saniyede açılır. Daha geç resim çekin: `--times 10,14` |
| Karakter yok, yalnız arka plan var | `.scn` dosyası kartta değil ya da adı `scene.json` içindeki `name` ile aynı değil |
| `/opt/blocksds/core/... No such file` | yukarıdaki 3.4 adımı |
| `$'\r': command not found` | dosya Windows satır sonlarına çevrilmiş: `git config core.autocrlf input` deyip projeyi yeniden indirin |
| derlemede `assets.h` yok hatası | önce `placeholder_art.py` ve `make_assets.py` çalıştırın |
