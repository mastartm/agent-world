"""Savaşın mağara görünümü: yalnızca çizim. Haritanın yerine gösterilir."""

import random

import pygame

import koy_cizim_araclari as arac

KAHRAMAN_X, CANAVAR_X = 0.27, 0.70  # alanın genişliğine oranla
FIGUR = 96


def _zemin(al, en, boy):
    rasgele = random.Random(3)
    kare = arac.KARE
    resim = pygame.Surface((en, boy))
    for y in range(boy // kare + 1):
        for x in range(en // kare + 1):
            if y < 2 or x in (0, en // kare - 1) or y >= boy // kare - 4:
                no = 40
            else:
                no = rasgele.choices((48, 49, 42), weights=(80, 17, 3))[0]
            resim.blit(al("D", no), (x * kare, y * kare))
    ortu = pygame.Surface((en, boy), pygame.SRCALPHA)
    ortu.fill((10, 6, 20, 110))
    resim.blit(ortu, (0, 0))
    return resim


class SavasEkrani:
    def __init__(self, al, en, boy):
        self.al, self.en, self.boy = al, en, boy
        self.zemin = _zemin(al, en, boy)

    def _figur(self, ekran, yazilar, savas, s, x, y, sola):
        ayakta = s.ayakta
        if savas.yapan == s.ad and not savas.sonuc:
            x += -26 if sola else 26  # hamle yapan bir adım öne
            pygame.draw.ellipse(ekran, arac.BASLIK, (x - 6, y + FIGUR - 20, FIGUR + 12, 26), 3)
        if savas.hedef == s.ad and not savas.sonuc:
            pygame.draw.ellipse(ekran, arac.KOTU, (x - 6, y + FIGUR - 20, FIGUR + 12, 26), 3)
        resim = pygame.transform.scale(self.al("D", s.karo), (FIGUR, FIGUR))
        if sola:
            resim = pygame.transform.flip(resim, True, False)
        if s.can <= 0:
            resim = pygame.transform.rotate(resim, 90)
        if not ayakta:
            resim.set_alpha(90)
        ekran.blit(resim, (x, y))
        orta = x + FIGUR // 2
        arac.etiket(ekran, yazilar["normal"], s.ad, orta, y - 20, sinir=ekran.get_rect())
        if getattr(s, "kacti", False):
            arac.etiket(ekran, yazilar["normal"], "KAÇTI", orta, y + FIGUR - 4, arac.ORTA, ekran.get_rect())
            return
        oran = 100 * s.can / s.azami
        arac.cubuk(ekran, x - 2, y + FIGUR + 6, FIGUR + 4, oran, arac.ruh_rengi(oran), 8)
        arac.metin(ekran, yazilar["kucuk"], f"{s.can}/{s.azami}", (orta - 18, y + FIGUR + 15))

    def ciz(self, ekran, yazilar, savas):
        ekran.blit(self.zemin, (0, 0))
        arac.etiket(ekran, yazilar["baslik"], f"Mağara: {savas.baslik}  (tur {savas.tur})",
                    self.en // 2, 18, arac.BASLIK)
        for liste, oran, sola in ((savas.kahramanlar, KAHRAMAN_X, False),
                                  (savas.canavarlar, CANAVAR_X, True)):
            sutunlar = [liste] if len(liste) <= 4 else [liste[:4], liste[4:]]
            for i, sutun in enumerate(sutunlar):
                x = int(self.en * oran) + (i * 190 if sola else 0)
                aralik = 150
                ust = 110 + (4 - len(sutun)) * aralik // 2
                for j, s in enumerate(sutun):
                    self._figur(ekran, yazilar, savas, s, x, ust + j * aralik, sola)

        kutu = pygame.Rect(self.en // 2 - 500, self.boy - 190, 1000, 182)
        pygame.draw.rect(ekran, arac.PANEL_RENGI, kutu, border_radius=10)
        son = savas.satirlar[-8:]  # kutuya sığan
        for i, satir in enumerate(son):
            renk = arac.YAZI if i == len(son) - 1 else arac.SOLUK
            arac.metin(ekran, yazilar["normal"], satir, (kutu.x + 18, kutu.y + 8 + i * 20), renk, kutu.w - 36)
        if savas.sonuc:
            yazisi, renk = {"zafer": ("ZAFER!", arac.IYI), "yenilgi": ("YENİLGİ", arac.KOTU),
                            "çekilme": ("GERİ ÇEKİLDİLER", arac.ORTA)}[savas.sonuc]
            arac.etiket(ekran, yazilar["dev"], yazisi, self.en // 2, self.boy // 2 - 80, renk)
