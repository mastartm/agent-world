"""Köy: pencere ve çizim. Kurallar koy_hayat.py, koy_gorev.py ve koy_savas.py içinde.

    python koy.py         rastgele oyun
    python koy.py 12      12 numaralı oyun (aynı numara + aynı tuşlar yaklaşık aynı oyun)

Tıkla ya da 1-6: karakter | Boşluk: duraklat | Yukarı/aşağı: hız | V: mağara/köy görünümü
G: görev ilan et | T: güçlü canavar | Y: kilere yemek | K: yemek bozulsun | E: yer adları | ESC: çık
"""

import math
import sys
from datetime import datetime
from pathlib import Path

import pygame

import koy_harita as harita
import koy_hayat as hayat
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
SONUC_SANIYE = 7.0  # savaş bitince mağara görünümü kaç saniye daha kalır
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
        metin(ekran, yazilar["kucuk"], k.durum, (kutu.x + 10, kutu.y + 22), SOLUK, 190)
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
        y += 4
        metin(ekran, yazilar["normal"], f"Özellik: {secili.ozellik[0]}", (sol + 12, y))
        y += 20
        for satir in sar(yazilar["kucuk"], secili.ozellik[1], PANEL_EN - 24):
            metin(ekran, yazilar["kucuk"], satir, (sol + 12, y), SOLUK)
            y += 17
        y += 5
        metin(ekran, yazilar["normal"], "Neden böyle hissediyor?", (sol + 12, y))
        y += 21
        dusunceler = sorted(secili.tum_dusunceler(), key=lambda d: d[1])
        if not dusunceler:
            metin(ekran, yazilar["kucuk"], "Aklında özel bir şey yok.", (sol + 12, y), SOLUK)
            y += 17
        for yazisi, etki in dusunceler[:9]:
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


def alt_seridi_ciz(ekran, yazilar, hiz, duraklatildi):
    pygame.draw.rect(ekran, PANEL_RENGI, (0, HARITA_BOY, HARITA_EN, ALT_SERIT))
    durum = "DURAKLATILDI" if duraklatildi else f"Hız {hiz}x"
    metin(ekran, yazilar["normal"], durum, (12, HARITA_BOY + 10), BASLIK)
    metin(ekran, yazilar["kucuk"],
          "Boşluk: duraklat   Yukarı/aşağı: hız   V: mağara/köy   G: görev ilan et   T: güçlü canavar"
          "   Y: yemek gönder   K: yemek bozulsun   E: yer adları   ESC: çık",
          (150, HARITA_BOY + 11), SOLUK)


def main():
    numara = next((int(a) for a in sys.argv[1:] if a.isdigit()), None)
    pygame.init()
    ekran = pygame.display.set_mode(EKRAN_BOYUTU)
    pygame.display.set_caption("Ajan Dünyası: Köy")
    yazilar = yazi_tipleri()
    al = karolari_yukle()
    zemin, nesneler, _ = harita.haritayi_kur()
    arka_plan = arka_plan_ciz(al, zemin, nesneler)
    savas_ekrani = SavasEkrani(al, HARITA_EN, HARITA_BOY)
    koy = hayat.Koy(numara)

    KAYIT_KLASORU.mkdir(parents=True, exist_ok=True)
    kayit = KAYIT_KLASORU / f"koy-{datetime.now():%Y-%m-%d-%H%M%S}.log"
    yazilan = 0

    saat = pygame.time.Clock()
    calisiyor, duraklatildi, etiketler_acik, zaman = True, False, True, 0.0
    secili, hiz_sirasi = None, 0
    gosterilen = None  # mağara ekranında izlenen savaş
    magara_acik, sonuc_kalan, onceki_hiz = False, 0.0, None
    while calisiyor:
        sure = min(saat.tick(60) / 1000, 0.1)  # pencere sürüklenince oyun sıçramasın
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
                    koy.gorevler.hemen_ilan()
                elif olay.key == pygame.K_t:
                    koy.gorevler.guclu_canavar_gonder()
                elif olay.key == pygame.K_y:
                    koy.yemek_gonder()
                elif olay.key == pygame.K_k:
                    koy.kileri_bosalt()
                elif pygame.K_1 <= olay.key < pygame.K_1 + len(koy.koyluler):
                    tiklanan = koy.koyluler[olay.key - pygame.K_1]
                    secili = None if secili is tiklanan else tiklanan
            elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
                tiklanan = tiklanan_koylu(koy, olay.pos, haritada=not magara_acik)
                if tiklanan is not None or not magara_acik:
                    secili = None if tiklanan is secili else tiklanan
        if not duraklatildi:
            zaman += sure
            koy.ilerlet(sure * HIZLAR[hiz_sirasi] / SAAT_SANIYE)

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

        if magara_acik and gosterilen is not None:
            savas_ekrani.ciz(ekran, yazilar, gosterilen)
        else:
            haritayi_ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili)
            if gosterilen is not None:
                etiket(ekran, yazilar["baslik"], "Mağarada savaş var: V ile izle",
                       HARITA_EN // 2, 8, KOTU)
        alt_seridi_ciz(ekran, yazilar, HIZLAR[hiz_sirasi], duraklatildi)
        paneli_ciz(ekran, yazilar, koy, secili)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
