"""Köy: pencere ve çizim. Kurallar koy_hayat.py, koy_gorev.py ve koy_savas.py içinde.

    python koy.py         rastgele oyun, kararlar kurallarla, konuşma yok
    python koy.py --model kararlar ve konuşmalar yerel modelden (Ollama açık olmalı)
    python koy.py 12      12 numaralı oyun (aynı numara + aynı tuşlar yaklaşık aynı oyun)

Tıkla ya da 1-6: karakter | Boşluk: duraklat | Yukarı/aşağı: hız | V: mağara/köy görünümü
L: konuşmalar | I: güven tablosu | G: görev ilan et | T: güçlü canavar | B: ek ganimet
Y: kilere yemek | K: yemek bozulsun | E: yer adları | ESC: çık
"""

import math
import sys
from datetime import datetime
from pathlib import Path

import pygame

import koy_harita as harita
import koy_hayat as hayat
import koy_model
import koy_motor
import yz_beyin
from koy_cizim_araclari import (BASLIK, IYI, KARE, KART_RENGI, KOTU, PANEL_RENGI, SOLUK, YAZI,
                                cubuk, etiket, metin, ruh_rengi, sar)
from koy_savas_ekrani import SavasEkrani

VARLIKLAR = Path(__file__).parent / "varliklar"
KAYIT_KLASORU = Path(__file__).parent / "kayitlar"
PAKETLER = {"T": "tiny-town", "D": "tiny-dungeon"}
HARITA_EN, HARITA_BOY = harita.GENISLIK * KARE, harita.YUKSEKLIK * KARE
PANEL_EN, ALT_SERIT = 340, 40
EKRAN_BOYUTU = (HARITA_EN + PANEL_EN, HARITA_BOY + ALT_SERIT)
SAAT_SANIYE = 8.0  # 1x hızda bir oyun saati kaç gerçek saniye
HIZLAR = (1, 2, 4, 8, 16)
SONUC_SANIYE = 14.0
BALON_SANIYE = 9.0  # konuşma balonu ekranda kaç gerçek saniye kalır
BALON_EN = 230  # savaş bitince mağara görünümü kaç saniye daha kalır
KART_UST, KART_ADIM = 114, 48


def karolari_yukle():
    depo = {}

    def al(paket, no):
        if (paket, no) not in depo:
            dosya = VARLIKLAR / PAKETLER[paket] / "Tiles" / f"tile_{no:04d}.png"
            resim = pygame.image.load(str(dosya)).convert_alpha()
            depo[paket, no] = pygame.transform.scale(resim, (KARE, KARE))
        return depo[paket, no]

    return al


def yazi_tipleri():
    return {
        "kucuk": pygame.font.SysFont("segoeui", 13),
        "normal": pygame.font.SysFont("segoeui", 15, bold=True),
        "baslik": pygame.font.SysFont("segoeui", 19, bold=True),
        "dev": pygame.font.SysFont("segoeui", 54, bold=True),
    }


def arka_plan_ciz(al, zemin, nesneler):
    """Hiç değişmeyen kısım bir kez çizilir."""
    resim = pygame.Surface((HARITA_EN, HARITA_BOY))
    for katman in (zemin, nesneler):
        for (x, y), (paket, no) in katman.items():
            resim.blit(al(paket, no), (x * KARE, y * KARE))
    return resim


def konum(k):
    """Karakterin ekrandaki sol üst köşesi; yürürken iki kare arasında."""
    x, y = k.kare
    if k.yol:
        nx, ny = k.yol[0]
        x += (nx - x) * k.adim
        y += (ny - y) * k.adim
    return x * KARE, y * KARE


def karanlik(saat):
    """Gece örtüsünün koyuluğu (0-140). 18-21 arası kararır, 5-7 arası aydınlanır."""
    if 7 <= saat < 18:
        return 0
    if 18 <= saat < 21:
        return int(140 * (saat - 18) / 3)
    if 5 <= saat < 7:
        return int(140 * (7 - saat) / 2)
    return 140


def kart_alani(sira):
    return pygame.Rect(HARITA_EN + 10, KART_UST + sira * KART_ADIM, PANEL_EN - 20, KART_ADIM - 5)


def tiklanan_koylu(koy, nokta, haritada=True):
    for k in koy.koyluler:
        if kart_alani(k.sira).collidepoint(nokta):
            return k
    if haritada:
        for k in sorted(koy.koyluler, key=lambda k: -konum(k)[1]):
            x, y = konum(k)
            if not k.savasta and pygame.Rect(x, y - 24, KARE, KARE + 24).collidepoint(nokta):
                return k
    return None


def haritayi_ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili):
    sinir = pygame.Rect(0, 0, HARITA_EN, HARITA_BOY)
    ekran.blit(arka_plan, (0, 0))
    disaridakiler = sorted((k for k in koy.koyluler if not k.savasta),
                           key=lambda k: konum(k)[1])  # aşağıdaki öndedir
    for k in disaridakiler:
        x, y = konum(k)
        if k.uyuyor and k.yer == k.ev:
            continue
        if k is secili:
            pygame.draw.ellipse(ekran, BASLIK, (x + 5, y + KARE - 16, KARE - 10, 15), 2)
        golge = pygame.Surface((KARE, KARE), pygame.SRCALPHA)
        pygame.draw.ellipse(golge, (0, 0, 0, 70), (10, KARE - 13, KARE - 20, 10))
        ekran.blit(golge, (x, y))
        resim = al("D", k.karo)
        if k.sola_bakiyor:
            resim = pygame.transform.flip(resim, True, False)
        if k.uyuyor:  # yerde sızan yan yatar
            resim = pygame.transform.rotate(resim, 90)
        zipla = abs(math.sin(zaman * 10 + k.sira)) * 5 if k.yol else 0
        ekran.blit(resim, (x, y - zipla))

    koyuluk = karanlik(koy.saat)
    if koyuluk:
        gece = pygame.Surface((HARITA_EN, HARITA_BOY), pygame.SRCALPHA)
        gece.fill((14, 18, 60, koyuluk))
        ekran.blit(gece, (0, 0))

    if etiketler_acik:
        for ad, (x, y) in harita.ETIKETLER.items():
            etiket(ekran, yazilar["kucuk"], ad, int(x * KARE), int(y * KARE) + 2, BASLIK, sinir)
    for k in disaridakiler:
        x, y = konum(k)
        orta = int(x) + KARE // 2
        if k.uyuyor and k.yer == k.ev:
            etiket(ekran, yazilar["normal"], f"{k.ad}  z z", orta, int(y) - 22, (190, 210, 255), sinir)
            continue
        yazisi = k.ad + ("  z z" if k.uyuyor else "")
        renk = KOTU if k.can < hayat.AGIR_YARA * k.azami_can else (255, 255, 255)
        etiket(ekran, yazilar["normal"], yazisi, orta, int(y) - 26, renk, sinir)
        cubuk(ekran, orta - 18, int(y) - 5, 36, k.ruh_hali(), ruh_rengi(k.ruh_hali()), 4)


def paneli_ciz(ekran, yazilar, koy, secili):
    sol = HARITA_EN
    pygame.draw.rect(ekran, PANEL_RENGI, (sol, 0, PANEL_EN, EKRAN_BOYUTU[1]))
    metin(ekran, yazilar["baslik"], koy.saat_yazisi(), (sol + 12, 6), BASLIK)
    metin(ekran, yazilar["normal"], f"Handaki yemek: {koy.kiler} porsiyon", (sol + 12, 32),
          YAZI if koy.kiler else KOTU)
    birinci, ikinci = koy.gorevler.aciklama()
    kutu = pygame.Rect(sol + 10, 58, PANEL_EN - 20, 50)
    pygame.draw.rect(ekran, KART_RENGI, kutu, border_radius=7)
    if koy.gorevler.durum != "yok":
        pygame.draw.rect(ekran, KOTU, kutu, 2, border_radius=7)
    metin(ekran, yazilar["normal"], birinci, (kutu.x + 10, kutu.y + 5), YAZI, kutu.w - 20)
    metin(ekran, yazilar["kucuk"], ikinci, (kutu.x + 10, kutu.y + 27), SOLUK, kutu.w - 20)

    for k in koy.koyluler:
        kutu = kart_alani(k.sira)
        pygame.draw.rect(ekran, KART_RENGI, kutu, border_radius=7)
        if k is secili:
            pygame.draw.rect(ekran, BASLIK, kutu, 2, border_radius=7)
        metin(ekran, yazilar["normal"], f"{k.ad} · {k.sinif}", (kutu.x + 10, kutu.y + 2), YAZI, 190)
        metin(ekran, yazilar["kucuk"], k.durum, (kutu.x + 10, kutu.y + 22), SOLUK, 138)
        metin(ekran, yazilar["kucuk"], f"{k.altin} altın", (kutu.x + 152, kutu.y + 22), BASLIK)
        can = 100 * k.can / k.azami_can
        for satir, (ad, deger) in enumerate((("can", can), ("ruh", k.ruh_hali()))):
            y = kutu.y + 7 + satir * 20
            metin(ekran, yazilar["kucuk"], ad, (kutu.x + 208, y - 5), SOLUK)
            cubuk(ekran, kutu.x + 236, y + 1, kutu.w - 248, deger, ruh_rengi(deger), 7)

    y = KART_UST + len(koy.koyluler) * KART_ADIM + 4
    if secili is None:
        metin(ekran, yazilar["kucuk"], "Ayrıntı için bir karaktere tıkla (1-6).", (sol + 12, y), SOLUK)
        y += 24
    else:
        for ad, deger, sayi in (
            ("Can", 100 * secili.can / secili.azami_can, f"{int(secili.can)}/{secili.azami_can}"),
            ("Tokluk", 100 - secili.aclik, str(int(100 - secili.aclik))),
            ("Enerji", secili.enerji, str(int(secili.enerji))),
            ("Ruh hali", secili.ruh_hali(), str(secili.ruh_hali())),
        ):
            metin(ekran, yazilar["kucuk"], ad, (sol + 12, y))
            cubuk(ekran, sol + 90, y + 6, PANEL_EN - 160, deger, ruh_rengi(deger), 8)
            metin(ekran, yazilar["kucuk"], sayi, (sol + PANEL_EN - 58, y))
            y += 19
        y += 2
        metin(ekran, yazilar["kucuk"],
              f"Altın {secili.altin}  ·  silah +{secili.silah}  ·  zırh +{secili.zirh}  ·  iksir {secili.iksir}",
              (sol + 12, y), BASLIK)
        y += 20
        metin(ekran, yazilar["kucuk"], "Güveni:", (sol + 12, y), SOLUK)
        digerleri = [d for d in koy.koyluler if d is not secili]
        for i, diger in enumerate(digerleri):
            puan = secili.guven.get(diger.ad, 0)
            metin(ekran, yazilar["kucuk"], f"{diger.ad} {puan:+d}",
                  (sol + 74 + i % 3 * 88, y + i // 3 * 17), guven_rengi(puan))
        y += 38
        metin(ekran, yazilar["normal"], f"Özellik: {secili.ozellik[0]}", (sol + 12, y))
        y += 20
        for satir in sar(yazilar["kucuk"], secili.ozellik[1], PANEL_EN - 24):
            metin(ekran, yazilar["kucuk"], satir, (sol + 12, y), SOLUK)
            y += 17
        y += 5
        metin(ekran, yazilar["normal"], "Neden böyle hissediyor?", (sol + 12, y))
        y += 21
        dusunceler = sorted(secili.tum_dusunceler(), key=lambda d: -abs(d[1]))[:7]
        dusunceler.sort(key=lambda d: d[1])
        if not dusunceler:
            metin(ekran, yazilar["kucuk"], "Aklında özel bir şey yok.", (sol + 12, y), SOLUK)
            y += 17
        for yazisi, etki in dusunceler:
            metin(ekran, yazilar["kucuk"], f"{etki:+d}", (sol + 12, y), IYI if etki > 0 else KOTU)
            metin(ekran, yazilar["kucuk"], yazisi, (sol + 48, y), YAZI, PANEL_EN - 58)
            y += 17

    y += 8
    metin(ekran, yazilar["normal"], "Köyde olanlar", (sol + 12, y))
    y += 21
    sigan = max(0, (EKRAN_BOYUTU[1] - y - 4) // 17)
    for satir in koy.olaylar[-sigan:] if sigan else []:
        gun_saat, _, olan = satir.partition("  ")
        metin(ekran, yazilar["kucuk"], f"{gun_saat.split()[-1]}  {olan}", (sol + 12, y), SOLUK, PANEL_EN - 20)
        y += 17


def balonlari_ciz(ekran, yazilar, koy, balonlar):
    """balonlar: ad -> (söz, bitiş). Haritada görünen konuşanların üstüne, çakışmadan."""
    yazi = yazilar["kucuk"]
    cizilen = []
    sinir = pygame.Rect(0, 0, HARITA_EN, HARITA_BOY)
    for k in koy.koyluler:
        if k.ad not in balonlar or k.savasta or (k.uyuyor and k.yer == k.ev):
            continue
        satirlar = sar(yazi, f"{k.ad}: {balonlar[k.ad][0]}", BALON_EN)[:5]
        en = max(yazi.size(s)[0] for s in satirlar) + 16
        kutu = pygame.Rect(0, 0, en, len(satirlar) * 17 + 8)
        x, y = konum(k)
        kutu.midbottom = (int(x) + KARE // 2, int(y) - 30)
        if kutu.top < 4:  # üstte yer yoksa altına
            kutu.top = int(y) + KARE + 4
        kutu.clamp_ip(sinir)
        for _ in range(12):
            carpan = next((c for c in cizilen if kutu.colliderect(c)), None)
            if carpan is None:
                break
            kutu.top = carpan.bottom + 3
            if kutu.bottom > HARITA_BOY:
                kutu.bottom = carpan.top - 3
        kutu.clamp_ip(sinir)
        cizilen.append(kutu)
        pygame.draw.rect(ekran, (250, 246, 232), kutu, border_radius=8)
        pygame.draw.rect(ekran, (60, 40, 50), kutu, 2, border_radius=8)
        for i, satir in enumerate(satirlar):
            metin(ekran, yazi, satir, (kutu.x + 8, kutu.y + 4 + i * 17), (40, 26, 34))


def konusmalari_ciz(ekran, yazilar, koy):
    """Son konuşmaların tam metni."""
    kutu = pygame.Rect(0, 0, 900, HARITA_BOY - 80)
    kutu.center = (HARITA_EN // 2, HARITA_BOY // 2)
    ortu = pygame.Surface(kutu.size, pygame.SRCALPHA)
    pygame.draw.rect(ortu, (30, 22, 34, 242), ortu.get_rect(), border_radius=12)
    ekran.blit(ortu, kutu)
    metin(ekran, yazilar["baslik"], "Konuşmalar (en yeni altta)  ·  kapat: L", (kutu.x + 20, kutu.y + 12), BASLIK)
    bloklar, kalan = [], kutu.h - 70
    for zaman_yazisi, ad, soz in reversed(koy.sozler):
        satirlar = sar(yazilar["normal"], soz, kutu.w - 60)
        boy = 20 + len(satirlar) * 20 + 6
        if boy > kalan:
            break
        kalan -= boy
        bloklar.append((zaman_yazisi, ad, satirlar))
    y = kutu.y + 52
    if not bloklar:
        metin(ekran, yazilar["normal"], "Henüz kimse konuşmadı. Konuşma için oyunu --model ile aç.",
              (kutu.x + 20, y), SOLUK)
    for zaman_yazisi, ad, satirlar in reversed(bloklar):
        metin(ekran, yazilar["kucuk"], f"{ad}  ·  {zaman_yazisi}", (kutu.x + 20, y), BASLIK)
        y += 20
        for satir in satirlar:
            metin(ekran, yazilar["normal"], satir, (kutu.x + 36, y))
            y += 20
        y += 6


def guven_rengi(puan):
    return IYI if puan >= 3 else KOTU if puan <= -3 else YAZI


def guven_tablosu_ciz(ekran, yazilar, koy):
    """Satırdaki kişinin sütundakine güveni."""
    hucre_en, hucre_boy = 104, 40
    adet = len(koy.koyluler)
    kutu = pygame.Rect(0, 0, 40 + (adet + 1) * hucre_en, 110 + adet * hucre_boy)
    kutu.center = (HARITA_EN // 2, HARITA_BOY // 2)
    ortu = pygame.Surface(kutu.size, pygame.SRCALPHA)
    pygame.draw.rect(ortu, (30, 22, 34, 238), ortu.get_rect(), border_radius=12)
    ekran.blit(ortu, kutu)
    metin(ekran, yazilar["baslik"], "Kim kime ne kadar güveniyor?  (-10 ile +10)", (kutu.x + 20, kutu.y + 12), BASLIK)
    metin(ekran, yazilar["kucuk"], "Satırdaki kişinin sütundakine güveni. -4 ve altı: onun grubuna girmez. Kapat: I",
          (kutu.x + 20, kutu.y + 42), SOLUK)
    ust, sol = kutu.y + 72, kutu.x + 20
    for i, k in enumerate(koy.koyluler):
        metin(ekran, yazilar["normal"], k.ad, (sol + (i + 1) * hucre_en + 24, ust))
        metin(ekran, yazilar["normal"], k.ad, (sol + 4, ust + 28 + i * hucre_boy + 8))
        for j, diger in enumerate(koy.koyluler):
            alan = pygame.Rect(sol + (j + 1) * hucre_en + 2, ust + 28 + i * hucre_boy, hucre_en - 4, hucre_boy - 4)
            puan = k.guven.get(diger.ad, 0)
            if diger is k:
                renk = (40, 32, 44)
            else:  # renk puana göre yeşile ya da kırmızıya kayar
                hedef, oran = (IYI if puan > 0 else KOTU), abs(puan) / 10
                renk = tuple(int(a + (b - a) * oran * 0.75) for a, b in zip(KART_RENGI, hedef))
            pygame.draw.rect(ekran, renk, alan, border_radius=6)
            if diger is not k:
                yuzey = yazilar["normal"].render(f"{puan:+d}" if puan else "0", True, YAZI)
                ekran.blit(yuzey, yuzey.get_rect(center=alan.center))


def alt_seridi_ciz(ekran, yazilar, hiz, duraklatildi, model_yazisi=""):
    pygame.draw.rect(ekran, PANEL_RENGI, (0, HARITA_BOY, HARITA_EN, ALT_SERIT))
    durum = "DURAKLATILDI" if duraklatildi else f"Hız {hiz}x"
    metin(ekran, yazilar["normal"], durum, (12, HARITA_BOY + 10), BASLIK)
    metin(ekran, yazilar["kucuk"],
          "Boşluk  ↑↓: hız  V: mağara  L: konuşmalar  I: güven  G: görev  T: güçlü canavar"
          "  B: ganimet  Y: yemek  K: bozulsun  E: adlar  ESC: çık",
          (140, HARITA_BOY + 11), SOLUK, HARITA_EN - 460)
    metin(ekran, yazilar["normal"], model_yazisi, (HARITA_EN - 300, HARITA_BOY + 10), BASLIK, 290)


def main():
    numara = next((int(a) for a in sys.argv[1:] if a.isdigit()), None)
    model_acik = "--model" in sys.argv[1:]
    pygame.init()
    ekran = pygame.display.set_mode(EKRAN_BOYUTU)
    pygame.display.set_caption("Ajan Dünyası: Köy")
    yazilar = yazi_tipleri()
    al = karolari_yukle()
    zemin, nesneler, _ = harita.haritayi_kur()
    arka_plan = arka_plan_ciz(al, zemin, nesneler)
    savas_ekrani = SavasEkrani(al, HARITA_EN, HARITA_BOY)
    model = koy_model.ModelKarar() if model_acik else None
    koy = hayat.Koy(numara, karar=model)
    motor = None
    if model:
        motor = koy_motor.Motor(koy)
        model.koy, model.bekle = koy, motor.bekle

    def yap(is_):
        """Oyunu değiştiren tuşlar; modelliyken oyunun sırası gelince çalışır."""
        motor.komut(is_) if motor else is_()

    KAYIT_KLASORU.mkdir(parents=True, exist_ok=True)
    kayit = KAYIT_KLASORU / f"koy-{datetime.now():%Y-%m-%d-%H%M%S}.log"
    yazilan = yazilan_gerekce = 0
    balonlar, okunan_soz = {}, 0  # ad -> (söz, biteceği gerçek saniye)
    gercek, dusunme = 0.0, 0.0
    konusma_acik = False

    saat = pygame.time.Clock()
    calisiyor, duraklatildi, etiketler_acik, zaman = True, False, True, 0.0
    secili, hiz_sirasi = None, 0
    gosterilen = None  # mağara ekranında izlenen savaş
    tablo_acik = False
    magara_acik, sonuc_kalan, onceki_hiz = False, 0.0, None
    while calisiyor:
        sure = min(saat.tick(60) / 1000, 0.1)  # pencere sürüklenince oyun sıçramasın
        gercek += sure
        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                calisiyor = False
            elif olay.type == pygame.KEYDOWN:
                if olay.key == pygame.K_ESCAPE:
                    calisiyor = False
                elif olay.key == pygame.K_SPACE:
                    duraklatildi = not duraklatildi
                elif olay.key == pygame.K_e:
                    etiketler_acik = not etiketler_acik
                elif olay.key in (pygame.K_UP, pygame.K_DOWN):
                    yon = 1 if olay.key == pygame.K_UP else -1
                    hiz_sirasi = max(0, min(len(HIZLAR) - 1, hiz_sirasi + yon))
                    onceki_hiz = None  # hızı sen seçtin; savaş sonrası geri alınmaz
                elif olay.key == pygame.K_v and gosterilen is not None:
                    magara_acik = not magara_acik
                elif olay.key == pygame.K_g:
                    yap(koy.gorevler.hemen_ilan)
                elif olay.key == pygame.K_i:
                    tablo_acik, konusma_acik = not tablo_acik, False
                elif olay.key == pygame.K_l:
                    konusma_acik, tablo_acik = not konusma_acik, False
                elif olay.key == pygame.K_b:
                    yap(koy.gorevler.ganimet_ekle)
                elif olay.key == pygame.K_t:
                    yap(koy.gorevler.guclu_canavar_gonder)
                elif olay.key == pygame.K_y:
                    yap(koy.yemek_gonder)
                elif olay.key == pygame.K_k:
                    yap(koy.kileri_bosalt)
                elif pygame.K_1 <= olay.key < pygame.K_1 + len(koy.koyluler):
                    tiklanan = koy.koyluler[olay.key - pygame.K_1]
                    secili = None if secili is tiklanan else tiklanan
            elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
                tiklanan = tiklanan_koylu(koy, olay.pos, haritada=not magara_acik)
                if tiklanan is not None or not magara_acik:
                    secili = None if tiklanan is secili else tiklanan
        if not duraklatildi:
            zaman += sure
            adim = sure * HIZLAR[hiz_sirasi] / SAAT_SANIYE
            motor.ilerlet(adim) if motor else koy.ilerlet(adim)
        elif motor and motor.dusunen is None:
            motor.ilerlet(0)  # duraklatılmışken basılan tuşlar da işlesin
        dusunme = dusunme + sure if motor and motor.dusunen else 0.0

        for _, ad, soz in koy.sozler[okunan_soz:]:
            balonlar[ad] = (soz, gercek + BALON_SANIYE)
        okunan_soz = len(koy.sozler)
        if motor and motor.dusunen:  # beklerken balonlar kaybolmasın
            balonlar = {ad: (s, max(bitis, gercek + 3)) for ad, (s, bitis) in balonlar.items()}
        balonlar = {ad: b for ad, b in balonlar.items() if b[1] > gercek}

        savas = koy.gorevler.savas
        if savas is not None and savas is not gosterilen:  # savaş başladı: 1x ve mağara görünümü
            gosterilen, magara_acik, sonuc_kalan = savas, True, SONUC_SANIYE
            onceki_hiz, hiz_sirasi = hiz_sirasi, 0
        elif savas is None and gosterilen is not None and not duraklatildi:
            sonuc_kalan -= sure
            if sonuc_kalan <= 0:
                gosterilen, magara_acik = None, False
                if onceki_hiz is not None:
                    hiz_sirasi, onceki_hiz = onceki_hiz, None

        if len(koy.olaylar) > yazilan:
            with open(kayit, "a", encoding="utf-8") as f:
                f.writelines(satir + "\n" for satir in koy.olaylar[yazilan:])
            yazilan = len(koy.olaylar)
        if model and len(model.gerekceler) > yazilan_gerekce:
            with open(kayit, "a", encoding="utf-8") as f:
                f.writelines(satir + "\n" for satir in model.gerekceler[yazilan_gerekce:])
            yazilan_gerekce = len(model.gerekceler)

        if magara_acik and gosterilen is not None:
            savas_ekrani.ciz(ekran, yazilar, gosterilen)
        else:
            haritayi_ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili)
            if gosterilen is not None:
                etiket(ekran, yazilar["baslik"], "Mağarada savaş var: V ile izle",
                       HARITA_EN // 2, 8, KOTU)
        if not (magara_acik and gosterilen is not None):
            balonlari_ciz(ekran, yazilar, koy, balonlar)
        if tablo_acik:
            guven_tablosu_ciz(ekran, yazilar, koy)
        if konusma_acik:
            konusmalari_ciz(ekran, yazilar, koy)
        if motor and motor.dusunen:
            etiket(ekran, yazilar["baslik"], f"{motor.dusunen} düşünüyor... {int(dusunme)} sn",
                   HARITA_EN // 2, 48, BASLIK)
        model_yazisi = f"YEREL MODEL · çağrı {model.cagri}" if model else "KURAL MODU (konuşma yok)"
        alt_seridi_ciz(ekran, yazilar, HIZLAR[hiz_sirasi], duraklatildi, model_yazisi)
        paneli_ciz(ekran, yazilar, koy, secili)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
