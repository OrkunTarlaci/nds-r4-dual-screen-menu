# Kendi 3D karakterini ekle (animasyonlu)

**[English](ADD_3D_MODELS.md) | Türkçe**

Oyununun henüz 3D karakteri yok mu? **Ücretsiz bir 3D model** bul ve kullandığın **yapay zekâya** ver (OpenAI Codex, Claude Code,
Gemini CLI, Cursor, Copilot... dosya düzenleyip komut çalıştırabilen herhangi biri). O da karakteri menüye **hareketli** olarak koysun:
koşarak gelir, nefes alır, etrafına bakar, dokununca tepki verir.

![Bu projeden altı karakter](img/animations.gif)

**İçindekiler:** [Kısa yol](#kısa-yol-işi-yapay-zekâya-yaptır) · [Model bulma](#1-ücretsiz-model-bul) · [Kopyalanacak mesajlar](#2-kopyalayıp-kullanabileceğin-mesajlar) ·
[Nasıl çalışıyor](#3-arka-planda-ne-oluyor-üç-durum) · [Elle yapma](#4-elle-yapmak-istersen) · [scene.json](#5-bütün-ayarlar-scenejson) · [Hareket yazma](#6-hareket-yazma-movespy) ·
[Test](#7-emülatörde-test) · [SD kart](#8-sd-karta-kopyalama) · [Sorunlar](#9-bir-şey-yanlış-görünüyorsa) · [Sınırlar](#10-dsin-sınırları) · [Paylaşma](#11-karakterini-paylaşmak)

---

## Kısa yol: işi yapay zekâya yaptır

1. **Projeyi indir:** GitHub'daki yeşil **Code** düğmesi → *Download ZIP* → klasöre çıkar. (Veya `git clone`.)
2. **Klasörü yapay zekâ programında aç.**
   - *Codex:* bu klasörde başlat (uygulama, editör eklentisi veya terminalde `codex`). `AGENTS.md` dosyasını kendisi okur.
   - *Claude Code:* klasörü aç. `CLAUDE.md` dosyasını okur, o da aynı talimatlara yönlendirir.
   - *Gemini CLI:* klasörde `gemini` yaz. `GEMINI.md` dosyasını okur, o da aynı talimatlara yönlendirir.
   - *Cursor, Copilot, Windsurf ve diğerleri:* klasörü aç, ilk mesaja "Önce AGENTS.md dosyasını oku" diye başla.
   - Dosyalarına erişemeyen, yalnızca sohbet edilen bir internet sitesi bunu yapamaz, çünkü araçları çalıştıramaz.
3. **İlk mesaj, test programları:**
   > AGENTS.md dosyasını oku ve 0. adımı yap: hangi test programları eksik bak, nereden indirileceğini söyle, ben evet deyince kur. Sonra menünün emülatördeki resmini göster.
4. **Ücretsiz bir model bul** ([nereden?](#1-ücretsiz-model-bul)) ve **GLB** olarak indir.
5. **İkinci mesaj, karakterin:**
   > docs/ADD_3D_MODELS.tr.md dosyasını oku. C:\Users\ben\Downloads\yoshi.glb modelini "D:\01 - Games\Yoshi.nds" oyununa ekle. Animasyonlu olsun: dururken hareket etsin, koşarak gelsin, dokununca özel bir hareket yapsın, arada bir başka bir şey daha yapsın. Hareketler karaktere yakışsın. SD karta kopyalamadan önce bana göster.
6. **Önizlemeye bak**, istediğin değişikliği normal cümlelerle söyle: "daha büyük olsun", "kanat çırpsın", "kolları bozuk duruyor".
7. **Evet de**, SD karta yazsın.

> Her yapay zekâ aynı başarıyı göstermez. Zor kısmı (küçültme, boyama, iskelet, temel hareketler) buradaki araçlar yapar; yapay zekâya bakmak, seçmek ve iyileştirmek kalır.

---

## 1. Ücretsiz model bul

| Site | Bilmen gereken |
|---|---|
| [Sketchfab](https://sketchfab.com/search?features=downloadable&type=models) | en çok model burada. **Downloadable** süzgecini, hareketli model için **Animated** süzgecini aç. Ücretsiz hesap ister. **glb** olarak indir |
| [Quaternius](https://quaternius.com/) | sade, animasyonlu çok sayıda karakter, CC0 |
| [Kenney](https://kenney.nl/assets?q=3d) | sade oyun modelleri, CC0 |
| [Poly Pizza](https://poly.pizza/) | küçük, az üçgenli modeller, CC0 ve CC BY |
| [OpenGameArt](https://opengameart.org/) | karışık; her birinin lisansına bak |

**DS için en iyi model:**

- [x] **.glb** (en iyisi) veya **.gltf** biçiminde
- [x] kendi **iskeleti ve animasyonu** var ("rigged", "animated"): en az uğraşla en iyi hareket
- [x] üçgen sayısı az (500 ile 20.000 arası; fazlası da çalışır)
- [x] tek karakter; zemin, stant veya manzara yok
- [x] renkleri resim (doku) olarak duruyor; parlama ve cam efektleri kaybolur
- [x] iskeleti yoksa kolları gövdeden biraz ayrık

**Lisansa bak** (indirme sayfasında yazar):

| Lisans | Kendi kartına koymak | Yayımlamak |
|---|---|---|
| **CC0** / kamu malı | evet | evet |
| **CC BY** | evet | evet; yapan kişi, bağlantı, lisans ve değişiklikler yazılarak |
| **CC BY-SA** | evet | evet, aynı lisansla |
| **CC BY-NC** | evet | yalnız para kazanmadan |
| **CC BY-ND** | evet, kendin için | değiştirilmiş hâli **hayır**, yani hazır sahne de olmaz |
| "Standard", "Editorial" veya hiçbiri | yapana sor | **hayır** |

Tanınmış karakterlerde karakterin kendisi de sahibine aittir. Ücretsiz tut, kendine sakla veya hayran işi olduğunu açıkça yaz; asla satma.

---

## 2. Kopyalayıp kullanabileceğin mesajlar

BÜYÜK harfli yerleri değiştir. Hangi yapay zekâyı kullanırsan kullan aynı mesajlar geçerli.

**Modelin zaten animasyonu var**
> docs/ADD_3D_MODELS.tr.md dosyasını oku. YOL\MODEL.glb modelini YOL\OYUN.nds oyununa ekle, adı AD olsun. Dosyadaki bütün animasyonları listele. idle, run, act (en fazla 1,7 sn) ve act2 için en uygunlarını seç, seçimini söyle ve önizlemeyi göster.

**Modelin iskeleti var ama hareketi yok**
> docs/ADD_3D_MODELS.tr.md dosyasının 6. bölümünü oku. YOL\MODEL.glb modelini YOL\OYUN.nds oyununa ekle, adı AD olsun. Dosyada animasyon yok: kendi iskeletini kullan ve moves.py yaz; GERÇEK BİR HAYVAN/KARAKTER gibi hareket etsin. Dururken nefes alsın, etrafına baksın. Dokununca ÖZEL HAREKETİ ANLAT. Bana göstermeden önce preview.png dosyasına kendin bak ve en az iki kez iyileştir.

**Model düz bir heykel (iskelet yok)**
> docs/ADD_3D_MODELS.tr.md dosyasını oku. YOL\MODEL.glb modelini --body biped ile YOL\OYUN.nds oyununa ekle, adı AD olsun. joints.png dosyasına bak: kırmızı noktalar omuz, dirsek, el, kalça, diz ve ayaklarda olmalı. Oturana kadar scene.json içinde düzelt. Sonra moves.py içinde karaktere uygun hareketler yaz ve önizlemeyi göster.

**Yalnız oyunu biliyorum, model öner**
> OYUN ADI için animasyonlu bir karakter istiyorum. Lisansı değiştirmeye izin veren, ücretsiz indirilebilen üç model öner. Bağlantı, yapan kişi, lisans, üçgen sayısı ve animasyonu olup olmadığını yaz. Henüz hiçbir şey indirme.

**Çalışıyor ama beğenmedim**
> models/custom/AD içinde: yüzde 20 büyüt, daha yavaş ve ağır hareket etsin, dokununca ayağını yere vursun, arka plan jungle olsun. Önceki ve sonraki hâlini göster.

**Bitirme**
> Menüyü derle; AD karakterini melonDS'te test kartıyla ve hız testiyle dene (kaçan kare 0 olmalı). Sonra F: harfli SD kartıma hangi dosyaların gideceğini göster ve evet dememi bekle. Kopyaladıktan sonra dosyaları geri okuyup karşılaştır.

---

## 3. Arka planda ne oluyor: üç durum

`add_model.py` dosyanın içine bakar ve kendisi karar verir:

| Durum | Dosyada ne var | Araç ne yapar | Buradaki örnek |
|---|---|---|---|
| **A** | iskelet **ve** animasyon | dosyanın kendi animasyonunu oynatır; idle/run/act/act2'yi adlarından seçer, eksik olanı yazar | Black Kyurem |
| **B** | iskelet var, animasyon **yok** | iskeleti kullanır, hareketi yazar: nefes, bütün kemiklerden geçen dalga, zıplama, dönerek sıçrama, küçük bir dans | Giratina |
| **C** | iskelet **yok** | iskelet ekler: `spine` (bütün gövde: kalça, göğüs, baş) veya `--body biped` (kollu bacaklı 15 kemik, gerçek koşu adımları) | Donkey Kong, Woody |

Yani heykel bile olsa her model hareketlenir. `moves.py` ile hareketleri karaktere özel yaparsın.

Araç bu arada şunları da yapar:

- modeli 3 birim boya getirir, ayaklarını yere bastırır;
- çizgi film modellerindeki ters "kontur" katmanını çıkarır (yoksa renklerin üstünü örter);
- üçgenleri birkaç yöntemle azaltır, aslına en çok benzeyeni seçer;
- her şeyi yumuşak gölgelerle tek bir 256x128 resme yeniden boyar;
- iskeleti en çok 22 kemiğe indirir, sağ ve solu eşit tutar;
- karakteri yerinde tutar, ekrandan yürüyüp çıkmaz.

---

## 4. Elle yapmak istersen

Önce programları kur: [TEST_TOOLS.tr.md](TEST_TOOLS.tr.md). Bütün komutlar proje klasöründe çalışır.

### 1. adım: dosyanın içine bak

```
python tools/add_model.py info C:\Users\ben\Downloads\yoshi.glb
```

Ad, yapan kişi, lisans, üçgen sayısı, malzemeler, iskelet, animasyonlar ve hangi durum olduğu yazar.

### 2. adım: oyun kodunu bul

```
python tools/add_model.py code "D:\01 - Games\Yoshi.nds"
```

Her DS oyununun 4 harfli kodu vardır; ilk üçü oyunu, dördüncüsü bölgeyi gösterir. İlk üçünü kullan, bütün dillerde çalışsın. ROM yalnızca okunur.

### 3. adım: ekle

```
python tools/add_model.py add C:\Users\ben\Downloads\yoshi.glb --name yoshi --code AYW --theme hills
```

| Seçenek | Anlamı |
|---|---|
| `--name` | kısa ad: a-z, 0-9, `_` |
| `--code` | bir veya birkaç oyun kodu. O oyunun zaten karakteri varsa yerine seninki gelir |
| `--theme` | arka plan: `castle` `hills` `race` `village` `jungle` `stage` `dreamland` `dreamland_night` `sunset` `coast` `garden` `bedroom` `park` `candy` `kitchen` `ice` |
| `--enter` | nasıl gelsin: `run` (koşarak), `walk` (yürüyerek), `drive` (kayıp dönerek), `drop` (yukarıdan düşerek) |
| `--body biped` | kollu bacaklı, ama dosyasında iskelet olmayan karakter |
| `--turn 90` | model yana bakıyorsa bu kadar derece döndür |
| `--up z` / `--up -z` | model sırtüstü / yüzüstü yatıyorsa |
| `--idle` `--run` `--act` `--act2` | animasyonu kendin seç: adının bir parçası, ör. `--act roar` |
| `--skip` | çıkarılacak malzemeler, ör. `--skip lightning ground` |
| `--triangles 1500` | daha çok ayrıntı (normali 1300, en çok 1700) |
| `--scale 0.8` | daha büyük (normali 0.66) |
| `--replace` | aynı adla baştan başla |

### 4. adım: sonuca bak

`models/custom/yoshi/` klasöründe:

- `preview.gif`: dört hareket art arda;
- `preview.png`: aynısının resmi, her satır bir hareket;
- `joints.png`: gövdedeki eklem yerleri. `biped` için şöyle durmalı:

![Eklemler](img/joints_example.png)

Yanlış duran eklemin sayılarını `scene.json` içindeki `joints` bölümünde düzelt (x yana, y yukarı, z öne; yalnız sol taraf yazılır, sağ taraf aynalanır). Sonra:

```
python tools/add_model.py build yoshi
```

![Sonuç: koşan, zıplayan ve el sallayan bir heykel](img/added_model.gif)

---

## 5. Bütün ayarlar: scene.json

Her değişiklikten sonra: `python tools/add_model.py build AD`. `codes`, `theme`, `enter`, `scale` ve `face` değişirse `assemble_dual.py` çalıştırıp menüyü de yeniden derle.

| Satır | Anlamı |
|---|---|
| `name`, `file` | sahnenin adı, aynı klasördeki model dosyası |
| `codes` | oyun kodları, üçer harf: `["AYW"]` |
| `theme`, `enter` | arka plan, geliş biçimi |
| `scale`, `face` | menüdeki boyu; baktığı yön, derece (-28: biraz kartuşa doğru) |
| `body` | `auto`, `spine`, `biped` |
| `turn`, `up` | modeli döndür veya ayağa kaldır |
| `triangles` | ayrıntı, en çok 1700 |
| `clips` | dosyadaki animasyonlar: `{"idle": "Idle", "run": "Run", "act": "Roar", "act2": null}`. `null`: yerine yazılmış hareket |
| `bones` | kemikleri kendin seç, adlarının başıyla: `["Hips", "Spine", "Head", "Wing_L", "Wing_R"]` |
| `joints`, `radius` | biped: eklem yerleri; kol ve bacak kalınlığı, ör. `{"arm": 0.12, "leg": 0.16, "head": 0.6}` |
| `skip` | çıkarılacak malzemeler |
| `two_sided` | arkadan da görünmesi gereken malzemeler (pelerin, saç, ince kanat) |
| `keep_outline` | `true`: kontur katmanını çıkarma |
| `face_detail` | resimde başa ayrılan pay (normali 1.5) |
| `shading` | boyanan gölgenin gücü, 0 ile 1 arası (normali 0.45) |
| `crease` | bu açıdan keskin kenarlar keskin kalır (normali 60) |
| `lively` | kendiliğinden yazılan hareketlerin gücü (normali 1) |
| `credit` | yapan kişi, bağlantı, lisans |

---

## 6. Hareket yazma: moves.py

`scene.json` dosyasının yanına `moves.py` koy. Denenmiş, eksiksiz örnekler: [moves_dragon.py](examples/moves_dragon.py) (iskeletli) ve [moves_biped.py](examples/moves_biped.py) (kollu bacaklı).

Hareket bir fonksiyondur: saniye olarak `t` zamanını alır, bir **duruş** döndürür.

```python
from charrig import *

def nod(t, T=1.7):                       # başıyla onaylar
    rest = dict(root=(0, 0, 0), head=(0, 0, 0))
    down = dict(root=(0, -.1, 0), head=(25, 0, 0))
    return seq(t, [(0, rest), (.4, down, "out"), (.9, down), (T, rest, "io")])

CLIPS = {"act": (1.7, False, nod)}      # ad: (saniye, tekrar eder mi?, fonksiyon)
```

`CLIPS` içine yazmadığın hareket olduğu gibi kalır. A durumunda senin hareketin, dosyanın idle animasyonunun üstüne eklenir; `ON_IDLE = False` bunu kapatır.

**Her gövdede geçerli sözcükler**

| Sözcük | Anlamı |
|---|---|
| `root=(x, y, z)` | bütün gövdeyi taşır; karakterin boyu 3 birimdir |
| `yaw`, `flip`, `roll` | bütün gövdeyi döndürür: kendi çevresinde, öne, yana (derece; `yaw=360` tam tur) |
| `sq` | ezilme ve uzama: 0.8 basık, 1 normal, 1.15 uzamış |
| `kemik adı=(öne, çevre, yana)` | o kemiği derece olarak büker. Adları `build` yazar; baş her zaman `head` olur |

**`biped` için ek sözcükler**

| Sözcük | Anlamı |
|---|---|
| `aL`, `aR` | üst kol: (açı, yön). Açı 0 aşağı, 90 yatay, 180 yukarı. Yön 0 yana, 90 öne, -90 arkaya |
| `fL`, `fR` | ön kol, aynı biçimde |
| `hL`, `hR` | el (üç açı) |
| `pL`, `pR` | ayak: (x, y, z, parmak ucu yukarı, dışa dönük), durduğu yere göre. Diz kendisi bükülür |
| `hips`, `chest`, `head` | (öne, çevre, yana) |
| `air=1` | ayaklar gövdeyle birlikte yerden kalkar (zıplama) |

**Yardımcılar:** `seq` duruştan duruşa geçer (`"io"` yumuşak, `"in"` gitgide hızlı, `"out"` yavaşlayarak, `"back"` biraz fazla gidip döner, `"el"` yaylanır) · `osc(t, 2)` saniyede iki kez -1 ile 1 arasında salınır · `win(t, a, b)` a ile b arasında 1 olur, kenarları yumuşaktır · `add` ekler, `over` yerine koyar, `mix(a, b, k)` karıştırır.

**Hareketi canlı gösteren şeyler**

1. *Önce hazırlık:* zıplamadan önce çömelme, vurmadan önce geri çekilme.
2. *Farklı hızlar:* yavaş hazırlık, hızlı hareket, kısa bekleme, yumuşak dönüş.
3. *Peşinden gelme:* kuyruk, kulak ve kanat gövdeden biraz geç gelir (`osc(t, f, -.1)`, sonraki kemik `-.2`).
4. *Ağırlık:* goril alçak ve ağır iner, kuş neredeyse yere değmez.
5. *Tekrar eden hareket* tam dalga ister: 4 saniyede `osc(t, 1/4)`, `osc(t, 2/4)`, `osc(t, 3/4)`.
6. `act` ve `act2` durma duruşuyla başlar ve biter.
7. Hayvanın veya karakterin gerçek videolarına bak.

Projedeki büyük örnekler: `tools/golge.py` (Giratina), `tools/goril.py` (goril), `tools/cast.py` (diğerleri).

---

## 7. Emülatörde test

Oyun gerekmez: test kartında senin kodunla sahte bir oyun bulunur.

```
python tools/assemble_dual.py
wsl bash ./build.sh                          # Linux/macOS: bash ./build.sh
python tools/test/make_test_card.py AYW
python tools/test/run_menu.py --keep
```

Karakter yaklaşık 2 saniye sonra gelir. `act` için üstüne tıkla, `act2` için bekle. Sonra [hız testi](TEST_TOOLS.tr.md#hız-ölçümü): `k0` olmak zorunda.

İlk kez mi? Önce `placeholder_art.py` ve `make_assets.py` çalıştır: [TEST_TOOLS.tr.md](TEST_TOOLS.tr.md#i̇lk-test-yaklaşık-5-dakika-oyun-gerekmez).

## 8. SD karta kopyalama

> Önce kartı yedekle: [README, Önemli uyarılar](../README.tr.md#önemli-uyarılar).
> Çizilmiş sade kartuşlarla değil, kendi gerçek resimlerinle derle.

| Bilgisayardaki dosya | SD karttaki yeri |
|---|---|
| `sdroot/_macro/scenes/yoshi.scn` | `/_macro/scenes/yoshi.scn` |
| `dualDS.nds` | `/_nds/TWiLightMenu/main.srldr` (adı değişir!) |

İkisi de gerekir: hangi oyunun hangi karakteri alacağını menü programı bilir. Sonradan **yalnız** hareketi değiştirirsen `.scn` dosyasını kopyalamak yeter.

---

## 9. Bir şey yanlış görünüyorsa

| Gördüğün | Yapılacak |
|---|---|
| Sırtüstü veya yüzüstü yatıyor | `--up z` veya `--up -z` |
| Yanını veya sırtını gösteriyor | `--turn 90`, `-90` veya `180` |
| Çok küçük, ya da çevresinde kocaman bir şey var | zemini, standı, efektleri çıkar: `skip` |
| Arkadan bakınca parça eksik (pelerin, saç, kanat) | malzemeyi `two_sided` içine yaz |
| Her yer koyu veya lekeli | kontur katmanı: malzemesini `skip` içine yaz |
| Yüzü belirsiz | `face_detail` 2 ile 2.5 arası, `triangles` 1600 |
| Delik veya yırtık yüzey | `triangles` artır; ya da Blender'da *Merge by Distance*, *Recalculate Normals*, *Decimate* |
| Kollar yırtılıyor veya gövdeye yapışıyor | `joints` düzelt, `radius` küçült |
| Yanlış animasyon | kendin seç: `clips` veya `--act AD` |
| Tekrar ederken atlıyor | gerçekten tekrar eden animasyon seç ("Idle", "Walk_loop") |
| "This file is compressed" | Blender'da aç, sıkıştırmasız .glb olarak dışa aktar |
| `.fbx`, `.blend` | Blender'da aç, .glb olarak dışa aktar |
| Çok tüylü veya milyonlarca üçgenli | çalışır ama uzun sürer; Donkey Kong için kullanılan `tools/glbclip.py` içindeki `dense()` bölümüne bak |
| Menüde yalnız arka plan var | `.scn` kartta yok ya da menü yeniden derlenmedi |
| Hâlâ eski karakter geliyor | `assemble_dual.py` çalıştır, derle, menüyü yeniden kopyala |

## 10. DS'in sınırları

| | Sınır | Burada kullanılan |
|---|---|---|
| Karedeki çokgen (her şey birlikte) | 2.048 | karakter en çok 1.700 |
| Karedeki köşe | 6.144 | |
| Cihazın belleği | 4 MB | sahne dosyası en çok 600 KB |
| Doku resmi | küçük | 256x128, 255 renk |
| Kemik | 24 | 22 |
| Hız | saniyede 60 resim | resim başına 16,7 ms |

Oyun başına bir karakter eklenir. Aynı sahnede birkaç karakter, kendi arka planın veya özel efekt için C kodu gerekir: `source/_ch.txt` içindeki `chBack()`, `chFront()` ve `chScene` tablosu.

## 11. Karakterini paylaşmak

Yalnız lisansı izin veriyorsa (1. bölümdeki tablo).

1. `scene.json` içindeki `credit` satırını eksiksiz doldur.
2. `models/CREDITS.md` dosyasına satır ekle: ad, yapan kişi, bağlantı, lisans, değişiklikler.
3. Git, `models/custom/` klasörünü bilerek yok sayar. Klasörünü kendin ekle: `git add -f models/custom/yoshi`.
4. `preview.gif` ile bir pull request aç.

ROM, oyun kaydı, kapak resmi veya bir oyundan sökülmüş dosya koyma.
