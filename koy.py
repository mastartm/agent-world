"""Köy: pencere ve çizim. Kurallar koy_hayat.py içinde.

    python koy.py         rastgele oyun
    python koy.py 12      12 numaralı oyun (aynı numara + aynı tuşlar yaklaşık aynı oyun)

Tıkla ya da 1-3: karakter | Boşluk: duraklat | Yukarı/aşağı: hız
Y: kilere yemek | K: kiler bozulsun | E: yer adları | ESC: çık
"""

import math
import sys
from datetime import datetime
from pathlib import Path

import pygame

import koy_harita as harita
import koy_hayat as hayat

VARLIKLAR = Path(__file__).parent / "varliklar"
KAYIT_KLASORU = Path(__file__).parent / "kayitlar"
PAKETLER = {"T": "tiny-town", "D": "tiny-dungeon"}
KARE = 48  # 16 piksellik karo 3 kat büyütülür
HARITA_EN, HARITA_BOY = harita.GENISLIK * KARE, harita.YUKSEKLIK * KARE
PANEL_EN, ALT_SERIT = 330, 40
EKRAN_BOYUTU = (HARITA_EN + PANEL_EN, HARITA_BOY + ALT_SERIT)
SAAT_SANIYE = 8.0  # 1x hızda bir oyun saati kaç gerçek saniye
HIZLAR = (1, 2, 4, 8, 16)

YAZI, SOLUK, BASLIK = (232, 228, 220), (170, 160, 170), (250, 226, 160)
IYI, ORTA, KOTU = (120, 196, 96), (232, 188, 70), (220, 90, 76)
PANEL_RENGI, KART_RENGI = (38, 30, 40), (56, 46, 60)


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


def ruh_rengi(ruh):
    return IYI if ruh >= 55 else ORTA if ruh >= hayat.KEYIFSIZ else KOTU


def cubuk(ekran, x, y, en, deger, renk, boy=6):
    pygame.draw.rect(ekran, (20, 14, 22), (x - 1, y - 1, en + 2, boy + 2))
    pygame.draw.rect(ekran, renk, (x, y, int(en * deger / 100), boy))


def metin(ekran, yazi, icerik, nokta, renk=YAZI, en=None):
    """Yazıyı çizer; en verilirse sığmayan kısmı '…' ile keser."""
    if en is not None and yazi.size(icerik)[0] > en:
        while icerik and yazi.size(icerik + "…")[0] > en:
            icerik = icerik[:-1]
        icerik += "…"
    ekran.blit(yazi.render(icerik, True, renk), nokta)


def etiket(ekran, yazi, icerik, orta_x, ust_y, renk=(255, 255, 255)):
    """Koyu zeminli küçük yazı; haritanın dışına taşmaz."""
    yuzey = yazi.render(icerik, True, renk)
    kutu = yuzey.get_rect(midtop=(orta_x, ust_y)).inflate(10, 2)
    kutu.clamp_ip(pygame.Rect(0, 0, HARITA_EN, HARITA_BOY))
    zemin = pygame.Surface(kutu.size, pygame.SRCALPHA)
    pygame.draw.rect(zemin, (30, 22, 30, 190), zemin.get_rect(), border_radius=5)
    ekran.blit(zemin, kutu)
    ekran.blit(yuzey, yuzey.get_rect(center=kutu.center))


def kart_alani(sira):
    return pygame.Rect(HARITA_EN + 10, 66 + sira * 64, PANEL_EN - 20, 58)


def tiklanan_koylu(koy, nokta):
    for k in koy.koyluler:
        if kart_alani(k.sira).collidepoint(nokta):
            return k
    for k in sorted(koy.koyluler, key=lambda k: -konum(k)[1]):
        x, y = konum(k)
        if pygame.Rect(x, y - 24, KARE, KARE + 24).collidepoint(nokta):
            return k
    return None


def haritayi_ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili):
    ekran.blit(arka_plan, (0, 0))
    siradakiler = sorted(koy.koyluler, key=lambda k: konum(k)[1])  # aşağıdaki öndedir
    for k in siradakiler:
        x, y = konum(k)
        evde_uyuyor = k.uyuyor and k.yer == k.ev
        if evde_uyuyor:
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
        zipla = abs(math.sin(zaman * 10)) * 5 if k.yol else 0
        ekran.blit(resim, (x, y - zipla))

    koyuluk = karanlik(koy.saat)
    if koyuluk:
        gece = pygame.Surface((HARITA_EN, HARITA_BOY), pygame.SRCALPHA)
        gece.fill((14, 18, 60, koyuluk))
        ekran.blit(gece, (0, 0))

    if etiketler_acik:
        for ad, (x, y) in harita.ETIKETLER.items():
            etiket(ekran, yazilar["kucuk"], ad, int(x * KARE), int(y * KARE) + 2, BASLIK)
    for k in siradakiler:
        x, y = konum(k)
        orta = int(x) + KARE // 2
        if k.uyuyor and k.yer == k.ev:
            etiket(ekran, yazilar["normal"], f"{k.ad}  z z", orta, int(y) - 22, (190, 210, 255))
            continue
        etiket(ekran, yazilar["normal"], k.ad + ("  z z" if k.uyuyor else ""), orta, int(y) - 26)
        cubuk(ekran, orta - 18, int(y) - 5, 36, k.ruh_hali(), ruh_rengi(k.ruh_hali()), 4)


def paneli_ciz(ekran, yazilar, koy, secili):
    sol = HARITA_EN
    pygame.draw.rect(ekran, PANEL_RENGI, (sol, 0, PANEL_EN, EKRAN_BOYUTU[1]))
    metin(ekran, yazilar["baslik"], koy.saat_yazisi(), (sol + 12, 8), BASLIK)
    metin(ekran, yazilar["normal"], f"Handaki yemek: {koy.kiler} porsiyon", (sol + 12, 36),
          YAZI if koy.kiler else KOTU)

    for k in koy.koyluler:
        kutu = kart_alani(k.sira)
        pygame.draw.rect(ekran, KART_RENGI, kutu, border_radius=7)
        if k is secili:
            pygame.draw.rect(ekran, BASLIK, kutu, 2, border_radius=7)
        metin(ekran, yazilar["normal"], f"{k.ad} · {k.sinif}", (kutu.x + 10, kutu.y + 5))
        metin(ekran, yazilar["kucuk"], k.durum, (kutu.x + 10, kutu.y + 24), SOLUK, kutu.w - 20)
        cubuk(ekran, kutu.x + 10, kutu.y + 46, kutu.w - 60, k.ruh_hali(), ruh_rengi(k.ruh_hali()))
        metin(ekran, yazilar["kucuk"], str(k.ruh_hali()), (kutu.right - 38, kutu.y + 39))

    y = 266
    if secili is None:
        metin(ekran, yazilar["kucuk"], "Ayrıntı için bir karaktere tıkla (1, 2, 3).", (sol + 12, y), SOLUK)
        y += 28
    else:
        for ad, deger, renk in (
            ("Tokluk", 100 - secili.aclik, ruh_rengi(100 - secili.aclik)),
            ("Enerji", secili.enerji, ruh_rengi(secili.enerji)),
            ("Ruh hali", secili.ruh_hali(), ruh_rengi(secili.ruh_hali())),
        ):
            metin(ekran, yazilar["kucuk"], ad, (sol + 12, y))
            cubuk(ekran, sol + 90, y + 6, PANEL_EN - 150, deger, renk, 8)
            metin(ekran, yazilar["kucuk"], str(int(deger)), (sol + PANEL_EN - 44, y))
            y += 21
        y += 6
        metin(ekran, yazilar["normal"], f"Özellik: {secili.ozellik[0]}", (sol + 12, y))
        y += 21
        for satir in sar(yazilar["kucuk"], secili.ozellik[1], PANEL_EN - 24):
            metin(ekran, yazilar["kucuk"], satir, (sol + 12, y), SOLUK)
            y += 18
        y += 8
        metin(ekran, yazilar["normal"], "Neden böyle hissediyor?", (sol + 12, y))
        y += 22
        dusunceler = sorted(secili.tum_dusunceler(), key=lambda d: d[1])
        if not dusunceler:
            metin(ekran, yazilar["kucuk"], "Aklında özel bir şey yok.", (sol + 12, y), SOLUK)
            y += 18
        for yazisi, etki in dusunceler:
            metin(ekran, yazilar["kucuk"], f"{etki:+d}", (sol + 12, y), IYI if etki > 0 else KOTU)
            metin(ekran, yazilar["kucuk"], yazisi, (sol + 48, y), YAZI, PANEL_EN - 58)
            y += 18

    y += 12
    metin(ekran, yazilar["normal"], "Köyde olanlar", (sol + 12, y))
    y += 22
    sigan = max(0, (EKRAN_BOYUTU[1] - y - 6) // 18)
    for satir in koy.olaylar[-sigan:] if sigan else []:
        gun_saat, _, olan = satir.partition("  ")
        metin(ekran, yazilar["kucuk"], f"{gun_saat.split()[-1]}  {olan}", (sol + 12, y), SOLUK, PANEL_EN - 20)
        y += 18


def sar(yazi, icerik, en):
    satirlar, satir = [], ""
    for kelime in icerik.split():
        aday = f"{satir} {kelime}".strip()
        if yazi.size(aday)[0] > en and satir:
            satirlar.append(satir)
            satir = kelime
        else:
            satir = aday
    return satirlar + [satir]


def ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili, hiz, duraklatildi):
    haritayi_ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili)
    pygame.draw.rect(ekran, PANEL_RENGI, (0, HARITA_BOY, HARITA_EN, ALT_SERIT))
    durum = "DURAKLATILDI" if duraklatildi else f"Hız {hiz}x"
    metin(ekran, yazilar["normal"], durum, (12, HARITA_BOY + 10), BASLIK)
    metin(ekran, yazilar["kucuk"],
          "Boşluk: duraklat   Yukarı/aşağı: hız   Y: kilere yemek   K: yemek bozulsun   E: yer adları   ESC: çık",
          (150, HARITA_BOY + 11), SOLUK)
    paneli_ciz(ekran, yazilar, koy, secili)


def main():
    numara = next((int(a) for a in sys.argv[1:] if a.isdigit()), None)
    pygame.init()
    ekran = pygame.display.set_mode(EKRAN_BOYUTU)
    pygame.display.set_caption("Ajan Dünyası: Köy")
    yazilar = yazi_tipleri()
    al = karolari_yukle()
    zemin, nesneler, _ = harita.haritayi_kur()
    arka_plan = arka_plan_ciz(al, zemin, nesneler)
    koy = hayat.Koy(numara)

    KAYIT_KLASORU.mkdir(parents=True, exist_ok=True)
    kayit = KAYIT_KLASORU / f"koy-{datetime.now():%Y-%m-%d-%H%M%S}.log"
    yazilan = 0

    saat = pygame.time.Clock()
    calisiyor, duraklatildi, etiketler_acik, zaman = True, False, True, 0.0
    secili, hiz_sirasi = None, 0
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
                elif olay.key == pygame.K_UP:
                    hiz_sirasi = min(len(HIZLAR) - 1, hiz_sirasi + 1)
                elif olay.key == pygame.K_DOWN:
                    hiz_sirasi = max(0, hiz_sirasi - 1)
                elif olay.key == pygame.K_y:
                    koy.yemek_gonder()
                elif olay.key == pygame.K_k:
                    koy.kileri_bosalt()
                elif olay.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    tiklanan = koy.koyluler[olay.key - pygame.K_1]
                    secili = None if secili is tiklanan else tiklanan
            elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
                tiklanan = tiklanan_koylu(koy, olay.pos)
                secili = None if tiklanan is secili else tiklanan
        if not duraklatildi:
            zaman += sure
            koy.ilerlet(sure * HIZLAR[hiz_sirasi] / SAAT_SANIYE)
        if len(koy.olaylar) > yazilan:
            with open(kayit, "a", encoding="utf-8") as f:
                f.writelines(satir + "\n" for satir in koy.olaylar[yazilan:])
            yazilan = len(koy.olaylar)
        ciz(ekran, yazilar, al, arka_plan, koy, zaman, etiketler_acik, secili,
            HIZLAR[hiz_sirasi], duraklatildi)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
