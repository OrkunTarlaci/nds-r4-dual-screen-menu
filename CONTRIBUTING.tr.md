# Katkıda bulunma

**[English](CONTRIBUTING.md) | Türkçe**

Yardım etmek istediğin için teşekkürler! Hata bildirimleri, gerçek cihaz test sonuçları, yeni 3D karakterler, çeviriler ve kod
katkılarının hepsi değerli. Uzman olman gerekmez: bir yapay zekâ asistanıyla da çalışabilirsin (Codex, Claude Code, Gemini CLI,
Cursor, Copilot...). Ona şunu söyle: *"AGENTS.md ve CONTRIBUTING.tr.md dosyalarını oku, adım 0'ı yap."*

## Nasıl yardım edebilirsin

| Elinde... | Şunu yap |
|---|---|
| bir hata var | [hata bildirimi](../../issues/new?template=bug_report.yml) aç |
| denemediğimiz bir DS / DSi / flashcart var | [cihaz raporu](../../issues/new?template=hardware_report.yml) aç, "çalışıyor" demek de işe yarar |
| bir fikir var | [özellik isteği](../../issues/new?template=feature_request.yml) aç ya da [Discussions](../../discussions)'da konu başlat |
| 3D karakteri olmayan bir oyun var | [docs/ADD_3D_MODELS.tr.md](docs/ADD_3D_MODELS.tr.md) adımlarını izle, pull request gönder |
| bildiğin bir dil var | menü yazılarını ya da rehberleri çevir (README'de "Menü dilini değiştirme") |
| bir sorun var | [Discussions](../../discussions)'da sor |

Yeni misin? [`good first issue`](../../issues?q=is%3Aopen+label%3A%22good+first+issue%22) etiketli işlere bak.

## Kurulum

1. Depoyu fork'la ve kendi kopyanı klonla.
2. Test programlarını kur: `python tools/test/check_tools.py` eksikleri listeler. Ayrıntılar: [docs/TEST_TOOLS.tr.md](docs/TEST_TOOLS.tr.md).
3. Zincirin çalıştığını göster (oyun ve SD kart gerekmez):
   ```
   python tools/test/placeholder_art.py
   python tools/make_assets.py .
   python tools/assemble_dual.py
   wsl bash ./build.sh                       (Linux/macOS: bash ./build.sh)
   python tools/test/make_test_card.py
   python tools/test/run_menu.py
   ```
   Resimler `test_shots/` klasörüne düşer.

## Pull request açmadan önce

- [ ] BlocksDS ile yeni uyarı vermeden derleniyor.
- [ ] melonDS'te denedin ve `test_shots/` resimlerine baktın.
- [ ] 3D çizen her şey için: `python tools/test/make_bench.py 0` **0 kaçan kare** gösteriyor.
- [ ] Emülatörde neyi, gerçek cihazda neyi denediğini açıkça yazdın.
- [ ] `source/main.c` üretilen bir dosya: `source/_*.txt` dosyalarını değiştirip `python tools/assemble_dual.py` çalıştırdın.
- [ ] Yeni 3D model: lisansı paylaşmaya ve değiştirmeye izin veriyor; yazar, bağlantı ve lisans `models/CREDITS.md` içinde.
- [ ] Davranışı değiştirdiysen belgeleri **iki dilde de** (Türkçe ve İngilizce) güncelledin. Tek dil biliyorsan yaz, başkası çevirir.

Pull request'leri küçük tut: her pull request'te tek özellik ya da tek düzeltme çok daha kolay incelenir.

## Bunları asla ekleme

- Oyunlar ve kayıtlar: `.nds`, `.gba`, `.gb`, `.gbc`, `.sav` dosyaları.
- Kapak resimleri, kart fotoğrafları, flashcart'ın kendi yazılımı (YSMenu vb.), BIOS ya da firmware dosyaları.
- Oyunlardan çıkarılmış 3D modeller ya da lisansı paylaşmaya izin vermeyen modeller.
- Kişisel bilgiler (adının geçtiği yollar, konsolunun seri numarası, SD kartının içeriğinin fotoğrafları).

Bu tür dosyalar içeren pull request'ler kapatılır.

## Kod düzeni

- C (BlocksDS, ARM9/ARM7) ve Python 3.10+.
- Yorumlar Türkçe ya da İngilizce olabilir.
- Hızı tahmin etme, ölç. DS bir karede en fazla 2.048 çokgen ve 6.144 köşe çizer.

## Lisans

Katkıda bulunarak katkının projenin lisansı olan [GNU GPL v2](COPYING) ile yayınlanmasını kabul etmiş olursun. 3D modeller
kendi lisanslarını korur, liste `models/CREDITS.md` içinde.

## Nazik ol

Saygılı ve sabırlı ol. Buradaki pek çok kişi yeni başlıyor. Taciz kabul edilmez.
