// macro DS - cift ekranli R4 menusu ("Polar" temasi)
// Alt ekran (dokunmatik): 3B kartuslar. Ust ekran: secili oyunun vitrini (yazilimla, katmanli cizim).
// NDS oyunlari kartin kendi YSMenu cekirdegiyle (AUTO_BOOT), GBA oyunlari GBARunner2, GB/GBC GameYob ile acilir.

#include <nds.h>
#include <fat.h>
#include <gl2d.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
#include <math.h>
#include <fcntl.h>
#include <malloc.h>

#include "assets.h"
#include "nds_loader_arm9.h"

// ------------------------------------------------------------------ ayarlar
// Klasorler kart adi olmadan yazilir; basina dev gelir ("fat:" = flas kart, "sd:" = DSi'nin kendi SD yuvasi)
#ifdef TWILIGHT                                       // TWiLight Menu++ surumu (DSi): build.sh dualDSi "-DTWILIGHT"
#define NDS_DIR         "/roms/NDS"
#define GBA_DIR         "/roms/GBA"
#define GB_DIR          "/roms/GB"
#define GB_DIR2         "/roms/GBC"
#define TWL_DIR         "/_nds/TWiLightMenu"
#define CONSOLE_NAME    "DSi"
#else
#define NDS_DIR         "/01 - Games"
#define GBA_DIR         "/GBA/gba"
#define GB_DIR          "/GB"
#define GB_DIR2         "/GBA"                       // GB/GBC oyunlari burada da olabilir
#define CONSOLE_NAME    "DS"
#endif
#define LABEL_DIR       "/_macro/labels"
#define YSMENU_KERNEL   "fat:/_macro/ysmenu.dat"     // kartin orijinal R4.dat'i (YSMenu cekirdegi)
#define YSMENU_INI      "fat:/TTMenu/YSMenu.ini"
#define GBAR2_A7        "fat:/_nds/GBARunner2_arm7dldi_ds.nds"
#define GAMEYOB         "fat:/_nds/TWiLightMenu/emulators/gameyob.nds"
#define MAX_GAMES       96
#define MAX_LABELS      48

#define FX(f) ((s32)((f) * 4096))

// Renk paleti (RGB15)
#define C_BG0       RGB15(1, 1, 3)
#define C_BG1       RGB15(0, 0, 1)
#define C_INK       RGB15(3, 4, 6)
#define C_TEXT      RGB15(31, 31, 31)
#define C_MUTED     RGB15(17, 19, 23)
#define C_FAINT     RGB15(9, 10, 13)
#define C_ACCENT    RGB15(11, 19, 31)
#define C_CYAN      RGB15(12, 27, 31)
#define C_VIOLET    RGB15(20, 10, 31)
#define C_WHITE     RGB15(31, 31, 31)
#define C_BLACK     RGB15(0, 0, 0)
#define C_SHADOW    RGB15(0, 0, 1)
#define C_BG_TOP    C_WHITE
// acik ("Polar") tema
#define P_BG        RGB15(29, 29, 30)
#define P_PANEL     RGB15(31, 31, 31)
#define P_INK       RGB15(3, 4, 6)
#define P_MUTED     RGB15(13, 14, 17)
#define P_FAINT     RGB15(24, 25, 27)
#define P_LINE      RGB15(26, 26, 28)

enum { T_GBA, T_GB, T_GBC, T_NDS };
enum { TAB_NDS, TAB_GBA, TAB_GB, TAB_N };

typedef struct {
    char file[128];     // dosya adi
    char title[72];     // ekranda gorunen ad
    char sub[48];       // ikinci satir (NDS: yayinci)
    int type;
    int tab;            // hangi sekmede
    int dir;            // hangi klasorde (dirs[])
    int sep;            // 1 = bolum basligi (GBA klasorundeki ayirici dosya), oyun degil
    int label;          // etiket dokusu, -1 = yok
    u16 c1, c2;         // etiketi olmayan oyunlar icin renk
    u16 tint;           // oyunun baskin rengi
    u8 cgb;             // GB/GBC rom basligi 0x143
    u8 hasSave;
    u8 hb;              // homebrew (.nds ama ticari oyun degil): dogrudan baslatilir
    u8 boss;            // ozel 3B sahnesi olan oyun (1: Pokemon Platinum, 2: HeartGold, 3: Black, 4: Mystery Dungeon, 5: Phantom Hourglass, 6: Spirit Tracks, 7..22: _ch.txt karakterleri)
    u8 bgSt, faceSt;    // ASSET_*: arka plan ve net kartus yuzu (menu acikken parca parca okunur)
    u16 shell;          // kartus plastigi rengi
    u16 *icon;          // 32x32 kucuk resim, BIT15 = opak
    u16 *tile;          // ust ekran resmi (GBA/GB: etiketin tamami, en fazla 72x64)
    int tileW, tileH;
    u16 *bg;            // ust ekran arka plani: kapagin bulanik hali (128x96)
    u8 *face;           // net kartus yuzu: 512 B palet + 256x128 piksel
} Game;

static const char *dev = "fat:";     // oyunlarin oldugu kart (bootWork belirler)
static Game games[MAX_GAMES];
static int gameCount = 0;

static glImage fontS[FONT_S_N];                   // buyuk yazilar yalniz ust ekranda (dokuya gerek yok)
static glImage logoW[1], dotImg[1], glowImg[1], cartImg[1], gbCartImg[1], dsCartImg[1];
static glImage labelImg[MAX_LABELS][1];
static int labelCount = 0;

static int frame = 0;
static u16 tintCur = RGB15(12, 16, 28);   // animasyonlu ortam rengi
static int polyId = 1;

// ------------------------------------------------------------------ yardimcilar
static inline float clampf(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
static inline float easeOut(float t) { t = clampf(t, 0, 1); return 1 - (1 - t) * (1 - t) * (1 - t); }
static inline float easeOut5(float t) { t = clampf(t, 0, 1); float u = 1 - t; return 1 - u * u * u * u * u; }
static inline float easeIn(float t) { t = clampf(t, 0, 1); return t * t * t; }
static inline float easeInOut(float t) { t = clampf(t, 0, 1); return t * t * (3 - 2 * t); }
static inline float easeBack(float t)
{
    t = clampf(t, 0, 1) - 1;
    return 1 + 2.70158f * t * t * t + 1.70158f * t * t;
}
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
// 0..1 araliginda: a'da baslar, b'de biter
static inline float span(float t, float a, float b) { return clampf((t - a) / (b - a), 0, 1); }

// t: 0..32. Uc kanal tek carpimla (R 0-4, B 10-14, G 21-25; aralarda tasma payi)
#define SPREAD_M 0x03E07C1Fu
static inline u32 spread(u16 c) { return (c | ((u32)c << 16)) & SPREAD_M; }
static inline u16 unspread(u32 s) { return (u16)(s | (s >> 16)); }
static inline u16 mixI(u16 a, u16 b, int t)
{
    return unspread(((spread(a) * (32 - t) + spread(b) * t) >> 5) & SPREAD_M);
}
static u16 mixColor(u16 a, u16 b, float t) { return mixI(a, b, (int)(clampf(t, 0, 1) * 32 + 0.5f)); }

// Rengi canli ve parlak tut (koyu temada ortam isigi icin)
static u16 vivid(u16 c, float minBright)
{
    int r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
    int m = r > g ? (r > b ? r : b) : (g > b ? g : b);
    if (m == 0) return RGB15(10, 14, 28);
    float k = minBright * 31 / m;
    if (k < 1) k = 1;
    r = (int)(r * k); g = (int)(g * k); b = (int)(b * k);
    return RGB15(r > 31 ? 31 : r, g > 31 ? 31 : g, b > 31 ? 31 : b);
}

// Saydamlik: 0 = gorunmez, 31 = tam opak. Her yari saydam cizim farkli polygon ID ister.
static void alpha(int a)
{
    if (a < 1) a = 1;
    if (a > 31) a = 31;
    if (a == 31) { glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_ID(63)); return; }   // opak: ortak kimlik (dis cizgi yalniz karakterlerde)
    polyId = polyId % 62 + 1;
    glPolyFmt(POLY_ALPHA(a) | POLY_CULL_NONE | POLY_ID(polyId));
}

static float sinf_(float x)  // hizli sinus (donanim tablosu)
{
    int a = (int)(x * 32768.0f / 6.2831853f);
    return sinLerp((s16)a) / 4096.0f;
}
static inline float cosf_(float x) { return sinf_(x + 1.5707963f); }

// ------------------------------------------------------------------ yazi
enum { FS, FL, FM };                                // kucuk, buyuk, orta
static const u8 *const fontAdv[3] = { font_s_adv, font_l_adv, font_m_adv };
static int glyphIndex(u32 cp)
{
    if (cp >= 32 && cp < 127) return cp - 32;          // ASCII: dogrudan
    for (int i = 95; i < FONT_S_N; i++)
        if (font_codepoints[i] == cp) return i;
    return '?' - 32;
}

static u32 nextCodepoint(const char **s)
{
    const u8 *p = (const u8 *)*s;
    u32 c = *p++;
    if (c >= 0xC0 && c < 0xE0) c = ((c & 0x1F) << 6) | (*p++ & 0x3F);
    else if (c >= 0xE0) { c = ((c & 0x0F) << 12) | ((p[0] & 0x3F) << 6) | (p[1] & 0x3F); p += 2; }
    *s = (const char *)p;
    return c;
}

static int textWidthSp(int large, const char *s, int sp)
{
    const u8 *adv = fontAdv[large];
    int w = 0, n = 0;
    while (*s) { w += adv[glyphIndex(nextCodepoint(&s))]; n++; }
    return w + (n > 1 ? (n - 1) * sp : 0);
}
static int textWidth(int large, const char *s) { return textWidthSp(large, s, 0); }

// align: 0 sol, 1 orta, 2 sag ; sp: harf araligi (piksel)
static void drawTextSp(int large, int x, int y, const char *s, u16 color, int a, int align, int sp)
{
    if (a <= 0) return;
    const glImage *f = fontS;                       // 3B ekranda yalniz kucuk yazi
    const u8 *adv = font_s_adv;
    if (align == 1) x -= textWidthSp(large, s, sp) / 2;
    else if (align == 2) x -= textWidthSp(large, s, sp);
    glColor(color);
    alpha(a);
    while (*s) {
        int g = glyphIndex(nextCodepoint(&s));
        if (g != 0) glSprite(x, y, GL_FLIP_NONE, &f[g]);
        x += adv[g] + sp;
    }
    glColor(C_WHITE);
}
static void drawText(int large, int x, int y, const char *s, u16 color, int a, int align)
{
    drawTextSp(large, x, y, s, color, a, align, 0);
}

// Uzun adlari sigdir
static void fitText(int large, char *out, const char *in, int maxW)
{
    strcpy(out, in);
    if (textWidth(large, out) <= maxW) return;
    int n = strlen(out);
    while (n > 1) {
        n--;
        while (n > 0 && ((u8)out[n] & 0xC0) == 0x80) n--;  // UTF-8 ortasinda kesme
        out[n] = 0;
        char tmp[96];
        snprintf(tmp, sizeof(tmp), "%s...", out);
        if (textWidth(large, tmp) <= maxW) { strcpy(out, tmp); return; }
    }
}

// ------------------------------------------------------------------ 2B cizim parcalari
static void sprite(const glImage *img, float cx, float cy, float sx, float sy, u16 color, int a)
{
    if (a <= 0) return;
    glColor(color);
    alpha(a);
    glSpriteScaleXY((int)(cx - img->width * sx / 2), (int)(cy - img->height * sy / 2),
                    FX(sx), FX(sy), GL_FLIP_NONE, img);
    glColor(C_WHITE);
}

static void box(int x1, int y1, int x2, int y2, u16 color, int a)
{
    if (a <= 0) return;
    alpha(a);
    glBoxFilled(x1, y1, x2, y2, color);
}

static void roundBox(int x1, int y1, int x2, int y2, u16 color, int a)
{
    if (a <= 0) return;
    alpha(a);
    glBoxFilled(x1 + 2, y1, x2 - 2, y2, color);
    glBoxFilled(x1, y1 + 2, x1 + 1, y2 - 2, color);
    glBoxFilled(x2 - 1, y1 + 2, x2, y2 - 2, color);
    glBoxFilled(x1 + 1, y1 + 1, x1 + 1, y2 - 1, color);
    glBoxFilled(x2 - 1, y1 + 1, x2 - 1, y2 - 1, color);
}

// Hap (pill) seklinde: uclari yarim daire (en fazla 24 px yuksek)
static void pill(int x1, int y1, int x2, int y2, u16 color, int a)
{
    static u8 tab[25][24];
    int h = y2 - y1 + 1, r = h / 2;
    if (a <= 0 || h < 2 || h > 24) return;
    if (!tab[h][r])
        for (int k = 0; k < h; k++) {
            float d = (k + 0.5f - h / 2.0f) / (h / 2.0f);
            tab[h][k] = (u8)(r * sqrtf(clampf(1 - d * d, 0, 1)) + 0.5f);
        }
    alpha(a);
    for (int k = 0, n; k < h; k += n) {             // ayni genislikteki satirlar tek dortgen
        for (n = 1; k + n < h && tab[h][k + n] == tab[h][k]; n++) ;
        glBoxFilled(x1 + r - tab[h][k], y1 + k, x2 - r + tab[h][k], y1 + k + n - 1, color);
    }
}

// Ucgen (ok isaretleri, isik huzmeleri)
static void tri(int x1, int y1, int x2, int y2, int x3, int y3, u16 c1, u16 c2, u16 c3, int a)
{
    if (a <= 0) return;
    alpha(a);
    glTriangleFilledGradient(x1, y1, x2, y2, x3, y3, c1, c2, c3);
}

// ------------------------------------------------------------------ katmanlar
// Arka plan katmani: derinlikte en arkada.  Arayuz katmani: en onde.
static void beginBack(void) { glBegin2D(); glTranslatef32(0, 0, -3890); }   // z = -0.95
static void beginFront(void) { glBegin2D(); glTranslatef32(0, 0, 3072); }   // z = +0.75
static void end2D(void) { glEnd2D(); }

static void endFrame(void)
{
    glFlush(GL_TRANS_MANUALSORT);
    swiWaitForVBlank();
    frame++;
}

// ------------------------------------------------------------------ 3B sahne
// Kamera orijinde, -z'ye bakar. Dikey gorus acisi 50 derece.
// Ozel izdusum: derinlik degerleri 2B katmanlarin arasina sigsin diye sikistirilir
// (uzaklik 2 -> NDC -0.3, sonsuz -> NDC 0.7).
#define CAM_F     2.1445069f            // 1 / tan(25 derece)
#define CAM_D     3.30f                 // ortadaki kartusun uzakligi
#define CART_Y    0.193523f             // ortadaki kartusun yuksekligi (sekme cubugunun altinda kalmaz)
#define CART_S    1.15f                 // ortadaki kartusun olcegi (doku 1:1 piksel = net)

static void begin3D(void)
{
    m4x4 m;
    memset(&m, 0, sizeof(m));
    m.m[0] = floattof32(CAM_F * 192.0f / 256.0f);
    m.m[5] = floattof32(CAM_F);
    m.m[10] = floattof32(-0.7f);
    m.m[11] = floattof32(-1.0f);
    m.m[14] = floattof32(-2.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadMatrix4x4(&m);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
}

// Dunya noktasini ekran pikseline cevir (2B isiklari 3B nesnelerle hizalamak icin)
static void project(float x, float y, float z, float *sx, float *sy)
{
    float d = -z;
    if (d < 0.1f) d = 0.1f;
    *sx = 128 + x * CAM_F * 96 / d;
    *sy = 96 - y * CAM_F * 96 / d;
}

static inline int deg(float d) { return (int)(d * 32768.0f / 360.0f); }

// Yerel koordinatlarda dokulu dortgen (y yukari). Ust ve alt koseler farkli renk alabilir.
static void quad3(const glImage *img, float x0, float yT, float x1, float yB, float z,
                  u16 cT, u16 cB, int flipV)
{
    int u0 = img->u_off, v0 = img->v_off, u1 = u0 + img->width, v1 = v0 + img->height;
    if (flipV) { int t = v0; v0 = v1; v1 = t; }
    v16 X0 = floattov16(x0), X1 = floattov16(x1), YT = floattov16(yT), YB = floattov16(yB), Z = floattov16(z);
    glBindTexture(0, img->textureID);
    glBegin(GL_QUADS);
    glColor(cT); glTexCoord2t16(inttot16(u0), inttot16(v0)); glVertex3v16(X0, YT, Z);
    glColor(cB); glTexCoord2t16(inttot16(u0), inttot16(v1)); glVertex3v16(X0, YB, Z);
    glTexCoord2t16(inttot16(u1), inttot16(v1)); glVertex3v16(X1, YB, Z);
    glColor(cT); glTexCoord2t16(inttot16(u1), inttot16(v0)); glVertex3v16(X1, YT, Z);
    glEnd();
}

// Paralelkenar (egik isik seridi)
static void quad3skew(const glImage *img, float x0, float yT, float x1, float yB, float skew, float z, u16 c)
{
    int u0 = img->u_off, v0 = img->v_off, u1 = u0 + img->width, v1 = v0 + img->height;
    glBindTexture(0, img->textureID);
    glColor(c);
    glBegin(GL_QUADS);
    glTexCoord2t16(inttot16(u0), inttot16(v0)); glVertex3v16(floattov16(x0 + skew), floattov16(yT), floattov16(z));
    glTexCoord2t16(inttot16(u0), inttot16(v1)); glVertex3v16(floattov16(x0), floattov16(yB), floattov16(z));
    glTexCoord2t16(inttot16(u1), inttot16(v1)); glVertex3v16(floattov16(x1), floattov16(yB), floattov16(z));
    glTexCoord2t16(inttot16(u1), inttot16(v0)); glVertex3v16(floattov16(x1 + skew), floattov16(yT), floattov16(z));
    glEnd();
}


// ================================================================== oyun listesi, etiketler, dokular
// Paletli bir goruntunun baskin rengi (doygun pikseller agirlikli)
static u16 averageColor(const u16 *pal, const u8 *pix, int w, int h, int stride)
{
    u32 r = 0, g = 0, b = 0, n = 0;
    for (int y = 0; y < h; y += 2)
        for (int x = 0; x < w; x += 2) {
            u8 i = pix[y * stride + x];
            u16 c = pal[i];
            int R = c & 31, G = (c >> 5) & 31, B = (c >> 10) & 31;
            int mx = R > G ? (R > B ? R : B) : (G > B ? G : B);
            int mn = R < G ? (R < B ? R : B) : (G < B ? G : B);
            u32 wgt = 1 + (mx - mn) * (mx - mn);
            r += R * wgt; g += G * wgt; b += B * wgt; n += wgt;
        }
    if (!n) return RGB15(12, 16, 28);
    return RGB15(r / n, g / n, b / n);
}

// 16 bit goruntunun baskin rengi
static u16 average16(const u16 *pix, int w, int h, int stride)
{
    u32 r = 0, g = 0, b = 0, n = 0;
    for (int y = 0; y < h; y += 2)
        for (int x = 0; x < w; x += 2) {
            u16 c = pix[y * stride + x];
            if (!(c & BIT(15))) continue;
            int R = c & 31, G = (c >> 5) & 31, B = (c >> 10) & 31;
            int mx = R > G ? (R > B ? R : B) : (G > B ? G : B);
            int mn = R < G ? (R < B ? R : B) : (G < B ? G : B);
            u32 wgt = 1 + (mx - mn) * (mx - mn);
            r += R * wgt; g += G * wgt; b += B * wgt; n += wgt;
        }
    if (!n) return RGB15(12, 16, 28);
    return RGB15(r / n, g / n, b / n);
}

static const char *ext(const char *f)
{
    const char *d = strrchr(f, '.');
    return d ? d : "";
}

// Dogal siralama ("2-" < "10-"), buyuk/kucuk harf duyarsiz
static int cmpName(const char *x, const char *y)
{
    while (*x && *y) {
        if (*x >= '0' && *x <= '9' && *y >= '0' && *y <= '9') {
            long nx = strtol(x, (char **)&x, 10), ny = strtol(y, (char **)&y, 10);
            if (nx != ny) return nx < ny ? -1 : 1;
            continue;
        }
        int cx = (*x >= 'A' && *x <= 'Z') ? *x + 32 : *x;
        int cy = (*y >= 'A' && *y <= 'Z') ? *y + 32 : *y;
        if (cx != cy) return cx - cy;
        x++; y++;
    }
    return (u8)*x - (u8)*y;
}
static int cmpGame(const void *a, const void *b)
{
    const Game *ga = a, *gb = b;
    if (ga->tab != gb->tab) return ga->tab - gb->tab;
    return cmpName(ga->file, gb->file);
}

// "0003 - Pokemon HeartGold .nds" -> "Pokemon HeartGold"; "0000-----Pokemon-----.gba" -> "Pokemon" (ayirici)
static void makeTitle(char *out, const char *file, int *sep)
{
    *sep = strstr(file, "---") != NULL;
    const char *p = file;
    while (*p >= '0' && *p <= '9') p++;
    while (*p == '-' || *p == ' ' || *p == '_') p++;
    if (!*p) p = file;
    snprintf(out, 72, "%s", p);
    char *d = strrchr(out, '.');
    if (d) *d = 0;
    int n = strlen(out);
    while (n > 0 && (out[n - 1] == ' ' || out[n - 1] == '-')) out[--n] = 0;
}

static const struct { const char *path; int tab; } dirs[] = {
    { NDS_DIR, TAB_NDS }, { GBA_DIR, TAB_GBA }, { GB_DIR, TAB_GB }, { GB_DIR2, TAB_GB },
};
#define DIR_N ((int)(sizeof(dirs) / sizeof(dirs[0])))

static void gamePath(const Game *g, char *out, int n)
{
    snprintf(out, n, "%s%s/%s", dev, dirs[g->dir].path, g->file);
}

static int hasWord(const char *s, const char *w)
{
    for (; *s; s++) {
        const char *a = s, *b = w;
        while (*a && *b && (*a | 32) == (*b | 32)) { a++; b++; }
        if (!*b) return 1;
    }
    return 0;
}

// GB kartus plastigi: Game Boy gri, GB+GBC ortak siyah, sadece GBC mor-gri; bazi oyunlarin kendi rengi
static void shellStyle(Game *g)
{
    if (g->cgb == 0xC0) g->shell = RGB15(21, 21, 27);
    else if (g->cgb == 0x80) g->shell = RGB15(6, 6, 8);
    else g->shell = RGB15(20, 20, 21);
    static const struct { const char *k; u16 c; } T[] = {
        { "yellow", RGB15(31, 25, 3) }, { "red version", RGB15(26, 5, 5) }, { "blue version", RGB15(5, 10, 27) },
        { "green version", RGB15(6, 20, 8) }, { "gold", RGB15(27, 21, 6) }, { "silver", RGB15(25, 25, 27) },
        { "crystal", RGB15(17, 24, 30) },
    };
    for (unsigned i = 0; i < sizeof(T) / sizeof(T[0]); i++)
        if (hasWord(g->title, T[i].k)) g->shell = T[i].c;
}

// UTF-16 -> UTF-8 (BMP)
static int putUtf8(char *o, int room, u16 c)
{
    if (c < 0x80) { if (room < 1) return 0; o[0] = c; return 1; }
    if (c < 0x800) { if (room < 2) return 0; o[0] = 0xC0 | (c >> 6); o[1] = 0x80 | (c & 63); return 2; }
    if (room < 3) return 0;
    o[0] = 0xE0 | (c >> 12); o[1] = 0x80 | ((c >> 6) & 63); o[2] = 0x80 | (c & 63);
    return 3;
}

// NDS banner: 32x32 simge + Ingilizce baslik ("Ad\nAlt ad\nYayinci")
static void readNdsBanner(Game *g, const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) return;
    u32 off = 0;
    char code[4] = { 0 };
    if (fseek(f, 0x0C, SEEK_SET) == 0 && fread(code, 1, 4, f) == 4) {
        g->hb = code[0] == '#' || code[0] == 0;
        static const char bc[][4] = { "CPU", "IPK", "IRB", "C2S", "AZE", "BKI", "ASM", "A2D", "AMC", "CLJ", "ABU", "AZW", "AKW", "YKW", "ASC", "VSO", "BWB", "ATR", "VT3", "AD3", "TAT", "YCQ" };
        g->boss = !memcmp(code, "IRE", 3) ? 23 : 0;                     // Black 2: Black Kyurem ve buz sahnesi
        for (int i = 0; i < (int)(sizeof(bc) / 4); i++) if (!memcmp(code, bc[i], 3)) g->boss = i + 1;   // tum diller
    }
    if (fseek(f, 0x68, SEEK_SET) != 0 || fread(&off, 4, 1, f) != 1 || off == 0 || off > 0x10000000) { fclose(f); return; }
    static u8 bn[0x440];
    if (fseek(f, off, SEEK_SET) != 0 || fread(bn, 1, sizeof(bn), f) != sizeof(bn)) { fclose(f); return; }
    fclose(f);
    // simge: 4x4 karo, karo basina 8x8 piksel, 4 bit; palet 16 renk (0 = saydam)
    const u8 *bmp = bn + 0x20;
    const u16 *pal = (const u16 *)(bn + 0x220);
    g->icon = malloc(32 * 32 * 2);
    if (g->icon) {
        for (int ty = 0; ty < 4; ty++)
            for (int tx = 0; tx < 4; tx++)
                for (int y = 0; y < 8; y++)
                    for (int x = 0; x < 8; x++) {
                        u8 b = bmp[(ty * 4 + tx) * 32 + y * 4 + x / 2];
                        int idx = (x & 1) ? (b >> 4) : (b & 15);
                        g->icon[(ty * 8 + y) * 32 + tx * 8 + x] = idx ? (pal[idx] | BIT(15)) : 0;
                    }
        g->tint = average16(g->icon, 32, 32, 32);
    }
    // Ingilizce baslik: satirlara bol; son satir yayinci, oncekiler ad
    const u16 *t = (const u16 *)(bn + 0x340);
    char lines[3][72];
    int nl = 0, k = 0;
    memset(lines, 0, sizeof(lines));
    for (int i = 0; i < 128 && t[i]; i++) {
        if (t[i] == '\n') { if (nl < 2) { nl++; k = 0; } continue; }
        if (t[i] == '\r') continue;
        k += putUtf8(lines[nl] + k, 70 - k, t[i]);
    }
    if (!lines[0][0]) return;
    int last = nl;
    if (last >= 1) {
        strncpy(g->sub, lines[last], sizeof(g->sub) - 1);
        g->title[0] = 0;
        for (int i = 0; i < last; i++) {
            if (i) strncat(g->title, " ", sizeof(g->title) - strlen(g->title) - 1);
            strncat(g->title, lines[i], sizeof(g->title) - strlen(g->title) - 1);
        }
    } else {
        strncpy(g->title, lines[0], sizeof(g->title) - 1);
    }
}

static int tabCount[TAB_N];         // oyun sayisi (ayiricilar haric)

static void scanDir(int di)
{
    int tab = dirs[di].tab;
    char dp[64];
    snprintf(dp, sizeof(dp), "%s%s", dev, dirs[di].path);
    DIR *dir = opendir(dp);
    if (!dir) return;
    struct dirent *e;
    while ((e = readdir(dir)) && gameCount < MAX_GAMES) {
        if (e->d_name[0] == '.') continue;
        const char *x = ext(e->d_name);
        int type;
        if (tab == TAB_NDS && !strcasecmp(x, ".nds")) type = T_NDS;
        else if (tab == TAB_GBA && !strcasecmp(x, ".gba")) type = T_GBA;
        else if (tab == TAB_GB && !strcasecmp(x, ".gbc")) type = T_GBC;
        else if (tab == TAB_GB && !strcasecmp(x, ".gb")) type = T_GB;
        else continue;
        if (type == T_NDS && hasWord(e->d_name, "GBARunner")) continue;   // emulator, oyun degil
#ifdef TWILIGHT
        if (type == T_NDS && hasWord(e->d_name, "Nintendo DSi")) continue;   // bu menunun .nds olarak kopyalanmis hali
#endif
        Game *g = &games[gameCount++];
        memset(g, 0, sizeof(*g));
        strncpy(g->file, e->d_name, sizeof(g->file) - 1);
        makeTitle(g->title, g->file, &g->sep);
        g->type = type;
        g->tab = tab;
        g->dir = di;
        g->label = -1;
        u32 h = 2166136261u;
        for (const char *c = g->file; *c; c++) h = (h ^ (u8)*c) * 16777619u;
        g->c1 = RGB15(8 + (h & 15), 8 + ((h >> 4) & 15), 14 + ((h >> 8) & 15));
        g->c2 = mixColor(g->c1, RGB15(2, 2, 6), 0.6f);
        g->tint = g->c1;
        g->shell = C_WHITE;
        if (g->sep) continue;
        tabCount[tab]++;
    }
    closedir(dir);
}

// tek oyunun dosya okumalari (kayit var mi, NDS basligi/simgesi, GB renk bayragi); acilista karede bir
static void probeGame(Game *g)
{
    if (g->sep) return;
    char path[256], sav[256];
    gamePath(g, path, sizeof(path));
    strcpy(sav, path);
    strcpy(strrchr(sav, '.'), ".sav");
    struct stat st;
    g->hasSave = stat(sav, &st) == 0 && st.st_size > 0;
#ifdef TWILIGHT
    if (!g->hasSave) {                              // TWiLight kayitlari oyun klasorundeki saves/ altinda tutar
        snprintf(sav, sizeof(sav), "%s%s/saves/%s", dev, dirs[g->dir].path, g->file);
        strcpy(strrchr(sav, '.'), ".sav");
        g->hasSave = stat(sav, &st) == 0 && st.st_size > 0;
    }
#endif
    if (g->type == T_NDS) {
        readNdsBanner(g, path);
    } else if (g->type != T_GBA) {
        FILE *rf = fopen(path, "rb");
        if (rf) {
            if (fseek(rf, 0x143, SEEK_SET) == 0) { int c = fgetc(rf); g->cgb = c < 0 ? 0 : (u8)c; }
            fclose(rf);
        }
        if (g->cgb == 0xC0 || g->cgb == 0x80) g->type = T_GBC;
        shellStyle(g);
    }
}

static void scanGames(void)
{
    for (int d = 0; d < DIR_N; d++) scanDir(d);
    qsort(games, gameCount, sizeof(Game), cmpGame);
}

// ------------------------------------------------------------------ etiketler
static void labelDims(const Game *g, int *w, int *h)
{
    if (g->type == T_NDS) { *w = DS_LABEL_W; *h = DS_LABEL_H; }
    else if (g->type == T_GBA) { *w = CART_LABEL_W; *h = CART_LABEL_H; }
    else { *w = GB_LABEL_W; *h = GB_LABEL_H; }
}

// 16 bitlik kucuk resim (liste simgesi): etiketin ortasindan kare kesip 32x32'ye kucult
static u16 *thumbFrom(const u16 *pal, const u8 *pix, const u16 *pix16, int w, int h, int stride)
{
    u16 *o = malloc(32 * 32 * 2);
    if (!o) return NULL;
    int side = w < h ? w : h, x0 = (w - side) / 2, y0 = (h - side) / 2;
    for (int y = 0; y < 32; y++)
        for (int x = 0; x < 32; x++) {
            int sx = x0 + x * side / 32, sy = y0 + y * side / 32;
            u16 c = pix16 ? pix16[sy * stride + sx] : pal[pix[sy * stride + sx]];
            o[y * 32 + x] = c | BIT(15);
        }
    return o;
}

static u16 *makeTile(const u16 *pal, const u8 *pix, int w, int h, int stride, int *ow, int *oh)
{
    // etiketin tamami (kesilmez), en fazla 72x64, kutu filtreli kucultme, yuvarlak koseler
    int dw = 72, dh = h * 72 / w;
    if (dh > 64) { dh = 64; dw = w * 64 / h; }
    u16 *o = malloc(dw * dh * 2);
    if (!o) return NULL;
    for (int y = 0; y < dh; y++) {
        int sy0 = y * h / dh, sy1 = (y + 1) * h / dh;
        if (sy1 <= sy0) sy1 = sy0 + 1;
        for (int x = 0; x < dw; x++) {
            int sx0 = x * w / dw, sx1 = (x + 1) * w / dw;
            if (sx1 <= sx0) sx1 = sx0 + 1;
            int r = 0, g = 0, b = 0, n = 0;
            for (int yy = sy0; yy < sy1; yy++)
                for (int xx = sx0; xx < sx1; xx++) {
                    u16 c = pal[pix[yy * stride + xx]];
                    r += c & 31; g += (c >> 5) & 31; b += (c >> 10) & 31; n++;
                }
            o[y * dw + x] = RGB15(r / n, g / n, b / n) | BIT(15);
        }
    }
    const int R = 7;
    for (int y = 0; y < R; y++)
        for (int x = 0; x < R; x++) {
            int dx = R - x, dy = R - y;
            if (dx * dx + dy * dy > R * R + 2) {
                o[y * dw + x] = 0; o[y * dw + dw - 1 - x] = 0;
                o[(dh - 1 - y) * dw + x] = 0; o[(dh - 1 - y) * dw + dw - 1 - x] = 0;
            }
        }
    *ow = dw; *oh = dh;
    return o;
}

// Uretilmis etiketler: _macro/labels/<oyun adi>.lbl (128x64, 256 renk)
static int loadLabels(int maxN)
{
    static u8 buf[512 + 8192];
    int done = 0;
    for (int i = 0; i < gameCount && labelCount < MAX_LABELS; i++) {
        Game *g = &games[i];
        if (g->sep || g->label != -1) continue;
        if (done >= maxN) return 0;
        done++;
        g->label = -2;                              // denendi (bulunamazsa -2 kalir)
        char path[256];
        if (g->type == T_NDS) {                     // NDS: kapak resminden hazirlanan etiket, dosya adiyla
            snprintf(path, sizeof(path), "%s%s/%s", dev, LABEL_DIR, g->file);
            strcpy(strrchr(path, '.'), ".lbl");
        } else {
            snprintf(path, sizeof(path), "%s%s/%s.lbl", dev, LABEL_DIR, g->title);
        }
        FILE *f = fopen(path, "rb");
        if (!f) continue;
        size_t n = fread(buf, 1, sizeof(buf), f);
        fclose(f);
        if (n != sizeof(buf)) continue;
        int lw, lh;
        labelDims(g, &lw, &lh);
        int id;
        if (g->type == T_NDS) {                     // NDS etiketi 64x64 doku (4 KB): kartustaki pencereye gerilir
            static u8 p64[64 * 64];
            for (int y = 0; y < 64; y++) memcpy(p64 + y * 64, buf + 512 + y * 128, 64);
            id = glLoadTileSet(labelImg[labelCount], 64, 64, 64, 64, GL_RGB256,
                               TEXTURE_SIZE_64, TEXTURE_SIZE_64, TEXGEN_OFF, 256, (u16 *)buf, p64);
        } else
            id = glLoadTileSet(labelImg[labelCount], lw, lh, 128, 64, GL_RGB256,
                               TEXTURE_SIZE_128, TEXTURE_SIZE_64, TEXGEN_OFF, 256, (u16 *)buf, buf + 512);
        if (id < 0) break;
        g->label = labelCount++;
        g->tint = averageColor((u16 *)buf, buf + 512, lw, lh, 128);
        if (!g->icon) g->icon = thumbFrom((u16 *)buf, buf + 512, NULL, lw, lh, 128);
        if (g->type != T_NDS) g->tile = makeTile((u16 *)buf, buf + 512, lw, lh, 128, &g->tileW, &g->tileH);
    }
    return 1;
}

// NDS etiketi (gercek DS kart etiketine benzer): ustte beyaz serit ve "NINTENDO DS", altinda
// oyunun simgesi 2 kat buyutulmus, simgenin renginden yumusak bir zemin uzerinde. 256 renk:
//   1..15 simge, 16..79 zemin gecisi, 80..87 serit -> yazi, 88 serit alt cizgisi
static void makeNdsLabels(void)
{
    static u16 pal[256];
    static u8 pix[128 * 64];
    for (int i = 0; i < gameCount && labelCount < MAX_LABELS; i++) {
        Game *g = &games[i];
        if (g->sep || g->type != T_NDS || g->label >= 0 || !g->icon) continue;
        u16 base = vivid(g->tint, 0.85f);
        u16 top = mixColor(base, C_WHITE, 0.45f), bot = mixColor(base, C_BLACK, 0.30f);
        for (int k = 0; k < 64; k++) pal[16 + k] = mixColor(top, bot, k / 63.0f);
        u16 band = RGB15(30, 30, 31), ink = RGB15(6, 6, 8);
        for (int k = 0; k < 8; k++) pal[80 + k] = mixColor(band, ink, k / 7.0f);
        pal[88] = RGB15(22, 22, 24);
        pal[0] = band;
        int iconPal = 1;
        static u16 ipal[16];
        for (int p = 0; p < 32 * 32; p++) {
            u16 c = g->icon[p];
            if (!(c & BIT(15))) continue;
            c &= 0x7FFF;
            int found = 0;
            for (int q = 1; q < iconPal; q++) if (ipal[q] == c) { found = 1; break; }
            if (!found && iconPal < 16) ipal[iconPal++] = c;
        }
        for (int q = 1; q < 16; q++) pal[q] = q < iconPal ? ipal[q] : 0;
        memset(pix, 0, sizeof(pix));
        int artH = DS_LABEL_H;
        for (int y = 0; y < DS_LABEL_H; y++)
            for (int x = 0; x < DS_LABEL_W; x++) {
                int yy = y;
                int dx = x - DS_LABEL_W / 2, dy = yy - artH / 3;
                int k = yy * 63 / artH + (dx * dx + dy * dy) / 90;
                if (k > 63) k = 63;
                pix[y * 128 + x] = 16 + k;
            }
        // simge 2x, resim alaninin ortasina (alan 50 px: simgenin ust/alt bos kenarlari kirpilir)
        int ox = (DS_LABEL_W - 64) / 2, oy = (artH - 64) / 2;
        for (int y = 0; y < 64; y++) {
            int py = oy + y;
            if (py < 0 || py >= DS_LABEL_H) continue;
            for (int x = 0; x < 64; x++) {
                u16 c = g->icon[(y / 2) * 32 + x / 2];
                if (!(c & BIT(15))) continue;
                c &= 0x7FFF;
                int q = 1;
                while (q < iconPal && ipal[q] != c) q++;
                if (q < iconPal) pix[py * 128 + ox + x] = q;
            }
        }
        int id = glLoadTileSet(labelImg[labelCount], DS_LABEL_W, DS_LABEL_H, 128, 64, GL_RGB256,
                               TEXTURE_SIZE_128, TEXTURE_SIZE_64, TEXGEN_OFF, 256, pal, pix);
        if (id < 0) break;
        g->label = labelCount++;
    }
}

// ------------------------------------------------------------------ varliklar: arka plan + net kartus yuzu
// Karttan her karede kucuk bir parca okunur; gezinirken menu karti beklemez. Bellek siniri dolunca
// secili oyuna en uzak olanlar birakilir.
enum { ASSET_NONE, ASSET_OK, ASSET_MISSING };
#define BG_W        128
#define BG_H        96
#define BG_BYTES    (BG_W * BG_H * 2)
#define FACE_W      256
#define FACE_H      128
#define FACE_BYTES  (512 + FACE_W * FACE_H)
static int assetLimit = 0;              // onbellek siniri: acilista bos bellege gore (sahne dosyasi ve oyun yukleyici icin 640 KB kalir)
#include <malloc.h>
static int assetMax(void)
{
    if (!assetLimit) { assetLimit = (int)(getHeapLimit() - getHeapEnd()) + (int)mallinfo().fordblks - 640 * 1024; if (assetLimit > 2100 * 1024) assetLimit = 2100 * 1024; if (assetLimit < 160 * 1024) assetLimit = 160 * 1024; }
    return assetLimit;
}
#define ASSET_CHUNK 8192

static int assetBytes = 0;
static struct { Game *g; int face, fd, off, size; u8 *buf; } job = { .fd = -1 };

static int openAsset(const Game *g, int face)
{
    static const char *const fmt[3] = { "%s/_macro/hero/%.*s.bg2", "%s/_macro/hero/%.*s.bgb", "%s/_macro/cards/%.*s.crd" };
    int n = strlen(g->file) - strlen(ext(g->file)), fd = -1;
    char path[192];
    for (int k = face ? 2 : 0; k < (face ? 3 : 2) && fd < 0; k++) {   // .bgb: eski surumun arka planlari
        snprintf(path, sizeof(path), fmt[k], dev, n, g->file);
        fd = open(path, O_RDONLY);
    }
    return fd;
}

static void assetAbort(void)
{
    if (job.fd < 0) return;
    close(job.fd);
    free(job.buf);
    assetBytes -= job.size;
    job.fd = -1;
}

// uzaklik: ayni bolumde sira farki, diger bolumler daha uzak
static int assetDist(const Game *g, int tab, int order, const int *selOf)
{
    int d = abs(order - selOf[g->tab]);
    return g->tab == tab ? d : 100 + d;
}

// Bir adim ilerle. order[]: her oyunun bolumundeki sirasi. Is yaptiysa 1.
static int assetStep(int tab, const int *order, const int *selOf)
{
    if (job.fd < 0) {
        Game *best = NULL;
        int bk = 1 << 20, bd = 0, face = 0;
        for (int i = 0; i < gameCount; i++) {
            Game *g = &games[i];
            if (g->sep || (g->bgSt && g->faceSt)) continue;
            int d = assetDist(g, tab, order[i], selOf);
            // sira: secilinin yuzu, zemini, iki komsunun yuzleri, sonra uzakliga gore digerleri
            int fc = g->faceSt == ASSET_NONE, key = d * 4 + (fc ? (d == 1 ? -2 : 0) : 1);
            if (key < bk) { bk = key; bd = d; best = g; face = fc; }
        }
        if (!best) return 0;
        int size = face ? FACE_BYTES : BG_BYTES;
        while (assetBytes + size > assetMax()) {              // yer ac: daha uzaktaki en uzak oyun
            Game *far = NULL;
            int fd = bd;
            for (int i = 0; i < gameCount; i++) {
                Game *g = &games[i];
                if (!g->bg && !g->face) continue;
                int d = assetDist(g, tab, order[i], selOf);
                if (d > fd) { fd = d; far = g; }
            }
            if (!far) return 0;
            if (far->bg) { free(far->bg); far->bg = NULL; assetBytes -= BG_BYTES; far->bgSt = ASSET_NONE; }
            if (far->face) { free(far->face); far->face = NULL; assetBytes -= FACE_BYTES; far->faceSt = ASSET_NONE; }
        }
        u8 *st = face ? &best->faceSt : &best->bgSt;
        int fd = openAsset(best, face);
        if (fd < 0) { *st = ASSET_MISSING; return 1; }
        u8 *buf = memalign(32, size);
        if (!buf) { close(fd); *st = ASSET_MISSING; return 1; }
        job.g = best; job.face = face; job.fd = fd; job.off = 0; job.size = size; job.buf = buf;
        assetBytes += size;
        return 1;
    }
    int want = job.size - job.off;
    if (want > ASSET_CHUNK) want = ASSET_CHUNK;
    int n = read(job.fd, job.buf + job.off, want);
    if (n != want) {                                           // bozuk/kisa dosya: bir daha denenmez
        if (job.face) job.g->faceSt = ASSET_MISSING; else job.g->bgSt = ASSET_MISSING;
        assetAbort();
        return 1;
    }
    job.off += n;
    if (job.off < job.size) return 1;
    close(job.fd);
    job.fd = -1;
    if (job.face) {
        DC_FlushRange(job.buf, job.size);                      // DMA ile VRAM'e gidecek
        job.g->face = job.buf; job.g->faceSt = ASSET_OK;
    } else { job.g->bg = (u16 *)job.buf; job.g->bgSt = ASSET_OK; }
    return 1;
}

// ------------------------------------------------------------------ dokular
static void loadTextures(void)
{
    static u16 white8[8];
    for (int i = 0; i < 8; i++) white8[i] = C_WHITE;
    glLoadSpriteSet(fontS, FONT_S_N, font_s_coords, GL_RGB8_A5, TEXTURE_SIZE_256, TEXTURE_SIZE_128,
                    TEXGEN_OFF, 8, white8, font_s_tex);
    {
        static u16 wpal[8];
        for (int i = 0; i < 8; i++) wpal[i] = C_WHITE;
        wpal[2] = RGB15(13, 21, 31);
        glLoadTileSet(logoW, 256, 64, 256, 64, GL_RGB8_A5, TEXTURE_SIZE_256, TEXTURE_SIZE_64,
#ifdef TWILIGHT
                      TEXGEN_OFF, 8, wpal, logo_dsi_tex);
#else
                      TEXGEN_OFF, 8, wpal, logo_tex);
#endif
    }
    glLoadTileSet(dotImg, 32, 32, 32, 32, GL_RGB8_A5, TEXTURE_SIZE_32, TEXTURE_SIZE_32,
                  TEXGEN_OFF, 8, white8, dot_tex);
    glLoadTileSet(glowImg, 128, 128, 128, 128, GL_RGB8_A5, TEXTURE_SIZE_128, TEXTURE_SIZE_128,
                  TEXGEN_OFF, 8, white8, glow_tex);
    glLoadTileSet(gbCartImg, 128, 128, 128, 128, GL_RGB256, TEXTURE_SIZE_128, TEXTURE_SIZE_128,
                  TEXGEN_OFF | GL_TEXTURE_COLOR0_TRANSPARENT, 256, gbcart_pal, gbcart_tex);
    glLoadTileSet(dsCartImg, 128, 128, 128, 128, GL_RGB256, TEXTURE_SIZE_128, TEXTURE_SIZE_128,
                  TEXGEN_OFF | GL_TEXTURE_COLOR0_TRANSPARENT, 256, dscart_pal, dscart_tex);
    glLoadTileSet(cartImg, 256, 128, 256, 128, GL_RGB256, TEXTURE_SIZE_256, TEXTURE_SIZE_128,
                  TEXGEN_OFF | GL_TEXTURE_COLOR0_TRANSPARENT, 256, cart_pal, cart_tex);
}
// ------------------------------------------------------------------ 3B kartus
typedef struct { float x, y, z, ry, rx, rz, s; } Pose;

// Kartus turune gore geometri; acilista bir kez hesaplanir (DS'te ondalikli sayi donanimi yok).
// Doku pikseli -> yerel birim: 64 px = 1, doku merkezi = (0, 0). v16: 4096 = 1
typedef struct {
    const glImage *shell;
    s16 L, R, T, B;                     // govde kutusu
    s16 lL, lR, lT, lB;                 // etiket
    s16 floor;                          // zemin cizgisi (yerel)
    s16 u0, u1, v0, v1;                 // govde kutusunun dokudaki yeri (piksel)
    s16 vf, vr;                         // yansima: zemin satiri ve REFL_LEN yukarisi
    s16 hqV;                            // net yuzde dolu satir (ekrandaki boy; card_faces.py ile ayni)
} CartGeo;
#define V(f)      ((s16)((f) * 4096))
#define THICK     V(0.16f)              // kartus kalinligi
#define REFL_LEN  V(0.55f)              // yansimanin boyu
#define INSET     V(0.03f)

static CartGeo geoT[3];                 // 0 NDS, 1 GBA, 2 GB/GBC

static void geoSet(CartGeo *g, const glImage *shell, int texW, int bx0, int by0, int bx1, int by1,
                   float lx, float ly, float lw, float lh, int bottom)
{
    g->shell = shell;
    g->L = (bx0 - texW / 2) * 64; g->R = (bx1 - texW / 2) * 64;
    g->T = (64 - by0) * 64;       g->B = (64 - by1) * 64;
    g->lL = V((lx - texW / 2) / 64); g->lR = V((lx + lw - texW / 2) / 64);
    g->lT = V(1 - ly / 64);          g->lB = V(1 - (ly + lh) / 64);
    g->floor = (64 - bottom) * 64;
    g->u0 = bx0; g->u1 = bx1; g->v0 = by0; g->v1 = by1;
    g->hqV = (int)((by1 - by0) * 1.121f + 0.5f);
    g->vf = bottom; g->vr = bottom - REFL_LEN / 64;
}
static void initGeo(void)
{
    geoSet(&geoT[0], dsCartImg, 128, DS_BODY_X0, DS_BODY_Y0, DS_BODY_X1, DS_BODY_Y1,
           DS_LABEL_X - 0.5f, DS_LABEL_Y - 0.3f, DS_LABEL_W + 1, DS_LABEL_H + 0.6f, DS_BOTTOM);
    geoSet(&geoT[1], cartImg, CART_TEX_W, CART_BODY_X0, CART_BODY_Y0, CART_BODY_X1, CART_BODY_Y1,
           CART_LABEL_X, CART_LABEL_Y, CART_LABEL_W, CART_LABEL_H, CART_BODY_Y1);
    geoSet(&geoT[2], gbCartImg, 128, GB_BODY_X0, GB_BODY_Y0, GB_BODY_X1, GB_BODY_Y1,
           GB_LABEL_X, GB_LABEL_Y, GB_LABEL_W, GB_LABEL_H, GB_BOTTOM);
}
static inline const CartGeo *geoOf(const Game *g) { return &geoT[g->type == T_NDS ? 0 : g->type == T_GBA ? 1 : 2]; }

static u16 mulColor(u16 a, u16 b)
{
    return RGB15((a & 31) * (b & 31) / 31, ((a >> 5) & 31) * ((b >> 5) & 31) / 31, ((a >> 10) & 31) * ((b >> 10) & 31) / 31);
}

// ---- net kartus yuzleri: VRAM'de 3 yuva (ortadaki ve iki yani)
#define FACE_SLOTS 3
static struct { glImage img[1]; const Game *g; int used; const void *act; } slot[FACE_SLOTS];   // act: karakter dokusu (kaynak adresi)
static int slotN = 0;
static struct { int s; const Game *g; const void *act; const u8 *pix; const u16 *pal; } facePend = { -1 };
static struct { const u32 *tex[2]; const u16 *pal[2]; } actSet;     // acik sahnenin dokulari (NULL: yok)
static int facePart = 0;               // yuklenen parca (0..3), 4: palet

static void initSlots(void)             // etiketlerden sonra: VRAM yetmezse net yuzsuz devam edilir
{
    u8 *tmp = calloc(1, FACE_BYTES);
    if (!tmp) return;
    for (slotN = 0; slotN < FACE_SLOTS; slotN++) {
        if (glLoadTileSet(slot[slotN].img, FACE_W, FACE_H, FACE_W, FACE_H, GL_RGB256, TEXTURE_SIZE_256, TEXTURE_SIZE_128,
                          TEXGEN_OFF | GL_TEXTURE_COLOR0_TRANSPARENT, 256, (u16 *)tmp, tmp + 512) < 0) break;
        slot[slotN].used = -9;
    }
    free(tmp);
}
static const glImage *faceOf(const Game *g)
{
    for (int i = 0; i < slotN; i++)
        if (slot[i].g == g) { slot[i].used = frame; return slot[i].img; }
    return NULL;
}
// want[]: net gorunmesi istenen oyunlar, onem sirasiyla. CIZIMDEN ONCE cagrilir: bosaltilan yuva bu karede artik
// cizilmez, yukleme de bir sonraki VBlank'te baslar.
static int actTex(int k)                  // sahnenin k. dokusu hazirsa kimligi, degilse -1
{
    for (int i = 0; i < slotN; i++) if (actSet.tex[k] && slot[i].act == actSet.tex[k]) return slot[i].img->textureID;
    return -1;
}
static int actReady(void) { return (!actSet.tex[0] || actTex(0) >= 0) && (!actSet.tex[1] || actTex(1) >= 0); }
static void faceWant(const Game *const *want, int n)
{
    if (facePend.s >= 0) return;
    int na = (actSet.tex[0] != NULL) + (actSet.tex[1] != NULL);
    if (na) {                                                      // sahne acik: ortadaki kartus + karakter dokulari
        n = slotN - na; if (n < 1) n = 1;
        int cen = 1; if (want[0] && want[0]->face) { cen = 0; for (int i = 0; i < slotN; i++) if (slot[i].g == want[0]) cen = 1; }
        for (int k = 0; cen && k < 2; k++) {
            if (!actSet.tex[k] || actTex(k) >= 0) continue;
            for (int i = 0; i < slotN; i++) {
                if (slot[i].g && slot[i].g == want[0]) continue;
                if (slot[i].act && (slot[i].act == actSet.tex[0] || slot[i].act == actSet.tex[1])) continue;
                slot[i].g = NULL; slot[i].act = NULL;
                facePend.s = i; facePend.g = NULL; facePend.act = actSet.tex[k]; facePend.pix = (const u8 *)actSet.tex[k]; facePend.pal = actSet.pal[k]; facePart = 0;
                return;
            }
        }
    }
    for (int w = 0; w < n; w++) {
        if (!want[w] || !want[w]->face) continue;
        int best = -1, has = 0;
        for (int i = 0; i < slotN && !has; i++) {
            int keep = 0;
            for (int k = 0; k < n; k++) if (slot[i].g && slot[i].g == want[k]) keep = 1;
            if (slot[i].g == want[w]) has = 1;
            if (slot[i].act && (slot[i].act == actSet.tex[0] || slot[i].act == actSet.tex[1])) keep = 1;
            if (!keep && (best < 0 || slot[i].used < slot[best].used)) best = i;
        }
        if (has || best < 0) continue;
        slot[best].g = NULL; slot[best].act = NULL;
        facePend.s = best; facePend.g = want[w]; facePend.act = NULL; facePend.pix = want[w]->face + 512; facePend.pal = (const u16 *)want[w]->face; facePart = 0;
        return;
    }
}
// VBlank'in hemen basinda (3B motor 214. satirda dokulari okumaya baslar). 32 KB tek seferde bu sureye ancak
// sigiyor, tasarsa ayni bankadaki etiketler bir kare bos cikiyordu: her VBlank'te 8 KB yazilir.
#define FACE_PART (FACE_W * FACE_H / 4)
static void faceUpload(void)
{
    if (facePend.s < 0) return;
    int s = facePend.s;
    const Game *g = facePend.g;
    if (g && !g->face) { facePend.s = -1; return; }
    int v = REG_VCOUNT;
    if (v < 192 || v > 200) return;                                // gec kalindi: sonraki kareye
    glBindTexture(0, slot[s].img->textureID);
    if (facePart < 4) {
        u32 dst = (u32)glGetTexturePointer(slot[s].img->textureID);
        vu8 *cr = (vu8 *)0x04000240 + ((dst - 0x06800000) >> 17);  // A, B, D bankasinin denetim yazmaci
        u8 old = *cr;
        *cr = VRAM_ENABLE;                                         // LCD kipi: islemci/DMA yazabilir
        dmaCopyWords(3, facePend.pix + facePart * FACE_PART, (u8 *)dst + facePart * FACE_PART, FACE_PART);
        *cr = old;
        facePart++;
        return;
    }
    glColorSubTableNtr(0, 256, facePend.pal);
    facePend.s = -1;
    slot[s].g = g;
    slot[s].act = facePend.act;
    slot[s].used = frame;
}

// ---- dortgenler (tam sayi)
static inline void vtx(int x, int y, int z) { glVertex3v16(x, y, z); }
static void quadUV(const glImage *img, int x0, int yT, int x1, int yB, int z, u16 cT, u16 cB, int u0, int v0, int u1, int v1)
{
    if (img) glBindTexture(0, img->textureID); else glBindTexture(0, 0);
    if (img) { u0 += img->u_off; u1 += img->u_off; v0 += img->v_off; v1 += img->v_off; }
    glBegin(GL_QUADS);
    glColor(cT); glTexCoord2t16(inttot16(u0), inttot16(v0)); vtx(x0, yT, z);
    glColor(cB); glTexCoord2t16(inttot16(u0), inttot16(v1)); vtx(x0, yB, z);
    glTexCoord2t16(inttot16(u1), inttot16(v1)); vtx(x1, yB, z);
    glColor(cT); glTexCoord2t16(inttot16(u1), inttot16(v0)); vtx(x1, yT, z);
    glEnd();
}
static void sideFace(int xa, int ya, int xb, int yb, u16 c1, u16 c2)      // kalinlik kenari
{
    glBindTexture(0, 0);
    glBegin(GL_QUADS);
    glColor(c1); vtx(xa, ya, 0); vtx(xb, yb, 0);
    glColor(c2); vtx(xb, yb, -THICK); vtx(xa, ya, -THICK);
    glEnd();
}

static u16 reflBg = RGB15(2, 2, 5);

static void cart3D(const Game *g, Pose p, u16 col, int a, int refl)
{
    if (a <= 0) return;
    const CartGeo *q = geoOf(g);
    glPushMatrix();
    glTranslatef32(floattof32(p.x), floattof32(p.y), floattof32(p.z));
    int ry = deg(p.ry);
    if (p.rz != 0) glRotateZi(deg(p.rz));
    glRotateYi(ry);
    if (p.rx != 0) glRotateXi(deg(p.rx));
    int s = floattof32(p.s);
    glScalef32(s, s, s);

    // isik: kartus yana dondukce on yuz kararir, kenarlar parlar
    int c = abs(cosLerp((s16)ry)) >> 7;                            // 0..32
    u16 shellCol = mulColor(col, g->type == T_GB || g->type == T_GBC ? g->shell : C_WHITE);
    u16 front = mixI(col, C_BLACK, (32 - c) * 29 >> 6);
    u16 sFront = mixI(shellCol, C_BLACK, (32 - c) * 29 >> 6);
    const glImage *hq = faceOf(g);

    if (a >= 31) {                                                 // kalinlik: ust kenar basamakli, cizilmez
        u16 sideA = mixI(shellCol, C_BLACK, 11 + (c >> 2));
        u16 sideB = mixI(sideA, C_BLACK, 11);
        int L = q->L + INSET, R = q->R - INSET, T = q->T - INSET, B = q->B + V(0.02f);
        if (c < 16) {
            u16 back = mixI(shellCol, C_BLACK, 18);
            alpha(31); quadUV(q->shell, q->L, q->T, q->R, q->B, -THICK, back, back, q->u0, q->v0, q->u1, q->v1);
        }
        // yalniz kameraya bakan kenarlar: DS, eni sifira inen yuzeyi de cizgi olarak cizer (kenarda noktalar)
        float sy = sinLerp(ry) / 4096.0f, cy = cosLerp(ry) / 4096.0f;
        float sx = sinLerp(deg(p.rx)) / 4096.0f, cx = cosLerp(deg(p.rx)) / 4096.0f, k = p.s / 4096.0f;
        float ox = cy * p.x - sy * p.z, oy = sx * sy * p.x + cx * p.y + sx * cy * p.z;
        int all = p.rz != 0;
        if (all || ox + L * k > 0.03f) { alpha(31); sideFace(L, T, L, B, sideA, sideB); }
        if (all || ox + R * k < -0.03f) { alpha(31); sideFace(R, T, R, B, sideA, sideB); }
        if (all || oy + B * k > 0.03f) { alpha(31); sideFace(L, B, R, B, sideB, sideB); }
    }
    alpha(a);
    if (hq) quadUV(hq, q->L, q->T, q->R, q->B, 0, front, front, 0, 0, FACE_W, q->hqV);
    else {
        quadUV(q->shell, q->L, q->T, q->R, q->B, 0, sFront, sFront, q->u0, q->v0, q->u1, q->v1);
        alpha(a);
        if (g->label >= 0) {
            const glImage *l = labelImg[g->label];
            quadUV(l, q->lL, q->lT, q->lR, q->lB, V(0.006f), front, front, 0, 0, l->width, l->height);
        } else quadUV(NULL, q->lL, q->lT, q->lR, q->lB, V(0.006f), mixI(g->c1, C_BLACK, (32 - c) >> 1), mixI(g->c2, C_BLACK, (32 - c) >> 1), 0, 0, 0, 0);
    }

    // zemindeki kisa yansima (arka plan rengine erir)
    if (refl > 0) {
        int f = q->floor, end = f - REFL_LEN;
        u16 rt = mixI(col, C_BLACK, 10), rs = mixI(shellCol, C_BLACK, 10);
        alpha(refl);
        if (hq) {
            int h = q->T - q->B;
            quadUV(hq, q->L, f, q->R, end, 0, rt, reflBg, 0, (q->T - f) * q->hqV / h, FACE_W, (q->T - f - REFL_LEN) * q->hqV / h);
        } else {
            quadUV(q->shell, q->L, f, q->R, end, 0, rs, reflBg, q->u0, q->vf, q->u1, q->vr);
            int yT = 2 * f - q->lB, yB = 2 * f - q->lT;
            if (yB < end) yB = end;
            if (yT > yB) {
                int kT = (f - yT) * 32 / REFL_LEN, kB = (f - yB) * 32 / REFL_LEN;
                alpha(refl);
                if (g->label >= 0) {
                    const glImage *l = labelImg[g->label];
                    quadUV(l, q->lL, yT, q->lR, yB, V(0.006f), mixI(rt, reflBg, kT), mixI(rt, reflBg, kB),
                           0, l->height, l->width, l->height * (yB - 2 * f + q->lT) / (q->lT - q->lB));
                } else quadUV(NULL, q->lL, yT, q->lR, yB, V(0.006f), mixI(g->c2, reflBg, kT), mixI(g->c1, reflBg, kB), 0, 0, 0, 0);
            }
        }
    }
    glPopMatrix(1);
}

// Kaydirma seridindeki bir yuvanin duzeni (off: ortadan uzaklik, kesirli olabilir)
static Pose slotPose(float off)
{
    Pose p;
    float ao = fabsf(off), sg = off < 0 ? -1.0f : 1.0f;
    float near = clampf(ao, 0, 1), far = clampf(ao - 1, 0, 4);
    p.x = sg * (near * 2.05f + far * 0.85f);
    p.z = -CAM_D - near * 1.45f - far * 0.60f;
    p.y = CART_Y - near * 0.06f;
    p.ry = -sg * near * 62.0f;
    p.rx = 0;
    p.rz = 0;
    p.s = CART_S;
    return p;
}

// ------------------------------------------------------------------ arka plan (koyu, oyunun rengine burunen)
static float floorSy = 108;               // ortadaki kartusun zemin cizgisi (ekran y), animasyonlu
#define FLOOR_SY ((int)floorSy)

static float floorFor(const Game *g)
{
    return 96 - (CART_Y + geoOf(g)->floor / 4096.0f * CART_S) * CAM_F * 96 / CAM_D;
}

// yumusak nokta: merkez piksel, olcek 1/4096
static void spr(const glImage *img, int cx, int cy, int sx, int sy, u16 color, int a)
{
    if (a <= 0) return;
    glColor(color);
    alpha(a);
    glSpriteScaleXY(cx - ((img->width * sx) >> 13), cy - ((img->height * sy) >> 13), sx, sy, GL_FLIP_NONE, img);
    glColor(C_WHITE);
}

static void dust(int fade)              // yavasca yukselen, parildayan toz (fade 0..32)
{
    u16 col = mixI(C_WHITE, vivid(tintCur, 0.8f), 13);
    for (int i = 0; i < 12; i++) {
        u32 h = (u32)i * 2654435761u;
        int depth = 90 + (h >> 28) * 10;                             // 90..240 / 256
        int y = 192 - ((((h >> 16) & 255) * 192 + frame * (26 + (depth >> 2))) >> 8) % 200;
        int x = ((h >> 8) & 255) + ((sinLerp((s16)(frame * 58 + i * 5215)) * depth * 6) >> 20);
        int tw = ((5 * 256 + 6 * depth) * (154 + (sinLerp((s16)(frame * 227 + i * 8866)) * 102 >> 12)) >> 16) * fade >> 5;
        int s = 205 + (depth * 287 >> 8);
        spr(dotImg, x, y, s, s, col, tw);
    }
}

// fade: ortam isiginin gucu (0 = bos uzay), glow: kartusun arkasindaki isik
static void backdrop(float fade, float glow, float gx, float gy)
{
    u16 t = vivid(tintCur, 0.80f);
    u16 top = mixColor(C_BG0, t, 0.08f * fade);
    u16 hor = mixColor(RGB15(1, 1, 4), t, 0.28f * fade);
    reflBg = mixI(hor, C_BG1, 11);
    u16 bot = mixColor(C_BG1, t, 0.05f * fade);
    int fl = FLOOR_SY;
    alpha(31);
    glBoxFilledGradient(0, 0, 255, fl, top, hor, hor, top);
    alpha(31);
    glBoxFilledGradient(0, fl, 255, 191, hor, bot, bot, hor);

    // kartusun arkasindaki isik (yavasca nefes alir) + zemine dusen isik havuzu
    if (glow > 0) {
        int br = sinLerp((s16)(frame * 91));                         // -4096..4096, ~6 sn
        spr(glowImg, (int)gx, (int)gy - 4, FX(1.75f) + (br >> 4), FX(1.1f) + (br >> 5), t, (int)(17 * glow));
        spr(glowImg, (int)gx, fl + 2, FX(1.7f), FX(0.17f), mixI(t, C_WHITE, 10), (int)(14 * glow));
    }
    // ufuk cizgisi: ortada parlak, kenarlarda kaybolur
    if (fade > 0) {
        u16 hc = mixI(t, C_WHITE, 11);
        alpha((int)(14 * fade));
        glBoxFilledGradient(8, fl, 127, fl, hor, hor, hc, hc);
        alpha((int)(14 * fade));
        glBoxFilledGradient(128, fl, 247, fl, hc, hc, hor, hor);
    }
    dust((int)(fade * 32));
}

// Noktalardan halka (buyuk olceklerde bile puruzsuz)
static void dotRing(float cx, float cy, float rx, float ry, float s, u16 col, int a, float rot)
{
    if (a <= 0) return;
    int n = 40;
    for (int i = 0; i < n; i++) {
        float an = i * 6.2831853f / n + rot;
        sprite(dotImg, cx + cosf_(an) * rx, cy + sinf_(an) * ry, s, s, col, a);
    }
}

// ------------------------------------------------------------------ acilis animasyonu
// 0.00-1.38  bos uzay: yuzlerce parcacik girdap gibi merkeze akar, ustten isik huzmeleri iner
// 1.38-1.70  cekirdek patlar: flas, iki sok dalgasi, yatay (anamorfik) lens parlamasi
// 1.40-2.70  "GAME BOY micro" logosu 3B, kalinligiyla uzaktan donerek gelir
// 2.75-3.40  logonun uzerinden isik gecer, alt yazi harf aralikli belirir
// 3.55-4.00  logo kameraya dogru akip kaybolur -> kartuslar sirayla gelir (menu)
#define N_P 140

static void logo3D(float z, float y, float ry, float rx, float rz, float s, int a, float shine)
{
    if (a <= 0) return;
    glPushMatrix();
    glTranslatef32(0, floattof32(y), floattof32(z));
    if (rz != 0) glRotateZi(deg(rz));
    glRotateYi(deg(ry));
    if (rx != 0) glRotateXi(deg(rx));
    glScalef32(floattof32(s), floattof32(s), floattof32(s));
    // ekstruzyon: arkaya dogru koyulasan mavi katmanlar
    for (int k = 6; k >= 1; k--) {
        alpha(a);
        u16 c = mixColor(RGB15(8, 14, 31), C_BLACK, k * 0.11f);
        quad3(logoW, -2, 0.5f, 2, -0.5f, -k * 0.035f, c, mixColor(c, C_BLACK, 0.3f), 0);
    }
    alpha(a);
    quad3(logoW, -2, 0.5f, 2, -0.5f, 0, C_WHITE, RGB15(24, 27, 31), 0);
    if (shine > 0 && shine < 1) {
        float sx = -2.4f + 4.8f * shine;
        alpha((int)(a * 0.6f * sinf_(shine * 3.14159f)));
        quad3skew(dotImg, sx - 0.18f, 0.55f, sx + 0.18f, -0.55f, 0.3f, 0.01f, C_WHITE);
    }
    glPopMatrix(1);
}

static void (*bootTick)(void) = NULL;  // acilista yapilacak yukleme adimi (bitince NULL)
static u16 bootDoneTint = 0;
static void (*bootIdle)(void) = NULL;  // yukleme bittikten sonra bos sureyi doldurur (diger oyunlarin gorselleri)
static void bootAnimation(void)
{
    static float pa[N_P], pr[N_P], pw[N_P];
    static u16 pc[N_P];
    u32 rnd = 0x9E3779B9;
    for (int i = 0; i < N_P; i++) {
        rnd = rnd * 1103515245 + 12345;
        pa[i] = (rnd >> 8 & 0xFFFF) / 65536.0f * 6.2831853f;
        rnd = rnd * 1103515245 + 12345;
        pr[i] = 90 + (rnd >> 8 & 0xFFFF) / 65536.0f * 150;
        rnd = rnd * 1103515245 + 12345;
        pw[i] = 1.6f + (rnd >> 8 & 0xFFFF) / 65536.0f * 1.8f;
        int k = (rnd >> 20) & 3;
        pc[i] = k == 0 ? C_VIOLET : (k == 1 ? C_WHITE : C_CYAN);
    }
    u16 gameTint = tintCur;
    tintCur = RGB15(8, 13, 30);        // acilista notr mavi ortam isigi
    const int LEN = 240;               // 4 sn
    for (int f = 0; f < LEN; f++) {
        scanKeys();
        if (bootTick) bootTick();      // kart okuma: karede bir kucuk adim (animasyon akarken)
        if (!bootTick && f > 15 && (keysDown() & (KEY_A | KEY_B | KEY_START | KEY_TOUCH))) break;
        float t = f / 60.0f;

        // ---- logo konumu (3B)
        float c = span(t, 1.40f, 2.70f);
        float k = easeOut5(c);
        float out = easeIn(span(t, 3.55f, 4.0f));
        float lz = lerpf(-26.0f, -CAM_D, k) + out * 1.6f;
        float ly = lerpf(-0.1f, 0.22f, easeOut(c)) + out * 0.25f;
        float lry = (1 - k) * 540, lrx = (1 - k) * -22, lrz = (1 - k) * 16;
        float gx, gy;
        project(0, ly, lz, &gx, &gy);

        // ---- 1) arka plan
        beginBack();
        float amb = easeInOut(span(t, 1.5f, 2.9f));
        backdrop(amb, amb * (1 - out), 128, gy + 10);

        float rays = span(t, 0.15f, 0.8f) * (1 - span(t, 2.3f, 3.3f));
        if (rays > 0) {
            float sw = sinf_(t * 0.9f) * 22;
            u16 rc = C_CYAN;
            tri(128 + (int)sw, -12, 40 + (int)sw * 2, 192, 120 + (int)sw * 2, 192, rc, C_BG0, C_BG0, (int)(9 * rays));
            tri(128 - (int)sw, -12, 136 - (int)sw * 2, 192, 216 - (int)sw * 2, 192, mixColor(rc, C_VIOLET, 0.5f), C_BG0, C_BG0, (int)(7 * rays));
            tri(128, -12, 104, 192, 152, 192, C_WHITE, C_BG0, C_BG0, (int)(6 * rays));
        }

        for (int i = 0; i < N_P; i++) {
            float x, y, x2, y2;
            int a;
            float s = 0.07f + (i & 3) * 0.025f;
            if (t < 1.38f) {
                float q = clampf(t / 1.38f, 0, 1), q2 = clampf(t / 1.38f - 0.045f, 0, 1);
                float r = pr[i] * (1 - q * q), r2 = pr[i] * (1 - q2 * q2);
                float an = pa[i] + q * q * pw[i], an2 = pa[i] + q2 * q2 * pw[i];
                x = 128 + cosf_(an) * r; y = 92 + sinf_(an) * r * 0.78f;
                x2 = 128 + cosf_(an2) * r2; y2 = 92 + sinf_(an2) * r2 * 0.78f;
                a = (int)(26 * span(t, 0.0f, 0.5f) * (0.5f + 0.5f * (1 - r / pr[i])));
            } else {
                float e = t - 1.38f;
                float rb = 30 + pr[i] * 1.1f;
                float r = rb * easeOut(e / 1.3f), r2 = rb * easeOut((e - 0.05f) / 1.3f);
                float an = pa[i] + pw[i] + e * 0.5f;
                x = 128 + cosf_(an) * r; y = 92 + sinf_(an) * r * 0.78f;
                x2 = 128 + cosf_(an) * r2; y2 = 92 + sinf_(an) * r2 * 0.78f;
                a = (int)(28 * (1 - span(e, 0.25f, 1.4f)));
            }
            if (a <= 0) continue;
            sprite(dotImg, x2, y2, s * 0.8f, s * 0.8f, pc[i], a / 2);
            sprite(dotImg, x, y, s, s, pc[i], a);
        }

        float core = easeIn(span(t, 0.45f, 1.40f)) * (1 - span(t, 1.40f, 1.75f));
        if (core > 0) {
            sprite(dotImg, 128, 92, 1 + 4.5f * core, 1 + 4.0f * core, C_CYAN, (int)(18 * core));
            sprite(dotImg, 128, 92, 0.4f + 1.4f * core, 0.4f + 1.4f * core, C_WHITE, (int)(30 * core));
        }
        // logonun arkasindaki genis parlama
        if (c > 0) sprite(dotImg, gx, gy, 3 + 5 * k, 1.5f + 2.2f * k, C_ACCENT, (int)(13 * span(c, 0, 0.3f) * (1 - out)));
        end2D();

        // ---- 2) 3B logo
        begin3D();
        if (c > 0) logo3D(lz, ly, lry, lrx, lrz, 0.82f, (int)(31 * (1 - out)), span(t, 2.75f, 3.40f));

        // ---- 3) on katman
        beginFront();
        float fl = (t >= 1.38f) ? 1 - span(t, 1.38f, 1.68f) : 0;
        if (fl > 0) box(0, 0, 255, 191, C_WHITE, (int)(30 * fl * fl));
        float sw1 = span(t, 1.38f, 2.15f), sw2 = span(t, 1.50f, 2.35f);
        if (sw1 > 0 && sw1 < 1) {
            float r = easeOut(sw1);
            dotRing(128, 92, 8 + r * 170, 6 + r * 130, 0.30f + 0.2f * r, C_CYAN, (int)(26 * (1 - r)), r * 0.6f);
        }
        if (sw2 > 0 && sw2 < 1) {
            float r = easeOut(sw2);
            dotRing(128, 92, 6 + r * 110, 5 + r * 85, 0.18f + 0.1f * r, C_WHITE, (int)(24 * (1 - r)), -r * 0.4f);
        }
        float lf = (t >= 1.36f) ? 1 - span(t, 1.36f, 2.3f) : span(t, 1.1f, 1.36f);
        if (lf > 0) {
            sprite(dotImg, 128, 92, 16 * (0.5f + 0.5f * lf), 0.30f, C_CYAN, (int)(22 * lf));
            sprite(dotImg, 128, 92, 10 * (0.5f + 0.5f * lf), 0.10f, C_WHITE, (int)(30 * lf));
            for (int g = 1; g <= 3; g++) {
                float d = g * 0.45f;
                sprite(dotImg, 128 + 70 * d, 92 + 40 * d, 0.5f * g, 0.5f * g, g == 2 ? C_VIOLET : C_CYAN, (int)(8 * lf));
            }
        }
        // alt yazi
        float st = span(t, 2.95f, 3.35f) * (1 - span(t, 3.5f, 3.8f));
        if (st > 0) {
            int lw = (int)(74 * easeOut(span(t, 2.95f, 3.35f)));
            int yy = (int)gy + 30;
            box(128 - lw, yy, 128 + lw, yy, C_ACCENT, (int)(31 * st));
            drawTextSp(0, 128, yy + 5 + (int)(6 * (1 - st)), "DUAL SCREEN EDITION", C_MUTED, (int)(31 * st), 1, 2);
        }
        end2D();
        int v = REG_VCOUNT;                // karede bos sure varsa: diger gorselleri onden oku
        if (!bootTick && bootIdle && (v < 40 || v >= 192)) bootIdle();
        endFrame();
    }
    while (bootTick) bootTick();      // animasyon atlandiysa yuklemeyi bitir
    tintCur = bootDoneTint ? bootDoneTint : gameTint;
}


// ================================================================== ozel sahne: Giratina (Pokemon Platinum)
// Oyun secilip durulunca: kartus yana cekilir, zeminde golge yayilir, golgeden kirmizi gozlu siluet yukselir,
// renkleri asagidan yukari acilir. Hicbir girdi beklemez; baska oyuna gecilince golgeye geri coker.
typedef struct { s16 x, y, z; u16 c; } GVtx;
typedef struct { const GVtx *v; int quads, tris; s16 px, py, pz; } GPart;
#define BOSS_WAIT  22                   // durduktan sonra baslama gecikmesi (kare)
#define BOSS_FULL  150                  // renklerin tamamen acildigi an
static int bossT = 0;                   // sahnenin suresi (kare)
static int bossKind = 1;                // 1: Giratina, 2: Ho-Oh, 3: hazir model (_glb.txt), 4: Pikachu (_pika.txt), 5: Link (_link.txt), 6: tren ve Link (_st.txt), 7..23: oteki oyunlarin karakterleri (_ch.txt)
static int bossOut = 0;                 // sahne kapaniyor
static float bossK = 0;                 // 1: sahnede, 0: yok (cikarken azalir)
static float bossQuake = 0;              // kukremede kartusun sarsintisi (piksel)
static float bossE = 0;                 // kartuslarin yana cekilmesi 0..1
#define ROAR_LEN 104
static int bossRoar = 0;                // kukreme (kare, ROAR_LEN'den geri sayar)
#define BOSS_SHIFT 1.06f                // kartusun sola kaymasi (dunya birimi; 66 piksel)
#define BOSS_X 0.90f
#define BOSS_Z (-5.35f)

// bekleme dongusu: kartusa bakar, kanat cirpip havalanir, sonunda yeniden kukrer
#define BOSS_CYC 620
static inline int bossCyc(void) { int k = bossT - BOSS_WAIT - BOSS_FULL - ROAR_LEN; return k < 0 ? -1 : k % BOSS_CYC; }
static inline int bossIdle(int k) { return bossCyc() == k; }
static inline float bossAct(float a, float b) { float c = bossCyc(); return c < 0 ? 0 : easeInOut(span(c, a, a + 28)) * (1 - easeInOut(span(c, b - 28, b))); }

static void actPick(int kind);           // sahneyi iste (_scenes.txt)
static int actLoaded(int kind);
static int topWork = 0;                  // ust ekran kayiyor ya da zemini eriyor: agir sahneler (1..4) bitmesini bekler
static void bossStep(int want)          // want: istenen sahne, 0: yok
{
    if (want && want != bossKind) {     // once oteki sahne kapanir
        if (bossK <= 0) { bossKind = want; bossT = 0; bossRoar = 0; }
        else want = 0;
    }
    bossOut = !want;
    if (want) {
        if (bossT == 3) actPick(bossKind);
        int rdy = bossT < 3 || bossT > BOSS_WAIT || (actLoaded(bossKind) && !(bossKind <= 4 && topWork));
        if (bossT < 30000 && !(bossT == BOSS_WAIT && !(rdy && actReady()))) bossT++;      // kart okunana kadar bekler
        if (bossT > BOSS_WAIT) bossK = bossK > 0.94f ? 1 : bossK + 0.06f;
        if (bossT == BOSS_WAIT + BOSS_FULL - 6) bossRoar = ROAR_LEN;
    } else {
        bossK -= bossKind <= 4 ? 0.10f : 0.07f;
        if (bossK <= 0) { bossK = 0; bossT = 0; bossRoar = 0; actPick(0); }
    }
    if (want && bossIdle(BOSS_CYC - 1)) bossRoar = ROAR_LEN;
    int rt = ROAR_LEN - bossRoar;
    bossQuake = bossRoar > 0 && rt > 26 && rt < 70 ? (70 - rt) * (bossKind == 23 ? 0.03f : bossKind >= 7 ? 0.0f : bossKind == 6 ? 0.01f : bossKind == 5 ? 0.02f : bossKind == 4 ? 0.05f : bossKind == 3 ? 0.06f : bossKind == 2 ? 0.045f : 0.09f) * bossK * sinf_(frame * 1.9f) : 0;
    float e = bossT > BOSS_WAIT && want ? 1 : 0;
    bossE += (e - bossE) * (want ? 0.09f : 0.20f);
    if (bossE < 0.002f) bossE = 0;
    if (bossRoar > 0) bossRoar--;
}
static inline float bossSpan(float a, float b) { return span((float)(bossT - BOSS_WAIT), a, b); }

// kenari sicrayan golge lekesi
static void bossBlob(int cx, int cy, float rx, float ry, int seed, u16 c)
{
    enum { N = 18 };
    int px[N], py[N];
    alpha(31);                          // tek cokgen kimligi: saydam isiklarla cakismasin
    if (rx < 1.5f) return;
    for (int i = 0; i < N; i++) {
        int an = i * 65536 / N;
        float k = 1 + (sinLerp((s16)(an * 3 + seed * 7919)) * 0.16f + sinLerp((s16)(an * 7 + seed * 4001 + frame * 160)) * 0.13f) / 4096.0f;
        px[i] = cx + (int)(cosLerp((s16)an) * rx * k / 4096);
        py[i] = cy + (int)(sinLerp((s16)an) * ry * k / 4096);
    }
    for (int i = 0; i < N; i++) { int j = (i + 1) % N; glTriangleFilled(cx, cy, px[i], py[i], px[j], py[j], c); }
}

// golgeden cikan kivranan kol: dibi kalin, ucu ince
static void bossArm(int x0, int y0, float len, int seed, float lean, u16 c)
{
    enum { N = 8 };
    if (len < 4) return;
    float x = x0, y = y0, st = len / N, t = frame / 60.0f;
    int lx = 0, ly = 0, rx = 0, ry = 0;
    alpha(31);
    for (int i = 0; i <= N; i++) {
        float an = lean + sinf_(t * 2.6f + seed * 1.7f + i * 0.55f) * (0.10f + i * 0.13f);
        float w = (1 - i / (float)N) * (3.2f + len * 0.05f), c1 = sinf_(an + 1.5708f), s1 = sinf_(an);
        int ax = (int)(x - c1 * w), ay = (int)(y - s1 * w), bx = (int)(x + c1 * w), by = (int)(y + s1 * w);
        if (i) { glTriangleFilled(lx, ly, rx, ry, bx, by, c); if (i < N) glTriangleFilled(lx, ly, bx, by, ax, ay, c); }
        lx = ax; ly = ay; rx = bx; ry = by;
        x += s1 * st; y -= c1 * st;
    }
}

static float bossFeetY(void) { return FLOOR_SY + 14; }          // ayaklarin ekran satiri
static float bossScreenX(void) { return 128 + BOSS_X * CAM_F * 96 / -BOSS_Z; }

// arka katman: zemin grilesir, golge yayilir
static void giBack(void)
{
    if (bossK <= 0) return;
    float g = bossSpan(0, 40) * bossK, full = bossSpan(95, BOSS_FULL);
    int fl = FLOOR_SY, sx = (int)bossScreenX(), fy = (int)bossFeetY();
    u16 hi = mixColor(RGB15(17, 16, 19), RGB15(15, 10, 19), full), lo = mixColor(RGB15(6, 6, 7), RGB15(5, 3, 8), full);
    alpha((int)(27 * g));
    if (g > 0.03f) glBoxFilledGradient(0, 0, 255, fl, lo, hi, hi, lo);
    alpha((int)(27 * g));
    if (g > 0.03f) glBoxFilledGradient(0, fl, 255, 191, hi, lo, lo, hi);
    spr(glowImg, sx, fy - 58, FX(1.7f), FX(1.35f), mixColor(RGB15(24, 23, 26), RGB15(22, 13, 24), full), (int)(17 * g));
    u16 ink = RGB15(1, 0, 2);
    float r = easeOut(bossSpan(2, 46)) * bossK;
    bossBlob(sx, fy + 1, 84 * r, 15 * r, 1, ink);
    static const s8 sp[5][4] = { { -98, 10, 13, 4 }, { 62, 24, 15, 5 }, { -52, 28, 17, 5 }, { 14, 34, 11, 4 }, { 74, -7, 9, 2 } };
    for (int i = 0; i < 5; i++) {
        float q = easeOut(bossSpan(14 + i * 5, 34 + i * 5)) * bossK;
        bossBlob(sx + sp[i][0], fy + sp[i][1], sp[i][2] * q, sp[i][3] * q, i + 2, ink);
    }
    // kollar: once uzanip Giratina'yi cikarir, renkler acilinca kisalip yerde kivranir
    static const s8 ar[6][3] = { { -74, 2, -28 }, { -48, 8, -12 }, { -18, 10, 6 }, { 24, 10, -5 }, { 54, 7, 14 }, { 78, 1, 30 } };
    for (int i = 0; i < 6; i++) {
        float q = easeOut(bossSpan(16 + i * 4, 52 + i * 4)) * (1 - 0.72f * full) * bossK;
        bossArm(sx + ar[i][0], fy + ar[i][1], (64 + (i * 37) % 34) * q, i, ar[i][2] / 57.0f, ink);
    }
    // kukreme: yerden savrulan golge parcalari
    int rt = ROAR_LEN - bossRoar - 26;
    if (bossRoar > 0 && rt > 0 && rt < 50) {
        alpha(31);
        for (int i = 0; i < 14; i++) {
            float vx = (i - 6.5f) * 0.42f + ((i * 5) % 3 - 1) * 0.3f, vy = 1.9f + (i * 7) % 5 * 0.35f;
            int x = sx + (int)((i - 6.5f) * 9 + vx * rt), y = fy + 4 - (int)(vy * rt - 0.062f * rt * rt), z = 2 + (i * 3) % 4, an = rt * (900 + i * 130);
            if (y > fy + 24) continue;
            int cx = cosLerp((s16)an) * z >> 12, sn = sinLerp((s16)an) * z >> 12;
            glTriangleFilled(x + cx, y + sn, x - sn, y + cx, x - cx * 2, y - sn * 2, i % 3 ? ink : RGB15(20, 2, 6));
        }
    }
    // golgeden yukselen parcaciklar
    float w = bossSpan(18, 40) * (1 - 0.6f * full) * bossK;
    for (int i = 0; i < 9 && w > 0; i++) {
        int life = (frame * 2 + i * 41) % 96;
        int x = sx - 84 + (i * 53) % 168 + (sinLerp((s16)(frame * 300 + i * 9000)) >> 10);
        spr(dotImg, x, fy - life, FX(0.22f), FX(0.30f), ink, (int)(26 * w * (1 - life / 96.0f)));
    }
}

typedef struct { int mode, k, front; } BossTint;                // mode 0: oldugu gibi, 1: tek karisim, 2: asagidan yukari
static u16 bossSh = RGB15(1, 0, 2);

ITCM_CODE ARM_CODE static u16 bossCol(u32 c, int y, const BossTint *t)
{
    int k = t->k;                                               // 0: renk, 32: golge
    if (t->mode == 2) {
        int d = y - t->front;                                   // cephenin ustu golge, alti renk; sinir kor gibi
        k = d <= 0 ? 0 : d >= 1024 ? 32 : d >> 5;
        if (d > -700 && d < 500) {
            int q = d < 0 ? (d + 700) >> 5 : (500 - d) >> 5;    // 0..21
            u32 h = RGB15(31, 7, 12);
            return ((((c & 0x7C1F) * (32 - q) + (h & 0x7C1F) * q) >> 5) & 0x7C1F) | ((((c & 0x3E0) * (32 - q) + (h & 0x3E0) * q) >> 5) & 0x3E0);
        }
    }
    return ((((c & 0x7C1F) * (32 - k) + (bossSh & 0x7C1F) * k) >> 5) & 0x7C1F) | ((((c & 0x3E0) * (32 - k) + (bossSh & 0x3E0) * k) >> 5) & 0x3E0);
}
// koselerde bukulme (2048 = 1 birim): boyun yukari dogru, kuyruk geriye dogru, kanat zari dalga
static struct { int by, bz, nx, nz, tx, ty, tp, wa, wp; } bend;
#define BEND_Y 2867
#define BEND_Z (-2700)
ITCM_CODE ARM_CODE static void bossBend(int kind, int *x, int *y, int *z)
{
    if (kind == 1) {
        int h = *y - bend.by, q = bend.bz - *z;
        if (h > 0) { h = h * h >> 11; *x += h * bend.nx >> 12; *z += h * bend.nz >> 12; }
        if (q > 0) {
            int q2 = q * q >> 11, a = bend.tp + (*z << 2);
            *x += (q2 * bend.tx >> 12) * sinLerp((s16)a) >> 12;
            *y += (q2 * bend.ty >> 12) * (4096 + sinLerp((s16)(a + 9000))) >> 12;
        }
    } else if (kind == 3) {                                     // yelpaze kuyruk: asagi dogru
        int d = -*y;
        if (d > 0) { int q2 = d * d >> 11, a = bend.tp + (d << 2); *x += (q2 * bend.tx >> 12) * sinLerp((s16)a) >> 12; *z += (q2 * bend.ty >> 12) * sinLerp((s16)(a + 7000)) >> 12; }
    } else {
        int d = *x < 0 ? -*x : *x;
        *z += (d * bend.wa >> 12) * sinLerp((s16)(bend.wp + d * 11 - *y * 5)) >> 12;
    }
}
ITCM_CODE ARM_CODE static void bossVerts(const GVtx *v, int n, int py, const BossTint *t, int kind)
{
    for (; n > 0; n--, v++) {
        int x = v->x, y = v->y, z = v->z;
        GFX_COLOR = t->mode ? bossCol(v->c, y + py, t) : v->c;
        if (kind) bossBend(kind, &x, &y, &z);
        GFX_VERTEX16 = (u16)x | (u32)(u16)y << 16;
        GFX_VERTEX16 = (u16)z;
    }
}
// parca: once ust parcanin (varsa) sonra kendi donusu
static void pivotDraw(const GPart *p, float rx, float ry, float rz)
{
    glTranslatef32(p->px, p->py, p->pz);
    if (rz != 0) glRotateZi(deg(rz));
    if (ry != 0) glRotateYi(deg(ry));
    if (rx != 0) glRotateXi(deg(rx));
}
static void partDraw(const GPart *p, int kind, const BossTint *t)
{
    glBegin(GL_QUADS);
    bossVerts(p->v, p->quads * 4, p->py, t, kind);
    glEnd();
    glBegin(GL_TRIANGLES);
    bossVerts(p->v + p->quads * 4, p->tris * 3, p->py, t, kind);
    glEnd();
}

static float bossEyeX, bossEyeY, bossEyeA;                      // gozlerin ekrandaki yeri (isik icin)

static void giDraw(void);                                        // _gira.txt (karttan okunan model)

// on katman: gozlerin kizil isigi, kukreme halkasi
static void giFront(void)
{
    int ft = ROAR_LEN - bossRoar - 26;                          // kizil parlama
    if (bossRoar > 0 && ft >= 0 && ft < 14 && bossK > 0) box(0, 0, 255, 191, RGB15(31, 4, 8), (14 - ft) * 5 / 14);
    if (bossEyeA > 0) {
        int x = (int)bossEyeX, y = (int)bossEyeY;
        spr(glowImg, x, y, FX(0.42f), FX(0.20f), RGB15(31, 3, 6), (int)(20 * clampf(bossEyeA, 0, 1)));
        spr(dotImg, x - 4, y, FX(0.20f), FX(0.16f), RGB15(31, 14, 12), (int)(27 * clampf(bossEyeA, 0, 1)));
        spr(dotImg, x + 4, y, FX(0.20f), FX(0.16f), RGB15(31, 14, 12), (int)(27 * clampf(bossEyeA, 0, 1)));
    }
    int rt = ROAR_LEN - bossRoar - 26;                          // agzin acildigi an
    if (bossRoar > 0 && rt > 0 && rt < 44 && bossK > 0) {
        float r = easeOut(rt / 44.0f);
        dotRing((int)bossEyeX, (int)bossEyeY + 6, 12 + r * 130, 10 + r * 95, 0.30f + 0.2f * r, RGB15(31, 6, 10), (int)(26 * (1 - r)), r * 0.5f);
    }
}

// ================================================================== ozel sahne: Ho-Oh (Pokemon HeartGold)
// Mavi gok, beyaz bulutlar; Ho-Oh kuyrugundan yildizlar dokerek uzaktan sola ucar,
// donup saga gelir ve kartusa (sola) bakarak havada asili kalir.
#include "hooh.h"
#define HO_X 1.10f
#define HO_Y (-0.06f)
#define HO_Z (-5.35f)
#define HO_LAND 136.0f                  // yerine vardigi an
#define HO_C0 300                       // bekleme dongusunde kartusun arkasindan attigi tur
#define HO_C1 470
typedef struct { float x, y, z, yaw, air; } HoPos;              // air: 1 ucusta (one yatik), 0 asili

// konum yalniz zamana bagli: yildiz izi ayni islevin gecmisinden cizilir
static HoPos hoPos(float tf)
{
    static const float key[6][5] = {                            // an, x, y, z, yon
        { 0, 12.0f, 1.9f, -14.5f, -88 }, { 30, 4.7f, 1.7f, -11.6f, -86 }, { 58, 1.05f, 1.2f, -9.4f, -72 },
        { 84, 0.85f, 0.7f, -7.4f, 6 }, { 108, 1.95f, 0.15f, -5.8f, 18 }, { HO_LAND, HO_X, HO_Y, HO_Z, -50 } };
    HoPos p = { HO_X, HO_Y, HO_Z, -50, 0 };
    if (tf < 0) tf = 0;
    if (tf < HO_LAND) {
        int i = 0;
        while (i < 4 && tf >= key[i + 1][0]) i++;
        float h = key[i + 1][0] - key[i][0], u = (tf - key[i][0]) / h, v[4];
        for (int c = 0; c < 4; c++) {                           // Hermite; varista hiz sifir
            float a = key[i][c + 1], b = key[i + 1][c + 1];
            float ma = i ? (b - key[i - 1][c + 1]) / (key[i + 1][0] - key[i - 1][0]) : (b - a) / h;
            float mb = i < 4 ? (key[i + 2][c + 1] - a) / (key[i + 2][0] - key[i][0]) : 0;
            float u2 = u * u, u3 = u2 * u;
            v[c] = (2 * u3 - 3 * u2 + 1) * a + (u3 - 2 * u2 + u) * h * ma + (3 * u2 - 2 * u3) * b + (u3 - u2) * h * mb;
        }
        p.x = v[0]; p.y = v[1]; p.z = v[2]; p.yaw = v[3];
        p.air = 1 - easeInOut(span(tf, 92, HO_LAND));
        return p;
    }
    int c = (int)tf - BOSS_FULL - ROAR_LEN;
    if (c < 0) return p;
    float cf = c % BOSS_CYC, q = easeInOut(span(cf, HO_C0, HO_C1));
    if (q > 0 && q < 1) {
        float th = q * 6.2831853f;
        p.x -= 1.75f * sinf_(th); p.z -= 1.75f * (1 - cosf_(th)); p.y += 0.30f * sinf_(q * 3.14159f);
        p.yaw -= 360 * q;
        p.air = easeInOut(span(cf, HO_C0, HO_C0 + 36)) * (1 - easeInOut(span(cf, HO_C1 - 40, HO_C1)));
    }
    return p;
}

static float hoSX, hoSY;                                        // govdenin ekrandaki yeri
static float hoPh = 0;                                          // kanat evresi
#define HO_S 0.76f
static struct { HoPos p; float hx, tx, roar, wind, look, glide, brake, hang, flap, tip, yaw, pitch, bank, m[9]; } hs;

static void hoPose(float tf)
{
    float t = frame / 60.0f, rt = ROAR_LEN - bossRoar, cyc = tf - BOSS_FULL - ROAR_LEN;
    HoPos p = hoPos(tf);
    hs.roar = bossRoar > 0 ? easeInOut(span(rt, 22, 36)) * (1 - easeInOut(span(rt, 68, 90))) : 0;
    hs.wind = bossRoar > 0 ? easeInOut(span(rt, 0, 16)) * (1 - easeInOut(span(rt, 18, 30))) : 0;
    hs.look = bossAct(70, 220);
    hs.glide = tf < HO_LAND ? bossSpan(54, 68) * (1 - bossSpan(90, 102)) : cyc > 0 ? bossAct(HO_C0 + 45, HO_C1 - 25) : 0;    // donerken kanat acik suzulur
    hs.brake = bossSpan(106, 120) * (1 - bossSpan(HO_LAND, HO_LAND + 14));              // yerine gelirken gucle cirpar
    hoPh += 0.088f + 0.07f * p.air + 0.09f * hs.brake + 0.12f * hs.roar;
    if (hoPh > 6.2831853f) hoPh -= 6.2831853f;
    hs.hang = 1 - p.air;
    float amp = (25 + 9 * hs.brake + 6 * p.air) * (1 - 0.88f * hs.glide) * (1 - 0.65f * hs.roar), base = 27 * hs.hang + 20 * p.air * (1 - hs.glide) + 6 * p.air + 26 * hs.roar - 22 * hs.wind;
    hs.flap = base + amp * sinf_(hoPh);
    hs.tip = 6 + 20 * sinf_(hoPh - 1.05f) * (1 - 0.85f * hs.glide) * (1 - 0.5f * hs.roar) + 8 * hs.roar;
    float dy = hoPos(tf + 2).yaw - hoPos(tf - 2).yaw;           // donuse yatar
    if (dy > 180) dy -= 360; else if (dy < -180) dy += 360;
    hs.bank = clampf(-1.9f * dy, -30, 30) * p.air;
    p.y += hs.hang * (0.060f * sinf_(hoPh - 2.4f) + 0.035f * sinf_(t * 1.1f)) + 0.05f * hs.roar;
    p.x += hs.hang * 0.03f * sinf_(t * 0.8f) + hs.roar * 0.012f * ((frame & 2) ? 1 : -1);
    if (bossOut) { float o = (1 - bossK) * (1 - bossK); p.x += 2.6f * o; p.y += 1.9f * o; }     // yukari ucup gider
    hs.yaw = p.yaw + hs.hang * (4 * sinf_(t * 0.7f) - 8 * hs.look);
    hs.pitch = 58 * p.air + 4 * sinf_(hoPh - 1.5f) * hs.hang - 9 * hs.wind + 5 * hs.roar - 14 * hs.brake;
    hs.p = p;
    hs.hx = -50 * p.air - 4 * sinf_(hoPh - 1.5f) * hs.hang + 3 * sinf_(t * 1.7f) + 14 * hs.wind - 22 * hs.roar + 12 * hs.look;     // bas ve kuyruk egimi
    hs.tx = 10 * sinf_(hoPh - 2.2f) * hs.hang - 12 * p.air + 10 * hs.brake;
    float cy = cosLerp(deg(hs.yaw)) / 4096.0f, sy = sinLerp(deg(hs.yaw)) / 4096.0f, cx = cosLerp(deg(hs.pitch)) / 4096.0f, sx = sinLerp(deg(hs.pitch)) / 4096.0f;
    float cz = cosLerp(deg(hs.bank)) / 4096.0f, sz = sinLerp(deg(hs.bank)) / 4096.0f;   // Ry * Rx * Rz
    hs.m[0] = cy * cz + sy * sx * sz; hs.m[1] = -cy * sz + sy * sx * cz; hs.m[2] = sy * cx;
    hs.m[3] = cx * sz;                hs.m[4] = cx * cz;                 hs.m[5] = -sx;
    hs.m[6] = -sy * cz + cy * sx * sz; hs.m[7] = sy * sz + cy * sx * cz; hs.m[8] = cy * cx;
}
// model noktasi -> ekran
static void hoPt(float x, float y, float z, float *sx, float *sy)
{
    const float *m = hs.m;
    project(hs.p.x + HO_S * (m[0] * x + m[1] * y + m[2] * z), hs.p.y + HO_S * (m[3] * x + m[4] * y + m[5] * z), hs.p.z + HO_S * (m[6] * x + m[7] * y + m[8] * z), sx, sy);
}
static void hoDisc(int cx, int cy, int rx, int ry, int n, int arc, u16 c)       // arc: 32768 tam, 16384 yarim daire
{
    int px = cx + rx, py = cy;
    for (int i = 1; i <= n; i++) {
        int an = i * arc / n, x = cx + (rx * cosLerp((s16)an) >> 12), y = cy + (ry * sinLerp((s16)an) >> 12);
        glTriangleFilled(cx, cy, px, py, x, y, c);
        px = x; py = y;
    }
}

// kuyruktan dokulen dort koseli yildizlar; her biri dogdugu yerde kalir, parildayarak suzulur
static void hoStars(float tf, float k)
{
    enum { N = 13, EV = 6 };
    static struct { int id; float x, y, px; } born[N];          // dogum yeri bir kez hesaplanir
    int T = (int)tf;
    for (int i = 0; i < N; i++) {
        int age = i * EV + T % EV, id = (T - age) / EV;
        if (T - age < 4) break;
        int sl = id % N;
        if (born[sl].id != id + 1) {
            HoPos b = hoPos(T - age - 3);
            float px = CAM_F * 96 / -b.z, h = 1 - b.air;
            u32 q = (u32)id * 2654435761u;
            project(b.x + h * 0.75f, b.y - h * 0.95f, b.z, &born[sl].x, &born[sl].y);
            born[sl].x += ((int)(q >> 24) - 128) * px * 0.0065f; born[sl].y += ((int)(q >> 16 & 255) - 128) * px * 0.0050f;
            born[sl].px = px; born[sl].id = id + 1;
        }
        float x = born[sl].x, y = born[sl].y + age * 0.30f, px = born[sl].px;
        u32 q = (u32)id * 2654435761u;
        float l = age / (float)(N * EV), tw = 0.55f + 0.45f * sinf_(age * 0.33f + id), z = (2.6f + px * 0.13f + (q >> 8 & 3) * 0.6f) * tw * (1 - l * l);
        if (z < 1) continue;
        int X = (int)x, Y = (int)y, Z = (int)(z + 0.5f), w = Z > 4 ? 2 : 1;
        u16 c = id & 1 ? RGB15(31, 31, 31) : RGB15(23, 30, 31);
        spr(dotImg, X, Y, FX(z * 0.055f), FX(z * 0.055f), RGB15(18, 28, 31), (int)(17 * k * (1 - l)));
        alpha(31);
        glTriangleFilled(X, Y - Z, X + w, Y, X - w, Y, c); glTriangleFilled(X, Y + Z, X - w, Y, X + w, Y, c);
        glTriangleFilled(X - Z, Y, X, Y - w, X, Y + w, c); glTriangleFilled(X + Z, Y, X, Y + w, X, Y - w, c);
    }
}

static void hoBack(void)
{
    if (bossK <= 0) return;
    float tf = bossT - BOSS_WAIT, g = bossSpan(0, 34) * bossK, near = bossSpan(84, HO_LAND) * bossK;
    int fl = FLOOR_SY, a = (int)(30 * g);
    if (tf < 0) tf = 0;
    hoPose(tf);
    project(hs.p.x, hs.p.y, hs.p.z, &hoSX, &hoSY);
    if (g > 0.03f) {
        u16 top = RGB15(2, 10, 23), mid = RGB15(11, 21, 30), dark = RGB15(1, 4, 11), flr = RGB15(8, 16, 25);
        alpha(a); glBoxFilledGradient(0, 0, 255, fl, top, mid, mid, top);
        alpha(a); glBoxFilledGradient(0, fl, 255, 191, flr, dark, dark, flr);
        // beyaz bulutlar: duz tabanli, tombul; yavasca saga suzulur
        static const s16 cl[3][4] = { { 40, 0, 20, 10 }, { 170, 4, 27, 7 }, { 300, -62, 13, 14 } };       // x, ufka gore y, boy, hiz
        for (int i = 0; i < 3; i++) {
            int x = (cl[i][0] + frame * cl[i][3] / 100) % 380 - 60, y = fl + cl[i][1];
            float z = cl[i][2];
            spr(glowImg, x, y - (int)(z * 0.5f), FX(z * 0.075f), FX(z * 0.040f), C_WHITE, (int)(14 * g));
            alpha((int)(29 * g));
            static const s16 pf[5][4] = { { -155, 62, 48, 0 }, { 165, 70, 52, 0 }, { -78, 78, 88, 1 }, { 82, 82, 80, 1 }, { 4, 92, 122, 1 } };   // x, en, boy (yuzde), parlak
            for (int k = 0, zi = cl[i][2]; k < 5; k++) hoDisc(x + zi * pf[k][0] / 100, y, zi * pf[k][1] / 100, -zi * pf[k][2] / 100, 7, 16384, pf[k][3] ? RGB15(30, 31, 31) : RGB15(27, 30, 31));
        }
    }
    // zemindeki golge: alcaldikca koyulasir
    if (near > 0) spr(glowImg, (int)hoSX + 4, FLOOR_SY + 17, FX(1.10f), FX(0.17f), RGB15(1, 2, 7), (int)(22 * near * (1 - 0.6f * hs.p.air)));
    if (tf > 2) hoStars(tf, bossK);
}

static void hoDraw(void)
{
    float tf = bossT - BOSS_WAIT, t = frame / 60.0f;
    if (bossK <= 0 || tf <= 2) return;
    HoPos p = hs.p;
    float roar = hs.roar, wind = hs.wind, look = hs.look, glide = hs.glide, hang = hs.hang, flap = hs.flap, tip = hs.tip;
    float nx = 0.06f * sinf_(t * 1.4f) - 0.08f * look, nz = 0.05f * sinf_(hoPh + 0.6f) - 0.14f * wind + 0.06f * roar;
    bend.nx = floattof32(nx); bend.nz = floattof32(nz); bend.by = 1434; bend.bz = -32000;
    bend.tx = floattof32(0.10f + 0.05f * p.air); bend.ty = floattof32(0.10f);
    bend.tp = (int)(-hoPh * 10430); bend.wa = floattof32(0.055f); bend.wp = -(int)(hoPh * 10430);

    glPushMatrix();
    glTranslatef32(floattof32(p.x), floattof32(p.y), floattof32(p.z));
    glRotateYi(deg(hs.yaw));
    glRotateXi(deg(hs.pitch));
    if (hs.bank != 0) glRotateZi(deg(hs.bank));
    int s = floattof32(HO_S * 2);
    glScalef32(s, s, s);
    BossTint tn = { 0, 0, 0 };                                  // uzakta gok renginden belirir
    float col = bossSpan(8, 40) * (bossOut ? bossK : 1);
    bossSh = RGB15(11, 21, 30);
    if (col < 1) { tn.mode = 1; tn.k = 32 - (int)(32 * col); }
    glBindTexture(0, 0);
    alpha(31);
    partDraw(&oPart[O_BODY], 1, &tn);
    glPushMatrix();
    pivotDraw(&oPart[O_TAIL], hs.tx, 5 * sinf_(t * 1.2f), 0);
    partDraw(&oPart[O_TAIL], 3, &tn);
    glPopMatrix(1);
    glPushMatrix();
    glTranslatef32((int)(0.49f * nx * 2048), 0, (int)(0.49f * nz * 2048));
    pivotDraw(&oPart[O_HEAD], hs.hx, 7 * sinf_(t * 0.6f) - 20 * look, -30 * nx);
    partDraw(&oPart[O_HEAD], 0, &tn);
    partDraw(&oPart[O_EYES], 0, &tn);
    glTranslatef32(oPart[O_JAW].px - oPart[O_HEAD].px, oPart[O_JAW].py - oPart[O_HEAD].py, oPart[O_JAW].pz - oPart[O_HEAD].pz);
    glRotateXi(deg(5 + 3 * sinf_(t * 1.3f) + roar * (31 + 4 * sinf_(t * 38))));
    partDraw(&oPart[O_JAW], 0, &tn);
    glPopMatrix(1);
    for (int i = 0; i < 2; i++) {
        float m = i ? 1 : -1;
        const GPart *in = &oPart[i ? O_WINGR : O_WINGL], *ou = &oPart[i ? O_TIPR : O_TIPL];
        glPushMatrix();
        pivotDraw(in, -10 * cosf_(hoPh) * (1 - glide), m * (8 * hang - 10 * wind), m * flap);
        partDraw(in, 2, &tn);
        glTranslatef32(ou->px - in->px, ou->py - in->py, ou->pz - in->pz);
        glRotateZi(deg(m * tip));
        partDraw(ou, 2, &tn);
        glPopMatrix(1);
    }
    glPopMatrix(1);
    hoPt(0, 1.42f, 1.45f, &bossEyeX, &bossEyeY);                // gaganin ucu
}

static void hoFront(void)
{
    if (bossK <= 0) return;
    float tf = bossT - BOSS_WAIT;
    float land = span(tf, HO_LAND - 10, HO_LAND + 26);          // varinca altin halka
    if (land > 0 && land < 1) dotRing(hoSX, hoSY, 20 + 95 * easeOut(land), 16 + 74 * easeOut(land), 0.26f, RGB15(31, 25, 10), (int)(24 * (1 - land) * bossK), land * 0.6f);
    int rt = ROAR_LEN - bossRoar - 24;
    if (bossRoar > 0 && rt >= 0) {
        if (rt < 14) box(0, 0, 255, 191, RGB15(31, 27, 14), (14 - rt) * 5 / 14);
        for (int k = 0; k < 2; k++) {
            float r = (rt - k * 11) / 44.0f;
            if (r <= 0 || r >= 1) continue;
            r = easeOut(r);
            dotRing((int)bossEyeX, (int)bossEyeY, 8 + r * 130, 7 + r * 95, 0.28f + 0.2f * r, k ? RGB15(31, 14, 8) : RGB15(31, 27, 12), (int)(25 * (1 - r)), r * 0.5f);
        }
    }
}


// ================================================================== hazir model sahnesi: Pokemon Black
// Model tools/glb2nds.py ile kullanicinin GLB dosyasindan donusturulur (kaynak ve lisans: README). Dosyada animasyon yok:
// Model dosyadaki iskeletiyle oynatilir: kanat cirparak uzaktan ucup gelir, saga konar, kartusa bakar; arada havalanip
// geri konar, kukrer. Dokununca kukrer.
#include "reshiram.h"
#define GM_X 1.02f
#define GM_Z (-5.6f)
#define GM_IN 100.0f                    // yerine vardigi an

static void gmBack(void)
{
    if (bossK <= 0) return;
    float g = bossSpan(0, 40) * bossK, near = bossSpan(50, GM_IN) * bossK;
    int fl = FLOOR_SY, a = (int)(29 * g), sx = 128 + (int)(GM_X * CAM_F * 96 / -GM_Z);
    if (g > 0.03f) {
        u16 top = RGB15(3, 3, 8), mid = RGB15(15, 8, 8), flr = RGB15(9, 5, 7), dark = RGB15(2, 1, 4);
        alpha(a); glBoxFilledGradient(0, 0, 255, fl, top, mid, mid, top);
        alpha(a); glBoxFilledGradient(0, fl, 255, 191, flr, dark, dark, flr);
    }
    spr(glowImg, sx, 96, FX(2.0f), FX(1.7f), RGB15(31, 15, 6), (int)(15 * near));
    spr(glowImg, sx, fl + 16, FX(1.3f), FX(0.17f), RGB15(1, 0, 2), (int)(24 * near));
    for (int i = 0; i < 12 && g > 0; i++) {                     // yukselen korlar
        int life = (frame + i * 31) % 120;
        spr(dotImg, 10 + (i * 71) % 240 + (sinLerp((s16)(frame * 240 + i * 6000)) >> 9), 178 - life, FX(0.11f), FX(0.11f), i & 1 ? RGB15(31, 20, 6) : RGB15(31, 11, 4), (int)(25 * g * (120 - life) / 120));
    }
}

// kemik hareketi: her kosenin grubu (sol/sag kanat, bas, kuyruk) ve agirligi (0..16) tools/glb2nds.py'dan gelir.
// Agirliga gore bolunmus aci tablolari her kare bir kez doldurulur; kose basina en cok uc donus.
static struct { int ci[2][17], si[2][17], co[2][17], so[2][17], cn[17], sn[17], cy[17], sy[17], cj[17], sj[17], tail[48]; } rk;   // tail: kuyruk ekseni boyunca (128'lik dilimler) yana kayma
static void rkFill(int *c, int *s, float a) { for (int i = 0; i <= 16; i++) { int d = deg(a * i / 16); c[i] = cosLerp(d); s[i] = sinLerp(d); } }
static void rkWing(int k, int (*c)[17], int (*s)[17], float a)
{
    rkFill(c[0], s[0], a);
    for (int i = 0; i <= 16; i++) { c[1][i] = c[0][i]; s[1][i] = -s[0][i]; }   // sag kanat aynadir
    (void)k;
}
#define RROT(cs, sn, a, b, pa, pb) do { int da_ = (a) - (pa), db_ = (b) - (pb); (a) = (pa) + ((da_ * (cs) - db_ * (sn)) >> 12); (b) = (pb) + ((da_ * (sn) + db_ * (cs)) >> 12); } while (0)
ITCM_CODE ARM_CODE static void rshVerts(const GVtx *v, const u16 *m, int n, const BossTint *t)
{
    for (; n > 0; n--, v++, m++) {
        int x = v->x, y = v->y, z = v->z, g = *m & 7, w = (*m >> 3) & 31, w2 = (*m >> 8) & 31;
        GFX_COLOR = t->mode ? bossCol(v->c, y, t) : v->c;
        if (g == 1 || g == 2) {                                 // kanat: once dis yari (on kol), sonra butun kanat (omuz)
            int sd = g - 1, px = sd ? -R_POX : R_POX;
            if (w2) RROT(rk.co[sd][w2], rk.so[sd][w2], x, y, px, R_POY);
            px = sd ? -R_PIX : R_PIX;
            RROT(rk.ci[sd][w], rk.si[sd][w], x, y, px, R_PIY);
        } else if (g == 3) {                                    // bas: cene acilir, bas egilir ve yana doner
            if (w2) RROT(rk.cj[w2], rk.sj[w2], y, z, R_JY, R_JZ);
            RROT(rk.cn[w], rk.sn[w], y, z, R_NY, R_NZ);
            RROT(rk.cy[w], rk.sy[w], z, x, R_NZ, 0);
        } else if (g == 4) {                                    // kuyruk: uca dogru buyuyen dalga
            int q = (R_TZ - z) >> 7;
            if (q > 0) x += rk.tail[q < 47 ? q : 47] * w >> 4;
        }
        GFX_VERTEX16 = (u16)x | (u32)(u16)y << 16;
        GFX_VERTEX16 = (u16)z;
    }
}
static void rshPart(int i, const BossTint *t)
{
    const GPart *p = &rPart[i];
    glBegin(GL_QUADS);
    rshVerts(p->v, rMeta[i], p->quads * 4, t);
    glEnd();
    glBegin(GL_TRIANGLES);
    rshVerts(p->v + p->quads * 4, rMeta[i] + p->quads * 4, p->tris * 3, t);
    glEnd();
}

static float gmPh = 0;                                          // kanat evresi
static void gmDraw(void)
{
    float tf = bossT - BOSS_WAIT, t = frame / 60.0f;
    if (bossK <= 0 || tf <= 2) return;
    float q = easeInOut(span(tf, 0, GM_IN)), far = 1 - q;
    float air = 1 - easeInOut(span(tf, GM_IN - 20, GM_IN + 6));            // ucarken 1, yerde 0
    float brake = span(tf, GM_IN - 34, GM_IN - 16) * (1 - span(tf, GM_IN - 2, GM_IN + 12));   // inerken gucle cirpar
    float rt = ROAR_LEN - bossRoar;
    float roar = bossRoar > 0 ? easeInOut(span(rt, 22, 36)) * (1 - easeInOut(span(rt, 70, 90))) : 0;
    float wind = bossRoar > 0 ? easeInOut(span(rt, 0, 16)) * (1 - easeInOut(span(rt, 18, 30))) : 0;   // once geri cekilir
    float look = bossAct(70, 220), hop = bossAct(300, 450);    // bekleme dongusu: kartusa bakar, havalanip geri konar
    float fly = air > hop ? air : hop;
    gmPh += 0.070f + 0.115f * fly + 0.07f * brake + 0.04f * roar;
    if (gmPh > 6.2831853f) gmPh -= 6.2831853f;
    float s1 = sinf_(gmPh), s2 = sinf_(gmPh - 1.15f);
    float ain = fly * (-14 + 36 * s1) + (1 - fly) * (-9 + 5 * s1) + 24 * roar - 16 * wind + 8 * brake * s1;
    float aout = fly * (5 + 28 * s2) + (1 - fly) * (2 + 4 * s2) + roar * (14 + 3 * sinf_(t * 30)) - 8 * wind;
    rkWing(0, rk.ci, rk.si, ain);
    rkWing(1, rk.co, rk.so, aout);
    rkFill(rk.cn, rk.sn, 4 * sinf_(t * 1.3f) - 22 * wind + 12 * roar - 9 * fly + 6 * look);
    rkFill(rk.cy, rk.sy, 16 * look + 5 * sinf_(t * 0.5f) - 6 * roar);
    rkFill(rk.cj, rk.sj, 3 + 2 * sinf_(t * 1.1f) + roar * (28 + 4 * sinf_(t * 36)));
    {   // kuyruk dalgasi: dilim basina bir kez
        int tx = floattof32(0.045f + 0.045f * fly + 0.03f * roar), tp = (int)(frame * (170 + 170 * fly + 120 * roar));
        for (int b = 0; b < 48; b++) { int qq = b * 128 + 64, q2 = qq * qq >> 11, zz = R_TZ - qq; rk.tail[b] = (((q2 * tx) >> 12) * sinLerp((s16)(tp + (zz << 2)))) >> 12; }
    }

    float x = GM_X + 5.5f * far, z = GM_Z - 12 * far * far;
    float y = (96 - bossFeetY()) * -GM_Z / (CAM_F * 96) + 2.6f * far + 0.012f * sinf_(t * 1.6f)
            + fly * 0.07f * sinf_(gmPh - 1.7f) + hop * 0.42f + 0.02f * roar;
    if (bossOut) { float o = (1 - bossK) * (1 - bossK); x += 3 * o; y += 1.5f * o; }
    float yaw = -58 - 24 * far + 3 * sinf_(t * 0.7f), pitch = 15 * air * (1 - brake) - 10 * brake + 5 * roar - 6 * wind + 6 * hop;
    float sx = 0.78f, sy = sx * (1 + 0.012f * sinf_(t * 2.0f) - 0.03f * wind);
    glPushMatrix();
    glTranslatef32(floattof32(x + roar * 0.012f * ((frame & 2) ? 1 : -1)), floattof32(y), floattof32(z));
    glRotateYi(deg(yaw));
    glRotateXi(deg(pitch));
    glRotateZi(deg(10 * far * sinf_(q * 3.14159f)));
    glScalef32(floattof32(sx * 2), floattof32(sy * 2), floattof32(sx * 2));
    BossTint tn = { 0, 0, 0 };                                  // karanliktan belirir
    float col = bossSpan(4, 50) * (bossOut ? bossK : 1);
    bossSh = RGB15(8, 5, 8);
    if (col < 1) { tn.mode = 1; tn.k = 32 - (int)(32 * col); }
    glBindTexture(0, 0);
    alpha(31);
    for (int i = 0; i < R_N; i++) rshPart(i, &tn);
    glPopMatrix(1);
    float cy = cosLerp(deg(yaw)) / 4096.0f, sn = sinLerp(deg(yaw)) / 4096.0f;
    project(x + sn * R_MZ * sx, y + R_MY * sy, z + cy * R_MZ * sx, &bossEyeX, &bossEyeY);     // agzin yeri
}

static void gmFront(void)
{
    if (bossK <= 0) return;
    float l = span(bossT - BOSS_WAIT, GM_IN - 6, GM_IN + 30);   // konunca toz halkasi
    if (l > 0 && l < 1) dotRing(bossEyeX, FLOOR_SY + 12, 20 + 105 * easeOut(l), 5 + 14 * easeOut(l), 0.26f, RGB15(31, 19, 7), (int)(24 * (1 - l) * bossK), l * 0.6f);
    int rt = ROAR_LEN - bossRoar - 24;                          // kukreme: kor rengi parlama ve agizdan halkalar
    if (bossRoar > 0 && rt >= 0) {
        if (rt < 14) box(0, 0, 255, 191, RGB15(31, 16, 6), (14 - rt) * 5 / 14);
        for (int k = 0; k < 2; k++) {
            float r = (rt - k * 11) / 44.0f;
            if (r <= 0 || r >= 1) continue;
            r = easeOut(r);
            dotRing((int)bossEyeX, (int)bossEyeY, 8 + r * 130, 7 + r * 95, 0.28f + 0.2f * r, k ? RGB15(31, 10, 4) : RGB15(31, 25, 12), (int)(25 * (1 - r)), r * 0.5f);
        }
    }
}

// ================================================================== hazir model sahnesi: Pokemon Mystery Dungeon
// Model tools/glb2nds.py ile kullanicinin GLB dosyasindan donusturulur (kaynak ve lisans: README); dosyanin kendi
// iskeleti ve 'Idle' / 'Jump' animasyonlari kullanilir. Sag ustten ziplayip takla atarak duser, inisine yildirim
// carpar; dogrulup kartusa bakar, yanaklarindan kivilcim cikar. Dokununca (ve donguyle) elektrik bosaltir.
#include "pikachu.h"
#define PK_X 0.98f
#define PK_Z (-5.6f)
#define PK_IN 14.0f                     // ziplayis basi
#define PK_LAND 62.0f                   // yere vurdugu an
#define PK_S 0.62f
static int pkM[P_NB][12];               // bu karenin kemik matrisleri (DS 4x3, 1.0 = 4096; ceviri kose biriminde)

static void pkClip(int c, float f, int loop, int (*out)[12])                    // f: klip karesi (30 kare/sn)
{
    const PClip *k = &pClip[c]; int n = k->frames, a = (int)f, w = (int)((f - a) * 4096), b;
    if (loop) { a %= n; b = (a + 1) % n; } else { if (a > n - 1) a = n - 1; if (a < 0) a = 0; b = a + 1 < n ? a + 1 : a; }
    const s16 *A = k->m + a * P_NB * 12, *B = k->m + b * P_NB * 12; int *o = &out[0][0];
    for (int j = 0; j < P_NB * 12; j++) o[j] = A[j] + (((B[j] - A[j]) * w) >> 12);
}
static void pkMix(int (*o)[12], int (*m)[12], float k)                            // o += (m - o) * k
{
    int w = (int)(k * 4096); int *a = &o[0][0], *b = &m[0][0];
    if (w <= 0) return;
    for (int j = 0; j < P_NB * 12; j++) a[j] += ((b[j] - a[j]) * w) >> 12;
}
// bas: egilme (pitch +: asagi), donme (yaw), yana yatma (roll); bas kemiginin eklemi etrafinda, kulaklar da birlikte
static void pkHead(float pitch, float yaw, float roll)
{
    int cp = cosLerp(deg(pitch)), sp = sinLerp(deg(pitch)), cy = cosLerp(deg(yaw)), sy = sinLerp(deg(yaw)), cr = cosLerp(deg(roll)), sr = sinLerp(deg(roll));
    int X[3][3] = { { 4096, 0, 0 }, { 0, cp, -sp }, { 0, sp, cp } }, Y[3][3] = { { cy, 0, sy }, { 0, 4096, 0 }, { -sy, 0, cy } }, Z[3][3] = { { cr, -sr, 0 }, { sr, cr, 0 }, { 0, 0, 4096 } }, T[3][3], Q[3][3];
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) T[i][j] = (X[i][0] * Z[0][j] + X[i][1] * Z[1][j] + X[i][2] * Z[2][j]) >> 12;
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) Q[i][j] = (Y[i][0] * T[0][j] + Y[i][1] * T[1][j] + Y[i][2] * T[2][j]) >> 12;
    const int *h = pkM[P_HEAD], b[3] = { P_HPX, P_HPY, P_HPZ }; int p[3];
    for (int i = 0; i < 3; i++) p[i] = ((h[i] * b[0] + h[3 + i] * b[1] + h[6 + i] * b[2]) >> 12) + h[9 + i];
    for (int k = 0; k < P_NB; k++) {
        if (!pHeadSub[k]) continue;
        int *m = pkM[k], n[12];
        for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++) n[j * 3 + i] = (Q[i][0] * m[j * 3] + Q[i][1] * m[j * 3 + 1] + Q[i][2] * m[j * 3 + 2]) >> 12;
        for (int i = 0; i < 3; i++) n[9 + i] = ((Q[i][0] * (m[9] - p[0]) + Q[i][1] * (m[10] - p[1]) + Q[i][2] * (m[11] - p[2])) >> 12) + p[i];
        for (int j = 0; j < 12; j++) m[j] = n[j];
    }
}
static void pkPoint(int bone, int x, int y, int z, float *o)                        // model noktasi -> model uzayi (birim)
{
    const int *m = pkM[bone];
    for (int i = 0; i < 3; i++) o[i] = (((m[i] * x + m[3 + i] * y + m[6 + i] * z) >> 12) + m[9 + i]) / 2048.0f;
}
ITCM_CODE ARM_CODE static void pkVerts(const GVtx *v, const u8 *b, int n, const BossTint *t)
{
    for (; n > 0; n--, v++, b++) {
        const int *m = pkM[*b]; int x = v->x, y = v->y, z = v->z;
        int X = ((x * m[0] + y * m[3] + z * m[6]) >> 12) + m[9];
        int Y = ((x * m[1] + y * m[4] + z * m[7]) >> 12) + m[10];
        int Z = ((x * m[2] + y * m[5] + z * m[8]) >> 12) + m[11];
        GFX_COLOR = t->mode ? bossCol(v->c, Y, t) : v->c;
        GFX_VERTEX16 = (u16)X | (u32)(u16)Y << 16;
        GFX_VERTEX16 = (u16)Z;
    }
}
static void pkPart(int i, const BossTint *t)
{
    const GPart *p = &pPart[i];
    if (p->quads) { glBegin(GL_QUADS); pkVerts(p->v, pBone[i], p->quads * 4, t); glEnd(); }
    glBegin(GL_TRIANGLES);
    pkVerts(p->v + p->quads * 4, pBone[i] + p->quads * 4, p->tris * 3, t);
    glEnd();
}

// kirik cizgi yildirim: genis renkli hale, ustune ince beyaz cekirdek
static u32 pkHash(u32 x) { x ^= x >> 15; x *= 0x2C1B3C6Du; x ^= x >> 12; x *= 0x297A2D39u; return x ^ (x >> 15); }
static void pkBolt(float x0, float y0, float x1, float y1, u32 seed, float w, int a, int segs)
{
    if (a <= 0) return;
    float dx = x1 - x0, dy = y1 - y0, L = sqrtf(dx * dx + dy * dy) + 0.01f, nx = -dy / L, ny = dx / L, px[12], py[12];
    if (segs > 11) segs = 11;
    for (int i = 0; i <= segs; i++) {
        float o = (i == 0 || i == segs) ? 0 : ((int)(pkHash(seed * 31 + i) & 255) - 128) / 128.0f * L * 0.16f;
        px[i] = x0 + dx * i / segs + nx * o; py[i] = y0 + dy * i / segs + ny * o;
    }
    for (int pass = 0; pass < 2; pass++) {
        float hw = pass ? w * 0.38f : w; u16 c = pass ? RGB15(31, 31, 28) : RGB15(31, 27, 6);
        alpha(pass ? a : a * 2 / 3);
        for (int i = 0; i < segs; i++) {
            float ex = px[i + 1] - px[i], ey = py[i + 1] - py[i], l = sqrtf(ex * ex + ey * ey) + 0.01f, qx = -ey / l * hw, qy = ex / l * hw;
            glTriangleFilled(px[i] + qx, py[i] + qy, px[i] - qx, py[i] - qy, px[i + 1] - qx, py[i + 1] - qy, c);
            glTriangleFilled(px[i] + qx, py[i] + qy, px[i + 1] - qx, py[i + 1] - qy, px[i + 1] + qx, py[i + 1] + qy, c);
        }
    }
}

static float pkSx = 200, pkSy = 120, pkTopY = 80, pkChX[2], pkChY[2], pkFly = 0, pkSpin = 0;   // ekrandaki yerler
static float pkFlash(void)                                       // yildirim parlamasi 0..1
{
    float tf = bossT - BOSS_WAIT, f = 0, rt = ROAR_LEN - bossRoar;
    if (tf >= PK_LAND - 3 && tf < PK_LAND + 14) f = 1 - span(tf, PK_LAND, PK_LAND + 14);
    if (bossRoar > 0 && rt > 24 && rt < 44) { float g = 1 - span(rt, 26, 44); if (g > f) f = g; }
    return f;
}

static void pkBack(void)
{
    if (bossK <= 0) return;
    float g = bossSpan(0, 30) * bossK, fl_ = pkFlash();
    int fl = FLOOR_SY, a = (int)(29 * g), sx = 128 + (int)(PK_X * CAM_F * 96 / -PK_Z);
    if (g > 0.03f) {                                            // aksam gogu: lacivertten turkuaza, zemin yosun yesili
        u16 top = mixColor(RGB15(2, 3, 10), RGB15(24, 26, 14), fl_ * 0.5f), mid = mixColor(RGB15(6, 14, 18), RGB15(31, 30, 16), fl_ * 0.5f);
        u16 flr = mixColor(RGB15(4, 9, 7), RGB15(20, 20, 8), fl_ * 0.4f), dark = RGB15(1, 3, 4);
        alpha(a); glBoxFilledGradient(0, 0, 255, fl, top, mid, mid, top);
        alpha(a); glBoxFilledGradient(0, fl, 255, 191, flr, dark, dark, flr);
    }
    for (int i = 0; i < 16 && g > 0; i++) {                     // yildizlar
        u32 h = pkHash(i + 7); int tw = 12 + (sinLerp((s16)(frame * (120 + (h & 63)) + i * 4100)) * 10 >> 12);
        spr(dotImg, (h >> 8) % 256, (h >> 16) % (fl - 20), FX(0.07f), FX(0.07f), RGB15(26, 29, 31), (int)(tw * g));
    }
    float near = span(pkFly, 1, 0);                             // golge: yere yaklastikca koyulasir
    spr(glowImg, sx, 98, FX(1.9f), FX(1.6f), RGB15(31, 27, 6), (int)((8 + 14 * fl_) * bossK * bossSpan(PK_LAND - 10, PK_LAND + 30)));
    spr(glowImg, sx, fl + 16, FX(0.55f + 0.35f * near), FX(0.09f + 0.04f * near), RGB15(0, 1, 1), (int)(26 * near * bossK * bossSpan(PK_IN, PK_IN + 20)));
}

static void pkDraw(void)
{
    float tf = bossT - BOSS_WAIT, t = frame / 60.0f;
    if (bossK <= 0 || tf < PK_IN) return;
    float rt = ROAR_LEN - bossRoar, cyc = bossCyc();
    float look = bossAct(60, 250), tilt = bossAct(330, 420);
    // ---- govde klibi: havada 'Jump'in ucus karesi, inince inis kareleri, sonra 'Idle'; bosalma ve ara sira sevinc ziplamasi
    float air = span(tf, PK_IN, PK_LAND), land = tf - PK_LAND;
    if (land < 0) pkClip(P_JUMP, air < 0.55f ? 15 + air * 10 : 21, 0, pkM);
    else if (land < 44) { pkClip(P_JUMP, 25 + land * 0.5f, 0, pkM); if (land > 30) { static int id[P_NB][12]; pkClip(P_IDLE, t * 30, 1, id); pkMix(pkM, id, span(land, 30, 44)); } }
    else pkClip(P_IDLE, t * 30, 1, pkM);
    float jf = -1;                                              // jump klibinin karesi (bosalma / sevinc)
    if (bossRoar > 0) jf = rt * 0.45f;
    else if (cyc >= 470 && cyc < 470 + 46 * 2) jf = (cyc - 470) * 0.5f;
    if (jf >= 0 && jf < 45 && land >= 44) {
        static int jm[P_NB][12]; pkClip(P_JUMP, jf, 0, jm);
        pkMix(pkM, jm, span(jf, 0, 4) * (1 - span(jf, 40, 45)));
    }
    // ---- bas: once kartusa bakar, egilip kalkar; hep yukari bakmaz
    float settle = span(land, 10, 40), charge = bossRoar > 0 ? easeInOut(span(rt, 0, 18)) * (1 - easeInOut(span(rt, 24, 34))) : 0;
    float rel = bossRoar > 0 ? easeInOut(span(rt, 24, 30)) * (1 - easeInOut(span(rt, 60, 80))) : 0;
    float pitch = 12 * settle + 4 * sinf_(t * 1.4f) + 14 * look + 12 * charge - 22 * rel + 8 * tilt * sinf_(t * 3) - 16 * (1 - settle) * (land < 0);
    float yaw = (-26 * look + 8 * sinf_(t * 0.55f)) * settle + 10 * (1 - look) * sinf_(t * 0.23f) * settle;
    float roll = (5 * sinf_(t * 0.8f) + 16 * tilt) * settle;
    pkHead(pitch, yaw, roll);
    // ---- yer ve yorunge: sag disaridan yukari siçrar, takla atarak iner
    float x = PK_X, y0 = (96 - bossFeetY()) * -PK_Z / (CAM_F * 96), y = y0, sq = 1, spin = 0;
    if (land < 0) {
        float u = air; x = PK_X + 3.6f * (1 - u); y = y0 + 4.2f * u * (1 - u) * 1.9f + 1.4f * (1 - u) * (1 - u) - 0.6f * (1 - u);
        spin = -360 * easeInOut(span(u, 0.25f, 0.85f)); sq = 1 + 0.10f * (u > 0.85f);
    } else { float k = span(land, 0, 12); sq = 1 - 0.20f * sinf_(3.14159f * k) * (1 - k); }
    if (jf >= 0 && jf < 45 && land >= 44) y += 0.0f;           // klibin kendi ziplamasi yukseklik veriyor
    pkFly = land < 0 ? (y - y0) / 2.0f : 0; pkSpin = spin;
    if (bossOut) { float o = (1 - bossK) * (1 - bossK); x += 3 * o; y += 2.5f * o; }
    float yawB = -38 + 4 * sinf_(t * 0.4f) - 30 * (land < 0), s = PK_S;
    glPushMatrix();
    glTranslatef32(floattof32(x + (pkFlash() > 0.3f ? 0.02f * ((frame & 2) ? 1 : -1) : 0)), floattof32(y), floattof32(PK_Z));
    glRotateYi(deg(yawB));
    glTranslatef32(0, floattof32(0.9f * s), 0); glRotateXi(deg(spin)); glTranslatef32(0, floattof32(-0.9f * s), 0);
    glScalef32(floattof32(s * 2 / sqrtf(sq)), floattof32(s * 2 * sq), floattof32(s * 2 / sqrtf(sq)));
    BossTint tn = { 0, 0, 0 };                                  // renk hesabi yok: parlama ekran isigiyla (kose basina maliyet olmasin)
    if (bossOut && bossK < 1) { tn.mode = 1; bossSh = RGB15(2, 3, 10); tn.k = 32 - (int)(32 * bossK); }
    glBindTexture(0, 0);
    alpha(31);
    for (int i = 0; i < P_N; i++) pkPart(i, &tn);
    glPopMatrix(1);
    // ekrandaki yerler: yanaklar (kivilcim), basin ustu (bosalma), ayaklar
    float cyw = cosLerp(deg(yawB)) / 4096.0f, syw = sinLerp(deg(yawB)) / 4096.0f, o[3];
    for (int k = 0; k < 2; k++) {
        pkPoint(P_HEAD, k ? -P_CHX : P_CHX, P_CHY, P_CHZ, o);
        float lx = o[0] * s, ly = o[1] * s, lz = o[2] * s;
        project(x + cyw * lx + syw * lz, y + ly, PK_Z - syw * lx + cyw * lz, &pkChX[k], &pkChY[k]);
    }
    pkPoint(P_HEAD, 0, P_HPY + 1800, 0, o);
    project(x + syw * o[2] * s, y + o[1] * s, PK_Z + cyw * o[2] * s, &pkSx, &pkTopY);
    project(x, y, PK_Z, &pkSx, &pkSy);
    bossEyeX = (pkChX[0] + pkChX[1]) / 2; bossEyeY = (pkChY[0] + pkChY[1]) / 2;
}

static void pkFront(void)
{
    if (bossK <= 0) return;
    float tf = bossT - BOSS_WAIT, land = tf - PK_LAND, rt = ROAR_LEN - bossRoar, fl_ = pkFlash();
    int A = (int)(31 * bossK), gy = FLOOR_SY + 14;
    if (tf >= PK_IN && land < 0) {                              // ucarken govdede citirdayan kivilcimlar
        for (int i = 0; i < 2; i++) { u32 h = pkHash(frame / 3 * 7 + i); float an = (h & 1023) * 0.00614f, r = 10 + (h >> 10) % 10;
            pkBolt(pkSx + cosf_(an) * 6, pkSy - 26 + sinf_(an) * 10, pkSx + cosf_(an) * r * 2, pkSy - 26 + sinf_(an) * r * 1.6f, h, 1.2f, A * 2 / 3, 4); }
    }
    if (land >= -5 && land < 10) {                              // inise gokten yildirim
        float k = span(land, -5, 10);
        pkBolt(pkSx + 30, 28, pkSx, gy - 4, (u32)(frame / 2), 3.2f - 2 * k, (int)(A * (1 - k)), 7);
        pkBolt(pkSx + 30, 28, pkSx - 40, gy - 30, (u32)(frame / 2) + 99, 1.6f, (int)(A * (1 - k) * 0.7f), 5);
    }
    if (fl_ > 0) box(0, 0, 255, 191, RGB15(31, 31, 20), (int)(9 * fl_ * bossK));
    float l = span(land, 0, 30);                                // yer halkasi ve yerde kosan elektrik
    if (l > 0 && l < 1) {
        dotRing(pkSx, gy, 14 + 96 * easeOut(l), 4 + 13 * easeOut(l), 0.24f, RGB15(31, 28, 8), (int)(24 * (1 - l) * bossK), l * 0.6f);
        for (int i = 0; i < 4; i++) { float an = 3.14159f * (i + 0.5f) / 4, e = 18 + 70 * easeOut(l);
            pkBolt(pkSx, gy, pkSx + cosf_(an) * e, gy + sinf_(an) * e * 0.14f, (u32)(i * 13 + frame / 3), 1.2f, (int)(A * (1 - l)), 5); }
    }
    if (land > 30 && !bossRoar) {                               // beklerken yanaklarda kivilcim
        for (int k = 0; k < 2; k++) {
            u32 h = pkHash(frame / 4 * 2 + k + 991);
            if ((h & 7) > 2) continue;
            float an = (k ? 3.14159f : 0) + (((h >> 4) & 255) - 128) / 160.0f, r = 7 + (h >> 12) % 7;
            pkBolt(pkChX[k], pkChY[k], pkChX[k] + cosf_(an) * r, pkChY[k] - 3 + sinf_(an) * r * 0.7f, h, 0.9f, A * 3 / 4, 3);
        }
    }
    if (bossRoar > 0) {                                         // elektrik bosaltma: once yanaklar dolar, sonra goge ve cevreye
        if (rt < 26) for (int k = 0; k < 2; k++) for (int i = 0; i < 2; i++) {
            u32 h = pkHash(frame / 2 * 5 + k * 2 + i); float an = (h & 1023) * 0.00614f, r = 6 + rt * 0.45f;
            pkBolt(pkChX[k], pkChY[k], pkChX[k] + cosf_(an) * r, pkChY[k] + sinf_(an) * r, h, 1.0f, A, 3);
        }
        float r = span(rt, 24, 74);
        if (r > 0 && r < 1) {
            int a = (int)(A * (1 - r) * (1 - r) * 1.3f); if (a > 31) a = 31;
            for (int i = 0; i < 4; i++) {                       // ustteki sekmelerin altinda kalir
                float tx = pkSx - 100 + i * 66 + (int)(pkHash(i + frame / 4) % 30) - 15;
                pkBolt(pkSx, pkTopY, tx, 30, (u32)(i * 77 + frame / 3), 2.2f, a, 6);
            }
            dotRing(pkSx, pkSy - 26, 10 + 120 * easeOut(r), 8 + 80 * easeOut(r), 0.26f, RGB15(31, 29, 10), (int)(24 * (1 - r) * bossK), r);
            for (int i = 0; i < 2; i++) { u32 h = pkHash(frame / 3 * 3 + i + 400); float an = (h & 1023) * 0.00614f, e = 26 + (h >> 10) % 30;
                pkBolt(pkSx, pkSy - 24, pkSx + cosf_(an) * e, pkSy - 24 + sinf_(an) * e * 0.8f, h, 1.4f, a, 5); }
        }
    }
}
// ================================================================== karakter sahneleri (bossKind 7 ve sonrasi)
// Her oyun icin bir ya da birkac karakter (tools/cast.py): GERCEK dokulu, iskeletli. Iskelet ve isik islemcide degil 3B
// motorda: her kemik (ve iki kemigin karisimi) matris yigininda bir yuvadir, model tek komut listesiyle (DMA) cizilir.
// Sahnenin dokusu yandaki kartuslarin net yuz yuvalarina konur (sahne acikken onlar gorunmez).
// Klipler ayni siradadir: bekle, kos, hareket (dokununca), hareket 2 (arada).
// Sahneler karttadir (/_macro/scenes/<ad>.scn): oyunun ustunde durunca parca parca okunur, menu dosyasi kucuk kalir.
typedef struct { const s16 *m; int frames, fps, loop; } CLip;                  // kare basina kemik basina 12 deger (DS 4x3, 4.12)
typedef struct { const u32 *list; const u8 (*slot)[3]; const u8 *hsub; CLip clip[8]; int ns, nb, head, tex, hx, hy, hz, ex, ey, ez; } CDef;
static CDef chDef[4];                                                          // yuklu sahnenin karakterleri
static struct { const char *have, *want, *bad; int fd, off, size; u8 *buf; } scn = { .fd = -1 };
enum { CL_IDLE, CL_RUN, CL_ACT, CL_ACT2 };
enum { EN_RUN, EN_WALK, EN_FLY, EN_DRIVE, EN_DROP, EN_RIDE };           // giris bicimi (EN_RIDE: onundeki aktorun ustunde gelir)
typedef struct { u8 enter; s16 delay; float x, z, s, face, speed; } ChActor;
typedef struct { u8 style, na; ChActor a[4]; const char *file; } ChScene;
//                       giris   gecikme  x      z       olcek  yon    kosu hizi
static const ChScene chScene[] = {
    { 0, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.66f, -30, 1.0f } }, "m64" },                    // 7  Super Mario 64 DS
    { 1, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.66f, -28, 1.0f } }, "nsmb" },                   // 8  New Super Mario Bros
    { 2, 1, { { EN_DRIVE, 0,  0.92f, -5.0f, 0.54f, -38, 1.0f } }, "kart" },                   // 9  Mario Kart DS
    { 3, 4, { { EN_RUN,   0,  0.58f, -5.7f, 0.50f, -20, 1.0f }, { EN_RUN, 10, 1.34f, -5.9f, 0.56f, -36, 1.0f },
              { EN_RUN,  26,  0.72f, -4.6f, 0.27f, -16, 1.0f }, { EN_RUN, 36, 1.30f, -4.7f, 0.27f, -40, 1.0f } }, "ml" },   // 10 Mario & Luigi
    { 4, 1, { { EN_RUN,   0,  0.98f, -5.3f, 0.66f, -28, 1.0f } }, "dk" },                     // 11 Donkey Kong
    { 5, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.66f, -28, 1.0f } }, "wario" },                  // 12 WarioWare
    { 6, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.50f, -26, 1.0f } }, "kirbyss" },                // 13 Kirby Squeak Squad
    { 7, 2, { { EN_FLY,   0,  0.98f, -5.4f, 0.46f, -90, 1.0f }, { EN_RIDE, 0, 0.98f, -5.2f, 0.58f, -26, 1.0f } }, "kirby" },  // 14 Kirby Super Star Ultra
    { 8, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.68f, -28, 1.2f } }, "sonic" },                  // 15 Sonic Rush
    { 9, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.68f, -28, 1.2f } }, "sonic" },                  // 16 Sonic Classic Collection
    { 10, 1, { { EN_WALK,  0,  0.98f, -5.3f, 0.72f, -34, 0.8f } }, "zombie" },                 // 17 Plants vs Zombies
    { 11, 0, { { 0 } }, NULL },                                                                  // 18 Tetris DS (karaktersiz: dusen parcalar)
    { 12, 1, { { EN_RUN,   0,  0.95f, -5.1f, 0.78f, -26, 1.0f } }, "woody" },                  // 19 Toy Story 3
    { 13, 1, { { EN_RUN,   0,  0.95f, -5.1f, 0.62f, -46, 1.0f } }, "dog" },                    // 20 Nintendogs
    { 14, 1, { { EN_DROP,  0,  0.95f, -5.2f, 0.66f, -28, 1.0f } }, "jake" },                   // 21 Adventure Time
    { 15, 1, { { EN_RUN,   0,  0.95f, -5.2f, 0.70f, -26, 1.0f } }, "mama" },                   // 22 Cooking Mama 2
    { 16, 1, { { EN_RUN,   0,  0.98f, -5.4f, 0.74f, -40, 1.0f } }, "kyurem" },                 // 23 Pokemon Black 2: Black Kyurem (kullanicinin modeli)
};
#define CH_FIRST 7
#define CH_MAXB 24
static int chM[CH_MAXB][12], chTmp[CH_MAXB][12];
static const CDef *chD;
static inline const ChScene *chSc(void) { return &chScene[bossKind - CH_FIRST]; }

// ---- karttan yukleme: her cagrida en fazla 8 KB. Is yaptiysa 1
static void scnClose(void) { if (scn.fd >= 0) close(scn.fd); scn.fd = -1; }
static int sceneStep(void)
{
    if (!scn.want || scn.want == scn.have || scn.want == scn.bad) return 0;
    if (scn.fd < 0) {
        char path[64]; snprintf(path, sizeof path, "%s/_macro/scenes/%s.scn", dev, scn.want);
        scn.have = NULL; free(scn.buf); scn.buf = NULL;
        for (int i = 0; i < slotN; i++) slot[i].act = NULL;            // eski sahnenin dokulari gecersiz (yeni sahne ayni adrese gelebilir)
        if (facePend.s >= 0 && facePend.act) facePend.s = -1;
        int h[4]; scn.fd = open(path, O_RDONLY);
        if (scn.fd < 0 || read(scn.fd, h, 16) != 16 || h[0] != 0x334E4353 || h[3] < 1024 || h[3] > 600 * 1024 || !(scn.buf = memalign(32, h[3]))) { scnClose(); scn.bad = scn.want; return 1; }
        memcpy(scn.buf, h, 16); scn.off = 16; scn.size = h[3]; return 1;
    }
    int n = scn.off & 511 ? 8192 - (scn.off & 511) : 8192; if (n > scn.size - scn.off) n = scn.size - scn.off;      // kesim sinirina hizali
    if (read(scn.fd, scn.buf + scn.off, n) != n) { scnClose(); scn.bad = scn.want; return 1; }
    scn.off += n; if (scn.off < scn.size) return 1;
    scnClose(); DC_FlushRange(scn.buf, scn.size);
    const int *h = (const int *)scn.buf; u8 *B = scn.buf;
    for (int i = 0; i < h[2] && i < 4; i++) {
        const int *w = h + 8 + i * 48; CDef *d = &chDef[i]; d->list = (const u32 *)(B + w[0]); d->slot = (const u8 (*)[3])(B + w[1]); d->hsub = B + w[2];
        for (int c = 0; c < 8; c++) d->clip[c] = (CLip){ (const s16 *)(B + w[3 + c * 4]), w[4 + c * 4], w[5 + c * 4], w[6 + c * 4] };
        memcpy(&d->ns, w + 35, 10 * sizeof(int));
    }
    scn.have = scn.want; return 1;
}

ITCM_CODE ARM_CODE static void chLerp(int *o, const s16 *A, const s16 *B, int w, int n) { while (n--) { int a = *A++; *o++ = a + (((*B++ - a) * w) >> 12); } }
static void chClip(int c, float sec, int (*out)[12])
{
    const CLip *k = &chD->clip[c]; float f = sec * k->fps; int n = k->frames, a = (int)f, b, w = (int)((f - a) * 4096), nb = chD->nb;
    if (k->loop) { a %= n; b = (a + 1) % n; } else { if (a > n - 1) a = n - 1; if (a < 0) { a = 0; w = 0; } b = a + 1 < n ? a + 1 : a; }
    chLerp(&out[0][0], k->m + a * nb * 12, k->m + b * nb * 12, w, nb * 12);
}
static float chLen(int c) { return (chD->clip[c].frames - 1) / (float)chD->clip[c].fps; }
static void chBlend(int c, float sec, float k)
{
    if (k <= 0.001f) return;
    if (k >= 0.999f) { chClip(c, sec, chM); return; }
    chClip(c, sec, chTmp); int w = (int)(k * 4096), *a = &chM[0][0], *b = &chTmp[0][0];
    for (int j = 0; j < chD->nb * 12; j++) a[j] += ((b[j] - a[j]) * w) >> 12;
}
static void chHead(float pitch, float yaw, float roll)          // bas kemigi ve alt kemikleri eklemi etrafinda
{
    int cp = cosLerp(deg(pitch)), sp = sinLerp(deg(pitch)), cy = cosLerp(deg(yaw)), sy = sinLerp(deg(yaw)), cr = cosLerp(deg(roll)), sr = sinLerp(deg(roll));
    int X[3][3] = { { 4096, 0, 0 }, { 0, cp, -sp }, { 0, sp, cp } }, Y[3][3] = { { cy, 0, sy }, { 0, 4096, 0 }, { -sy, 0, cy } }, Z[3][3] = { { cr, -sr, 0 }, { sr, cr, 0 }, { 0, 0, 4096 } }, T[3][3], Q[3][3];
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) T[i][j] = (X[i][0] * Z[0][j] + X[i][1] * Z[1][j] + X[i][2] * Z[2][j]) >> 12;
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) Q[i][j] = (Y[i][0] * T[0][j] + Y[i][1] * T[1][j] + Y[i][2] * T[2][j]) >> 12;
    const int *h = chM[chD->head], b[3] = { chD->hx, chD->hy, chD->hz }; int p[3];
    for (int i = 0; i < 3; i++) p[i] = ((h[i] * b[0] + h[3 + i] * b[1] + h[6 + i] * b[2]) >> 12) + h[9 + i];
    for (int k = 0; k < chD->nb; k++) {
        if (!chD->hsub[k]) continue;
        int *m = chM[k], n[12];
        for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++) n[j * 3 + i] = (Q[i][0] * m[j * 3] + Q[i][1] * m[j * 3 + 1] + Q[i][2] * m[j * 3 + 2]) >> 12;
        for (int i = 0; i < 3; i++) n[9 + i] = ((Q[i][0] * (m[9] - p[0]) + Q[i][1] * (m[10] - p[1]) + Q[i][2] * (m[11] - p[2])) >> 12) + p[i];
        for (int j = 0; j < 12; j++) m[j] = n[j];
    }
}
static void chPoint(int bone, int x, int y, int z, float *o)
{
    const int *m = chM[bone];
    for (int i = 0; i < 3; i++) o[i] = (((m[i] * x + m[3 + i] * y + m[6 + i] * z) >> 12) + m[9 + i]) / 4096.0f;
}
// Isik: sol ustten sicak ana isik, sag arkadan soguk kenar isigi (yon, kamera uzayinda)
static void chLight(void)
{
    glLight(0, RGB15(18, 17, 16), floattov10(0.501f), floattov10(-0.622f), floattov10(-0.602f));
    glLight(1, RGB15(9, 11, 13), floattov10(-0.755f), floattov10(-0.352f), floattov10(0.553f));
    glMaterialf(GL_DIFFUSE, RGB15(31, 31, 31)); glMaterialf(GL_AMBIENT, 0); glMaterialf(GL_SPECULAR, 0); glMaterialf(GL_EMISSION, RGB15(16, 16, 17));
}
// Kemik matrislerini yuvalara koy, listeyi cizdir. Yuva 3..29: kemikler, 30: govdenin yeri
static void chCall(int id, int tex)
{
    glBindTexture(0, tex);
    glPolyFmt(POLY_ALPHA(31) | POLY_CULL_BACK | POLY_ID(id) | POLY_FORMAT_LIGHT0 | POLY_FORMAT_LIGHT1);
    MATRIX_STORE = 30;
    for (int i = 0; i < chD->ns; i++) {
        const int *a = chM[chD->slot[i][0]], *b = chM[chD->slot[i][1]]; int w = chD->slot[i][2];
        if (i) MATRIX_RESTORE = 30;
        if (!w) for (int j = 0; j < 12; j++) MATRIX_MULT4x3 = a[j];
        else for (int j = 0; j < 12; j++) MATRIX_MULT4x3 = a[j] + (((b[j] - a[j]) * w) >> 2);
        MATRIX_STORE = 3 + i;
    }
    glCallList(chD->list);
}

// ---- her aktorun ekrandaki durumu (on katman efektleri icin)
typedef struct { float sx, sy, top, ex[2], ey[2], ea, run, land, act, wx, wy, wz, yaw; } ChOut;
static ChOut chO[4];
static float chArr(const ChActor *a) { return a->enter == EN_WALK ? 170 : a->enter == EN_DRIVE ? 62 : a->enter == EN_FLY || a->enter == EN_RIDE ? 92 : a->enter == EN_DROP ? 70 : 74; }

static void chActor(int ai)
{
    const ChScene *sc = chSc(); const ChActor *a = &sc->a[ai]; ChOut *O = &chO[ai];
    chD = &chDef[ai];
    float tf = bossT - BOSS_WAIT - a->delay, t = frame / 60.0f + ai * 0.7f, arr = chArr(a);
    if (bossK <= 0 || tf < 2) { O->sx = -100; return; }
    float rt = ROAR_LEN - bossRoar, cyc = bossCyc();
    float u = span(tf, 0, arr), stop = span(tf, arr - 6, arr + 8);
    float floorY = (96 - bossFeetY()) * -a->z / (CAM_F * 96);
    float x = a->x, y = floorY, z = a->z, yaw = a->face, lean = 0;
    // ---- govde: giris -> bekle; dokununca hareket, donguyle ikinci hareket
    chClip(CL_IDLE, t, chM);
    float runK = 0;
    if (a->enter == EN_RUN || a->enter == EN_WALK) {
        runK = 1 - stop; float d = a->enter == EN_WALK ? 2.6f : 3.6f;
        x = a->x + d * (1 - easeOut(u) * 0.35f - u * 0.65f);
        if (runK > 0) chBlend(CL_RUN, tf / 60.0f * a->speed, runK);
        yaw = -90 * (1 - easeInOut(span(tf, arr - 2, arr + 24))) + a->face * easeInOut(span(tf, arr - 2, arr + 24));
    } else if (a->enter == EN_DRIVE) {                            // kart: hizla gelir, kayarak doner, durur
        runK = 1 - stop; x = a->x + 4.2f * (1 - easeOut(u));
        float sk = span(tf, arr - 22, arr + 18); yaw = -90 + (a->face + 90) * easeOut(sk) + 26 * sinf_(sk * 3.14159f);
        if (runK > 0) chBlend(CL_RUN, tf / 60.0f * 2, 1);
        lean = -8 * sinf_(sk * 3.14159f);
    } else if (a->enter == EN_DROP) {                             // yukaridan duser, cokup kalkar
        float f = span(tf, 0, arr - 10); y = floorY + 3.2f * (1 - f * f);
        float land = span(tf, arr - 10, arr + 20); y -= 0.08f * sinf_(land * 3.14159f) * (land > 0);
        yaw = a->face + 40 * (1 - easeOut(span(tf, arr - 10, arr + 30)));
        if (tf < arr + 30) chBlend(CL_ACT, clampf((tf - arr + 30) / 60.0f, 0.6f, 1.4f), 1 - span(tf, arr + 14, arr + 30));
        O->land = land;
    } else if (a->enter == EN_FLY || a->enter == EN_RIDE) {        // yildizla saga yukaridan suzulur
        const ChActor *s = a->enter == EN_RIDE ? &sc->a[0] : a;
        float f = easeOut(u); x = s->x + 3.4f * (1 - f); y = floorY + (a->enter == EN_RIDE ? 1.12f : 0.40f) + 2.0f * (1 - f) * (1 - f) + 0.05f * sinf_(t * 3);
        if (a->enter == EN_FLY) {                                 // indirdikten sonra yildiz geri ucar
            float g = span(tf, arr + 20, arr + 80); x += 3.5f * g * g; y += 1.6f * g * g; yaw = -90 + 360 * span(tf, arr + 16, arr + 50);
            if (g >= 1) { O->sx = -100; return; }
        } else {                                                 // Kirby: yildizdan atlar
            float hop = span(tf, arr + 6, arr + 30); y = y * (1 - hop) + (floorY + 0.5f * sinf_(hop * 3.14159f)) * hop;
            if (hop >= 1) y = floorY;
            yaw = -90 + (a->face + 90) * easeInOut(hop);
            if (hop > 0 && hop < 1) chBlend(CL_ACT, 0.35f + hop * 0.6f, 1);
        }
    }
    if (a->enter != EN_FLY) {
        if (bossRoar > 0 && tf > arr + 20) {                     // hareket (dokununca)
            float k = span(rt, 0, 8) * (1 - span(rt, ROAR_LEN - 10, ROAR_LEN));
            chBlend(CL_ACT, rt / 60.0f, k); O->act = rt;
            if (sc->style == 4) O->land = span(rt, 85, 104);     // Donkey Kong: yumruklarini yere vurunca toz halkasi
        } else O->act = -1;
        if (cyc >= 300 && cyc < 300 + chLen(CL_ACT2) * 60 && bossRoar <= 0)
            chBlend(CL_ACT2, (cyc - 300) / 60.0f, span(cyc, 300, 310) * (1 - span(cyc, 300 + chLen(CL_ACT2) * 60 - 10, 300 + chLen(CL_ACT2) * 60)));
    } else O->act = -1;
    // ---- bas: kartusa bakar, etrafa bakar
    float settle = span(tf, arr + 10, arr + 40), at = bossAct(90, 230), look = bossAct(460, 560);
    float hy = settle * (-16 - 12 * at + 30 * look * sinf_((cyc - 460) * 0.035f) + 5 * sinf_(t * 0.5f)) - (a->face + 90) * 0 ;
    float hp = settle * (4 + 3 * sinf_(t * 1.1f) + 5 * at - 6 * look);
    if (a->enter == EN_FLY) hy = hp = 0;
    if (O->act >= 0) { hy *= 0.3f; hp *= 0.3f; }
    chHead(hp, hy, 3 * sinf_(t * 0.8f) * settle);
    if (bossOut) { float o = (1 - bossK) * (1 - bossK); x += 3.5f * o; }
    // ---- ciz
    int tex = actTex(chD->tex);
    float S = a->s;
    if (tex >= 0) {
        glPushMatrix();
        glTranslatef32(floattof32(x), floattof32(y), floattof32(z));
        glRotateYi(deg(yaw)); if (lean) glRotateZi(deg(lean));
        glScalef32(floattof32(S), floattof32(S), floattof32(S));
        chCall(1 + ai * 8, tex);
        glPopMatrix(1);
    }
    // ---- ekranda: ayak, bas ustu, gozler
    float c = cosLerp(deg(yaw)) / 4096.0f, s = sinLerp(deg(yaw)) / 4096.0f, o[3];
    #define CH_W(px, py, pz, ox, oy) project(x + (c * (px) + s * (pz)) * S, y + (py) * S, z + (-s * (px) + c * (pz)) * S, ox, oy)
    project(x, y, z, &O->sx, &O->sy); float tx; CH_W(0, 3.1f, 0, &tx, &O->top);
    for (int k = 0; k < 2; k++) { chPoint(chD->head, k ? -chD->ex : chD->ex, chD->ey, chD->ez, o); CH_W(o[0], o[1], o[2], &O->ex[k], &O->ey[k]); }
    { const int *m = chM[chD->head]; float fx = m[6] / 4096.0f, fz = m[8] / 4096.0f, wz = -s * fx + c * fz; O->ea = clampf((wz - 0.35f) * 2.5f, 0, 1); }
    #undef CH_W
    O->run = runK * (tf < arr); O->wx = x; O->wy = y; O->wz = z; O->yaw = yaw;
    if (ai == 0) { bossEyeX = (O->ex[0] + O->ex[1]) / 2; bossEyeY = (O->ey[0] + O->ey[1]) / 2; }
}

// ---- Tetris: dusen parcalar (kupler), yigin dolar, satir silinir
static const u8 tsShape[7][4][2] = { { {0,0},{1,0},{2,0},{3,0} }, { {0,0},{1,0},{0,1},{1,1} }, { {0,0},{1,0},{2,0},{1,1} }, { {0,0},{1,0},{1,1},{2,1} },
                                     { {1,0},{2,0},{0,1},{1,1} }, { {0,0},{0,1},{1,0},{2,0} }, { {0,0},{1,0},{2,0},{2,1} } };
static const u16 tsCol[7] = { RGB15(4, 28, 30), RGB15(30, 28, 4), RGB15(22, 6, 28), RGB15(30, 6, 6), RGB15(6, 28, 8), RGB15(6, 10, 30), RGB15(31, 18, 4) };
static void tsCube(float x, float y, float z, float h, u16 c)
{
    u16 lt = mixI(c, RGB15(31, 31, 31), 12), dk = mixI(c, RGB15(0, 0, 0), 12), dd = mixI(c, RGB15(0, 0, 0), 20);
    v16 X0 = floattov16(x - h), X1 = floattov16(x + h), Y0 = floattov16(y - h), Y1 = floattov16(y + h), Z0 = floattov16(z - h), Z1 = floattov16(z + h);
    glBegin(GL_QUADS);
    GFX_COLOR = c;  glVertex3v16(X0, Y0, Z1); glVertex3v16(X1, Y0, Z1); glVertex3v16(X1, Y1, Z1); glVertex3v16(X0, Y1, Z1);    // on
    GFX_COLOR = lt; glVertex3v16(X0, Y1, Z1); glVertex3v16(X1, Y1, Z1); glVertex3v16(X1, Y1, Z0); glVertex3v16(X0, Y1, Z0);    // ust
    GFX_COLOR = dk; glVertex3v16(X0, Y0, Z0); glVertex3v16(X0, Y0, Z1); glVertex3v16(X0, Y1, Z1); glVertex3v16(X0, Y1, Z0);    // sol
    GFX_COLOR = dd; glVertex3v16(X1, Y0, Z1); glVertex3v16(X1, Y0, Z0); glVertex3v16(X1, Y1, Z0); glVertex3v16(X1, Y1, Z1);    // sag
    glEnd();
}
#define TS_W 6
#define TS_H 9
static u8 tsGrid[TS_H][TS_W]; static int tsPiece = -1, tsPx, tsPy, tsRot, tsClear = -1, tsClearT = 0, tsSeed = 7, tsLast = -1;
static void tsCells(int p, int r, int (*out)[2])
{
    for (int i = 0; i < 4; i++) {
        int cx = tsShape[p][i][0], cy = tsShape[p][i][1];
        for (int k = 0; k < r; k++) { int t = cx; cx = cy; cy = -t + 3; }
        out[i][0] = cx; out[i][1] = cy;
    }
    int mx = 9, my = 9; for (int i = 0; i < 4; i++) { if (out[i][0] < mx) mx = out[i][0]; if (out[i][1] < my) my = out[i][1]; }
    for (int i = 0; i < 4; i++) { out[i][0] -= mx; out[i][1] -= my; }
}
static int tsFits(int p, int r, int px, int py)
{
    int c[4][2]; tsCells(p, r, c);
    for (int i = 0; i < 4; i++) { int x = px + c[i][0], y = py + c[i][1]; if (x < 0 || x >= TS_W || y < 0) return 0; if (y < TS_H && tsGrid[y][x]) return 0; }
    return 1;
}
static void tsStep(void)                                          // 12 karede bir: parca iner; yer bulamazsa oturur
{
    if (tsClear >= 0) { if (++tsClearT > 3) { for (int y = tsClear; y < TS_H - 1; y++) for (int x = 0; x < TS_W; x++) tsGrid[y][x] = tsGrid[y + 1][x]; for (int x = 0; x < TS_W; x++) tsGrid[TS_H - 1][x] = 0; tsClear = -1; } return; }
    if (tsPiece < 0) {
        tsSeed = tsSeed * 1103515245 + 12345; tsPiece = (tsSeed >> 16) % 7; if (tsPiece == tsLast) tsPiece = (tsPiece + 3) % 7; tsLast = tsPiece;
        tsRot = (tsSeed >> 20) & 3; tsPx = (tsSeed >> 8) % (TS_W - 2); tsPy = TS_H;
        int best = -1, bx = 0, br = 0;                            // en alcak oturan yeri secer (yigin duzgun dolar)
        for (int r = 0; r < 4; r++) for (int px = 0; px < TS_W; px++) {
            int py = TS_H; if (!tsFits(tsPiece, r, px, py)) continue;
            while (py > 0 && tsFits(tsPiece, r, px, py - 1)) py--;
            int c[4][2], sc = 0; tsCells(tsPiece, r, c); for (int i = 0; i < 4; i++) sc += 20 - (py + c[i][1]) * 3;
            if (sc > best) { best = sc; bx = px; br = r; }
        }
        if (best < 0) { memset(tsGrid, 0, sizeof tsGrid); tsPiece = -1; return; }
        tsPx = bx; tsRot = br; return;
    }
    if (tsFits(tsPiece, tsRot, tsPx, tsPy - 1)) { tsPy--; return; }
    int c[4][2]; tsCells(tsPiece, tsRot, c);
    for (int i = 0; i < 4; i++) { int y = tsPy + c[i][1]; if (y >= TS_H) { memset(tsGrid, 0, sizeof tsGrid); tsPiece = -1; return; } tsGrid[y][tsPx + c[i][0]] = tsPiece + 1; }
    tsPiece = -1;
    for (int y = 0; y < TS_H; y++) { int f = 1; for (int x = 0; x < TS_W; x++) f &= tsGrid[y][x] != 0; if (f) { tsClear = y; tsClearT = 0; break; } }
}
static void tsDraw(void)
{
    float tf = bossT - BOSS_WAIT; if (bossK <= 0) return;
    if (bossT == BOSS_WAIT + 1) { memset(tsGrid, 0, sizeof tsGrid); tsPiece = -1; tsClear = -1; }
    int fast = bossRoar > 0 ? 3 : 12;
    if (tf > 10 && frame % fast == 0) tsStep();
    float h = 0.17f, x0 = 0.98f - TS_W * h, y0 = (96 - bossFeetY()) * 5.6f / (CAM_F * 96) + h, z = -5.6f, rise = 1 - easeOut(span(tf, 0, 40));
    glPushMatrix();
    glTranslatef32(floattof32(x0 + TS_W * h), floattof32(y0 - rise * 2.5f), floattof32(z));
    glRotateYi(deg(-18 + 5 * sinf_(frame / 140.0f))); glRotateXi(deg(8));
    glBindTexture(0, 0); alpha(31);
    for (int y = 0; y < TS_H; y++) for (int x = 0; x < TS_W; x++) {
        int v = tsGrid[y][x]; if (!v) continue;
        u16 c = tsCol[v - 1]; if (tsClear == y) c = (tsClearT & 1) ? RGB15(31, 31, 31) : c;
        tsCube((x - TS_W / 2.0f + 0.5f) * 2 * h, y * 2 * h, 0, h * 0.94f, c);
    }
    if (tsPiece >= 0) { int c[4][2]; tsCells(tsPiece, tsRot, c); for (int i = 0; i < 4; i++) if (tsPy + c[i][1] < TS_H + 2) tsCube((tsPx + c[i][0] - TS_W / 2.0f + 0.5f) * 2 * h, (tsPy + c[i][1]) * 2 * h, 0, h * 0.94f, tsCol[tsPiece]); }
    // kuyu: arka duvar ve kenarlar
    alpha(20); u16 wc = RGB15(4, 6, 14);
    glBegin(GL_QUADS); GFX_COLOR = wc;
    glVertex3v16(floattov16(-TS_W * h - 0.04f), floattov16(-h - 0.04f), floattov16(-h - 0.02f)); glVertex3v16(floattov16(TS_W * h + 0.04f), floattov16(-h - 0.04f), floattov16(-h - 0.02f));
    glVertex3v16(floattov16(TS_W * h + 0.04f), floattov16(TS_H * 2 * h), floattov16(-h - 0.02f)); glVertex3v16(floattov16(-TS_W * h - 0.04f), floattov16(TS_H * 2 * h), floattov16(-h - 0.02f));
    glEnd(); alpha(31);
    glPopMatrix(1);
    chO[0].sx = 128 + (x0 + TS_W * h) * CAM_F * 96 / 5.6f; chO[0].sy = bossFeetY(); chO[0].top = chO[0].sy - 110; chO[0].act = bossRoar > 0 ? ROAR_LEN - bossRoar : -1;
}

// ---- arka planlar: cizilmis sahneler (yumusak gecisli elipsler, kutular, ucgenler)
static int bkA;                                                    // sahnenin saydamligi (acilirken 0 -> 29)
static void bk(void) { alpha(bkA); }                               // yeni katman (kendi icinde ust uste binenler koyulasmaz)
static void chSky(u16 top, u16 hor, u16 g0, u16 g1)
{
    int fl = FLOOR_SY;
    bk(); glBoxFilledGradient(0, 0, 255, fl, top, hor, hor, top);
    bk(); glBoxFilledGradient(0, fl, 255, 191, g0, g1, g1, g0);
}
// elips (half: yalniz ust yarisi, tepe): ustten alta renk gecisi
static void elp(int cx, int cy, int rx, int ry, u16 ct, u16 cb, int half)
{
    int n = half ? (rx > 40 ? 12 : 8) : (rx > 14 ? 14 : 10), st = (half ? 16384 : 32768) / n, x0 = 0, y0 = 0; u16 c0 = 0, cm = half ? cb : mixI(ct, cb, 16);
    for (int i = 0; i <= n; i++) {
        s16 an = (s16)(-i * st); int s = sinLerp(an), x = cx + ((cosLerp(an) * rx) >> 12), y = cy + ((s * ry) >> 12);
        u16 c = half ? mixI(cb, ct, (-s) >> 7) : mixI(ct, cb, (s + 4096) >> 8);
        if (i) glTriangleFilledGradient(cx, cy, x, y, x0, y0, cm, c, c0);
        x0 = x; y0 = y; c0 = c;
    }
}
static void rct(int x0, int y0, int x1, int y1, u16 c) { glBoxFilled(x0, y0, x1, y1, c); }
static void rgr(int x0, int y0, int x1, int y1, u16 l, u16 r) { glBoxFilledGradient(x0, y0, x1, y1, l, l, r, r); }     // yatay gecis (silindir gibi)
static void tr3(int x0, int y0, int x1, int y1, int x2, int y2, u16 c) { glTriangleFilled(x0, y0, x1, y1, x2, y2, c); }
static void cloud(int x, int y, int r, u16 c, u16 sh)
{
    bk(); elp(x - r, y, r * 3 / 4, r / 2, c, sh, 1); elp(x + r, y, r * 3 / 4, r * 2 / 5, c, sh, 1); elp(x, y, r, r * 4 / 5, c, sh, 1);
}
static void chClouds(int n, u16 c, u16 sh)
{
    for (int i = 0; i < n; i++) cloud(((i * 97 + 40 + (frame >> 3) * (1 + (i & 1))) % 340) - 40, 34 + (i * 31) % 34, 13 + (i * 5) % 9, c, sh);
}
static void tree(int x, int y, int h, u16 l0, u16 l1)
{
    bk(); rgr(x - 3, y - h / 2, x + 3, y, RGB15(17, 10, 4), RGB15(10, 6, 2));
    bk(); elp(x - h / 4, y - h / 2, h / 4, h / 4, l0, l1, 0); elp(x + h / 4, y - h / 2, h / 4, h / 4, l0, l1, 0); elp(x, y - h * 3 / 4, h / 3, h / 3, l0, l1, 0);
}
static void palm(int x, int y, int h)
{
    int lx = x, ly = y; bk();
    for (int i = 1; i <= 5; i++) { int nx = x + i * i / 2, ny = y - h * i / 5; u16 c = i & 1 ? RGB15(20, 12, 5) : RGB15(24, 15, 7); tr3(lx - 3, ly, lx + 4, ly, nx + 3, ny, c); tr3(lx - 3, ly, nx + 3, ny, nx - 2, ny, c); lx = nx; ly = ny; }
    bk(); int sw = sinLerp((s16)(frame * 180)) >> 11;
    for (int i = 0; i < 6; i++) { static const s8 L[6][4] = { { -22, 2, -10, -9 }, { -17, 12, -11, 0 }, { -9, -13, -10, -10 }, { 22, 2, 10, -9 }, { 17, 12, 11, 0 }, { 9, -13, 10, -10 } }; tr3(lx, ly - 2, lx + L[i][2], ly + L[i][3], lx + L[i][0] + sw, ly + L[i][1], i % 3 == 1 ? RGB15(3, 15, 4) : RGB15(6, 22, 5)); tr3(lx, ly + 2, lx + L[i][2], ly + L[i][3], lx + L[i][0] + sw, ly + L[i][1], RGB15(4, 18, 4)); }
}
static void fence(int y, int h, int st, u16 c, u16 d) { bk(); rct(0, y - h * 3 / 4, 255, y - h * 3 / 4 + 2, d); rct(0, y - h / 3, 255, y - h / 3 + 2, d); bk(); for (int x = 2; x < 256; x += st) { rct(x, y - h, x + st / 2, y, c); tr3(x, y - h, x + st / 4, y - h - 4, x + st / 2 + 1, y - h, c); } }
static void flower(int x, int y, u16 c) { int s = sinLerp((s16)(frame * 220 + x * 900)) >> 11; rct(x, y - 6, x, y, RGB15(4, 16, 3)); elp(x + s, y - 8, 3, 3, c, c, 0); rct(x + s - 1, y - 9, x + s, y - 8, RGB15(31, 28, 6)); }
static void chStarB(int x, int y, int r, u16 c)
{
    for (int i = 0; i < 5; i++) { int a = i * 6554 - 8192, b = a + 3277, d = a - 3277, r2 = r * 27 / 64; int ax = x + ((cosLerp((s16)a) * r) >> 12), ay = y + ((sinLerp((s16)a) * r) >> 12); tr3(x, y, ax, ay, x + ((cosLerp((s16)b) * r2) >> 12), y + ((sinLerp((s16)b) * r2) >> 12), c); tr3(x, y, x + ((cosLerp((s16)d) * r2) >> 12), y + ((sinLerp((s16)d) * r2) >> 12), ax, ay, c); }
}
// buz kristali: isik alan ve golgede kalan iki yuz, parlak kenar
static void iceSpk(int x, int y, int w, int h, int lean, u16 lt, u16 dk)
{
    int tx = x + lean, ty = y - h, m = x + lean / 3;
    tr3(x - w, y, m, y, tx, ty, lt); tr3(m, y, x + w, y, tx, ty, dk); tr3(x - w, y, x - w + 2, y, tx, ty, RGB15(29, 31, 31));
}
static void chBack(void)
{
    if (bossK <= 0) return;
    const ChScene *sc = chSc(); float g = bossSpan(0, 30) * bossK; int fl = FLOOR_SY; bkA = (int)(29 * g);
    if (g < 0.03f) return;
    const u16 W = RGB15(31, 31, 31), WS = RGB15(24, 28, 31);
    switch (sc->style) {
    case 0:                                                      // Mario 64: kale, tepeler
        chSky(RGB15(6, 15, 31), RGB15(21, 28, 31), RGB15(9, 25, 6), RGB15(4, 15, 3)); chClouds(3, W, WS);
        bk(); elp(120, fl, 60, 26, RGB15(13, 25, 14), RGB15(16, 27, 20), 1); elp(250, fl, 50, 34, RGB15(12, 24, 13), RGB15(16, 27, 20), 1);
        bk(); rgr(196, fl - 40, 236, fl, RGB15(31, 29, 26), RGB15(24, 21, 20)); rgr(208, fl - 62, 224, fl - 38, RGB15(31, 30, 27), RGB15(25, 22, 21)); tr3(204, fl - 61, 216, fl - 82, 228, fl - 61, RGB15(29, 7, 6));
        for (int i = 0; i < 2; i++) { int x = 188 + i * 48; rgr(x, fl - 50, x + 10, fl, RGB15(31, 29, 26), RGB15(23, 20, 19)); tr3(x - 3, fl - 49, x + 5, fl - 66, x + 14, fl - 49, RGB15(29, 7, 6)); }
        bk(); rct(211, fl - 16, 221, fl, RGB15(15, 8, 4)); elp(216, fl - 16, 5, 6, RGB15(15, 8, 4), RGB15(15, 8, 4), 1); elp(216, fl - 48, 4, 5, RGB15(12, 20, 31), RGB15(31, 16, 22), 0);
        bk(); elp(150, fl + 1, 44, 13, RGB15(10, 26, 7), RGB15(8, 23, 5), 1); elp(252, fl + 1, 36, 12, RGB15(10, 26, 7), RGB15(8, 23, 5), 1);
        break;
    case 1: {                                                    // New Super Mario Bros: tepeler, boru, tugla, soru bloklari
        chSky(RGB15(9, 19, 31), RGB15(23, 29, 31), RGB15(25, 14, 6), RGB15(16, 8, 3)); chClouds(3, W, WS);
        bk(); elp(140, fl, 34, 46, RGB15(12, 27, 14), RGB15(18, 29, 22), 1); elp(200, fl, 44, 62, RGB15(10, 25, 12), RGB15(17, 28, 21), 1); elp(108, fl, 26, 26, RGB15(14, 28, 12), RGB15(18, 29, 20), 1);
        bk(); rgr(226, fl - 30, 233, fl, RGB15(5, 17, 4), RGB15(14, 31, 10)); rgr(233, fl - 30, 248, fl, RGB15(14, 31, 10), RGB15(3, 13, 3)); rgr(223, fl - 38, 233, fl - 30, RGB15(5, 18, 4), RGB15(17, 31, 13)); rgr(233, fl - 38, 251, fl - 30, RGB15(17, 31, 13), RGB15(3, 14, 3)); rct(223, fl - 30, 251, fl - 29, RGB15(2, 9, 2));
        bk(); for (int y = fl + 6, r = 0; y < 192; y += 13, r++) { rct(0, y, 255, y, RGB15(12, 5, 2)); rct(0, y + 1, 255, y + 1, RGB15(29, 18, 9)); for (int x = (r & 1) * 13; x < 256; x += 26) rct(x, y, x, y + 12, RGB15(12, 5, 2)); }
        bk(); glBoxFilledGradient(0, fl - 1, 255, fl + 4, RGB15(12, 29, 7), RGB15(5, 19, 3), RGB15(5, 19, 3), RGB15(12, 29, 7)); for (int x = 4; x < 256; x += 12) elp(x, fl + 4, 5, 4, RGB15(5, 19, 3), RGB15(5, 19, 3), 0);
        for (int i = 0; i < 3; i++) {
            int bx = 150 + i * 24, by = 40, hit = 0; if (chO[0].act >= 0 && i == 1) { float k = clampf((chO[0].act - 30) / 14.0f, 0, 1); by -= (int)(7 * sinf_(k * 3.14159f)); hit = chO[0].act > 36; }
            bk(); rct(bx, by, bx + 21, by + 21, RGB15(14, 7, 1)); bk(); glBoxFilledGradient(bx + 1, by + 1, bx + 20, by + 20, hit ? RGB15(22, 14, 8) : RGB15(31, 27, 9), hit ? RGB15(17, 10, 5) : RGB15(30, 17, 2), hit ? RGB15(17, 10, 5) : RGB15(30, 17, 2), hit ? RGB15(22, 14, 8) : RGB15(31, 27, 9));
            bk(); u16 q = RGB15(14, 7, 1); rct(bx + 2, by + 2, bx + 3, by + 3, q); rct(bx + 18, by + 2, bx + 19, by + 3, q); rct(bx + 2, by + 18, bx + 3, by + 19, q); rct(bx + 18, by + 18, bx + 19, by + 19, q);
            if (!hit) for (int s = 1; s >= 0; s--) { u16 k = s ? RGB15(16, 8, 1) : W; bk(); rct(bx + 7 + s, by + 4 + s, bx + 13 + s, by + 6 + s, k); rct(bx + 6 + s, by + 5 + s, bx + 8 + s, by + 8 + s, k); rct(bx + 12 + s, by + 5 + s, bx + 14 + s, by + 9 + s, k); rct(bx + 9 + s, by + 9 + s, bx + 12 + s, by + 13 + s, k); rct(bx + 9 + s, by + 15 + s, bx + 12 + s, by + 17 + s, k); }
        }
        break; }
    case 2: {                                                    // Mario Kart: tribun, bayrak, pist
        chSky(RGB15(8, 17, 31), RGB15(24, 29, 31), RGB15(12, 12, 14), RGB15(6, 6, 8)); chClouds(3, W, WS); int mv = (int)(4 * (1 - chO[0].run)) * 0;
        bk(); elp(120, fl, 70, 30, RGB15(9, 23, 8), RGB15(14, 27, 14), 1); elp(230, fl, 60, 40, RGB15(8, 21, 8), RGB15(14, 27, 14), 1);
        bk(); rgr(130, fl - 34, 250, fl - 6, RGB15(22, 23, 26), RGB15(17, 18, 21)); rct(126, fl - 38, 254, fl - 34, RGB15(29, 5, 5));
        bk(); for (int r = 0; r < 3; r++) for (int x = 0; x < 15; x++) { static const u16 cc[5] = { RGB15(31, 8, 6), RGB15(31, 27, 6), RGB15(8, 14, 30), RGB15(31, 31, 31), RGB15(8, 24, 8) }; int j = ((frame >> 3) + x * 3 + r) % 7 == 0; rct(134 + x * 8, fl - 31 + r * 8 - j, 137 + x * 8, fl - 28 + r * 8 - j, cc[(x * 7 + r * 3) % 5]); }
        for (int k = 0; k < 2; k++) { int x = 122 + k * 128; bk(); rct(x, fl - 62, x + 2, fl - 4, RGB15(20, 20, 22)); bk(); for (int i = 0; i < 12; i++) { int w = sinLerp((s16)(frame * 700 + (i / 3) * 6000)) >> 11; rct(x - 4 - (i / 3) * 5, fl - 62 + (i % 3) * 5 + w, x - (i / 3) * 5, fl - 58 + (i % 3) * 5 + w, (i / 3 + i % 3) & 1 ? RGB15(4, 4, 5) : W); } }
        bk(); for (int x = -32; x < 256; x += 32) { rct(x + 16 + mv, fl - 4, x + 31 + mv, fl + 2, RGB15(30, 4, 4)); rct(x + 32 + mv, fl - 4, x + 47 + mv, fl + 2, W); }
        bk(); for (int x = -20; x < 256; x += 56) { tr3(x + 12, 152, x + 40, 152, x + 30, 157, RGB15(29, 29, 30)); tr3(x + 12, 152, x + 30, 157, x, 157, RGB15(29, 29, 30)); }
        break; }
    case 3:                                                      // Mario & Luigi: mantar evler, cit, cicekler
        chSky(RGB15(11, 21, 31), RGB15(28, 30, 31), RGB15(12, 27, 8), RGB15(5, 17, 4)); chClouds(3, W, WS);
        bk(); elp(130, fl, 64, 30, RGB15(15, 28, 13), RGB15(20, 30, 20), 1); elp(236, fl, 56, 42, RGB15(13, 26, 12), RGB15(20, 30, 20), 1);
        for (int k = 0; k < 2; k++) { int x = k ? 236 : 126, r = k ? 20 : 15, y = fl; u16 c = k ? RGB15(8, 22, 8) : RGB15(30, 6, 6); bk(); rgr(x - r * 2 / 3, y - r, x + r * 2 / 3, y, RGB15(31, 29, 23), RGB15(24, 20, 15)); elp(x, y - r + 2, r, r, c, mixI(c, 0, 10), 1); bk(); elp(x, y - r - r / 3, r / 4, r / 4, W, W, 0); elp(x - r * 2 / 3, y - r, r / 5, r / 5, W, W, 1); elp(x + r * 2 / 3, y - r, r / 5, r / 5, W, W, 1); rct(x - 3, y - 9, x + 3, y, RGB15(14, 8, 4)); }
        fence(fl + 3, 13, 11, RGB15(31, 31, 30), RGB15(25, 25, 25)); bk(); for (int i = 0; i < 7; i++) flower(112 + i * 23, fl + 9 + (i * 5) % 7, i & 1 ? RGB15(31, 12, 18) : RGB15(31, 24, 6));
        break;
    case 4:                                                      // Donkey Kong: orman, sarmasik, varil
        chSky(RGB15(3, 12, 9), RGB15(18, 27, 11), RGB15(13, 9, 4), RGB15(6, 4, 2));
        bk(); for (int i = 0; i < 4; i++) tr3(150 + i * 26, 0, 162 + i * 26, 0, 90 + i * 40, fl, RGB15(24, 29, 14));
        bk(); for (int i = 0; i < 5; i++) elp(20 + i * 58, fl, 36, 34 + (i * 13) % 22, RGB15(5, 17, 6), RGB15(9, 21, 8), 1);
        bk(); for (int i = 0; i < 3; i++) { int x = 116 + i * 60; rgr(x, 0, x + 9, fl + 2, RGB15(13, 9, 5), RGB15(7, 5, 3)); } bk(); for (int i = 0; i < 9; i++) elp(i * 32, -2, 24, 26 + (i * 7) % 12, RGB15(3, 13, 3), RGB15(7, 20, 5), 0);
        bk(); for (int i = 0; i < 5; i++) { int x = 104 + i * 36, h = 40 + (i * 23) % 34, sw = sinLerp((s16)(frame * 130 + i * 9000)) >> 10; tr3(x, 0, x + 3, 0, x + sw + 1, h, RGB15(5, 15, 3)); elp(x + sw, h, 4, 6, RGB15(9, 23, 6), RGB15(5, 15, 3), 0); }
        bk(); rgr(224, fl - 24, 236, fl + 4, RGB15(15, 8, 3), RGB15(26, 16, 7)); rgr(236, fl - 24, 250, fl + 4, RGB15(26, 16, 7), RGB15(12, 6, 2)); rct(223, fl - 20, 251, fl - 17, RGB15(9, 9, 10)); rct(223, fl - 3, 251, fl, RGB15(9, 9, 10)); bk(); elp(237, fl - 10, 7, 6, RGB15(29, 6, 4), RGB15(24, 4, 3), 0); tr3(233, fl - 13, 242, fl - 10, 233, fl - 7, RGB15(31, 27, 6));
        bk(); for (int i = 0; i < 6; i++) elp(100 + i * 32, fl + 2, 12, 7, RGB15(8, 21, 5), RGB15(5, 14, 3), 1);
        break;
    case 5: {                                                    // WarioWare: donen isinlar, sehir, sahne
        chSky(RGB15(31, 25, 5), RGB15(31, 17, 2), RGB15(17, 6, 21), RGB15(8, 2, 12)); int cx = 172, cy = 76;
        bk(); for (int i = 0; i < 12; i++) { int an = i * 32768 / 12 + frame * 25, an2 = an + 1365; tr3(cx, cy, cx + ((cosLerp((s16)an) * 230) >> 12), cy + ((sinLerp((s16)an) * 230) >> 12), cx + ((cosLerp((s16)an2) * 230) >> 12), cy + ((sinLerp((s16)an2) * 230) >> 12), RGB15(31, 29, 11)); }
        bk(); glBoxFilledGradient(0, fl, 255, 191, RGB15(17, 6, 21), RGB15(8, 2, 12), RGB15(8, 2, 12), RGB15(17, 6, 21)); bk(); for (int i = -4; i < 9; i += 2) { tr3(128 + i * 24, fl, 128 + (i + 1) * 24, fl, 128 + i * 60, 191, RGB15(23, 10, 27)); tr3(128 + (i + 1) * 24, fl, 128 + (i + 1) * 60, 191, 128 + i * 60, 191, RGB15(15, 5, 19)); }
        bk(); static const u8 B[7][2] = { { 104, 30 }, { 122, 44 }, { 140, 24 }, { 200, 36 }, { 217, 54 }, { 236, 32 }, { 250, 46 } }; for (int i = 0; i < 7; i++) rct(B[i][0], fl - B[i][1], B[i][0] + 15, fl, i & 1 ? RGB15(20, 8, 4) : RGB15(24, 11, 3)); bk(); for (int i = 0; i < 7; i++) for (int y = 5; y < B[i][1] - 3; y += 8) for (int q = 0; q < 2; q++) if ((i * 3 + y + q * 5 + (frame >> 6)) % 4) rct(B[i][0] + 3 + q * 6, fl - B[i][1] + y, B[i][0] + 5 + q * 6, fl - B[i][1] + y + 3, RGB15(31, 28, 9));
        break; }
    case 6: case 7: {                                            // Kirby: Dream Land (6 gunduz, 7 gece)
        int n = sc->style == 7;
        chSky(n ? RGB15(3, 3, 14) : RGB15(16, 23, 31), n ? RGB15(18, 11, 27) : RGB15(31, 27, 27), n ? RGB15(8, 19, 13) : RGB15(13, 28, 10), n ? RGB15(4, 11, 9) : RGB15(7, 20, 6));
        if (!n) chClouds(4, W, RGB15(31, 26, 28)); else { bk(); elp(222, 44, 17, 17, RGB15(31, 31, 24), RGB15(29, 27, 16), 0); bk(); elp(229, 40, 14, 14, RGB15(4, 4, 15), RGB15(6, 5, 17), 0); }
        for (int i = 0; i < (n ? 16 : 0); i++) { u32 h = (u32)i * 2654435761u; int tw = (sinLerp((s16)(frame * (150 + (h & 127)) + i * 7000)) * 16 >> 12); if (tw > 0) spr(dotImg, (h >> 8) % 256, 26 + (h >> 20) % 70, FX(0.06f), FX(0.06f), RGB15(31, 31, 24), (int)(tw * 1.8f * g)); }
        u16 h0 = n ? RGB15(9, 16, 22) : RGB15(17, 29, 20), h1 = n ? RGB15(13, 14, 25) : RGB15(24, 31, 25), t0 = n ? RGB15(6, 17, 11) : RGB15(12, 27, 9), t1 = n ? RGB15(4, 11, 8) : RGB15(7, 19, 5);
        bk(); elp(128, fl, 50, 28, h0, h1, 1); elp(196, fl, 40, 44, h0, h1, 1); elp(250, fl, 44, 30, h0, h1, 1);
        tree(238, fl + 3, 54, t0, t1); tree(116, fl + 1, 34, t0, t1); bk(); for (int i = 0; i < 5; i++) { int x = 226 + (i * 11) % 26, y = fl - 40 + (i * 17) % 24; elp(x, y, 2, 3, RGB15(31, 8, 8), RGB15(24, 3, 5), 0); }
        bk(); for (int i = 0; i < 8; i++) flower(106 + i * 20, fl + 8 + (i * 7) % 9, i % 3 == 0 ? RGB15(31, 31, 31) : i % 3 == 1 ? RGB15(31, 16, 24) : RGB15(31, 26, 8));
        break; }
    case 8: {                                                    // Sonic Rush: gun batimi, deniz kenari sehir
        chSky(RGB15(11, 6, 21), RGB15(31, 19, 10), RGB15(13, 13, 17), RGB15(6, 6, 9)); bk(); elp(196, fl - 8, 30, 30, RGB15(31, 30, 16), RGB15(31, 15, 8), 0);
        for (int L = 0; L < 2; L++) { bk(); u16 c = L ? RGB15(8, 5, 14) : RGB15(17, 9, 19); for (int i = 0; i < 10; i++) { int x = i * 28 - L * 12, h = (L ? 24 : 46) + (i * 53 + L * 31) % 34; rct(x, fl - h, x + 18, fl, c); if ((i + L) % 3 == 0) rct(x + 8, fl - h - 8, x + 9, fl - h, c); } if (L) { bk(); for (int i = 0; i < 10; i++) { int x = i * 28 - 12, h = 24 + (i * 53 + 31) % 34; for (int w = fl - h + 5; w < fl - 4; w += 8) for (int q = 0; q < 3; q++) if ((i * 7 + w + q * 3) % 5 > 1) rct(x + 3 + q * 5, w, x + 5 + q * 5, w + 2, RGB15(31, 27, 13)); } } }
        bk(); rct(0, fl - 3, 255, fl - 1, RGB15(24, 25, 28)); rct(0, fl, 255, fl + 1, RGB15(4, 4, 6)); bk(); { int o = (frame * 2) % 64; for (int x = -64; x < 256; x += 64) { tr3(x + o + 20, 158, x + o + 52, 158, x + o + 38, 163, RGB15(31, 27, 6)); tr3(x + o + 20, 158, x + o + 38, 163, x + o + 4, 163, RGB15(31, 27, 6)); } }
        break; }
    case 9: {                                                    // Sonic klasik: Green Hill
        chSky(RGB15(4, 11, 30), RGB15(17, 26, 31), RGB15(22, 12, 4), RGB15(12, 6, 2)); chClouds(3, W, WS);
        bk(); elp(120, fl - 8, 60, 26, RGB15(10, 17, 24), RGB15(14, 22, 28), 1); elp(230, fl - 8, 60, 34, RGB15(9, 15, 23), RGB15(14, 22, 28), 1); bk(); glBoxFilledGradient(0, fl - 12, 255, fl - 4, RGB15(8, 18, 31), RGB15(16, 26, 31), RGB15(16, 26, 31), RGB15(8, 18, 31)); for (int i = 0; i < 6; i++) { int x = (i * 47 + (frame >> 1)) % 256; rct(x, fl - 10 + (i & 1) * 3, x + 10, fl - 10 + (i & 1) * 3, W); }
        palm(228, fl, 58); palm(116, fl - 2, 40);
        bk(); for (int y = fl + 4, r = 0; y < 192; y += 12, r++) for (int x = (r & 1) * 12; x < 256; x += 24) rct(x, y, x + 11, y + 11, RGB15(14 - r, 7 - r / 2, 2));
        bk(); glBoxFilledGradient(0, fl - 4, 255, fl + 3, RGB15(13, 30, 6), RGB15(4, 18, 3), RGB15(4, 18, 3), RGB15(13, 30, 6)); for (int x = 3; x < 256; x += 8) tr3(x, fl + 3, x + 7, fl + 3, x + 3, fl + 9, RGB15(5, 20, 3));
        bk(); for (int i = 0; i < 4; i++) { int x = 140 + i * 30, s = sinLerp((s16)(frame * 220 + x * 900)) >> 11; if (x > 215) x += 28; rct(x, fl - 12, x, fl - 3, RGB15(4, 16, 3)); for (int k = 0; k < 5; k++) elp(x + s + ((cosLerp((s16)(k * 6554)) * 4) >> 12), fl - 14 + ((sinLerp((s16)(k * 6554)) * 4) >> 12), 3, 3, i & 1 ? RGB15(31, 26, 4) : RGB15(27, 10, 30), i & 1 ? RGB15(31, 20, 2) : RGB15(20, 6, 26), 0); elp(x + s, fl - 14, 2, 2, W, W, 0); }
        break; }
    case 10:                                                     // Bitkiler Zombilere Karsi: ev, cit, mezar taslari, aycicegi
        chSky(RGB15(9, 19, 31), RGB15(26, 30, 31), RGB15(13, 26, 5), RGB15(6, 16, 2)); chClouds(2, W, WS); bk(); elp(210, fl - 10, 70, 30, RGB15(9, 21, 7), RGB15(12, 24, 9), 1);
        fence(fl + 1, 26, 12, RGB15(27, 18, 10), RGB15(17, 10, 5));
        bk(); for (int c = 0; c < 6; c++) for (int r = 0; r < 3; r++) if ((c + r) & 1) { int y0 = fl + 2 + r * 20, y1 = y0 + 19, a = y0 - fl + 60, b = y1 - fl + 60, k = c - 3; tr3(128 + k * a, y0, 128 + (k + 1) * a, y0, 128 + k * b, y1, RGB15(10, 22, 3)); tr3(128 + (k + 1) * a, y0, 128 + (k + 1) * b, y1, 128 + k * b, y1, RGB15(9, 20, 3)); }
        for (int i = 0; i < 2; i++) { int x = 216 + i * 26, y = fl + 6 + i * 8; bk(); rgr(x - 9, y - 18, x + 9, y, RGB15(20, 21, 22), RGB15(13, 14, 16)); elp(x, y - 18, 9, 8, RGB15(22, 23, 24), RGB15(17, 18, 19), 1); bk(); rct(x - 1, y - 21, x, y - 8, RGB15(8, 9, 10)); rct(x - 4, y - 17, x + 3, y - 16, RGB15(8, 9, 10)); elp(x, y, 12, 4, RGB15(12, 7, 3), RGB15(9, 5, 2), 1); }
        { int s = sinLerp((s16)(frame * 260)) >> 10, x = 117, y = fl + 24; bk(); rct(x - 1, y - 18, x + 1, y, RGB15(6, 22, 3)); tr3(x, y, x - 11, y - 5, x - 2, y - 7, RGB15(8, 26, 4)); tr3(x, y, x + 11, y - 5, x + 2, y - 7, RGB15(8, 26, 4)); bk(); for (int k = 0; k < 10; k++) elp(x + s + ((cosLerp((s16)(k * 3277)) * 9) >> 12), y - 24 + ((sinLerp((s16)(k * 3277)) * 9) >> 12), 4, 4, RGB15(31, 28, 5), RGB15(31, 21, 2), 0); bk(); elp(x + s, y - 24, 8, 8, RGB15(20, 11, 4), RGB15(15, 8, 3), 0); bk(); rct(x + s - 4, y - 27, x + s - 3, y - 24, 0); rct(x + s + 2, y - 27, x + s + 3, y - 24, 0); rct(x + s - 3, y - 21, x + s + 2, y - 21, 0); rct(x + s - 4, y - 22, x + s - 4, y - 22, 0); rct(x + s + 3, y - 22, x + s + 3, y - 22, 0); }
        break;
    case 11:                                                     // Tetris: gece mavisi, izgara
        chSky(RGB15(2, 3, 10), RGB15(6, 8, 20), RGB15(4, 5, 14), RGB15(2, 2, 8));
        for (int x = 0; x < 256; x += 16) { alpha((int)(8 * g)); glBoxFilled(x, 0, x, 191, RGB15(10, 14, 28)); }
        for (int y = 0; y < 192; y += 16) { alpha((int)(8 * g)); glBoxFilled(0, y, 255, y, RGB15(10, 14, 28)); }
        break;
    case 12: {                                                   // Toy Story: Andy'nin odasi
        chSky(RGB15(9, 17, 29), RGB15(13, 21, 31), RGB15(24, 15, 8), RGB15(14, 8, 4)); for (int i = 0; i < 9; i++) cloud(104 + (i % 3) * 58 + (i / 3 & 1) * 28, 38 + (i / 3) * 32, 10, W, RGB15(27, 30, 31));
        bk(); rct(0, fl - 7, 255, fl, RGB15(30, 29, 27)); rct(0, fl - 8, 255, fl - 8, RGB15(20, 20, 21)); bk(); for (int i = -8; i < 9; i++) { tr3(128 + i * 18, fl + 1, 129 + i * 18, fl + 1, 128 + i * 34, 191, RGB15(14, 8, 3)); }
        bk(); rgr(226, fl - 14, 246, fl + 6, RGB15(30, 8, 7), RGB15(22, 4, 4)); tr3(226, fl - 14, 246, fl - 14, 250, fl - 19, RGB15(31, 15, 13)); tr3(226, fl - 14, 250, fl - 19, 231, fl - 19, RGB15(31, 15, 13)); rgr(230, fl - 33, 247, fl - 17, RGB15(8, 16, 31), RGB15(5, 10, 23)); bk(); rct(232, fl - 9, 234, fl + 1, W); rct(238, fl - 9, 240, fl + 1, W); rct(232, fl - 9, 240, fl - 7, W); rct(232, fl - 5, 240, fl - 3, W); rct(234, fl - 30, 236, fl - 20, W); rct(234, fl - 30, 241, fl - 28, W); rct(234, fl - 26, 241, fl - 24, W); rct(234, fl - 22, 241, fl - 20, W); rct(241, fl - 29, 242, fl - 21, W);
        bk(); elp(122, fl + 14, 14, 14, RGB15(31, 28, 8), RGB15(27, 18, 2), 0); bk(); glBoxFilledGradient(109, fl + 11, 135, fl + 17, RGB15(8, 14, 30), RGB15(5, 9, 22), RGB15(5, 9, 22), RGB15(8, 14, 30)); bk(); chStarB(122, fl + 14, 8, RGB15(30, 5, 5));
        break; }
    case 13:                                                     // Nintendogs: park
        chSky(RGB15(12, 21, 31), RGB15(28, 31, 31), RGB15(15, 28, 8), RGB15(8, 19, 4)); chClouds(3, W, WS); bk(); elp(140, fl, 80, 24, RGB15(17, 29, 14), RGB15(21, 31, 20), 1);
        tree(236, fl + 1, 78, RGB15(12, 27, 8), RGB15(5, 17, 4)); tree(120, fl - 3, 48, RGB15(13, 27, 10), RGB15(6, 18, 5)); fence(fl + 1, 14, 12, W, RGB15(26, 27, 28));
        bk(); for (int i = 0; i < 6; i++) elp(110 + i * 30, fl + 3, 14, 7, RGB15(11, 26, 7), RGB15(8, 20, 5), 1); bk(); for (int i = 0; i < 6; i++) flower(116 + i * 25, fl + 12 + (i * 5) % 8, i & 1 ? RGB15(31, 31, 31) : RGB15(31, 14, 14));
        { int x = 238, y = fl + 30, r = 8; bk(); elp(x, y, r, r, RGB15(31, 12, 10), RGB15(22, 3, 4), 0); bk(); rct(x - 7, y - 1, x + 7, y + 1, W); elp(x - 3, y - 4, 2, 2, W, W, 0); }
        break;
    case 14: {                                                   // Adventure Time: agac ev, seker tepeler
        chSky(RGB15(8, 20, 31), RGB15(27, 31, 30), RGB15(14, 29, 10), RGB15(6, 19, 5)); chClouds(3, W, RGB15(31, 27, 29)); static const u16 rb[5] = { RGB15(31, 12, 12), RGB15(31, 22, 8), RGB15(30, 31, 12), RGB15(12, 29, 14), RGB15(12, 20, 31) };
        for (int i = 0; i < 6; i++) { alpha((int)(bkA * 0.75f)); u16 c = i < 5 ? rb[i] : RGB15(22, 29, 31); elp(150, fl, 72 - i * 5, 74 - i * 5, c, c, 1); }
        bk(); elp(116, fl, 40, 26, RGB15(31, 20, 26), RGB15(31, 26, 29), 1); elp(178, fl, 44, 20, RGB15(18, 29, 26), RGB15(24, 31, 29), 1); 
        bk(); rgr(224, fl - 60, 242, fl + 2, RGB15(20, 12, 6), RGB15(12, 7, 3)); tr3(216, fl + 3, 226, fl - 20, 240, fl + 3, RGB15(18, 11, 5)); tr3(228, fl + 3, 241, fl - 20, 252, fl + 3, RGB15(13, 7, 3)); bk(); elp(214, fl - 62, 20, 17, RGB15(11, 27, 9), RGB15(5, 18, 5), 0); elp(248, fl - 64, 20, 18, RGB15(11, 27, 9), RGB15(5, 18, 5), 0); elp(232, fl - 78, 24, 18, RGB15(13, 29, 10), RGB15(6, 20, 5), 0);
        bk(); elp(233, fl - 34, 6, 6, RGB15(31, 29, 14), RGB15(31, 23, 8), 0); bk(); rct(233, fl - 40, 233, fl - 28, RGB15(12, 7, 3)); rct(227, fl - 34, 239, fl - 34, RGB15(12, 7, 3)); rct(229, fl - 13, 237, fl + 1, RGB15(9, 5, 2)); elp(233, fl - 13, 4, 5, RGB15(9, 5, 2), RGB15(9, 5, 2), 1);
        break; }
    case 15: {                                                   // Cooking Mama: mutfak
        chSky(RGB15(31, 27, 20), RGB15(31, 30, 25), RGB15(25, 15, 7), RGB15(16, 9, 4)); bk(); for (int y = 26; y < fl - 22; y += 14) for (int x = ((y / 14) & 1) * 14; x < 256; x += 28) rct(x, y, x + 13, y + 13, RGB15(31, 23, 21));
        bk(); rct(110, 34, 158, 78, RGB15(30, 30, 29)); bk(); glBoxFilledGradient(113, 37, 155, 75, RGB15(10, 20, 31), RGB15(24, 30, 31), RGB15(24, 30, 31), RGB15(10, 20, 31)); cloud(136, 60, 8, W, WS); bk(); rct(133, 37, 135, 75, RGB15(30, 30, 29)); rct(113, 55, 155, 57, RGB15(30, 30, 29)); for (int i = 0; i < 2; i++) { int x = i ? 158 : 110, d = i ? -1 : 1; tr3(x, 33, x + d * 18, 33, x, 72, RGB15(30, 9, 11)); }
        bk(); rct(180, 62, 252, 65, RGB15(18, 10, 5)); rct(186, 66, 188, 70, RGB15(12, 7, 3)); rct(244, 66, 246, 70, RGB15(12, 7, 3)); bk(); rgr(186, 48, 206, 61, RGB15(31, 13, 10), RGB15(22, 5, 5)); rct(184, 46, 208, 48, RGB15(26, 8, 7)); rct(194, 43, 198, 45, RGB15(8, 8, 9)); rgr(214, 50, 224, 61, RGB15(30, 30, 31), RGB15(21, 22, 25)); rgr(230, 44, 238, 61, RGB15(14, 24, 10), RGB15(8, 16, 6)); rct(232, 40, 236, 44, RGB15(26, 20, 10)); rgr(242, 52, 250, 61, RGB15(31, 26, 10), RGB15(25, 17, 4));
        bk(); glBoxFilledGradient(0, fl - 24, 255, fl - 19, W, RGB15(25, 24, 23), RGB15(25, 24, 23), W); rct(0, fl - 18, 255, fl, RGB15(29, 21, 13)); for (int x = 8; x < 256; x += 42) { bk(); rct(x, fl - 15, x + 36, fl - 3, RGB15(25, 17, 9)); bk(); rct(x + 15, fl - 12, x + 21, fl - 11, RGB15(31, 29, 20)); }
        bk(); rgr(208, fl - 40, 236, fl - 25, RGB15(25, 26, 29), RGB15(13, 14, 17)); rct(205, fl - 42, 239, fl - 40, RGB15(28, 29, 31)); rct(200, fl - 36, 207, fl - 34, RGB15(6, 6, 7)); rct(237, fl - 36, 244, fl - 34, RGB15(6, 6, 7));
        for (int i = 0; i < 3; i++) { int life = (frame + i * 40) % 120; float k = life / 120.0f; spr(glowImg, 215 + i * 7 + (int)(4 * sinf_(k * 6 + i)), fl - 46 - (int)(30 * k), FX(0.06f + 0.09f * k), FX(0.06f + 0.09f * k), W, (int)(13 * g * sinf_(k * 3.14159f))); }
        break; }
    case 16: {                                                   // Pokemon Black 2: kutup gecesi, isik perdeleri, buz daglari
        chSky(RGB15(2, 3, 11), RGB15(9, 16, 24), RGB15(17, 25, 30), RGB15(5, 10, 19));
        for (int i = 0; i < 14; i++) spr(dotImg, (i * 83 + 17) % 256, 24 + (i * 37) % 52, FX(0.045f), FX(0.045f), W, (int)(g * (13 + 10 * sinf_(frame * 0.05f + i * 2))));
        for (int r = 0; r < 2; r++) {                            // dalgalanan isik perdeleri
            u16 c = r ? RGB15(20, 9, 26) : RGB15(5, 27, 20); int lx = 0, ly = 0;
            alpha((int)(bkA * (r ? 0.30f : 0.42f)) + 1);
            for (int i = 0; i <= 10; i++) {
                int x = i * 26 - 2, y = 46 + r * 16 + (sinLerp((s16)(frame * (70 + r * 30) + i * 3600 + r * 9000)) >> 9);
                if (i) { u16 d = RGB15(4, 8, 17); glTriangleFilledGradient(lx, ly, x, y, x, y - 30, c, c, d); glTriangleFilledGradient(lx, ly, x, y - 30, lx, ly - 30, c, d, d); }
                lx = x; ly = y;
            }
        }
        bk(); for (int i = 0; i < 6; i++) { static const s16 M[6][3] = { { 8, 34, 44 }, { 62, 40, 34 }, { 112, 38, 52 }, { 160, 34, 38 }, { 206, 42, 60 }, { 252, 34, 42 } }; int x = M[i][0], w = M[i][1], h = M[i][2];
            tr3(x - w, fl, x + 6, fl, x, fl - h, RGB15(14, 21, 28)); tr3(x + 6, fl, x + w, fl, x, fl - h, RGB15(8, 13, 22)); tr3(x - w / 4, fl - h * 3 / 4, x + w / 4, fl - h * 3 / 4, x, fl - h, RGB15(28, 30, 31)); }
        bk(); glBoxFilledGradient(0, fl - 2, 255, fl + 5, RGB15(28, 31, 31), RGB15(17, 25, 30), RGB15(17, 25, 30), RGB15(28, 31, 31));
        bk(); for (int i = 0; i < 5; i++) { int x = 12 + i * 58, y = fl + 14 + (i * 17) % 34; tr3(x, y, x + 34, y - 1, x + 20, y + 2, RGB15(24, 30, 31)); tr3(x + 20, y + 1, x + 26, y + 9, x + 23, y + 1, RGB15(24, 30, 31)); }
        bk(); iceSpk(246, fl + 10, 13, 62, 8, RGB15(18, 28, 31), RGB15(7, 17, 27)); iceSpk(228, fl + 9, 9, 34, -5, RGB15(20, 29, 31), RGB15(9, 19, 28)); iceSpk(114, fl + 6, 8, 30, -4, RGB15(18, 28, 31), RGB15(7, 17, 27)); iceSpk(126, fl + 7, 6, 18, 4, RGB15(20, 29, 31), RGB15(9, 19, 28));
        spr(glowImg, 178, fl - 26, FX(1.3f), FX(1.0f), RGB15(6, 26, 22), (int)(9 * g));
        break; }
    }
    for (int i = 0; i < sc->na; i++) if (chO[i].sx > -50) spr(glowImg, (int)chO[i].sx, (int)bossFeetY() + (i > 1) * 5 + 1, FX(0.36f * sc->a[i].s / 0.6f * (sc->style == 4 ? 2.1f : 1)), FX(sc->style == 4 ? 0.17f : 0.075f), RGB15(2, 2, 4), (int)(25 * bossK));
}

static void chDraw(void)
{
    const ChScene *sc = chSc();
    if (sc->style == 11) { tsDraw(); return; }
    chLight();
    for (int i = 0; i < sc->na; i++) chActor(i);
}

// ---- on katman: hareket efektleri
static void chCoin(float x, float y, float k, int a)             // donen altin para
{
    float w = fabsf(cosf_(k * 9)) * 0.16f + 0.02f;
    spr(glowImg, (int)x, (int)y, FX(w * 1.3f), FX(0.20f), RGB15(31, 24, 4), a); spr(dotImg, (int)x, (int)y, FX(w * 0.6f), FX(0.10f), RGB15(31, 31, 20), a);
}
static void chStar(float x, float y, float r, u16 c, int a, float rot)
{
    if (a <= 0) return;
    alpha(a);
    for (int i = 0; i < 5; i++) {
        float a0 = rot + i * 1.2566f, a1 = a0 + 0.6283f, a2 = a0 - 0.6283f;
        glTriangleFilled((int)x, (int)y, (int)(x + cosf_(a0) * r), (int)(y + sinf_(a0) * r), (int)(x + cosf_(a1) * r * 0.42f), (int)(y + sinf_(a1) * r * 0.42f), c);
        glTriangleFilled((int)x, (int)y, (int)(x + cosf_(a2) * r * 0.42f), (int)(y + sinf_(a2) * r * 0.42f), (int)(x + cosf_(a0) * r), (int)(y + sinf_(a0) * r), c);
    }
}
static void chFront(void)
{
    if (bossK <= 0) return;
    const ChScene *sc = chSc(); int A = (int)(31 * bossK), gy = (int)bossFeetY();
    ChOut *O = &chO[0]; float rt = O->act, t = frame / 60.0f;
    for (int i = 0; i < sc->na; i++) {                          // kosarken toz
        ChOut *o = &chO[i];
        if (o->run > 0.2f) for (int k = 0; k < 3; k++) {
            int life = (frame + k * 7 + i * 5) % 21; float q = life / 21.0f;
            spr(dotImg, (int)o->sx + 6 + (int)(q * 14) + k * 3, gy - 2 - (int)(sinf_(q * 3.14f) * 7), FX(0.10f + 0.12f * q), FX(0.08f + 0.08f * q), sc->style == 8 || sc->style == 9 || sc->style == 16 ? RGB15(31, 31, 31) : RGB15(28, 26, 22), (int)(A * 0.7f * (1 - q)));
        }
        if (o->land > 0 && o->land < 1) dotRing(o->sx, gy, 10 + 50 * easeOut(o->land), 3 + 7 * easeOut(o->land), 0.16f, RGB15(31, 28, 20), (int)(20 * (1 - o->land) * bossK), o->land);
    }
    switch (sc->style) {
    case 0: case 1:                                              // paralar: Mario ziplayinca halka halinde fiskirir / bloktan cikar
        if (rt >= 0) for (int i = 0; i < (sc->style ? 1 : 8); i++) {
            float k = sc->style ? span(rt, 36, 80) : span(rt, 18, 70); if (k <= 0 || k >= 1) continue;
            float an = i * 0.785f + k * 2, r = sc->style ? 0 : 30 * easeOut(k);
            float x = sc->style ? 161 + 24 : O->sx + cosf_(an) * r, y = sc->style ? 34 - 26 * sinf_(k * 3.14159f) : O->top - 10 + sinf_(an) * r * 0.5f - 20 * k;
            chCoin(x, y, k + i, (int)(A * (1 - k * k)));
        }
        if (sc->style == 0) for (int i = 0; i < 4; i++) { int life = (frame + i * 40) % 160; float k = life / 160.0f; chStar(30 + i * 60 + (i & 1) * 20, 30 + 20 * sinf_(k * 6.28f), 4, RGB15(31, 28, 6), (int)(A * 0.5f * sinf_(k * 3.14159f)), k * 3); }
        break;
    case 2:                                                      // kart: egzoz alevi, hizlanma
        if (rt >= 0 || O->run > 0.1f) for (int i = 0; i < 3; i++) {
            float c = cosLerp(deg(O->yaw)) / 4096.0f, s = sinLerp(deg(O->yaw)) / 4096.0f, ex, ey;
            project(O->wx - s * 0.75f, O->wy + 0.35f, O->wz - c * 0.75f, &ex, &ey);
            float f = 0.6f + 0.4f * sinf_(frame * 1.7f + i);
            spr(glowImg, (int)ex + i * 3, (int)ey - i, FX(0.16f * f), FX(0.10f * f), i ? RGB15(31, 20, 4) : RGB15(20, 24, 31), (int)(A * 0.8f));
        }
        if (rt >= 0) { float k = span(rt, 10, 90); dotRing(O->sx, gy - 10, 20 + 60 * k, 6 + 14 * k, 0.14f, RGB15(31, 26, 8), (int)(20 * (1 - k) * bossK), k * 4); }
        break;
    case 3:                                                      // Mario & Luigi: atlayinca yildiz parcalari
        for (int i = 0; i < sc->na; i++) if (chO[i].act >= 0) { float k = span(chO[i].act, 20, 60); if (k > 0 && k < 1) chStar(chO[i].sx, chO[i].top - 6 - 20 * k, 5 + 3 * k, i & 1 ? RGB15(10, 31, 10) : RGB15(31, 10, 8), (int)(A * (1 - k)), k * 4); }
        break;
    case 4:                                                      // Donkey Kong: gogsunu dovunce muzlar savrulur
        if (rt >= 0) for (int i = 0; i < 6; i++) { float k = span(rt, 20 + i * 4, 80 + i * 4); if (k <= 0 || k >= 1) continue; float x = O->sx + (i - 2.5f) * 14 * k, y = O->top + 10 - 50 * sinf_(k * 3.14159f) + 30 * k; spr(glowImg, (int)x, (int)y, FX(0.12f), FX(0.05f), RGB15(31, 28, 4), (int)(A * (1 - k))); }
        break;
    case 5:                                                      // Wario: altin paralar ve "W" isigi
        if (rt >= 0) for (int i = 0; i < 6; i++) { float k = span(rt, 10 + i * 6, 70 + i * 6); if (k > 0 && k < 1) chCoin(O->sx - 40 + i * 16, O->top - 20 + 70 * k * k, k + i, (int)(A * (1 - k))); }
        break;
    case 6: case 7:                                              // Kirby: yildizlar
        for (int i = 0; i < 5; i++) { int life = (frame + i * 31) % 150; float k = life / 150.0f; chStar(O->sx - 40 + i * 20, O->top - 10 - 40 * k, 3 + 2 * (i & 1), RGB15(31, 29, 8), (int)(A * 0.6f * sinf_(k * 3.14159f) * bossSpan(80, 120)), k * 5); }
        if (rt >= 0) { float k = span(rt, 30, 90); for (int i = 0; i < 6 && k > 0 && k < 1; i++) chStar(O->sx + cosf_(i * 1.05f) * 50 * k, O->top + 20 + sinf_(i * 1.05f) * 30 * k, 6 * (1 - k) + 2, RGB15(31, 29, 8), (int)(A * (1 - k)), k * 6); }
        if (sc->style == 7 && chO[0].sx > -50) for (int i = 0; i < 6; i++) spr(dotImg, (int)chO[0].sx + 10 + i * 8, (int)chO[0].sy - 20 + (int)(4 * sinf_(t * 6 + i)), FX(0.08f), FX(0.08f), RGB15(31, 30, 12), (int)(A * (1 - i / 6.0f)));
        break;
    case 8: case 9:                                              // Sonic: donen altin halkalar
        for (int i = 0; i < 5; i++) { float x = 140 + i * 22, y = 60 + 6 * sinf_(t * 2 + i), w = fabsf(cosf_(t * 3 + i)) * 0.14f + 0.03f; int a = (int)(A * bossSpan(20, 60)); if (rt >= 0) { float k = span(rt, 10 + i * 5, 50 + i * 5); y -= 60 * k; a = (int)(a * (1 - k)); } spr(glowImg, (int)x, (int)y, FX(w * 1.2f), FX(0.17f), RGB15(31, 26, 4), a); spr(dotImg, (int)x, (int)y, FX(w * 0.5f), FX(0.08f), RGB15(31, 31, 31), a / 2); }
        if (rt >= 0) { float k = span(rt, 6, 50); if (k > 0 && k < 1) spr(glowImg, (int)O->sx, (int)(O->top + 30), FX(0.6f * (1 - k) + 0.2f), FX(0.6f * (1 - k) + 0.2f), RGB15(10, 20, 31), (int)(A * 0.6f * (1 - k))); }
        break;
    case 10:                                                     // PvZ: gunes duser
        for (int i = 0; i < 2; i++) { int life = (frame + i * 190) % 380; float k = life / 380.0f; float x = 60 + i * 120, y = -10 + 140 * clampf(k * 2, 0, 1); spr(glowImg, (int)x, (int)y, FX(0.22f), FX(0.22f), RGB15(31, 28, 4), (int)(A * 0.8f * (k < 0.9f))); spr(dotImg, (int)x, (int)y, FX(0.12f), FX(0.12f), RGB15(31, 31, 18), (int)(A * (k < 0.9f))); }
        break;
    case 11:                                                     // Tetris: satir silinince isik
        if (tsClear >= 0) box(0, 0, 255, 191, RGB15(28, 30, 31), 6);
        break;
    case 12:                                                     // Woody: serif yildizi parlar
        if (rt >= 0) { float k = span(rt, 10, 70); if (k > 0 && k < 1) chStar(O->sx + 30, O->top + 10 - 30 * k, 8, RGB15(31, 26, 6), (int)(A * (1 - k)), k * 3); }
        break;
    case 13:                                                     // kopek: kalpler
        for (int i = 0; i < 3; i++) { int life = (frame + i * 50) % 150; float k = life / 150.0f; float x = O->sx + 20 + 6 * sinf_(k * 9 + i), y = O->top + 30 - 50 * k; int a = (int)(A * 0.7f * sinf_(k * 3.14159f) * (rt >= 0 ? 1.0f : 0.5f) * bossSpan(90, 120));
            spr(glowImg, (int)x - 2, (int)y, FX(0.07f), FX(0.07f), RGB15(31, 10, 16), a); spr(glowImg, (int)x + 2, (int)y, FX(0.07f), FX(0.07f), RGB15(31, 10, 16), a); spr(glowImg, (int)x, (int)y + 3, FX(0.06f), FX(0.06f), RGB15(31, 10, 16), a); }
        break;
    case 14:                                                     // Jake: renkli kivilcimlar
        if (rt >= 0) for (int i = 0; i < 8; i++) { float k = span(rt, 10, 80); if (k > 0 && k < 1) spr(dotImg, (int)(O->sx + cosf_(i * 0.785f) * 50 * k), (int)(O->top + 30 + sinf_(i * 0.785f) * 30 * k), FX(0.07f), FX(0.07f), i & 1 ? RGB15(31, 24, 4) : RGB15(31, 12, 20), (int)(A * (1 - k))); }
        break;
    case 15:                                                     // Cooking Mama: buhar ve isiltilar
        for (int i = 0; i < 4; i++) { int life = (frame + i * 30) % 120; float k = life / 120.0f; spr(glowImg, 30 + i * 12 + (int)(6 * sinf_(k * 6 + i)), gy - 30 - (int)(50 * k), FX(0.10f + 0.1f * k), FX(0.10f + 0.1f * k), RGB15(31, 31, 31), (int)(A * 0.3f * sinf_(k * 3.14159f))); }
        if (rt >= 0) for (int i = 0; i < 5; i++) { float k = span(rt, 10 + i * 5, 60 + i * 5); if (k > 0 && k < 1) chStar(O->sx - 40 + i * 20, O->top - 30 * k, 5, RGB15(31, 28, 10), (int)(A * (1 - k)), k * 4); }
        break;
    case 16: {                                                   // Black Kyurem: kar; kukreyince yerden buzlar firlar
        for (int i = 0; i < 16; i++) { int life = (frame * (2 + (i & 1)) / 2 + i * 47) % 200; spr(dotImg, ((i * 67 + life / 3) % 270) - 6 + (sinLerp((s16)(frame * 200 + i * 5000)) >> 10), life - 4, FX(0.05f + 0.02f * (i % 3)), FX(0.05f + 0.02f * (i % 3)), RGB15(30, 31, 31), (int)(A * 0.8f)); }
        float k = rt - 18; if (rt < 0 || k < 0) break;
        if (k < 12) box(0, 0, 255, 191, RGB15(16, 31, 30), (int)((12 - k) * 0.5f));
        for (int i = 0; i < 8; i++) {                            // iki yana sirayla cikan kristaller
            int sd = i & 1 ? 1 : -1, n = i / 2; float q = k - n * 4, up = easeOut(span(q, 0, 9)) * (1 - easeInOut(span(q, 44, 62))); if (up <= 0) continue;
            int x = (int)O->sx + sd * (30 + n * 15), h = (int)((40 - n * 5 + (i * 7) % 9) * up);
            alpha(A); if (h > 1) iceSpk(x, gy + 5 + (n & 1) * 4, 8 - n, h, sd * (5 + n * 2), n & 1 ? RGB15(26, 31, 31) : RGB15(19, 30, 31), n & 1 ? RGB15(10, 22, 31) : RGB15(6, 19, 28));
        }
        float r = span(k, 0, 40); if (r < 1) dotRing(O->sx, gy, 14 + 110 * easeOut(r), 4 + 14 * easeOut(r), 0.20f, RGB15(16, 31, 27), (int)(26 * (1 - r) * bossK), r);
        for (int i = 0; i < 10; i++) { float u = span(k, i % 4, 46 + i % 4); if (u <= 0 || u >= 1) continue; spr(dotImg, (int)(O->sx + cosf_(i * 0.63f) * 85 * u), (int)(gy - 70 * sinf_(u * 3.14159f) * (0.5f + 0.06f * i)), FX(0.09f), FX(0.09f), i & 1 ? RGB15(31, 31, 31) : RGB15(14, 31, 27), (int)(A * (1 - u))); }
        break; }
    }
}

// ================================================================== Pokemon Platinum: Giratina
// Model ve iskelet kullanicinin GLB dosyasindan (giratina.scn, tools/cast.py), hareketler tools/golge.py. Golgeden kara bir siluet
// olarak yukselir, kanatlarini acar, isik sonra gelir; bekleme, kukreme (act) ve arada basini uzatip kanat cirpma (act2). Arka plan, gozler ve kukreme halkasi: _boss.txt
static void giDraw(void)
{
    bossEyeA = 0;
    if (bossK <= 0 || bossT <= BOSS_WAIT + 24) return;
    float up = bossSpan(24, 88), rise = easeOut(up) * easeInOut(bossK), full = bossSpan(100, BOSS_FULL), t = frame / 60.0f;
    if (rise < 0.02f) return;
    float rt = ROAR_LEN - bossRoar, hit = bossRoar > 0 ? easeInOut(span(rt, 24, 34)) * (1 - easeInOut(span(rt, 60, 84))) : 0;
    float lit = (bossOut ? bossK * bossK : 1) * easeInOut(full), S = 0.70f, y0 = (96 - bossFeetY()) * -BOSS_Z / (CAM_F * 96);
    float x = BOSS_X + 0.05f + hit * 0.015f * ((frame & 2) ? 1 : -1), sy = S * rise, sx = S * (1 + 0.5f * (1 - rise));
    float yaw = -42 + 5 * sinf_(t * 0.5f), c = cosLerp(deg(yaw)) / 4096.0f, s = sinLerp(deg(yaw)) / 4096.0f;
    int tex = actTex(0), e = (int)(16 * lit), d = (int)(31 * lit);
    chD = &chDef[0]; chClip(CL_IDLE, t, chM);
    float en = (bossT - BOSS_WAIT - 24) / 60.0f, cyc = bossCyc();
    if (en < 2.4f) chBlend(CL_RUN, en < 2.2f ? en : 2.2f, 1 - clampf((en - 2.0f) / 0.4f, 0, 1));                 // giris
    if (bossRoar > 0) chBlend(CL_ACT, rt / 60.0f, span(rt, 0, 8) * (1 - span(rt, ROAR_LEN - 10, ROAR_LEN)));
    else for (int i = 0; i < 2; i++) {                            // dongude iki kez
        float a = cyc - (i ? 400 : 110), l = chLen(CL_ACT2) * 60;
        if (cyc >= 0 && a >= 0 && a < l) chBlend(CL_ACT2, a / 60.0f, span(a, 0, 12) * (1 - span(a, l - 12, l)));
    }
    chLight();
    glMaterialf(GL_DIFFUSE, RGB15(d, d, d)); glMaterialf(GL_EMISSION, RGB15(e, e, e));      // golgeden cikar: once kapkara
    if (tex >= 0) {
        glPushMatrix();
        glTranslatef32(floattof32(x), floattof32(y0), floattof32(BOSS_Z)); glRotateYi(deg(yaw));
        glScalef32(floattof32(sx), floattof32(sy), floattof32(sx));
        chCall(1, tex);
        glPopMatrix(1);
    }
    float o[3]; chPoint(chD->head, 0, chD->ey, chD->ez, o);        // gozler kafayla birlikte gider
    project(x + (c * o[0] + s * o[2]) * sx, y0 + o[1] * sy, BOSS_Z + (-s * o[0] + c * o[2]) * sx, &bossEyeX, &bossEyeY);
    bossEyeA = tex >= 0 ? bossSpan(58, 70) * bossK * (1 - full) : 0;
}

// ================================================================== karakter sahnesi: Zelda Phantom Hourglass
// Link ve kilici karttan gelir (link.scn, tools/zelda.py): gercek doku, isik ve iskelet 3B motorda (_ch.txt).
// Sahile kosarak gelir, one takla atip durur, kartusa doner; dokununca (ve donguyle) kilic savurup donme saldirisi yapar.
#define L_HANDL_X 2932
#define L_HANDL_Y 7032
#define L_HANDL_Z 1898
#define L_TIP_X 11754
#define L_TIP_Y 6934
#define L_TIP_Z 1928
#define L_EYE_X 882
#define L_EYE_Y 9448
#define L_EYE_Z 4478
#define L_HANDL 9                       // kilicin baglandigi kemik (sol el)
enum { L_WAIT, L_DASH, L_ROLL, L_LOOK, L_SPIN, L_SLASH };
#define LK_X 1.0f
#define LK_Z (-5.5f)
#define LK_S 0.64f
#define LK_ROLL 56.0f                   // taklanin basladigi an
#define LK_STOP 80.0f                   // durdugu an
static float lkSx = 200, lkSy = 150, lkTipX[12], lkTipY[12], lkHx[12], lkHy[12], lkEyeX[2], lkEyeY[2], lkEyeA = 0, lkSword = 0, lkRun = 0;
static int lkTrailN = 0;

static void lkBack(void)
{
    if (bossK <= 0) return;
    float g = bossSpan(0, 30) * bossK;
    int fl = FLOOR_SY, a = (int)(29 * g), sx = 128 + (int)(LK_X * CAM_F * 96 / -LK_Z);
    (void)a; if (g < 0.03f) return;
    bkA = (int)(29 * g); const u16 W = RGB15(31, 31, 31), WS = RGB15(24, 29, 31);
    chSky(RGB15(5, 15, 30), RGB15(22, 29, 31), RGB15(30, 26, 17), RGB15(25, 19, 11)); chClouds(3, W, WS);
    bk(); glBoxFilledGradient(0, fl - 20, 255, fl, RGB15(6, 19, 28), RGB15(7, 25, 28), RGB15(7, 25, 28), RGB15(6, 19, 28));      // deniz
    bk(); elp(222, fl - 19, 34, 15, RGB15(9, 23, 10), RGB15(6, 17, 10), 1); elp(206, fl - 19, 16, 24, RGB15(17, 14, 11), RGB15(9, 16, 10), 1);      // ada
    {   int bx = 128 + (frame >> 3) % 60, by = fl - 17 + (sinLerp((s16)(frame * 130)) >> 11);                       // yelkenli
        bk(); tr3(bx - 9, by, bx + 10, by, bx + 6, by + 5, RGB15(24, 7, 5)); tr3(bx - 9, by, bx + 6, by + 5, bx - 6, by + 5, RGB15(24, 7, 5)); rct(bx, by - 16, bx, by, RGB15(14, 8, 4)); tr3(bx + 1, by - 16, bx + 9, by - 3, bx + 1, by - 3, W); tr3(bx - 1, by - 13, bx - 1, by - 3, bx - 6, by - 3, RGB15(29, 29, 27)); }
    bk(); for (int i = 0; i < 6; i++) { int x = (i * 47 + (frame >> 2)) % 280 - 20, y = fl - 14 + (i * 5) % 12; rct(x, y, x + 9 + i % 3 * 4, y, RGB15(24, 31, 31)); }
    {   int w = sinLerp((s16)(frame * 90)) >> 11; bk(); for (int i = 0; i < 9; i++) elp(i * 32, fl + 1 + w, 19, 4, W, RGB15(18, 29, 30), 0); }                                     // kiyi kopugu
    palm(238, fl + 10, 74); bk(); elp(238, fl + 11, 20, 6, RGB15(9, 22, 6), RGB15(6, 16, 4), 1);
    bk(); elp(122, fl + 13, 6, 5, RGB15(31, 20, 17), RGB15(28, 13, 12), 1); chStarB(214, fl + 22, 6, RGB15(31, 15, 9)); elp(150, fl + 25, 3, 2, W, WS, 0);      // kabuk, deniz yildizi
    float near = bossSpan(LK_ROLL - 30, LK_STOP);               // golge
    spr(glowImg, (int)lkSx, fl + 15, FX(0.42f), FX(0.08f), RGB15(10, 6, 2), (int)(24 * bossK * (0.4f + 0.6f * near)));
    (void)sx; (void)lkSy;
}

static void lkDraw(void)
{
    float tf = bossT - BOSS_WAIT, t = frame / 60.0f;
    if (bossK <= 0 || tf < 6) return;
    float rt = ROAR_LEN - bossRoar, cyc = bossCyc();
    chD = &chDef[0]; chLight();
    // ---- govde: kos -> takla -> bekle; donguyle etrafa bakma, arada tek kilic darbesi
    float run = 1 - span(tf, LK_ROLL - 4, LK_ROLL + 2), roll = span(tf, LK_ROLL, LK_STOP);
    chClip(L_WAIT, t, chM);
    if (tf < LK_STOP + 10) {
        if (tf < LK_ROLL + 2) chClip(L_DASH, tf / 60.0f * 1.15f, chM);
        else chClip(L_ROLL, roll * chLen(L_ROLL), chM);
        if (tf >= LK_STOP) { float k = span(tf, LK_STOP, LK_STOP + 10); chClip(L_ROLL, chLen(L_ROLL), chM); chBlend(L_WAIT, t, k); }
        else if (tf >= LK_ROLL - 4 && tf < LK_ROLL + 2) { float k = span(tf, LK_ROLL - 4, LK_ROLL + 2); chBlend(L_ROLL, 0, k); }
    }
    float look = cyc >= 60 && cyc < 60 + 75 ? 1 : 0;
    if (look) { float s = (cyc - 60) / 60.0f; chBlend(L_LOOK, s, span(cyc, 60, 66) * (1 - span(cyc, 129, 135))); }
    float sword = 0, spin = 0;
    if (bossRoar > 0) {                                          // kilic: once darbe, sonra donme saldirisi
        sword = span(rt, 0, 3) * (1 - span(rt, 82, 86));
        if (rt < 34) chBlend(L_SLASH, rt / 34.0f * chLen(L_SLASH), span(rt, 0, 6));
        else if (rt < 70) { spin = span(rt, 34, 66); chBlend(L_SPIN, spin * chLen(L_SPIN), 1); }
        else chBlend(L_SPIN, chLen(L_SPIN), 1 - span(rt, 70, 88));
    } else if (cyc >= 330 && cyc < 380) {
        float u = span(cyc, 330, 362); sword = span(cyc, 330, 333) * (1 - span(cyc, 372, 378));
        chBlend(L_SLASH, u * chLen(L_SLASH), span(cyc, 330, 335) * (1 - span(cyc, 366, 378)));
    }
    lkSword = sword;
    // ---- bas: kartusa bakar, hafif sallanir
    float settle = span(tf, LK_STOP + 6, LK_STOP + 36), at = bossAct(180, 300) + (tf < 254 ? settle * (1 - span(tf, 130, 150)) : 0);
    float pitch = (6 + 3 * sinf_(t * 1.2f) + 6 * at) * settle * (1 - look) * (1 - sword);
    float yaw = (-24 * at + 6 * sinf_(t * 0.5f)) * settle * (1 - look) * (1 - sword);
    float rollH = 4 * sinf_(t * 0.7f) * settle * (1 - look) * (1 - sword);
    chHead(pitch, yaw, rollH);
    // ---- yer ve yon: sag disaridan kosar, takla ile yerine gelir, kartusa doner
    float y = (96 - bossFeetY()) * -LK_Z / (CAM_F * 96), x = LK_X;
    if (tf < LK_ROLL) x = LK_X + 0.95f + 4.2f * (1 - span(tf, 6, LK_ROLL)) * (1 - span(tf, 6, LK_ROLL) * 0.15f);
    else if (tf < LK_STOP) x = LK_X + 0.95f * (1 - easeOut(roll));
    if (bossOut) { float o = (1 - bossK) * (1 - bossK); x += 3.5f * o; }
    float face = easeInOut(span(tf, LK_STOP + 4, LK_STOP + 28)), yawB = -84 * (1 - face) - 34 * face + 4 * sinf_(t * 0.4f) * face;
    lkRun = run * (tf < LK_ROLL);
    int tex = actTex(0); s16 ys = deg(yawB);
    if (tex >= 0) for (int k = 0; k < (sword > 0.5f ? 2 : 1); k++) {      // Link, sonra elindeki kilic
        glPushMatrix();
        glTranslatef32(floattof32(x), floattof32(y), floattof32(LK_Z)); glRotateYi(ys);
        glScalef32(floattof32(LK_S), floattof32(LK_S), floattof32(LK_S));
        if (k) { memcpy(chTmp[0], chM[0], sizeof chM[0]); memcpy(chM[0], chM[L_HANDL], sizeof chM[0]); chD = &chDef[1]; }
        chCall(1 + k * 8, tex);
        if (k) { memcpy(chM[0], chTmp[0], sizeof chM[0]); chD = &chDef[0]; }
        glPopMatrix(1);
    }
    // ---- ekrandaki yerler: govde, gozler (parlama), kilic ucu ve el (isik izi)
    float c = cosLerp(deg(yawB)) / 4096.0f, s = sinLerp(deg(yawB)) / 4096.0f, o[3], S = LK_S;
    #define LK_W(px, py, pz, ox, oy) project(x + (c * (px) + s * (pz)) * S, y + (py) * S, LK_Z + (-s * (px) + c * (pz)) * S, ox, oy)
    project(x, y, LK_Z, &lkSx, &lkSy);
    for (int k = 0; k < 2; k++) { chPoint(chD->head, k ? -L_EYE_X : L_EYE_X, L_EYE_Y, L_EYE_Z, o); LK_W(o[0], o[1], o[2], &lkEyeX[k], &lkEyeY[k]); }
    { const int *m = chM[chD->head]; float fx = m[6] / 4096.0f, fz = m[8] / 4096.0f, wz = -s * fx + c * fz; lkEyeA = clampf((wz - 0.35f) * 2.5f, 0, 1); }
    bossEyeX = (lkEyeX[0] + lkEyeX[1]) / 2; bossEyeY = (lkEyeY[0] + lkEyeY[1]) / 2;
    if (sword > 0.5f) {
        for (int i = 11; i > 0; i--) { lkTipX[i] = lkTipX[i - 1]; lkTipY[i] = lkTipY[i - 1]; lkHx[i] = lkHx[i - 1]; lkHy[i] = lkHy[i - 1]; }
        chPoint(L_HANDL, L_TIP_X, L_TIP_Y, L_TIP_Z, o); LK_W(o[0], o[1], o[2], &lkTipX[0], &lkTipY[0]);
        chPoint(L_HANDL, L_HANDL_X + (L_TIP_X - L_HANDL_X) * 3 / 5, L_HANDL_Y + (L_TIP_Y - L_HANDL_Y) * 3 / 5, L_HANDL_Z + (L_TIP_Z - L_HANDL_Z) * 3 / 5, o); LK_W(o[0], o[1], o[2], &lkHx[0], &lkHy[0]);
        if (lkTrailN < 12) lkTrailN++;
    } else lkTrailN = 0;
    #undef LK_W
}

static void lkFront(void)
{
    if (bossK <= 0) return;
    float tf = bossT - BOSS_WAIT, rt = ROAR_LEN - bossRoar;
    int A = (int)(31 * bossK), gy = FLOOR_SY + 14;
    if (lkRun > 0.2f) for (int i = 0; i < 3; i++) {             // kosarken ayaklardan kum
        int life = (frame + i * 7) % 21; float k = life / 21.0f;
        spr(dotImg, (int)lkSx + 6 + (int)(k * 14) + i * 3, gy - 2 - (int)(sinf_(k * 3.14f) * 8), FX(0.10f + 0.12f * k), FX(0.08f + 0.08f * k), RGB15(30, 26, 18), (int)(A * 0.7f * (1 - k)));
    }
    float l = span(tf, LK_STOP - 6, LK_STOP + 20);              // taklanin sonunda kum halkasi
    if (l > 0 && l < 1) dotRing(lkSx, gy, 10 + 50 * easeOut(l), 3 + 7 * easeOut(l), 0.16f, RGB15(31, 28, 20), (int)(22 * (1 - l) * bossK), l);
    if (lkTrailN > 2) {                                          // kilic izi: uc ile el arasi seritler, eskidikce silinir
        int n = lkTrailN - 1; if (n > 6) n = 6;                // kisa iz; bir karede cok sicrayan parca cizilmez
        for (int i = 0; i < n; i++) {
            float dx = lkTipX[i + 1] - lkTipX[i], dy = lkTipY[i + 1] - lkTipY[i];
            if (dx * dx + dy * dy > 34 * 34) break;
            int a = (int)(A * 0.75f * (1 - (float)i / n)); if (a <= 0) continue;
            alpha(a);
            u16 col = i < 2 ? RGB15(31, 31, 31) : RGB15(20, 28, 31);
            glTriangleFilled(lkTipX[i], lkTipY[i], lkHx[i], lkHy[i], lkHx[i + 1], lkHy[i + 1], col);
            glTriangleFilled(lkTipX[i], lkTipY[i], lkHx[i + 1], lkHy[i + 1], lkTipX[i + 1], lkTipY[i + 1], col);
        }
        spr(glowImg, (int)lkTipX[0], (int)lkTipY[0], FX(0.22f), FX(0.22f), RGB15(26, 30, 31), A * 2 / 3);
    }
    if (bossRoar > 0) {                                          // donme saldirisi: bel hizasinda isik halkasi, kivilcimlar
        float r = span(rt, 36, 76);
        if (r > 0 && r < 1) {
            dotRing(lkSx, lkSy - 22, 16 + 70 * easeOut(r), 6 + 16 * easeOut(r), 0.20f, RGB15(22, 29, 31), (int)(26 * (1 - r) * bossK), r * 2);
            if (r < 0.25f) box(0, 0, 255, 191, RGB15(28, 31, 31), (int)(10 * (1 - r * 4) * bossK));
        }
        if (rt < 30) spr(glowImg, (int)lkTipX[0], (int)lkTipY[0], FX(0.4f + 0.2f * sinf_(rt * 0.6f)), FX(0.4f), RGB15(31, 31, 24), (int)(A * 0.6f));
    }
    for (int i = 0; i < 6; i++) {                               // kum saatinin altin kumu: Link'in cevresinde yukselir
        int life = (frame + i * 37) % 150; float k = life / 150.0f;
        spr(dotImg, (int)lkSx - 34 + (i * 13) % 68 + (sinLerp((s16)(frame * 150 + i * 9000)) >> 10), gy - (int)(k * 90), FX(0.05f), FX(0.05f), RGB15(31, 27, 12), (int)(A * 0.6f * sinf_(k * 3.14159f) * bossSpan(LK_STOP, LK_STOP + 40)));
    }
    for (int k = 0; k < 2; k++)                                  // gozlerde parlama noktasi
        if (lkEyeA > 0) spr(dotImg, (int)lkEyeX[k] - 1, (int)lkEyeY[k] - 1, FX(0.035f), FX(0.035f), RGB15(31, 31, 31), (int)(A * lkEyeA * 0.9f));
}

// ================================================================== karakter sahnesi: Zelda Spirit Tracks
// Tren (tekerlekleri doner) ve makinist Link karttan gelir (st.scn, tools/zelda.py) ve ray uzerinde sagdan girer. Link
// kabinde treni surer, frene asilir, durunca kartusa doner, el sallar; dokununca duduge asilir ve top vagonu ates eder.
#define T_NW 9
#define T_NB (2 + T_NW)
static const s16 tWheel[T_NW][5] = {{0,2032,-984,576,-3108},{0,2004,3656,1908,-2412},{0,2004,-348,1908,-2388},{0,2004,3684,1908,2384},{0,2004,-324,1908,2404},{0,2032,-948,576,3132},{1,1448,-7352,1392,-1756},{1,1616,-4564,568,572},{1,1448,-7352,1392,2900}};      // grup, merkez y, z, yaricap, x (4.12)
#define T_STACK_X 0
#define T_STACK_Y 3123
#define T_STACK_Z 1475
#define T_GUN_X -154
#define T_GUN_Y 2355
#define T_GUN_Z -1434
#define T_WHIS_X 256
#define T_WHIS_Y 3021
#define T_WHIS_Z 51
#define T_CAB_X 0
#define T_CAB_Y 737
#define T_CAB_Z -389
#define T_FRONT 2437
#define E_HEAD_X 0
#define E_HEAD_Y 7230
#define E_HEAD_Z -74
#define E_EYE_X 866
#define E_EYE_Y 9410
#define E_EYE_Z 2266
enum { E_DRIVE, E_WHISTLE, E_WAVE, E_BRAKE };
#define ST_YAW (-112.0f)                // trenin yonu (on = modelin +z'si: sola ve biraz geriye)
#define ST_X 0.80f                      // durdugu yer (dunya)
#define ST_Z (-5.0f)
#define ST_TS 0.92f                     // model biriminden dunya birimine
#define ST_ARR 150.0f                   // durdugu an
#define ST_D 12.0f                      // kac model birimi yol alarak gelir
#define ST_LYAW_DRIVE 38.0f             // Link'in govdesi: surerken one-kameraya arasi, durunca kameraya
#define ST_LYAW_CAM 106.0f
#define ST_LS 0.36f                     // Link'in olcegi (tren uzayinda): yuz secilsin diye biraz iri
#define ST_FEET (-0.36f)                // iri oldugu kadar asagida durur (basi catiya degmesin)
static float stS = -ST_D, stSpd = 0, stTx, stTy, stTz, stLyaw = ST_LYAW_DRIVE, stBob = 0;

static void stBones(float dist, float t)                          // govde hafif sallanir, tekerlekler yol kadar doner
{
    int bob[2] = { (int)(stBob * 4096 * sinf_(t * 9.0f)), (int)(stBob * 4096 * sinf_(t * 9.0f + 1.7f)) };
    for (int b = 0; b < T_NB; b++) { int *m = chM[b]; for (int j = 0; j < 12; j++) m[j] = 0; m[0] = m[4] = m[8] = 4096; }
    chM[0][10] = bob[0]; chM[1][10] = bob[1];
    for (int w = 0; w < T_NW; w++) {
        int *m = chM[2 + w], cy = tWheel[w][1], cz = tWheel[w][2];
        float a = dist * 4096.0f / tWheel[w][3]; s16 ang = (s16)(int)(a * 32768.0f / 6.2831853f);
        int c = cosLerp(ang), s = sinLerp(ang);
        m[4] = c; m[5] = s; m[7] = -s; m[8] = c;
        m[10] = cy - ((c * cy - s * cz) >> 12) + bob[tWheel[w][0]] / 3; m[11] = cz - ((s * cy + c * cz) >> 12);
    }
}
static void stWorld(float px, float py, float pz, float *wx, float *wy, float *wz)   // tren modeli -> dunya
{
    float c = cosLerp(deg(ST_YAW)) / 4096.0f, s = sinLerp(deg(ST_YAW)) / 4096.0f;
    *wx = stTx + (c * px + s * pz) * ST_TS; *wy = stTy + py * ST_TS; *wz = stTz + (-s * px + c * pz) * ST_TS;
}
static void stProj(float px, float py, float pz, float *sx, float *sy) { float x, y, z; stWorld(px, py, pz, &x, &y, &z); project(x, y, z, sx, sy); }
static void seWorldPt(int bone, int x, int y, int z, float *sx, float *sy)  // Link kemigindeki nokta -> ekran
{
    const int *m = chM[bone]; float o[3];
    for (int i = 0; i < 3; i++) o[i] = (((m[i] * x + m[3 + i] * y + m[6 + i] * z) >> 12) + m[9 + i]) / 4096.0f * (ST_LS * 2);   // Link birimi -> tren modeli (glbtex yuksekligi 3 -> 1.8)
    float c = cosLerp(deg(stLyaw)) / 4096.0f, s = sinLerp(deg(stLyaw)) / 4096.0f;
    stProj(T_CAB_X / 1024.0f + c * o[0] + s * o[2], T_CAB_Y / 1024.0f + ST_FEET + o[1], T_CAB_Z / 1024.0f - s * o[0] + c * o[2], sx, sy);
}

// ---- duman ve buhar: dunyada kalir (tren gecip gider), yukselir, buyur, silinir
typedef struct { float x, y, z, age, life, vx, vy, sz; u8 kind; } StPuff;
#define ST_NP 10
static StPuff stP[ST_NP]; static int stPn = 0;
static void stPuff(float px, float py, float pz, int kind)
{
    StPuff *p = &stP[stPn++ % ST_NP]; stWorld(px, py, pz, &p->x, &p->y, &p->z);
    p->age = 0; p->kind = kind; p->life = kind == 0 ? 70 : kind == 1 ? 34 : 50; p->sz = kind == 1 ? 0.18f : 0.26f;
    p->vx = kind == 0 ? 0.004f + stSpd * 0.0f : 0.002f; p->vy = kind == 1 ? 0.035f : 0.018f;
}
static float stEyeX[2], stEyeY[2], stEyeA = 0, stLx = 200, stLy = 110, stWhX, stWhY, stGunX, stGunY, stBall = -1, stBallX, stBallY;

static void stBack(void)
{
    if (bossK <= 0) return;
    float g = bossSpan(0, 30) * bossK;
    int fl = FLOOR_SY, a = (int)(29 * g);
    (void)a; if (g < 0.03f) return;
    bkA = (int)(29 * g); const u16 W = RGB15(31, 31, 31), WS = RGB15(24, 28, 31); int mv = (int)(stS * 3);      // tren yaklasirken tepeler kayar
    chSky(RGB15(7, 16, 30), RGB15(23, 29, 31), RGB15(14, 27, 8), RGB15(6, 17, 4)); chClouds(3, W, WS);
    bk(); rgr(212, 26, 226, fl, RGB15(24, 26, 29), RGB15(18, 21, 26)); tr3(208, 27, 219, 8, 230, 27, RGB15(14, 20, 27)); bk(); for (int i = 0; i < 4; i++) rct(217, 36 + i * 16, 220, 42 + i * 16, RGB15(12, 24, 31));      // Ruhlar Kulesi
    bk(); elp(120 - mv / 3, fl, 66, 32, RGB15(14, 27, 15), RGB15(19, 29, 21), 1); elp(236 - mv / 3, fl, 60, 44, RGB15(12, 25, 13), RGB15(19, 29, 21), 1);
    tree(116 - mv, fl + 1, 34, RGB15(12, 26, 8), RGB15(6, 17, 4)); tree(246 - mv, fl + 1, 46, RGB15(12, 26, 8), RGB15(6, 17, 4)); fence(fl + 2, 9, 14, RGB15(24, 17, 9), RGB15(17, 11, 5));
    bk(); for (int i = 0; i < 6; i++) flower(98 + i * 29, fl + 40 + (i * 5) % 9, i & 1 ? RGB15(31, 28, 9) : W);
    float x0, y0; stProj(0, 0, 0.4f, &x0, &y0);                  // golge
    spr(glowImg, (int)x0, (int)y0 + 2, FX(0.8f), FX(0.10f), RGB15(4, 8, 3), (int)(22 * bossK));
}

static void stRail(float t)                                     // ray: travers ve iki ray, duran trenin altinda (dunyada sabit)
{
    int g = 635, sw = 1000;
    for (int k = 0; k < 16; k++) {
        int z0 = -17000 + k * 1850, z1 = z0 + 260; u16 c = RGB15(13, 8, 4);
        GFX_COLOR = c; GFX_VERTEX16 = (u16)(-sw) | (u32)(u16)8 << 16; GFX_VERTEX16 = (u16)z0; GFX_VERTEX16 = (u16)sw | (u32)(u16)8 << 16; GFX_VERTEX16 = (u16)z0;
        GFX_VERTEX16 = (u16)sw | (u32)(u16)8 << 16; GFX_VERTEX16 = (u16)z1;
        GFX_VERTEX16 = (u16)(-sw) | (u32)(u16)8 << 16; GFX_VERTEX16 = (u16)z0; GFX_VERTEX16 = (u16)sw | (u32)(u16)8 << 16; GFX_VERTEX16 = (u16)z1;
        GFX_VERTEX16 = (u16)(-sw) | (u32)(u16)8 << 16; GFX_VERTEX16 = (u16)z1;
    }
    for (int r = -1; r <= 1; r += 2) {
        int x0 = r * g - 50, x1 = r * g + 50, y = 40, z0 = -17000, z1 = 13000; u16 c = RGB15(22, 22, 24);
        GFX_COLOR = c; GFX_VERTEX16 = (u16)x0 | (u32)(u16)y << 16; GFX_VERTEX16 = (u16)z0; GFX_VERTEX16 = (u16)x1 | (u32)(u16)y << 16; GFX_VERTEX16 = (u16)z0;
        GFX_VERTEX16 = (u16)x1 | (u32)(u16)y << 16; GFX_VERTEX16 = (u16)z1;
        GFX_VERTEX16 = (u16)x0 | (u32)(u16)y << 16; GFX_VERTEX16 = (u16)z0; GFX_VERTEX16 = (u16)x1 | (u32)(u16)y << 16; GFX_VERTEX16 = (u16)z1;
        GFX_VERTEX16 = (u16)x0 | (u32)(u16)y << 16; GFX_VERTEX16 = (u16)z1;
    }
    (void)t;
}

static void stDraw(void)
{
    float tf = bossT - BOSS_WAIT, t = frame / 60.0f;
    if (bossK <= 0) return;
    float rt = ROAR_LEN - bossRoar, cyc = bossCyc();
    // ---- tren: hizla gelir, yavaslayip durur; cikista ileri gider
    float u = span(tf, 0, ST_ARR), s0 = stS;
    stS = -ST_D * powf(1 - u, 2.2f);
    if (bossOut) stS += 9.0f * (1 - bossK) * (1 - bossK) + 0.0f;
    stSpd = stS - s0; if (stSpd < 0) stSpd = 0;
    stBob = 0.010f + 0.035f * clampf(stSpd * 8, 0, 1);
    float wy = (96 - (FLOOR_SY + 16)) * -ST_Z / (CAM_F * 96);
    float c = cosLerp(deg(ST_YAW)) / 4096.0f, s = sinLerp(deg(ST_YAW)) / 4096.0f;
    float rx = ST_X, rz = ST_Z;                                   // rayin yeri (duran trenin altinda)
    stTx = rx + s * stS * ST_TS; stTy = wy; stTz = rz + c * stS * ST_TS;
    float fx_, fy_; stProj(0, 1.5f, T_FRONT / 1024.0f, &fx_, &fy_);
    int off = fx_ > 300 || (bossOut && fx_ < -40 && 0);               // tren daha ekranin sag disinda: cizilmez (ilk anlarin yuku)
    if (off) {
        glPushMatrix(); glTranslatef32(floattof32(rx), floattof32(wy), floattof32(rz)); glRotateYi(deg(ST_YAW));
        glScalef32(floattof32(ST_TS * 4), floattof32(ST_TS * 4), floattof32(ST_TS * 4));
        glBindTexture(0, 0); alpha((int)(31 * bossSpan(6, 30) * bossK)); glBegin(GL_TRIANGLES); stRail(t); glEnd(); glPopMatrix(1);
        stEyeA = 0; return;
    }
    chD = &chDef[0]; stBones(stS, t); int bob0 = chM[0][10], tex = actTex(0), tex2 = actTex(1); chLight();
    if (tex >= 0) {
        glPushMatrix();
        glTranslatef32(floattof32(stTx), floattof32(stTy), floattof32(stTz)); glRotateYi(deg(ST_YAW)); glScalef32(floattof32(ST_TS), floattof32(ST_TS), floattof32(ST_TS));
        chCall(1, tex); glPopMatrix(1);
    }
    chD = &chDef[1];
    // ---- Link: surer, frene asilir, durunca kameraya doner, el sallar; dokununca duduk
    float brake = span(tf, ST_ARR - 60, ST_ARR - 50) * (1 - span(tf, ST_ARR + 36, ST_ARR + 50));
    chClip(E_DRIVE, t, chM);
    if (brake > 0) chBlend(E_BRAKE, span(tf, ST_ARR - 60, ST_ARR + 50) * chLen(E_BRAKE), brake);
    float turn = easeInOut(span(tf, ST_ARR + 30, ST_ARR + 62));
    float wave = 0, wst = 0;
    if (tf >= ST_ARR + 64 && tf < ST_ARR + 64 + 120) { wst = (tf - ST_ARR - 64) / 60.0f; wave = 1; }
    else if (cyc >= 300 && cyc < 420) { wst = (cyc - 300) / 60.0f; wave = 1; }
    if (wave) chBlend(E_WAVE, wst, 1);
    float whis = 0;
    if (bossRoar > 0) { whis = 1; chBlend(E_WHISTLE, rt / 60.0f, span(rt, 0, 4) * (1 - span(rt, 80, 86))); }
    stLyaw = ST_LYAW_DRIVE + (ST_LYAW_CAM - ST_LYAW_DRIVE) * turn * (bossOut ? bossK : 1);
    float at = bossAct(90, 230), look = bossAct(460, 560);
    float hy = (-28 * (1 - turn) + turn * (-18 - 14 * at + 34 * look * sinf_((cyc - 460) * 0.035f))) * (1 - whis * 0.6f);
    float hp = (4 + 3 * sinf_(t * 1.1f) + 5 * at * turn) * (1 - wave * 0.5f);
    chHead(hp, hy, 3 * sinf_(t * 0.8f) * turn);
    // ---- cizim
    glPushMatrix();                                              // ray (durdugu yerde, sabit)
    glTranslatef32(floattof32(rx), floattof32(wy), floattof32(rz)); glRotateYi(deg(ST_YAW));
    glScalef32(floattof32(ST_TS * 4), floattof32(ST_TS * 4), floattof32(ST_TS * 4));
    glBindTexture(0, 0); alpha((int)(31 * bossSpan(6, 30) * bossK)); glBegin(GL_TRIANGLES); stRail(t); glEnd();
    glPopMatrix(1);
    if (tex2 >= 0) {                                             // Link kabinde
        glPushMatrix();
        glTranslatef32(floattof32(stTx), floattof32(stTy), floattof32(stTz)); glRotateYi(deg(ST_YAW)); glScalef32(floattof32(ST_TS), floattof32(ST_TS), floattof32(ST_TS));
        glTranslatef32(T_CAB_X * 4, T_CAB_Y * 4 + bob0 + (int)(ST_FEET * 4096), T_CAB_Z * 4); glRotateYi(deg(stLyaw)); glScalef32(floattof32(ST_LS * 2), floattof32(ST_LS * 2), floattof32(ST_LS * 2));
        chCall(9, tex2); glPopMatrix(1);
    }
    // ---- ekrandaki yerler
    for (int k = 0; k < 2; k++) seWorldPt(chD->head, k ? -E_EYE_X : E_EYE_X, E_EYE_Y, E_EYE_Z, &stEyeX[k], &stEyeY[k]);
    seWorldPt(chD->head, 0, E_HEAD_Y, 0, &stLx, &stLy);
    {   const int *m = chM[chD->head]; float fx = m[6] / 4096.0f, fz = m[8] / 4096.0f;      // yuz kameraya donukse gozlerde isik
        float cl = cosLerp(deg(stLyaw)) / 4096.0f, sl = sinLerp(deg(stLyaw)) / 4096.0f, mx = cl * fx + sl * fz, mz = -sl * fx + cl * fz;
        stEyeA = clampf((-s * mx + c * mz - 0.35f) * 2.5f, 0, 1); }
    bossEyeX = (stEyeX[0] + stEyeX[1]) / 2; bossEyeY = (stEyeY[0] + stEyeY[1]) / 2;
    stProj(T_WHIS_X / 1024.0f, T_WHIS_Y / 1024.0f, T_WHIS_Z / 1024.0f, &stWhX, &stWhY);
    stProj(T_GUN_X / 1024.0f, T_GUN_Y / 1024.0f, T_GUN_Z / 1024.0f, &stGunX, &stGunY);
    // ---- duman: hizla giderken sik, dururken seyrek; duduk buhari; top atisi
    int every = stSpd > 0.02f ? 5 : stSpd > 0.004f ? 9 : 34;
    if ((frame % every) == 0 && !bossOut) stPuff(T_STACK_X / 1024.0f, T_STACK_Y / 1024.0f, T_STACK_Z / 1024.0f, 0);
    if (bossOut && (frame % 6) == 0) stPuff(T_STACK_X / 1024.0f, T_STACK_Y / 1024.0f, T_STACK_Z / 1024.0f, 0);
    if (whis && rt > 14 && rt < 76 && (frame % 3) == 0) stPuff(T_WHIS_X / 1024.0f, T_WHIS_Y / 1024.0f + 0.15f, T_WHIS_Z / 1024.0f, 1);
    if (tf > ST_ARR - 20 && tf < ST_ARR + 30 && (frame % 4) == 0) for (int k = 0; k < 2; k++) stPuff(0.9f, 0.25f, k ? -0.1f : 0.9f, 2);   // durusta tekerlek buhari
    if (bossRoar > 0 && tf > ST_ARR + 100 && rt == 40) { stBall = 0; stBallX = stGunX; stBallY = stGunY; for (int k = 0; k < 3; k++) stPuff(T_GUN_X / 1024.0f, T_GUN_Y / 1024.0f, T_GUN_Z / 1024.0f + 0.1f * k, 2); }
    for (int i = 0; i < ST_NP; i++) { StPuff *p = &stP[i]; if (p->age < p->life) { p->age++; p->x += p->vx; p->y += p->vy; p->vy *= 0.985f; } }
    if (stBall >= 0) { stBall++; if (stBall > 60) stBall = -1; }
}

static void stFront(void)
{
    if (bossK <= 0) return;
    float tf = bossT - BOSS_WAIT, rt = ROAR_LEN - bossRoar;
    int A = (int)(31 * bossK);
    for (int i = 0; i < ST_NP; i++) {                           // duman ve buhar
        StPuff *p = &stP[i]; if (p->age >= p->life) continue;
        float k = p->age / p->life, sx, sy; project(p->x, p->y, p->z, &sx, &sy);
        float sz = p->sz * (0.6f + 1.6f * k) * 5.5f / -p->z;
        u16 col = p->kind == 0 ? mixColor(RGB15(31, 31, 31), RGB15(20, 22, 24), k) : RGB15(31, 31, 31);
        spr(glowImg, (int)sx, (int)sy, FX(sz), FX(sz), col, (int)(A * (p->kind == 1 ? 0.8f : 0.6f) * (1 - k) * span(p->age, 0, 4)));
    }
    if (bossRoar > 0) {                                          // duduk: buhar ve ses halkalari
        float w = span(rt, 14, 76) * (1 - span(rt, 70, 80));
        if (w > 0) for (int k = 0; k < 2; k++) { float r = fmodf(rt * 0.05f + k * 0.5f, 1); dotRing(stWhX, stWhY - 10, 6 + 30 * r, 4 + 18 * r, 0.12f, RGB15(31, 31, 28), (int)(18 * (1 - r) * w * bossK), r); }
        if (rt >= 40 && rt < 52 && tf > ST_ARR + 100) {          // top: namlu alevi
            float f = span(rt, 40, 52); spr(glowImg, (int)stGunX, (int)stGunY, FX(0.5f * (1 - f) + 0.2f), FX(0.5f * (1 - f) + 0.2f), RGB15(31, 26, 10), (int)(A * (1 - f)));
            if (f < 0.3f) box(0, 0, 255, 191, RGB15(31, 30, 24), (int)(8 * (1 - f / 0.3f) * bossK));
        }
    }
    if (stBall >= 0) {                                           // gulle: yukari dogru kavis cizip uzaklasir
        float k = stBall / 60.0f; int x = (int)(stBallX + 120 * k), y = (int)(stBallY - 150 * k + 120 * k * k);
        spr(dotImg, x, y, FX(0.09f), FX(0.09f), RGB15(4, 4, 6), A); spr(glowImg, x, y, FX(0.2f), FX(0.2f), RGB15(31, 22, 8), (int)(A * 0.4f * (1 - k)));
    }
    for (int i = 0; i < 6; i++) {                               // ruh isiklari: trenin cevresinde yukselir
        int life = (frame + i * 41) % 160; float k = life / 160.0f;
        spr(dotImg, (int)stLx - 50 + (i * 23) % 100 + (sinLerp((s16)(frame * 140 + i * 9000)) >> 10), (int)stLy + 50 - (int)(k * 90), FX(0.05f), FX(0.05f), RGB15(26, 31, 22), (int)(A * 0.6f * sinf_(k * 3.14159f) * bossSpan(ST_ARR, ST_ARR + 40)));
    }
    for (int k = 0; k < 2; k++)                                  // gozlerde parlama
        if (stEyeA > 0) spr(dotImg, (int)stEyeX[k] - 1, (int)stEyeY[k] - 1, FX(0.03f), FX(0.03f), RGB15(31, 31, 31), (int)(A * stEyeA * 0.9f));
}

// ------------------------------------------------------------------ hangi sahne?
static const char *sceneFile(int kind) { return kind >= CH_FIRST ? chScene[kind - CH_FIRST].file : kind == 5 ? "link" : kind == 6 ? "st" : kind == 1 ? "giratina" : NULL; }
static void actPick(int kind)
{
    actSet.tex[0] = actSet.tex[1] = NULL;
    const char *f = sceneFile(kind); if (f) { if (scn.fd >= 0 && scn.want != f) scnClose(); scn.want = f; }
}
static int actLoaded(int kind)            // sahne okundu mu (dokularini da istet)
{
    const char *f = sceneFile(kind); if (!f || scn.bad == f) return 1;
    if (scn.have != f) return 0;
    const int *h = (const int *)scn.buf;
    for (int k = 0; k < h[1] && k < 2; k++) { actSet.pal[k] = (const u16 *)(scn.buf + h[4 + k * 2]); actSet.tex[k] = (const u32 *)(scn.buf + h[5 + k * 2]); }
    return 1;
}
static int sceneOk(void) { const char *f = sceneFile(bossKind); return !f || scn.have == f; }      // dosya kartta yoksa yalniz arka plan cizilir
static void bossBack(void)  { if (bossKind >= CH_FIRST) { chBack(); return; } switch (bossKind) { case 6: stBack(); break; case 5: lkBack(); break; case 4: pkBack(); break; case 3: gmBack(); break; case 2: hoBack(); break; default: giBack(); } }
static void bossDraw(void)  { if (!sceneOk()) return; if (bossKind >= CH_FIRST) { chDraw(); return; } switch (bossKind) { case 6: stDraw(); break; case 5: lkDraw(); break; case 4: pkDraw(); break; case 3: gmDraw(); break; case 2: hoDraw(); break; default: giDraw(); } }
static void bossFront(void) { if (!sceneOk()) return; if (bossKind >= CH_FIRST) { chFront(); return; } switch (bossKind) { case 6: stFront(); break; case 5: lkFront(); break; case 4: pkFront(); break; case 3: gmFront(); break; case 2: hoFront(); break; default: giFront(); } }
// ================================================================== ust ekran: katmanli yazilim cizimi
// Zemin (bulanik kapak, iki resim arasinda erime) + sabit katman (saat, tus ipuclari) + icerik katmani
// (simge, baslik; kayarak ve solarak degisir). Yalniz degisen satirlar yeniden hesaplanir ve kopyalanir.
#define SW 256
#define SH 192
#define CT_Y0 20                                             // icerik katmaninin ekrandaki ilk satiri
#define CT_H  144
static u16 fbMain[SW * SH] __attribute__((aligned(32)));     // ekrandaki goruntunun kopyasi
static u16 *subVram;
static int dirtY0 = 0, dirtY1 = SH - 1;                      // VRAM'e gidecek satirlar (y0 > y1: yok)
static int subFade = 0, subFadeSet = 0;                      // ust ekran karartma 0..16 (oyun baslatirken)

static void markDirty(int y0, int y1)
{
    if (y0 < dirtY0) dirtY0 = y0;
    if (y1 > dirtY1) dirtY1 = y1;
}

// Kare sonu. Sira onemli: once doku (3B motor VBlank'in ortasinda okumaya baslar), sonra ust ekran
static void endFrame2(void)
{
    glFlush(GL_TRANS_MANUALSORT);
    swiWaitForVBlank();
    faceUpload();
    if (dirtY0 <= dirtY1) {
        u32 n = (dirtY1 - dirtY0 + 1) * SW * 2;
        DC_FlushRange(fbMain + dirtY0 * SW, n);
        dmaCopyWords(3, fbMain + dirtY0 * SW, subVram + dirtY0 * SW, n);
        dirtY0 = SH; dirtY1 = -1;
    }
    if (subFadeSet) { REG_MASTER_BRIGHT_SUB = subFade ? (2 << 14) | subFade : 0; subFadeSet = 0; }
    frame++;
}

// ---- katman: piksel = onceden carpilmis renk (SPREAD_M duzeni) | alfa (0..32) << 26
typedef struct { u32 *px; int y0, h; u8 *mn, *mx; } Layer;   // mn/mx: satirdaki dolu aralik (mn > mx: bos)
#define LAYER(name, Y0, H) \
    static u32 name##Px[SW * (H)]; static u8 name##Mn[H], name##Mx[H]; \
    static Layer name = { name##Px, Y0, H, name##Mn, name##Mx }
LAYER(lyA, CT_Y0, CT_H);
LAYER(lyB, CT_Y0, CT_H);
LAYER(lyTop, 0, 19);
LAYER(lyBot, 166, 26);
static Layer *ly = &lyA;                                     // cizim hedefi

static void lyClear(Layer *l)
{
    for (int y = 0; y < l->h; y++) {
        if (l->mn[y] <= l->mx[y]) memset(l->px + y * SW + l->mn[y], 0, (l->mx[y] - l->mn[y] + 1) * 4);
        l->mn[y] = 255; l->mx[y] = 0;
    }
}
static inline void lyPx(u32 *p, u32 c, int a)                // a: 0..32
{
    u32 o = *p;
    int A = o >> 26;
    *p = (((o & SPREAD_M) * (32 - a) + c * a) >> 5 & SPREAD_M) | (u32)(a + ((A * (32 - a)) >> 5)) << 26;
}
ARM_CODE static void lySpan(int x0, int x1, int y, u16 col, int a)
{
    y -= ly->y0;
    if (x0 < 0) x0 = 0;
    if (x1 > SW - 1) x1 = SW - 1;
    if (y < 0 || y >= ly->h || x0 > x1 || a <= 0) return;
    if (x0 < ly->mn[y]) ly->mn[y] = x0;
    if (x1 > ly->mx[y]) ly->mx[y] = x1;
    u32 c = spread(col), *p = ly->px + y * SW + x0;
    for (int n = x1 - x0 + 1; n > 0; n--) lyPx(p++, c, a);
}

static u8 insetTab[13][13][2];      // [yaricap][kenardan satir] = {tam piksel, kesir 0..32}
static void initInsetTab(void)
{
    for (int r = 1; r <= 12; r++)
        for (int k = 0; k < r; k++) {
            float dy = r - k - 0.5f;
            float in = r - sqrtf(clampf(r * r - dy * dy, 0, r * r));
            insetTab[r][k][0] = (u8)in;
            insetTab[r][k][1] = (u8)((in - (int)in) * 32);
        }
}
static void lyRound(int x0, int y0, int x1, int y1, int r, u16 c, int a)       // yumusak kenarli kutu
{
    if (r > 12) r = 12;
    if (r * 2 > y1 - y0 + 1) r = (y1 - y0 + 1) / 2;
    for (int y = y0; y <= y1; y++) {
        int k = y - y0 < y1 - y ? y - y0 : y1 - y, in = 0, fr = 0;
        if (k < r) { in = insetTab[r][k][0]; fr = insetTab[r][k][1]; }
        lySpan(x0 + in, x0 + in, y, c, a * (32 - fr) >> 5);
        lySpan(x1 - in, x1 - in, y, c, a * (32 - fr) >> 5);
        lySpan(x0 + in + 1, x1 - in - 1, y, c, a);
    }
}
static void lyFill(int x0, int y0, int x1, int y1, u16 c, int a)
{
    for (int y = y0; y <= y1; y++) lySpan(x0, x1, y, c, a);
}

ARM_CODE static void lyText(int f, int x, int y, const char *s, u16 color, int a, int align)
{
    static const u8 *const texs[3] = { font_s_tex, font_l_tex, font_m_tex };
    static const u16 *const crds[3] = { font_s_coords, font_l_coords, font_m_coords };
    const u8 *tex = texs[f], *adv = fontAdv[f];
    if (align) x -= align == 1 ? textWidth(f, s) / 2 : textWidth(f, s);
    u32 c = spread(color);
    y -= ly->y0;
    while (*s) {
        int gi = glyphIndex(nextCodepoint(&s));
        const u16 *q = crds[f] + gi * 4;
        int gw = q[2], gh = q[3];
        if (gi != 0 && x >= 0 && x + gw < SW)
            for (int j = 0; j < gh; j++) {
                int yy = y + j;
                if (yy < 0 || yy >= ly->h) continue;
                const u8 *t = tex + (q[1] + j) * 256 + q[0];
                u32 *d = ly->px + yy * SW + x;
                int hit = 0;
                for (int i = 0; i < gw; i++) {
                    int al = t[i] >> 3;
                    if (al) { al += al >> 4; lyPx(d + i, c, al * a >> 5); hit = 1; }
                }
                if (hit) {
                    if (x < ly->mn[yy]) ly->mn[yy] = x;
                    if (x + gw - 1 > ly->mx[yy]) ly->mx[yy] = x + gw - 1;
                }
            }
        x += adv[gi];
    }
}
// yumusak golgeli yazi: renkli zeminde okunakli
static void lyTextS(int f, int x, int y, const char *s, u16 color, int align)
{
    lyText(f, x + 1, y + 1, s, C_BLACK, 20, align);
    lyText(f, x, y, s, color, 32, align);
}

// ---- zemin: 128x96 resim -> 256x192 (ara pikseller komsularin ortalamasi). Buyutulmus hali saklanir;
// icerik kayarken yalniz kopyalanir. Yeni resme erime iki karede bir adim ilerler.
static u16 bgCur[BG_W * BG_H] __attribute__((aligned(32))), bgTo[BG_W * BG_H] __attribute__((aligned(32)));
static u16 bgFull[SW * SH] __attribute__((aligned(32)));
#define BG_STEPS 8
static int bgStep = BG_STEPS, bgHalf = 0;                   // bgStep = BG_STEPS: erime bitti
static int ctX = 0, ctA = 0;                                // icerigin kaymasi (px) ve gorunurlugu (0..32)
static Layer *ctShow = &lyA;                                // ekrandaki icerik

// bir sozcukte iki piksel; bit 15 korunur
#define AVG_M 0x7BDE7BDEu
static inline u32 avgDn(u32 p, u32 q) { return (p & q) + (((p ^ q) & AVG_M) >> 1); }
static inline u32 avgUp(u32 p, u32 q) { return (p | q) - (((p ^ q) & AVG_M) >> 1); }
ITCM_CODE ARM_CODE static void bgMix(u32 *d, const u32 *b, int n)              // d = (3d + b) / 4
{
    for (; n > 0; n -= 4, d += 4, b += 4) {
        u32 p = d[0], q = d[1], r = d[2], t = d[3];
        d[0] = avgUp(p, avgDn(p, b[0]));
        d[1] = avgDn(q, avgUp(q, b[1]));
        d[2] = avgUp(r, avgDn(r, b[2]));
        d[3] = avgDn(t, avgUp(t, b[3]));
    }
}
ITCM_CODE ARM_CODE static void expandRow(u32 *d, const u16 *a)
{
    u32 q = a[0];
    for (int x = 1; x < BG_W; x++) {
        u32 n = a[x];
        *d++ = q | ((q & n) + (((q ^ n) & 0x7BDE) >> 1)) << 16;
        q = n;
    }
    *d = q | q << 16;
}
ITCM_CODE ARM_CODE static void midRow(u32 *d, const u32 *a, const u32 *b)
{
    for (int n = SW / 8; n > 0; n--, d += 4, a += 4, b += 4) {
        u32 p = a[0], q = a[1], r = a[2], t = a[3];
        d[0] = avgDn(p, b[0]); d[1] = avgDn(q, b[1]); d[2] = avgDn(r, b[2]); d[3] = avgDn(t, b[3]);
    }
}
static void bgEven(void) { for (int y = 0; y < BG_H; y++) expandRow((u32 *)(bgFull + y * 2 * SW), bgCur + y * BG_W); }
static void bgOdd(void)
{
    for (int y = 1; y < SH - 1; y += 2) midRow((u32 *)(bgFull + y * SW), (u32 *)(bgFull + (y - 1) * SW), (u32 *)(bgFull + (y + 1) * SW));
    memcpy(bgFull + (SH - 1) * SW, bgFull + (SH - 2) * SW, SW * 2);
}
ITCM_CODE ARM_CODE static void overRow(u16 *d, const u32 *s, int n, int ga)
{
    if (ga >= 32) {
        for (; n > 0; n--, d++) {
            u32 p = *s++;
            if (!p) continue;
            int A = p >> 26;
            *d = unspread(A >= 32 ? p & SPREAD_M : (p & SPREAD_M) + ((spread(*d) * (32 - A) >> 5) & SPREAD_M)) | BIT(15);
        }
        return;
    }
    for (; n > 0; n--, d++) {
        u32 p = *s++;
        if (!p) continue;
        int A = (p >> 26) * ga >> 5;
        *d = unspread((((p & SPREAD_M) * ga >> 5) & SPREAD_M) + ((spread(*d) * (32 - A) >> 5) & SPREAD_M)) | BIT(15);
    }
}
static void overLayer(u16 *line, const Layer *l, int y, int dx, int ga)
{
    y -= l->y0;
    if (y < 0 || y >= l->h || l->mn[y] > l->mx[y] || ga <= 0) return;
    int x0 = l->mn[y], x1 = l->mx[y];
    if (x0 + dx < 0) x0 = -dx;
    if (x1 + dx > SW - 1) x1 = SW - 1 - dx;
    if (x0 <= x1) overRow(line + x0 + dx, l->px + y * SW + x0, x1 - x0 + 1, ga);
}
static void composite(int y0, int y1)
{
    u16 line[SW] __attribute__((aligned(4)));               // yigin DTCM'de: hizli
    for (int y = y0; y <= y1; y++) {
        const Layer *l = y < 19 ? &lyTop : y >= 166 ? &lyBot : ctShow;
        int dx = l == ctShow ? ctX : 0, ga = l == ctShow ? ctA : 32, k = y - l->y0;
        u16 *d = fbMain + y * SW;
        const u16 *b = bgFull + y * SW;
        if (k < 0 || k >= l->h || l->mn[k] > l->mx[k] || ga <= 0) { memcpy(d, b, SW * 2); continue; }
        // yalniz katmanin dolu araligi hizli bellekte islenir (4 piksele hizali)
        int x0 = (l->mn[k] + dx) & ~3, x1 = (l->mx[k] + dx + 4) & ~3;
        x0 = x0 < 0 ? 0 : (x0 > SW ? SW : x0);
        x1 = x1 < x0 ? x0 : (x1 > SW ? SW : x1);
        memcpy(d, b, x0 * 2);
        memcpy(line + x0, b + x0, (x1 - x0) * 2);
        overLayer(line, l, y, dx, ga);
        memcpy(d + x0, line + x0, (x1 - x0) * 2);
        memcpy(d + x1, b + x1, (SW - x1) * 2);
    }
    markDirty(y0, y1);
}
// VBlank'ten bu yana gecen satir (263 satir = 16,7 ms): kalan sureye gore is yapmak icin
static inline int elapsed(void) { int v = REG_VCOUNT - SH; return v < 0 ? v + 263 : v; }

// ================================================================== durum
// Alt ekran (dokunmatik, 3B): kartuslar. Ust ekran: secili oyunun vitrini.
static int curTab = TAB_NDS;
static int car[TAB_N][MAX_GAMES];
static int carN[TAB_N];
static int sel[TAB_N];
static int orderOf[MAX_GAMES];                              // oyunun bolumundeki sirasi

static void buildLists(void)
{
    memset(carN, 0, sizeof(carN));
    for (int i = 0; i < gameCount; i++)
        if (!games[i].sep) {
            orderOf[i] = carN[games[i].tab];
            car[games[i].tab][carN[games[i].tab]++] = i;
        }
    memset(sel, 0, sizeof(sel));
}
static Game *gameAt(int t, int k) { return &games[car[t][k]]; }
static Game *curGame(void) { return carN[curTab] ? gameAt(curTab, sel[curTab]) : NULL; }
static const char *sysName2(int type)
{
    return type == T_NDS ? "Nintendo DS" : (type == T_GBA ? "Game Boy Advance" : (type == T_GBC ? "Game Boy Color" : "Game Boy"));
}
static const char *tabLong[TAB_N] = { "Nintendo DS oyunları", "Game Boy Advance oyunları", "Game Boy oyunları" };
static const char *tabName[TAB_N] = { "NDS", "GBA", "GB" };

// ================================================================== alt ekran: 3B kartuslar (dokunmatik)
static float flowVel = 0;                                   // seridin hizi: kartuslar harekete dogru hafif yatar
static int introDir = 1;                                    // bolum degisince kartuslar hangi yandan gelsin

static void flow(float pos, float introF, float explode, int skipCenter, int bump)
{
    int n = carN[curTab];
    if (!n) return;
    int center = (int)(pos + 0.5f);
    // net yuzler: once ortadaki, sonra gidilen yondeki komsu, sonra digeri
    int fw = flowVel < 0 ? -1 : 1;
    const Game *want[3] = { gameAt(curTab, center),
                            center + fw >= 0 && center + fw < n ? gameAt(curTab, center + fw) : NULL,
                            center - fw >= 0 && center - fw < n ? gameAt(curTab, center - fw) : NULL };
    faceWant(want, 3);
    float lean = clampf(flowVel * 70, -14, 14);
    for (int d = 3; d >= 0; d--) {
        for (int side = -1; side <= 1; side += 2) {
            if (d == 0 && side == 1) continue;
            int i = center + d * side;
            if (i < 0 || i >= n) continue;
            float off = i - pos, ao = fabsf(off);
            if (ao > 2.7f) continue;
            if (skipCenter && i == center) continue;
            Pose p = slotPose(off);
            float near = clampf(ao, 0, 1), far = clampf(ao - 1, 0, 3);
            u16 col = mixColor(C_WHITE, C_BLACK, near * 0.40f + far * 0.16f);
            int a = 31;
            if (far > 0.8f) a = (int)(31 * clampf(1 - (far - 0.8f) / 0.9f, 0, 1));
            int refl = (int)(9 - near * 3 - far * 2);
            float sg = off < 0 ? -1.0f : 1.0f;
            float c = clampf(1 - ao * 2, 0, 1);
            p.ry += lean;
            if (c > 0) {
                p.ry += sinf_(frame / 110.0f) * 5 * c;
                p.rx += sinf_(frame / 83.0f) * 2.5f * c;
                p.y += sinf_(frame / 52.0f) * 0.03f * c;
                p.s *= 1 + 0.05f * sinf_(bump / 12.0f * 3.14159f) * c;
            }
            if (introF < 60) {
                float ik = easeOut5(span(introF, ao * 5, 30 + ao * 5));
                p.x += (1 - ik) * 4.2f * introDir;
                p.z -= (1 - ik) * 1.2f;
                p.ry -= (1 - ik) * 110 * introDir;
                a = (int)(a * clampf(ik * 2.5f, 0, 1));
            }
            p.x -= (BOSS_SHIFT * bossE - bossQuake * 0.016f) * c; p.rz += bossQuake * 0.6f * c;                  // ozel sahne: kartus yana cekilir, komsular dagilir
            if (bossE > explode && ao > 0.3f) {
                p.x += sg * bossE * 2.4f;
                a = (int)(a * clampf(1 - bossE * 1.6f, 0, 1));
            } else if (explode > 0 && ao > 0.3f) {
                p.x += sg * explode * 3.0f;
                p.z -= explode * 1.5f;
                a = (int)(a * (1 - explode));
            }
            cart3D(gameAt(curTab, i), p, col, a, a >= 31 ? refl : 0);
        }
    }
}

// alt ekranin ust kenari: bolum dugmeleri (dokunulur); renkli isaret yeni bolume kayar
static void tabRect(int t, int *x0, int *x1)
{
    int w = 60, sx = 128 - (w * TAB_N) / 2;
    *x0 = sx + t * w;
    *x1 = *x0 + w - 1;
}
static void bottomOverlay(float a)
{
    static float mark = -1;
    if (mark < 0) mark = curTab;
    mark += (curTab - mark) * 0.28f;
    if (a <= 0) return;
    int A = (int)(31 * a);
    u16 t = vivid(tintCur, 0.85f);
    int sx0, sx1, ex0, ex1;
    tabRect(0, &sx0, &sx1);
    tabRect(TAB_N - 1, &ex0, &ex1);
    pill(sx0 - 3, 3, ex1 + 3, 21, RGB15(4, 5, 8), (int)(26 * a));
    int mx = sx0 + (int)(mark * 60 + 0.5f);
    pill(mx + 1, 5, mx + 58, 19, mixI(t, C_BLACK, 11), A);
    for (int k = 0; k < TAB_N; k++) {
        int x0, x1;
        tabRect(k, &x0, &x1);
        char lbl[16];
        snprintf(lbl, sizeof(lbl), "%s %d", tabName[k], tabCount[k]);
        float on = clampf(1 - fabsf(mark - k), 0, 1);
        drawText(0, (x0 + x1) / 2, 4, lbl, mixColor(RGB15(20, 22, 25), C_WHITE, on), A, 1);
    }
    // alt ipucu
    drawText(0, 128, 177, carN[curTab] ? "Kaydır: seç   •   Ortadakine dokun: oyna" : "Bu bölümde oyun yok",
             RGB15(20, 22, 25), (int)(A * 0.85f), 1);
}

// ================================================================== ust ekran: vitrin
// kelimelere gore satira bol; sigmayan kelime kalirsa son satir "..." ile biter ve *over = 1
static int wrapText(int f, const char *s, char lines[4][72], int maxW, int maxLines, int *over)
{
    int n = 0;
    *over = 0;
    while (*s && n < maxLines) {
        char line[72] = "";
        while (*s) {
            const char *sp = strchr(s, ' ');
            int len = sp ? sp - s : (int)strlen(s);
            char cand[160];
            snprintf(cand, sizeof(cand), "%s%s%.*s", line, line[0] ? " " : "", len, s);
            if (line[0] && textWidth(f, cand) > maxW) break;
            snprintf(line, sizeof(line), "%.71s", cand);
            s += len;
            while (*s == ' ') s++;
        }
        if (n == maxLines - 1 && *s) {
            char tmp[90];
            snprintf(tmp, sizeof(tmp), "%.70s %.16s", line, s);
            *over = 1;
            char fit[96];
            fitText(f, fit, tmp, maxW);
            snprintf(line, sizeof(line), "%.71s", fit);
            s += strlen(s);
        }
        if (textWidth(f, line) > maxW) *over = 1;               // tek kelime bile sigmadi
        strcpy(lines[n++], line);
    }
    return n;
}

static void drawStatusTop(void)
{
    static const char *gun[7] = { "Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt" };
    static const char *ay[12] = { "Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara" };
    ly = &lyTop;
    lyClear(ly);
    time_t now = time(NULL);
    struct tm *t = localtime(&now);
    char clk[8], dt[24];
    snprintf(clk, sizeof(clk), "%02d:%02d", t->tm_hour % 24, t->tm_min % 60);
    snprintf(dt, sizeof(dt), "%d %s %s", t->tm_mday, ay[t->tm_mon % 12], gun[t->tm_wday % 7]);
    lyTextS(FS, 8, 2, "Nintendo", C_TEXT, 0);
    lyTextS(FS, 8 + textWidth(FS, "Nintendo") + 3, 2, CONSOLE_NAME, RGB15(14, 22, 31), 0);
    // pil: DS yalnizca yuksek/dusuk bildirir
    static int lowSince = -1;
    u32 bat = getBatteryLevel();
    int lvl = bat & BATTERY_LEVEL_MASK, chg = (bat & BATTERY_CHARGER_CONNECTED) != 0;
    if (lvl <= 3 && !chg) { if (lowSince < 0) lowSince = frame; } else lowSince = -1;
    int stage = lvl >= 11 ? 3 : (lvl >= 7 ? 2 : ((lvl >= 3 && (lowSince < 0 || frame - lowSince < 36000)) ? 1 : 0));
    if (chg) stage = 3;
    static const u16 fillCol[4] = { RGB15(17, 2, 5), RGB15(31, 8, 6), RGB15(31, 25, 4), RGB15(11, 27, 13) };
    static const int fillW[4] = { 3, 6, 11, 15 };
    int x = 228, y = 5;
    lyRound(x, y, x + 19, y + 9, 3, RGB15(23, 25, 28), 32);
    lyRound(x + 1, y + 1, x + 18, y + 8, 2, RGB15(1, 1, 3), 32);
    lyFill(x + 20, y + 3, x + 21, y + 6, RGB15(23, 25, 28), 32);
    lyRound(x + 2, y + 2, x + 2 + fillW[stage], y + 7, 1, fillCol[stage], 32);
    int bx = x - 6;
    lyTextS(FS, bx, 2, clk, C_TEXT, 2);
    bx -= textWidth(FS, clk) + 7;
    lyTextS(FS, bx, 2, dt, RGB15(22, 24, 27), 2);
}

static void drawHints(const char *msg)                          // msg: tus ipuclari yerine tek satir yazi
{
    ly = &lyBot;
    lyClear(ly);
    int y = 171;
    if (msg) { lyTextS(FS, 128, y - 1, msg, C_TEXT, 1); return; }
    static const struct { const char *k, *t; int w; } H[3] = {
#ifdef TWILIGHT
        { "A", "Oyna", 14 }, { "SELECT", "Ayarlar", 42 }, { "START", "TWiLight", 38 },
#else
        { "A", "Oyna", 14 }, { "SELECT", "Parlaklık", 42 }, { "START", "YSMenu", 38 },
#endif
    };
    int x = 12;
    for (int i = 0; i < 3; i++) {
        lyRound(x, y, x + H[i].w - 1, y + 13, 7, i ? RGB15(9, 10, 14) : C_WHITE, 32);
        lyText(FS, x + H[i].w / 2, y - 1, H[i].k, i ? C_TEXT : C_INK, 32, 1);
        lyTextS(FS, x + H[i].w + 3, y - 1, H[i].t, i ? RGB15(23, 24, 27) : C_TEXT, 0);
        x += H[i].w + 3 + textWidth(FS, H[i].t) + 10;
    }
}

// 32x32 simgeyi 2 kat buyutur; capraz kenarlari yumusatir (Scale2x)
static void iconRow2x(const u16 *ic, int sy, u16 *o0, u16 *o1)
{
#define IC(xx, yy) ((xx) < 0 || (yy) < 0 || (xx) > 31 || (yy) > 31 ? 0 : ic[(yy) * 32 + (xx)])
    for (int x = 0; x < 32; x++) {
        u16 e = IC(x, sy), b = IC(x, sy - 1), d = IC(x - 1, sy), f = IC(x + 1, sy), h = IC(x, sy + 1);
        o0[x * 2] = d == b && b != f && d != h ? d : e;
        o0[x * 2 + 1] = b == f && b != d && f != h ? f : e;
        o1[x * 2] = d == h && d != b && h != f ? d : e;
        o1[x * 2 + 1] = h == f && d != h && b != f ? f : e;
    }
#undef IC
}
static void lyPixels(int x, int y, const u16 *s, int n)
{
    int run = 0;
    for (int i = 0; i <= n; i++) {                              // ayni renkli komsular tek seferde
        if (i < n && i > run && s[i] == s[run]) continue;
        if (i > run && (s[run] & BIT(15))) lySpan(x + run, x + i - 1, y, s[run] & 0x7FFF, 32);
        run = i;
    }
}
static void glassPlate(int x0, int y0, int x1, int y1)
{
    enum { R = 11 };
    for (int y = y0; y <= y1 + 5; y++) {
        int k = y - y0 < y1 - y ? y - y0 : y1 - y, in = 0;
        if (y > y1 - R) {                                           // golge: yalniz altta ve sagda gorunen kisim
            int d = y - (y1 - R);
            for (int q = 0; q < 2; q++) {                           // iki kat: disari dogru acilir
                int b = d - (q ? 5 : 3);
                int si = b > 0 ? insetTab[R][b >= R ? 0 : R - b][0] : 0;
                if (b < R) lySpan(y > y1 ? x0 + 2 + si : x1 - R, x1 + (q ? 3 : 1) - si, y, C_BLACK, 8);
            }
        } else if (y > y0 + 6) lySpan(x1 + 1, x1 + 2, y, C_BLACK, 9);
        if (y > y1) continue;
        int fr = 0;
        if (k < R) { in = insetTab[R][k][0]; fr = insetTab[R][k][1]; }
        lySpan(x0 + in, x0 + in, y, C_WHITE, 14 * (32 - fr) >> 5);
        lySpan(x1 - in, x1 - in, y, C_WHITE, 14 * (32 - fr) >> 5);
        if (k == 0) { lySpan(x0 + in + 1, x1 - in - 1, y, C_WHITE, y == y0 ? 18 : 10); continue; }
        int e = 1;                                                  // cerceve kosede daha genis
        if (k < R) e = insetTab[R][k - 1][0] - in;
        if (e < 1) e = 1;
        lySpan(x0 + in + 1, x0 + in + e, y, C_WHITE, 14);
        lySpan(x1 - in - e, x1 - in - 1, y, C_WHITE, 14);
        lySpan(x0 + in + e + 1, x1 - in - e - 1, y, RGB15(8, 8, 11), 16);
    }
}

#define PAGE_STAGES 8
// vitrin sayfasini 'ly' katmanina ciz; kareye dagitmak icin asamali
static void composeStage(const Game *g, int st)
{
    if (st == 0) { lyClear(ly); return; }
    if (!g) {
        if (st == 1) lyTextS(FL, 128, 78, "Bu bölümde oyun yok", C_TEXT, 1);
        return;
    }
    u16 t = vivid(g->tint, 0.85f);
    int ix = 14, iy = 30, cx = 102;
    if (st == 1) {
        int h = g->tile ? g->tileH + 8 : 72;
        glassPlate(ix, iy + (72 - h) / 2, ix + (g->tile ? g->tileW + 7 : 71), iy + (72 + h) / 2 - 1);
    } else if (st == 2 || st == 3) {
        int hf = st == 3;
        if (g->tile) {                                          // GBA/GB: etiketin tamami
            int y0 = hf ? g->tileH / 2 : 0, y1 = hf ? g->tileH : g->tileH / 2, by = iy + (72 - g->tileH) / 2;
            for (int y = y0; y < y1; y++) lyPixels(ix + 4, by + y, g->tile + y * g->tileW, g->tileW);
        } else if (g->icon) {
            u16 o[2][64];
            for (int y = hf ? 16 : 0; y < (hf ? 32 : 16); y++) {
                iconRow2x(g->icon, y, o[0], o[1]);
                lyPixels(ix + 4, iy + 4 + y * 2, o[0], 64);
                lyPixels(ix + 4, iy + 5 + y * 2, o[1], 64);
            }
        }
    } else if (st == 4) {
        // sistem rozeti + baslik: buyuk yaziyla 2 satira sigmazsa orta boy
        const char *sys = sysName2(g->type);
        int w1 = textWidth(FS, sys) + 14;
        lyRound(cx, 27, cx + w1 - 1, 41, 7, mixI(t, C_BLACK, 12), 32);
        lyText(FS, cx + w1 / 2, 27, sys, C_WHITE, 32, 1);
    } else if (st < 7) {
        static int tyEnd;                                       // basligin bittigi yer (sonraki asama icin)
        char lines[4][72];
        int ty;
        if (st == 6) goto info;
        int over, f = FL, lh = 21, nl = wrapText(FL, g->title, lines, 146, 2, &over);
        if (over) { f = FM; lh = 17; nl = wrapText(FM, g->title, lines, 146, 4, &over); }
        ty = 45;
        for (int i = 0; i < nl; i++, ty += lh) lyTextS(f, cx, ty, lines[i], C_WHITE, 0);
        tyEnd = ty + 3;
        return;
    info:
        ty = tyEnd;
        if (g->sub[0]) {
            char pub[56];
            fitText(FS, pub, g->sub, 146);
            lyTextS(FS, cx, ty, pub, RGB15(25, 26, 29), 0);
            ty += 16;
        }
        if (g->hasSave) {
            lyRound(cx, ty + 5, cx + 6, ty + 11, 3, RGB15(11, 28, 13), 32);
            lyTextS(FS, cx + 11, ty, "Kayıt var", RGB15(25, 27, 28), 0);
        }
    } else {                                                    // alt bant: bolum, sira ve ilerleme cizgisi
        int k = orderOf[g - games], n = carN[g->tab];
        char cnt[24];
        snprintf(cnt, sizeof(cnt), "%d / %d", k + 1, n);
        lyTextS(FS, 12, 136, tabLong[g->tab], RGB15(25, 26, 29), 0);
        lyTextS(FS, 243, 136, cnt, C_WHITE, 2);
        int tw = n > 0 ? 232 / n : 232;
        if (tw < 14) tw = 14;
        int tx = 12 + (n > 1 ? (232 - tw) * k / (n - 1) : 0);
        lyRound(12, 155, 243, 158, 2, C_WHITE, 7);
        lyRound(tx, 155, tx + tw - 1, 158, 2, t, 32);
    }
}

// ---- gecis: eski icerik kayarak solar, yenisi karsi yandan gelir; zemin ayri erir
enum { TOP_IDLE, TOP_OUT, TOP_IN };
static struct {
    int state, t, dir, stage, settle, bgOk;
    const Game *want, *bgGame;                              // istenen oyun; zemini ekranda olan oyun
    int minute;
} top = { .state = TOP_IDLE, .minute = -1, .stage = PAGE_STAGES };

static void topSelect(const Game *g, int dir, int settle)
{
    top.want = g;
    top.dir = dir;
    top.stage = 0;
    top.settle = settle;
    top.bgOk = 0;
    if (top.state != TOP_OUT) { top.state = TOP_OUT; top.t = 0; }
}

static void bgStart(const Game *g)                          // zemini g'ye dogru eritmeye basla
{
    if (g && g->bg) memcpy(bgTo, g->bg, sizeof(bgTo));
    else {                                                  // resmi olmayan oyun: renginden gecis
        u16 t = mixI(RGB15(3, 3, 6), vivid(g ? g->tint : tintCur, 0.85f), 7);
        for (int y = 0; y < BG_H; y++) {
            u16 a = mixI(t, C_BG1, y * 32 / BG_H) | BIT(15), b = mixI(t, C_BG1, (y * 32 + 48) / BG_H) | BIT(15);
            for (int x = 0; x < BG_W; x++) bgTo[y * BG_W + x] = (x ^ y) & 1 ? a : b;
        }
    }
    bgStep = 0;
}

// Ust ekrani bir kare ilerlet. Donus: 1 = bu karede agir is yapildi (karttan okuma beklesin)
static int topStep(void)
{
    int y0 = SH, y1 = -1, busy = 0;
#define ROWS(a, b) do { if ((a) < y0) y0 = (a); if ((b) > y1) y1 = (b); } while (0)
    int minute = (int)(time(NULL) / 60);
    if (minute != top.minute && top.state == TOP_IDLE && bgStep >= BG_STEPS && !bgHalf) { top.minute = minute; drawStatusTop(); ROWS(0, 18); }

    if (top.settle > 0) top.settle--;
    if (top.state == TOP_OUT && bossKind <= 4 && bossK > 0 && (bossOut || top.settle >= 2)) return 1;      // agir sahne kapanirken ust ekran birkac kare bekler
    if (top.state == TOP_OUT) {
        ctA = ctA > 7 ? ctA - 7 : 0;
        ctX -= top.dir * 3;
        ROWS(CT_Y0, CT_Y0 + CT_H - 1);
        if (ctA == 0 && top.stage >= PAGE_STAGES) {
            ctShow = ctShow == &lyA ? &lyB : &lyA;
            top.state = TOP_IN;
            top.t = 0;
        } else if (ctA == 0 && ++top.t > 1) { y0 = SH; y1 = -1; }     // icerik gizli, yenisi hazirlaniyor
    } else if (top.state == TOP_IN) {
        static const u8 X[13] = { 22, 17, 13, 10, 7, 5, 4, 3, 2, 1, 1, 0, 0 }, A[13] = { 4, 9, 14, 18, 22, 25, 27, 29, 30, 31, 32, 32, 32 };
        ctX = top.dir * X[top.t];
        ctA = A[top.t];
        ROWS(CT_Y0, CT_Y0 + CT_H - 1);
        if (++top.t >= 13) top.state = TOP_IDLE;
    }
    // zemin: resmi hazir oldugu anda (ya da olmadigi anlasilinca) erimeye baslar
    if (!top.bgOk && top.settle == 0 && (!top.want || top.want->bgSt != ASSET_NONE)) {
        top.bgOk = 1;
        if (top.bgGame != top.want || !top.want) { bgStart(top.want); top.bgGame = top.want; }
    }
    if (y1 >= y0) { composite(y0, y1); busy = 1; }
    // zemin erimesi: uc kucuk is, her biri ancak karede yer varsa (icerik kayarken bekler)
    if ((bgStep < BG_STEPS || bgHalf) && elapsed() < (bossK > 0 ? 30 : 60)) {
        busy = 1;
        if (bgHalf == 0) {
            if (++bgStep == BG_STEPS) memcpy(bgCur, bgTo, sizeof(bgCur));
            else bgMix((u32 *)bgCur, (const u32 *)bgTo, BG_W * BG_H / 2);
            bgEven();
            bgHalf = 1;
        } else if (bgHalf == 1) { bgOdd(); bgHalf = 2; }
        else { composite(0, SH - 1); bgHalf = 0; }
    }
    // yeni sayfa: karede sure kaldikca asama asama
    while (top.settle == 0 && top.stage < PAGE_STAGES && elapsed() < (bossK > 0 ? 35 : 105)) {
        ly = ctShow == &lyA ? &lyB : &lyA;
        composeStage(top.want, top.stage++);
        busy = 1;
    }
    return busy || top.state != TOP_IDLE;
}
static void topHints(const char *msg) { drawHints(msg); composite(166, SH - 1); }

// ================================================================== bildirim
static char toastMsg[80] = "";
static int toastT = 0;
static void setToast(const char *m, int frames)
{
    snprintf(toastMsg, sizeof(toastMsg), "%s", m);
    toastT = frames;
}
static void drawToast(void)
{
    if (toastT <= 0) return;
    float a = clampf(toastT / 20.0f, 0, 1);
    char l1[80], *l2;
    strcpy(l1, toastMsg);
    l2 = strchr(l1, '\n');
    if (l2) *l2++ = 0;
    int w = textWidth(0, l1);
    if (l2 && textWidth(0, l2) > w) w = textWidth(0, l2);
    w = w / 2 + 14;
    int y0 = 28, y1 = l2 ? 62 : 46;
    roundBox(128 - w, y0, 128 + w, y1, RGB15(4, 5, 8), (int)(28 * a));
    drawText(0, 128, y0 + 2, l1, C_TEXT, (int)(31 * a), 1);
    if (l2) drawText(0, 128, y0 + 18, l2, C_MUTED, (int)(31 * a), 1);
    toastT--;
}

#ifndef TWILIGHT
// ================================================================== TTMenu/YSMenu.ini
// Degerler YERINDE degistirilir: uzunluk farki ;MACRO_PAD satirindaki bosluklardan alinir, dosya boyu
// degismez ve FAT'a yazilmaz.
static char *iniRead(long *n)
{
    FILE *f = fopen(YSMENU_INI, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    *n = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = *n > 0 && *n < 65536 ? malloc(*n + 1) : NULL;
    if (buf && fread(buf, 1, *n, f) != (size_t)*n) { free(buf); buf = NULL; }
    fclose(f);
    if (buf) buf[*n] = 0;
    return buf;
}
// satir basindaki "ANAHTAR=" degerinin yeri ve uzunlugu
static char *iniFind(char *buf, const char *key, int *len)
{
    int k = strlen(key);
    for (char *p = buf; (p = strstr(p, key)) != NULL; p++)
        if (p == buf || p[-1] == '\n') { *len = strcspn(p + k, "\r\n"); return p + k; }
    return NULL;
}
// tek degeri degistir (bellekte); toplam boy ayni kalir. Yer yoksa 0
static int iniPut(char *buf, long n, const char *key, const char *val)
{
    int ol, pl, vl = strlen(val);
    char *v = iniFind(buf, key, &ol), *pad = iniFind(buf, ";MACRO_PAD", &pl);
    if (!v || !pad || pad < v) return 0;
    int diff = vl - ol;
    if (pl < diff) return 0;
    char *padEnd = pad + pl;
    if (diff > 0) {                                         // bosluk satirindan al
        memmove(v + vl, v + ol, padEnd - diff - (v + ol));
    } else if (diff < 0) {                                  // artani bosluk satirina ver
        memmove(v + vl, v + ol, padEnd - (v + ol));
        memset(padEnd + diff, ' ', -diff);
    }
    memcpy(v, val, vl);
    return (long)strlen(buf) == n;
}
static int iniSave(const char *buf, long n)
{
    FILE *f = fopen(YSMENU_INI, "r+b");
    if (!f) return 0;
    int ok = fwrite(buf, 1, n, f) == (size_t)n;
    if (fclose(f) != 0) ok = 0;
    return ok;
}

// ================================================================== parlaklik
// DS Lite'in 4 gercek arka isik seviyesi (1..4). Seviye guc yongasinda durur, oyun acilinca da gecerlidir;
// YSMenu.ini'deki BRIGHT (0..3) ile sonraki acilislarda ve YSMenu'de de ayni kalir.
static int bright = 4, brightSaved = 0, brightOk = 1;       // brightSaved 0: dosyada ayar yok
static int panelT = 0;                                      // panel acik kalma suresi (kare)

static void brightApply(void)
{
    u32 r = systemSetBacklightLevel(bright + 1);            // libnds: DS Lite 2..5
    brightOk = bright == 4 || r != PM_BACKLIGHT_MAX;        // ilk nesil DS'te ayar yok: hep en yuksek doner
}
static void brightLoad(const char *ini)                     // ini: YSMenu.ini icerigi (NULL olabilir)
{
    int len = 0;
    const char *v = ini ? iniFind((char *)ini, "BRIGHT=", &len) : NULL;
    if (v && len == 1 && v[0] >= '0' && v[0] <= '3') {
        bright = brightSaved = v[0] - '0' + 1;
        brightApply();
    } else bright = PersonalData->defaultBrightness + 1;    // konsolun kendi ayari: dokunma, yalniz goster
}
static int brightPut(char *buf, long n)
{
    char v[2] = { '0' + bright - 1, 0 };
    return iniPut(buf, n, "BRIGHT=", v);
}
static void brightSave(void)
{
    if (bright == brightSaved || !brightOk) return;
    long n;
    char *buf = iniRead(&n);
    if (buf && brightPut(buf, n) && iniSave(buf, n)) brightSaved = bright;
    else setToast("Parlaklık kaydedilemedi\nBu açılışta yine de geçerli", 180);
    free(buf);
}
#define PANEL_X0 30
#define PANEL_X1 225
#define PANEL_Y0 66
#define SEG_X(i) (PANEL_X0 + 44 + (i) * 36)
static void brightPanel(void)
{
    static float show = 0, lev = 4;
    show += ((panelT > 0) - show) * 0.25f;
    lev += (bright - lev) * 0.3f;
    if (panelT > 0) panelT--;
    if (show < 0.03f) { show = 0; return; }
    int A = (int)(31 * show), y = PANEL_Y0 + (int)((1 - show) * 10);
    box(0, 0, 255, 191, C_BLACK, A / 3);
    roundBox(PANEL_X0, y, PANEL_X1, y + 66, RGB15(4, 5, 8), A * 30 / 31);
    char m[32];
    snprintf(m, sizeof(m), "%d / 4", bright);
    drawText(0, PANEL_X0 + 12, y + 5, "Parlaklık", C_WHITE, A, 0);
    drawText(0, PANEL_X1 - 12, y + 5, m, RGB15(31, 27, 14), A, 2);
    // gunes: seviye arttikca buyur
    int cx = PANEL_X0 + 23, cy = y + 34, r = 9 + (int)(lev * 0.8f);
    for (int k = 0; k < 8; k++) {
        int an = frame * 24 + k * 4096;
        int dx = cosLerp((s16)an) * r >> 12, dy = sinLerp((s16)an) * r >> 12;
        box(cx + dx - 1, cy + dy - 1, cx + dx, cy + dy, RGB15(31, 27, 14), A);
    }
    pill(cx - 5, cy - 5, cx + 4, cy + 4, RGB15(31, 27, 14), A);
    for (int i = 0; i < 4; i++) {
        float on = clampf(lev - i, 0, 1);
        pill(SEG_X(i), y + 28, SEG_X(i) + 31, y + 39, mixColor(RGB15(9, 10, 14), RGB15(31, 27, 14), on), A);
    }
    drawText(0, 128, y + 47, brightOk ? "Oyunlarda da geçerli" : "Bu konsolda parlaklık ayarı yok", RGB15(20, 22, 25), A, 1);
}

#endif

// ================================================================== baslatma
#ifndef TWILIGHT
static int setAutoBoot(const char *value)                   // parlakligi da ayni yazimda saklar
{
    long n;
    char *buf = iniRead(&n);
    int ok = buf && iniPut(buf, n, "AUTO_BOOT=", value);
    if (ok && brightSaved != bright && brightOk && toastT == 0 && brightPut(buf, n)) brightSaved = bright;
    ok = ok && iniSave(buf, n);
    free(buf);
    return ok;
}

static void bootSettings(void)                              // son oyun + parlaklik (dosya bir kez okunur)
{
    long n;
    int len;
    char *buf = iniRead(&n);
    brightLoad(buf);
    char *v = buf ? iniFind(buf, "AUTO_BOOT=", &len) : NULL;
    const char *dir = NDS_DIR;
    int dl = strlen(dir);
    if (v && len > dl + 1 && !strncmp(v, dir, dl) && v[dl] == '/')
        for (int k = 0; k < carN[TAB_NDS]; k++) {
            const char *f = gameAt(TAB_NDS, k)->file;
            if ((int)strlen(f) == len - dl - 1 && !strncmp(f, v + dl + 1, len - dl - 1)) { sel[TAB_NDS] = k; curTab = TAB_NDS; }
        }
    free(buf);
}
#endif

static void fadeTop(int v) { if (v != subFade) { subFade = v; subFadeSet = 1; } }

// kartus one alinir, sonra yuvaya takilir; iki ekran birlikte kararir
static void launchAnim(const Game *g, float pos)
{
    u16 t = vivid(tintCur, 0.85f);
    topHints("Başlatılıyor...");
    for (int f = 0; f <= 50; f++) {
        float tt = f / 60.0f;
        float k1 = easeInOut(span(tt, 0.0f, 0.30f));
        float k2 = easeIn(span(tt, 0.26f, 0.58f));
        float ex = easeOut(span(tt, 0.0f, 0.35f));
        float black = span(tt, 0.62f, 0.83f);
        Pose p = slotPose(0);
        p.x -= BOSS_SHIFT * bossE * (1 - k1);
        p.z += 0.55f * k1;
        p.y += 0.18f * k1 - 2.9f * k2;
        p.rx = -12 * k1 - 55 * k2;
        float gx, gy;
        project(p.x, p.y, p.z, &gx, &gy);
        beginBack();
        backdrop(1, 1 - k2, gx, gy);
        bossStep(bossT > 0 && f < 26 ? bossKind : 0);       // golgesine doner / ucup gider
        bossBack();
        end2D();
        begin3D();
        bossDraw();
        flow(pos, 999, ex, 1, 0);
        cart3D(g, p, C_WHITE, 31, (int)(9 * (1 - k1)));
        beginFront();
        bossFront();
        float burst = span(tt, 0.52f, 0.60f) * (1 - span(tt, 0.60f, 0.83f));
        if (burst > 0) {
            spr(glowImg, 128, 191, FX(3.5f), FX(0.45f), t, (int)(28 * burst));
            spr(glowImg, 128, 191, FX(2.2f), FX(0.12f), C_WHITE, (int)(31 * burst));
        }
        if (black > 0) box(0, 0, 255, 191, C_BLACK, (int)(31 * black));
        end2D();
        fadeTop((int)(16 * black));
        endFrame2();
    }
}

// yukleyiciye gec; donerse hata olmustur
static void runFile(const char *file, int argc, const char **argv, const char *errFmt)
{
    REG_MASTER_BRIGHT = 0; REG_MASTER_BRIGHT_SUB = 0;
    int err = runNdsFile(file, argc, argv, 0);
    char msg[64];
    snprintf(msg, sizeof(msg), errFmt, err);
    setToast(msg, 240);
    fadeTop(0);
    subFadeSet = 1;
}

static void fadeOut2(const char *msg)                       // iki ekran birlikte kararir
{
    topHints(msg);
    for (int f = 0; f <= 16; f++) {
        beginFront();
        box(0, 0, 255, 191, C_BLACK, f * 2);
        end2D();
        fadeTop(f);
        endFrame2();
    }
}

#ifdef TWILIGHT
// ================================================================== TWiLight Menu++
// Oyunu bu menu acmaz: secimi TWiLight'in settings.ini dosyasina "son oyun" olarak yazar ve TWiLight'i "son oyunu ac"
// isaretiyle calistirir. Kayit dosyasi, oyuna ozel ayarlar, yamalar ve nds-bootstrap tamamen TWiLight'in isi kalir.
#define TWL_INI   TWL_DIR "/settings.ini"
#define BOOT_INI  "/_nds/nds-bootstrap.ini"
#define LAST_TXT  "/_macro/last.txt"
#define TWL_MAIN  TWL_DIR "/main.srldr"
typedef const char *KV[2];

static char *devPath(char *out, int n, const char *p) { snprintf(out, n, "%s%s", dev, p); return out; }

static char *textRead(const char *p, long *n)               // yoksa NULL
{
    char path[96];
    FILE *f = fopen(devPath(path, sizeof(path), p), "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    *n = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = *n >= 0 && *n < 65536 ? malloc(*n + 1) : NULL;
    if (buf && fread(buf, 1, *n, f) != (size_t)*n) { free(buf); buf = NULL; }
    fclose(f);
    if (buf) buf[*n] = 0;
    return buf;
}
static int textWrite(const char *p, const char *buf, size_t n)
{
    char path[96];
    FILE *f = fopen(devPath(path, sizeof(path), p), "wb");
    if (!f) return 0;
    int ok = fwrite(buf, 1, n, f) == n;
    if (fclose(f) != 0) ok = 0;
    return ok;
}
// satir "ANAHTAR = deger" mi? Degerin basi, degilse NULL
static const char *kvIs(const char *line, const char *key)
{
    int k = strlen(key);
    if (strncmp(line, key, k)) return NULL;
    line += k;
    while (*line == ' ' || *line == '\t') line++;
    if (*line++ != '=') return NULL;
    while (*line == ' ' || *line == '\t') line++;
    return line;
}
// [SRLOADER] altindaki degeri oku
static int iniInt(const char *key, int def)
{
    long n;
    char *buf = textRead(TWL_INI, &n);
    int in = 0;
    for (char *p = buf; p && *p; ) {
        const char *v;
        if (*p == '[') in = !strncmp(p, "[SRLOADER]", 10);
        else if (in && (v = kvIs(p, key))) { def = atoi(v); break; }
        p += strcspn(p, "\n");
        if (*p) p++;
    }
    free(buf);
    return def;
}
// Verilen anahtarlari degistir; dosyanin geri kalani oldugu gibi kalir. Olmayan anahtar bolum basina eklenir.
static int iniSet(const char *file, const char *sect, const KV *kv, int cnt)
{
    long n = 0;
    char path[96];
    char *src = textRead(file, &n);
    if (!src) {                                             // dosya var ama okunamadiysa ustune yazma
        if (access(devPath(path, sizeof(path), file), F_OK) == 0) return 0;
        src = calloc(1, 1);
        n = 0;
    }
    size_t cap = n + strlen(sect) + 16;
    for (int i = 0; i < cnt; i++) cap += strlen(kv[i][0]) + strlen(kv[i][1]) + 8;
    char *out = src ? malloc(cap) : NULL;
    if (!out) { free(src); return 0; }
    const char *nl = strstr(src, "\r\n") ? "\r\n" : "\n";
    int sl = strlen(sect), in = 0, seen = 0;
    char *o = out;
    for (int pass = 0; pass < 2 && !seen; pass++) {
        const char *p = src;
        if (pass) {                                         // bolum hic yok: sona ekle
            if (o > out && o[-1] != '\n') o += sprintf(o, "%s", nl);
            o += sprintf(o, "%s%s", sect, nl);
            for (int i = 0; i < cnt; i++) o += sprintf(o, "%s =%s%s%s", kv[i][0], kv[i][1][0] ? " " : "", kv[i][1], nl);
            break;
        }
        while (*p) {
            int len = strcspn(p, "\n"), hit = -1;
            if (p[len]) len++;
            if (*p == '[') in = !seen && !strncmp(p, sect, sl);
            else if (in) for (int i = 0; i < cnt; i++) if (kvIs(p, kv[i][0])) hit = i;
            if (hit < 0) { memcpy(o, p, len); o += len; }   // degisenler bolum basinda yazildi
            if (*p == '[' && in) {
                seen = 1;
                if (o[-1] != '\n') o += sprintf(o, "%s", nl);
                for (int i = 0; i < cnt; i++) o += sprintf(o, "%s =%s%s%s", kv[i][0], kv[i][1][0] ? " " : "", kv[i][1], nl);
            }
            p += len;
        }
    }
    int ok = (o - out == n && !memcmp(out, src, n)) || textWrite(file, out, o - out);
    free(out);
    free(src);
    return ok;
}

static void bootSettings(void)                              // son oynanan oyun
{
    long n;
    char *buf = textRead(LAST_TXT, &n);
    if (!buf) return;
    buf[strcspn(buf, "\r\n")] = 0;
    for (int t = 0; t < TAB_N; t++)
        for (int k = 0; k < carN[t]; k++) {
            const Game *g = gameAt(t, k);
            int dl = strlen(dirs[g->dir].path);
            if (!strncmp(buf, dirs[g->dir].path, dl) && buf[dl] == '/' && !strcmp(buf + dl + 1, g->file)) { sel[t] = k; curTab = t; }
        }
    free(buf);
}

enum { LT_GAME = 1, LT_DIRECT = 2, LT_GAMEYOB = 5, LT_GBAR2 = 17 };      // TWiLight: TLaunchType
static int consoleModel = 0;                                // 0: DSi, 1: gelistirici DSi, 2/3: 3DS ailesi

static int twlSelect(const char *rom, int type, int hb, const char *arg)
{
    int s = dev[0] == 'f';                                  // flas kart = TWiLight'in "ikinci aygiti"
    char t[4];
    snprintf(t, sizeof(t), "%d", type);
    const KV kv[] = {
        { "PREVIOUS_USED_DEVICE", s ? "1" : "0" }, { "SLOT1_LAUNCHED", "0" }, { "INTERNET_BROWSER_LAUNCHED", "0" },
        { "HOMEBREW_BOOTSTRAP", hb ? "1" : "0" }, { s ? "SECONDARY_LAUNCH_TYPE" : "LAUNCH_TYPE", t },
        { s ? "SECONDARY_ROM_PATH" : "ROM_PATH", rom }, { s ? "SECONDARY_HOMEBREW_ARG" : "HOMEBREW_ARG", arg },
    };
    consoleModel = iniInt("CONSOLE_MODEL", 0);
    return iniSet(TWL_INI, "[SRLOADER]", kv, sizeof(kv) / sizeof(kv[0]));
}

// DSi'yi Unlaunch uzerinden yeniden baslatir ve verilen dosyayi actirir (TWiLight'in kendi yontemi). Donerse olmamistir.
// Program 0x02004000'den basladigi icin (build.sh) asagidaki adresler bostur ve yeniden baslatmada silinmez.
static void unlaunchBoot(const char *path)
{
    vu8 *b = (vu8 *)0x02000800;
    for (int i = 0; i < 0x400; i++) b[i] = 0;
    for (int i = 0; i < 12; i++) b[i] = "AutoLoadInfo"[i];
    *(vu16 *)(b + 0x0C) = 0x3F0;                            // CRC'si alinan uzunluk
    *(vu32 *)(b + 0x10) = BIT(0) | BIT(1);                  // yoldaki dosyayi ac, asagidaki renkleri kullan
    for (int i = 0; path[i] && i < 0x103; i++) ((vu16 *)(b + 0x38))[i] = path[i];     // renkler 0: siyah
    *(vu16 *)(b + 0x0E) = swiCRC16(0xFFFF, (void *)(b + 0x10), 0x3F0);
    DC_FlushAll();
    fifoSendValue32(FIFO_USER_08, 0x544F4252);              // ARM7: konsolu yeniden baslat
    for (int i = 0; i < 180; i++) swiWaitForVBlank();
}

static void twlRun(void)
{
    vu32 *par = (vu32 *)0x02000000;                         // TWiLight'in acilis isaretleri
    par[0] = BIT(0) | BIT(3);                               // DSi acilis ekranini atla, son oyunu ac
    par[1] = 0x54455352;                                    // 'RSET'
    DC_FlushAll();
    if (isDSiMode() && consoleModel == 0 && dev[0] == 's') {
        unlaunchBoot("sdmc:" TWL_MAIN);
        setToast("DSi yeniden başlatılamadı", 240);
        fadeTop(0);
        return;
    }
    char path[96];
    const char *argv[1] = { devPath(path, sizeof(path), TWL_MAIN) };
    runFile(path, 1, argv, "TWiLight açılamadı (hata %d)");
}

static int needFile(const char *p, const char *msg)
{
    char path[96];
    if (access(devPath(path, sizeof(path), p), F_OK) == 0) return 1;
    setToast(msg, 220);
    return 0;
}

static void launchGame(Game *g, float pos)
{
    char rom[256], gbar[96];
    int ok, sd = dev[0] == 's';
    gamePath(g, rom, sizeof(rom));
    assetAbort();                                           // acik dosya kalmasin
    if (!needFile(TWL_MAIN, "TWiLight Menu++ bulunamadı")) return;
    if (g->type == T_NDS) ok = twlSelect(rom, g->hb ? LT_DIRECT : LT_GAME, 0, "");
    else if (g->type != T_GBA) {
        if (!needFile(TWL_DIR "/emulators/gameyob.nds", "GameYob bulunamadı")) return;
        ok = twlSelect(rom, LT_GAMEYOB, 0, rom);
    } else if (!sd) ok = twlSelect(rom, LT_GBAR2, 0, rom);
    else {                                                  // DSi: GBARunner2, nds-bootstrap icinden acilir
        const char *r = iniInt("CONSOLE_MODEL", 0) > 0 ? "/_nds/GBARunner2_arm7dldi_3ds.nds" : "/_nds/GBARunner2_arm7dldi_dsi.nds";
        if (!needFile(r, "GBARunner2 bulunamadı") || !needFile("/_nds/nds-bootstrap-hb-release.nds", "nds-bootstrap bulunamadı")) return;
        const KV kv[] = {
            { "DSI_MODE", "0" }, { "NDS_PATH", devPath(gbar, sizeof(gbar), r) }, { "HOMEBREW_ARG", rom },
            { "RAM_DRIVE_PATH", "" }, { "BOOST_CPU", "1" }, { "BOOST_VRAM", "0" },
        };
        ok = iniSet(BOOT_INI, "[NDS-BOOTSTRAP]", kv, sizeof(kv) / sizeof(kv[0])) && twlSelect(rom, LT_GAME, 1, rom);
    }
    if (!ok) { setToast("TWiLight ayarı yazılamadı", 200); return; }
    textWrite(LAST_TXT, rom + strlen(dev), strlen(rom) - strlen(dev));
    launchAnim(g, pos);
    twlRun();
}

// TWiLight'in kendi menusu ya da ayarlari: ikisi de "son oyun" gibi actirilir
static void launchTwl(int menu)
{
    char path[96];
    const char *f = menu ? TWL_DIR "/dsimenu.srldr" : TWL_DIR "/settings.srldr";
    assetAbort();
    if (!needFile(f, "TWiLight Menu++ bulunamadı") || !needFile(TWL_MAIN, "TWiLight Menu++ bulunamadı")) return;
    if (!twlSelect(devPath(path, sizeof(path), f), LT_DIRECT, 0, "")) { setToast("TWiLight ayarı yazılamadı", 200); return; }
    fadeOut2(menu ? "TWiLight açılıyor..." : "Ayarlar açılıyor...");
    twlRun();
}
#else
static void launchGame(Game *g, float pos)
{
    char rom[256];
    gamePath(g, rom, sizeof(rom));
    assetAbort();                                           // acik dosya kalmasin
    if (g->type == T_NDS) {
        if (access(YSMENU_KERNEL, F_OK) != 0) { setToast("YSMenu çekirdeği bulunamadı\n_macro/ysmenu.dat", 220); return; }
        if (!setAutoBoot(rom + strlen(dev))) { setToast("YSMenu.ini güncellenemedi", 200); return; }
        launchAnim(g, pos);
        const char *argv[1] = { YSMENU_KERNEL };
        runFile(YSMENU_KERNEL, 1, argv, "YSMenu açılamadı (hata %d)");
        return;
    }
    const char *emu = g->type == T_GBA ? GBAR2_A7 : GAMEYOB;
    if (access(emu, F_OK) != 0) { setToast("Emülatör bulunamadı", 180); return; }
    launchAnim(g, pos);
    const char *argv[2] = { emu, rom };
    runFile(emu, 2, argv, "Açılamadı (hata %d)");
}

static void launchYSMenu(void)
{
    assetAbort();
    if (access(YSMENU_KERNEL, F_OK) != 0) { setToast("YSMenu çekirdeği bulunamadı", 200); return; }
    if (!setAutoBoot("/01 - Games/")) { setToast("YSMenu.ini güncellenemedi", 200); return; }
    fadeOut2("YSMenu açılıyor...");
    const char *argv[1] = { YSMENU_KERNEL };
    runFile(YSMENU_KERNEL, 1, argv, "YSMenu açılamadı (hata %d)");
}
#endif

// ================================================================== ana menu
static void menu(void)
{
    float pos = sel[curTab];
    int intro = 0, bump = 0;
    int dragging = 0, tx0 = 0, moved = 0, segDrag = 0;
    float pos0 = 0;
    int lastSel = -2, lastTab = -1;
    touchPosition tp = { 0 };
    keysSetRepeat(18, 6);
    topHints(NULL);
    while (1) {
        scanKeys();
        int down = keysDown(), held = keysHeld(), up = keysUp();
        int rep = keysDownRepeat();
        int n = carN[curTab];
        if (intro > 20) {
            if (held & KEY_TOUCH) touchRead(&tp);
#ifdef TWILIGHT
            (void)up; (void)segDrag;
#else
            if (panelT > 0) {                              // parlaklik paneli acik: tuslar ona gider
                int b = bright;
                if (rep & (KEY_RIGHT | KEY_UP | KEY_R)) b++;
                if (rep & (KEY_LEFT | KEY_DOWN | KEY_L)) b--;
                int inside = tp.py >= PANEL_Y0 && tp.py <= PANEL_Y0 + 66 && tp.px >= PANEL_X0 && tp.px <= PANEL_X1;
                if (down & KEY_TOUCH) segDrag = inside;
                if ((held & KEY_TOUCH) && segDrag && tp.px >= SEG_X(0) - 6) b = (tp.px - SEG_X(0) + 40) / 36;
                b = b < 1 ? 1 : (b > 4 ? 4 : b);
                if (b != bright) { bright = b; brightApply(); }
                if (rep || (held & KEY_TOUCH)) panelT = 180;
                if ((down & (KEY_A | KEY_B | KEY_SELECT | KEY_START)) || ((down & KEY_TOUCH) && !inside)) panelT = 0;
                if (panelT <= 1) { panelT = 0; assetAbort(); brightSave(); }
                down = held = up = rep = 0;
            }
#endif
            if (n) {
                if (rep & (KEY_RIGHT | KEY_DOWN)) {
                    if (sel[curTab] < n - 1) { sel[curTab]++; bump = 12; } else if (down) flowVel += 0.07f;   // sonda yaylan
                }
                if (rep & (KEY_LEFT | KEY_UP)) {
                    if (sel[curTab] > 0) { sel[curTab]--; bump = 12; } else if (down) flowVel -= 0.07f;
                }
            }
            if (down & KEY_R) curTab = (curTab + 1) % TAB_N;
            if (down & KEY_L) curTab = (curTab + TAB_N - 1) % TAB_N;
            if (down & KEY_TOUCH) {
                if (tp.py < 24) {                          // bolum dugmeleri
                    for (int k = 0; k < TAB_N; k++) {
                        int x0, x1;
                        tabRect(k, &x0, &x1);
                        if (tp.px >= x0 && tp.px <= x1) curTab = k;
                    }
                } else if (n) { dragging = 1; tx0 = tp.px; pos0 = pos; moved = 0; }
            }
            if (curTab != lastTab) dragging = 0;
            if (dragging && (held & KEY_TOUCH)) {          // parmakla kaydirma
                int dx = tp.px - tx0;
                if (abs(dx) > 5) moved = 1;
                if (moved) {
                    float np = clampf(pos0 - dx / 72.0f, -0.4f, n - 0.6f);
                    flowVel = flowVel * 0.5f + (np - pos) * 0.5f;
                    pos = np;
                }
            }
            if (dragging && !(held & KEY_TOUCH)) {
                dragging = 0;
                if (moved) {                               // birakinca hizla orantili savrulur
                    int k = (int)floorf(pos + clampf(flowVel * 9, -3, 3) + 0.5f);
                    sel[curTab] = k < 0 ? 0 : (k >= n ? n - 1 : k);
                } else {                                    // dokunma: ortadaki -> oyna, yandaki -> sec
                    int sh = (int)(66 * bossE);             // ozel sahnede kartus solda
                    if (tx0 > 82 - sh && tx0 < 174 - sh) down |= KEY_A;
                    else if (sh > 40 && tx0 >= 174 - sh) { if (!bossRoar && bossT > BOSS_WAIT + BOSS_FULL) bossRoar = ROAR_LEN; }   // Giratina'ya / Ho-Oh'a dokun: kukrer, oter
                    else if (tx0 <= 82 && sel[curTab] > 0) { sel[curTab]--; bump = 12; }
                    else if (tx0 >= 174 && sel[curTab] < n - 1) { sel[curTab]++; bump = 12; }
                }
            }
            if ((down & KEY_A) && curGame()) {
                launchGame(curGame(), pos);                 // donerse baslatma basarisiz olmustur
                topHints(NULL);
                intro = 0;
            }
#ifdef TWILIGHT
            if (down & (KEY_START | KEY_SELECT)) { launchTwl(down & KEY_START); topHints(NULL); intro = 0; }
#else
            if (down & KEY_START) { launchYSMenu(); topHints(NULL); }
            if (down & KEY_SELECT) panelT = 180;
#endif
        }
        if (curTab != lastTab && lastTab >= 0) {
            introDir = curTab == (lastTab + 1) % TAB_N ? 1 : -1;
            pos = sel[curTab];
            flowVel = 0;
            intro = 0;
        }

        Game *g = curGame();
        n = carN[curTab];
        if (g) tintCur = mixI(tintCur, g->tint, 4);
        if (g && ((tintCur ^ g->tint) & 0x7FFF) && (frame & 1)) {   // tam sayi yuvarlamasi son adimda takilmasin
            int r = tintCur & 31, gg = (tintCur >> 5) & 31, b = (tintCur >> 10) & 31;
            int R = g->tint & 31, G = (g->tint >> 5) & 31, B = (g->tint >> 10) & 31;
            tintCur = RGB15(r + (R > r) - (R < r), gg + (G > gg) - (G < gg), b + (B > b) - (B < b));
        }
        if (!dragging) {                                   // yay: hizlanip yumusakca oturur
            flowVel += (sel[curTab] - pos) * 0.060f - flowVel * 0.42f;
            pos += flowVel;
            if (fabsf(sel[curTab] - pos) < 0.002f && fabsf(flowVel) < 0.002f) { pos = sel[curTab]; flowVel = 0; }
        } else if (n) {                                    // surukleme sirasinda vitrin de en yakin oyunu gostersin
            int k = (int)(pos + 0.5f);
            sel[curTab] = k < 0 ? 0 : (k >= n ? n - 1 : k);
        }
        if (bump > 0) bump--;
        if (intro < 90) intro++;
        if (g) floorSy += (floorFor(g) - floorSy) * 0.15f;

        if (curTab != lastTab) topSelect(g, lastTab < 0 ? 1 : introDir, 0);
        else if (sel[curTab] != lastSel) topSelect(g, sel[curTab] > lastSel ? 1 : -1, dragging ? 6 : 3);
        lastSel = sel[curTab];
        lastTab = curTab;
        // ozel sahne agirdir: o sirada arka plan islerine daha az sure kalir
        // karede sure kaldiysa karttan bir parca oku (secili oyunun zemini beklenmez: hazir olunca erir)
        int topBusy = topStep();
        topWork = top.state != TOP_IDLE || bgStep < BG_STEPS || bgHalf;
        if (!dragging && intro > 40 && elapsed() < (bossK > 0 ? (topBusy ? 0 : 35) : topBusy ? 80 : 110)) { int k_ = 0; while (elapsed() < 75 && sceneStep()) k_ = 1; if (!k_) assetStep(curTab, orderOf, sel); }      // sahne once: karede sure oldukca okur

        bossStep(g && !dragging && intro > 50 && fabsf(sel[curTab] - pos) < 0.02f ? g->boss : 0);
        Pose cp = slotPose(0);
        cp.x -= BOSS_SHIFT * bossE;
        float gx, gy;
        project(cp.x, cp.y, cp.z, &gx, &gy);
        float ui = easeOut(span(intro, 10, 40));
        static float uiShow = 0;                           // cubuk yalniz ilk acilista belirir, bolum degisince kaybolmaz
        if (ui > uiShow) uiShow = ui;
        beginBack();
        backdrop(1, g ? 1 : 0, gx, gy);
        bossBack();
        end2D();
        begin3D();
        bossDraw();
        flow(pos, intro, 0, 0, bump);
        beginFront();
        bossFront();
        bottomOverlay(uiShow);
        drawToast();
#ifndef TWILIGHT
        brightPanel();
#endif
        end2D();
        endFrame2();
    }
}

// ================================================================== giris
// acilis yukleme adimlari: her cagri bir kucuk is (animasyon karesi basina)
static bool fatOk = false;
static void bootPreload(void) { assetStep(curTab, orderOf, sel); }
static void bootWork(void)
{
    static int step = 0, pi = 0;
    switch (step) {
    case 0:
        fatOk = fatInitDefault();               // menu karta hicbir dosya olusturmaz/silmez
        if (!fatOk) { bootTick = NULL; return; }
#ifdef TWILIGHT
        if (isDSiMode() && access("sd:" TWL_DIR, F_OK) == 0) dev = "sd:";   // DSi: kendi SD yuvasi
#endif
        scanGames();                            // yalniz dosya adlari (hizli)
        step = 1;
        break;
    case 1:                                     // karede 2 oyun: kayit / baslik / simge
        for (int k = 0; k < 2 && pi < gameCount; k++) probeGame(&games[pi++]);
        if (pi >= gameCount) step = 2;
        break;
    case 2:                                     // karede 2 etiket
        if (loadLabels(2)) step = 3;
        break;
    case 3: {
        makeNdsLabels();
        initSlots();                            // kalan VRAM: net kartus yuzleri
        buildLists();
        bootSettings();
        if (!carN[curTab])
            for (int k = 0; k < TAB_N; k++) if (carN[k]) { curTab = k; break; }
        Game *g = curGame();
        if (g) { bootDoneTint = g->tint; floorSy = floorFor(g); }
        bootIdle = bootPreload;
        step = 4;
        break;
    }
    default: {                                  // ilk gorunen oyunun zemini ve yuzu animasyon surerken okunur
        Game *g = curGame();
        if (!g || (g->bgSt && g->faceSt) || !assetStep(curTab, orderOf, sel)) bootTick = NULL;
    }
    }
}

int main(int argc, char **argv)
{
    (void)argc; (void)argv;
    powerOn(PM_BACKLIGHT_TOP | PM_BACKLIGHT_BOTTOM);
    if (isDSiMode()) setCpuClock(true);     // DSi: islemci iki kat hizli
    BG_PALETTE[0] = 0; BG_PALETTE_SUB[0] = 0;   // yukleyiciden kalan beyaz zemin hemen siyah
    lcdMainOnBottom();                      // 3B kartuslar alt (dokunmatik) ekranda
    videoSetMode(MODE_0_3D);
    videoSetModeSub(MODE_5_2D);             // ust ekran: vitrin tuvali
    vramSetBankA(VRAM_A_TEXTURE);
    vramSetBankB(VRAM_B_TEXTURE);
    vramSetBankC(VRAM_C_SUB_BG);
    vramSetBankD(VRAM_D_TEXTURE);
    vramSetBankE(VRAM_E_TEX_PALETTE);
    initInsetTab();
    int bg = bgInitSub(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
    subVram = bgGetGfxPtr(bg);
    for (int i = 0; i < SW * SH; i++) fbMain[i] = RGB15(0, 0, 1) | BIT(15);
    for (int i = 0; i < SW * SH; i++) bgFull[i] = fbMain[i];
    for (int i = 0; i < BG_W * BG_H; i++) bgCur[i] = fbMain[i];
    lyClear(&lyA); lyClear(&lyB); lyClear(&lyTop); lyClear(&lyBot);

    glScreen2D();
    glClearColor(0, 0, 1, 31);
    glClearPolyID(63);
    glClearDepth(GL_MAX_DEPTH);
    glEnable(GL_BLEND);
    glEnable(GL_TEXTURE_2D);
    glEnable(GL_ANTIALIAS);                 // kenar yumusatma (donanim)
    glEnable(GL_OUTLINE);                   // karakterlerin ince dis cizgisi (donanim): renk, cokgen kimligi / 8
    for (int i = 0; i < 8; i++) glSetOutlineColor(i, RGB15(3, 2, 4));
    loadTextures();
    initGeo();

    bootTick = bootWork;                    // kart okuma animasyon karelerine dagitilir (beyaz bekleme yok)
    endFrame2();                            // ust ekran siyah
    bootAnimation();
    if (!fatOk) {
        ly = &lyA;
        lyTextS(FL, 128, 76, "Kart okunamadı", C_TEXT, 1);
        lyTextS(FS, 128, 102, "microSD kartı kontrol et", C_MUTED, 1);
        ctA = 32;
        composite(0, SH - 1);
        while (1) {
            beginBack();
            backdrop(1, 0, 128, 80);
            end2D();
            endFrame2();
        }
    }
    menu();
    return 0;
}
