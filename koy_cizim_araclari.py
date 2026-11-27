"""Köy ve savaş ekranlarının ortak renkleri ve küçük çizim araçları."""

import pygame

KARE = 48  # 16 piksellik karo 3 kat büyütülür

YAZI, SOLUK, BASLIK = (232, 228, 220), (170, 160, 170), (250, 226, 160)
IYI, ORTA, KOTU = (120, 196, 96), (232, 188, 70), (220, 90, 76)
PANEL_RENGI, KART_RENGI = (38, 30, 40), (56, 46, 60)


def ruh_rengi(deger):
    return IYI if deger >= 55 else ORTA if deger >= 30 else KOTU


def cubuk(ekran, x, y, en, deger, renk, boy=6):
    """deger 0-100."""
    pygame.draw.rect(ekran, (20, 14, 22), (x - 1, y - 1, en + 2, boy + 2))
    pygame.draw.rect(ekran, renk, (x, y, int(en * max(0, min(100, deger)) / 100), boy))


def metin(ekran, yazi, icerik, nokta, renk=YAZI, en=None):
    """Yazıyı çizer; en verilirse sığmayan kısmı '…' ile keser."""
    if en is not None and yazi.size(icerik)[0] > en:
        while icerik and yazi.size(icerik + "…")[0] > en:
            icerik = icerik[:-1]
        icerik += "…"
    ekran.blit(yazi.render(icerik, True, renk), nokta)


def etiket(ekran, yazi, icerik, orta_x, ust_y, renk=(255, 255, 255), sinir=None):
    """Koyu zeminli küçük yazı; sinir verilirse dışına taşmaz."""
    yuzey = yazi.render(icerik, True, renk)
    kutu = yuzey.get_rect(midtop=(orta_x, ust_y)).inflate(10, 2)
    if sinir is not None:
        kutu.clamp_ip(sinir)
    zemin = pygame.Surface(kutu.size, pygame.SRCALPHA)
    pygame.draw.rect(zemin, (30, 22, 30, 190), zemin.get_rect(), border_radius=5)
    ekran.blit(zemin, kutu)
    ekran.blit(yuzey, yuzey.get_rect(center=kutu.center))


def sar(yazi, icerik, en):
    """Uzun yazıyı satırlara böler."""
    satirlar, satir = [], ""
    for kelime in icerik.split():
        aday = f"{satir} {kelime}".strip()
        if yazi.size(aday)[0] > en and satir:
            satirlar.append(satir)
            satir = kelime
        else:
            satir = aday
    return satirlar + [satir]
