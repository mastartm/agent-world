"""K1 görüntü denemesi: köy haritası ve içinde dolaşan 3 karakter.

    python koy.py

Henüz açlık, görev, konuşma ya da yapay zekâ yok; yalnızca görünüş.
Boşluk: duraklat | E: yer adlarını aç/kapat | ESC: çık
"""

import math
import random
from pathlib import Path

import pygame

import koy_harita as harita

VARLIKLAR = Path(__file__).parent / "varliklar"
PAKETLER = {"T": "tiny-town", "D": "tiny-dungeon"}
KARE = 48  # 16 piksellik karo 3 kat büyütülür
ALT_SERIT = 40
EKRAN_BOYUTU = (harita.GENISLIK * KARE, harita.YUKSEKLIK * KARE + ALT_SERIT)
HIZ = 1.6  # kare / saniye


class Karakter:
    def __init__(self, ad, sinif, karo, ev):
        self.ad, self.sinif, self.karo = ad, sinif, karo
        self.kare = harita.YERLER[ev]  # yürürken bulunduğu son tam kare
        self.hedef = None  # gidilen yerin adı
        self.yol = []
        self.adim = 0.0  # self.kare ile yol[0] arası, 0-1
        self.bekleme = random.uniform(0.5, 2.5)
        self.yer = ev
        self.sola_bakiyor = False

    def ilerle(self, sure, kapali):
        if not self.yol:
            self.bekleme -= sure
            if self.bekleme <= 0:
                self.hedef = random.choice([y for y in harita.YERLER if y != self.yer])
                self.yol = harita.yol_bul(self.kare, harita.YERLER[self.hedef], kapali)
            return
        self.adim += sure * HIZ
        while self.adim >= 1 and self.yol:
            self.adim -= 1
            self.kare = self.yol.pop(0)
        if self.yol:
            if self.yol[0][0] != self.kare[0]:
                self.sola_bakiyor = self.yol[0][0] < self.kare[0]
        else:
            self.adim, self.yer, self.hedef = 0.0, self.hedef, None
            self.bekleme = random.uniform(2.0, 5.0)

    def konum(self):
        """Ekrandaki sol üst köşe (piksel); yürürken iki kare arasında."""
        x, y = self.kare
        if self.yol:
            nx, ny = self.yol[0]
            x += (nx - x) * self.adim
            y += (ny - y) * self.adim
        return x * KARE, y * KARE


def karakterleri_olustur():
    return [
        Karakter("Ali", "Savaşçı", 96, "Savaşçının evi"),
        Karakter("Ayşe", "Şifacı", 99, "Şifacının evi"),
        Karakter("Can", "Avcı", 112, "Avcının kulübesi"),
    ]


def karolari_yukle():
    depo = {}

    def al(paket, no):
        if (paket, no) not in depo:
            dosya = VARLIKLAR / PAKETLER[paket] / "Tiles" / f"tile_{no:04d}.png"
            resim = pygame.image.load(str(dosya)).convert_alpha()
            depo[paket, no] = pygame.transform.scale(resim, (KARE, KARE))
        return depo[paket, no]

    return al


def arka_plan_ciz(al, zemin, nesneler):
    """Hiç değişmeyen kısım bir kez çizilir."""
    resim = pygame.Surface((harita.GENISLIK * KARE, harita.YUKSEKLIK * KARE))
    for katman in (zemin, nesneler):
        for (x, y), (paket, no) in katman.items():
            resim.blit(al(paket, no), (x * KARE, y * KARE))
    return resim


def etiket(ekran, yazi, metin, orta_x, ust_y, renk=(255, 255, 255)):
    """Koyu zeminli küçük yazı; ekranın dışına taşmaz."""
    yuzey = yazi.render(metin, True, renk)
    kutu = yuzey.get_rect(midtop=(orta_x, ust_y)).inflate(10, 2)
    kutu.clamp_ip(ekran.get_rect())
    zemin = pygame.Surface(kutu.size, pygame.SRCALPHA)
    pygame.draw.rect(zemin, (30, 22, 30, 185), zemin.get_rect(), border_radius=5)
    ekran.blit(zemin, kutu)
    ekran.blit(yuzey, yuzey.get_rect(center=kutu.center))


def ciz(ekran, yazilar, al, arka_plan, karakterler, zaman, etiketler_acik, duraklatildi):
    kucuk, normal = yazilar
    ekran.blit(arka_plan, (0, 0))
    if etiketler_acik:
        for ad, (x, y) in harita.ETIKETLER.items():
            etiket(ekran, kucuk, ad, int(x * KARE), int(y * KARE) + 2, (250, 226, 160))

    # aşağıdaki karakter öndedir
    for k in sorted(karakterler, key=lambda k: k.konum()[1]):
        x, y = k.konum()
        zipla = abs(math.sin(zaman * 10)) * 5 if k.yol else 0
        golge = pygame.Surface((KARE, KARE), pygame.SRCALPHA)
        pygame.draw.ellipse(golge, (0, 0, 0, 70), (10, KARE - 13, KARE - 20, 10))
        ekran.blit(golge, (x, y))
        resim = al("D", k.karo)
        if k.sola_bakiyor:
            resim = pygame.transform.flip(resim, True, False)
        ekran.blit(resim, (x, y - zipla))
    for k in karakterler:
        x, y = k.konum()
        etiket(ekran, normal, k.ad, int(x) + KARE // 2, int(y) - 18)

    alt = harita.YUKSEKLIK * KARE
    pygame.draw.rect(ekran, (38, 30, 40), (0, alt, EKRAN_BOYUTU[0], ALT_SERIT))
    durum = "   |   ".join(
        f"{k.ad} ({k.sinif}): " + (f"→ {k.hedef}" if k.hedef else k.yer) for k in karakterler
    )
    ekran.blit(normal.render(durum, True, (232, 228, 220)), (12, alt + 10))
    ipucu = "DURAKLATILDI" if duraklatildi else "Boşluk: duraklat   E: adlar   ESC: çık"
    yuzey = kucuk.render(ipucu, True, (170, 160, 170))
    ekran.blit(yuzey, yuzey.get_rect(topright=(EKRAN_BOYUTU[0] - 12, alt + 12)))


def main():
    pygame.init()
    ekran = pygame.display.set_mode(EKRAN_BOYUTU)
    pygame.display.set_caption("Ajan Dünyası: Köy (görüntü denemesi)")
    yazilar = (
        pygame.font.SysFont("segoeui", 13, bold=True),
        pygame.font.SysFont("segoeui", 15, bold=True),
    )
    al = karolari_yukle()
    zemin, nesneler, kapali = harita.haritayi_kur()
    arka_plan = arka_plan_ciz(al, zemin, nesneler)
    karakterler = karakterleri_olustur()

    saat = pygame.time.Clock()
    calisiyor, duraklatildi, etiketler_acik, zaman = True, False, True, 0.0
    while calisiyor:
        sure = min(saat.tick(60) / 1000, 0.1)  # pencere sürüklenince karakter sıçramasın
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
        if not duraklatildi:
            zaman += sure
            for k in karakterler:
                k.ilerle(sure, kapali)
        ciz(ekran, yazilar, al, arka_plan, karakterler, zaman, etiketler_acik, duraklatildi)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
