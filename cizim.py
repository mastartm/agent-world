"""Çizim: dünyayı ekrana basar. Dünyayı okur, asla değiştirmez."""

import pygame

import dunya

KARE = 40  # bir karenin piksel boyutu
HARITA_G = dunya.GENISLIK * KARE
PANEL_G = 420
KART_YK = 72  # paneldeki ajan kartının yüksekliği
EKRAN_BOYUTU = (HARITA_G + PANEL_G, dunya.YUKSEKLIK * KARE + 60)

ARKA_PLAN = (196, 190, 176)
IZGARA = (178, 172, 158)
DUVAR_RENGI = (62, 62, 68)
YAZI_RENGI = (50, 46, 40)
PANEL_RENGI = (34, 34, 40)
PANEL_YAZI = (232, 230, 224)
SOLUK = (150, 148, 142)
BEYAZ = (252, 250, 244)
SATIR_RENKLERI = {"soz": PANEL_YAZI, "olay": (150, 205, 140), "dunya": (236, 196, 100), "red": (225, 120, 110)}
ODA_RENKLERI = {
    "Yatakhane": (168, 188, 208),
    "Yemekhane": (214, 192, 150),
    "Koridor": (196, 190, 176),
    "Depo": (186, 168, 190),
    "Avlu": (164, 196, 142),
}


def yazi_tipleri():
    return {
        "buyuk": pygame.font.SysFont("segoeui", 20, bold=True),
        "kucuk": pygame.font.SysFont("segoeui", 15),
    }


def _kare_alani(x, y, g=1, yk=1):
    return pygame.Rect(x * KARE, y * KARE, g * KARE, yk * KARE)


def _satirlara_bol(metin, tip, genislik):
    satirlar, satir = [], ""
    for kelime in metin.split():
        deneme = f"{satir} {kelime}".strip()
        if satir and tip.size(deneme)[0] > genislik:
            satirlar.append(satir)
            satir = kelime
        else:
            satir = deneme
    return satirlar + [satir]


def _ajan_merkezi(oyun, sira):
    ajan = oyun.ajanlar[sira]
    kayma = (sira - (len(oyun.ajanlar) - 1) / 2) * 14  # aynı karedekiler ayrışsın
    mx, my = _kare_alani(ajan.x, ajan.y).center
    return (int(mx + kayma), my)


def tiklanan_ajan(oyun, nokta):
    """Haritada ya da paneldeki kartta tıklanan ajan; yoksa None."""
    x, y = nokta
    if x >= HARITA_G:
        sira = (y - 10) // KART_YK
        return oyun.ajanlar[sira] if 0 <= sira < len(oyun.ajanlar) else None
    # üstte çizilen (sondaki) önce yakalansın
    for sira in reversed(range(len(oyun.ajanlar))):
        mx, my = _ajan_merkezi(oyun, sira)
        if (x - mx) ** 2 + (y - my) ** 2 <= (KARE // 2) ** 2:
            return oyun.ajanlar[sira]
    return None


def _harita(ekran, yazi, oyun):
    ekran.fill(ARKA_PLAN, pygame.Rect(0, 0, HARITA_G, dunya.YUKSEKLIK * KARE))
    for ad, alan in dunya.ODALAR.items():
        ekran.fill(ODA_RENKLERI[ad], _kare_alani(*alan))
    for y in range(dunya.YUKSEKLIK):
        for x in range(dunya.GENISLIK):
            if dunya.gecilebilir(x, y):
                pygame.draw.rect(ekran, IZGARA, _kare_alani(x, y), 1)
            else:
                ekran.fill(DUVAR_RENGI, _kare_alani(x, y))
    for ad, alan in dunya.ODALAR.items():
        etiket = f"{ad}  (yemek: {oyun.yemek[ad]})" if oyun.yemek[ad] else ad
        resim = yazi["buyuk"].render(etiket, True, YAZI_RENGI)
        kutu = _kare_alani(*alan)
        ekran.blit(resim, (kutu.x + 8, kutu.y + 4))  # sol üst: ortadaki ajanlar örtmesin


def _ajanlar(ekran, yazi, oyun, secili):
    merkezler = {}
    for sira, ajan in enumerate(oyun.ajanlar):
        merkez = merkezler[ajan.ad] = _ajan_merkezi(oyun, sira)
        if ajan is secili:
            pygame.draw.circle(ekran, BEYAZ, merkez, KARE // 3 + 5, 3)
        pygame.draw.circle(ekran, SOLUK if ajan.bayildi else ajan.renk, merkez, KARE // 3)
        pygame.draw.circle(ekran, DUVAR_RENGI, merkez, KARE // 3, 2)
        harf = yazi["buyuk"].render("x" if ajan.bayildi else ajan.ad[0], True, BEYAZ)
        ekran.blit(harf, harf.get_rect(center=merkez))
    return merkezler


def _balonlar(ekran, yazi, oyun, merkezler, balonlar):
    harita = pygame.Rect(0, 0, HARITA_G, dunya.YUKSEKLIK * KARE)
    # dolu alanlar: ajan daireleri ve daha önce çizilen balonlar
    dolu = [pygame.Rect(0, 0, KARE, KARE).move(mx - KARE // 2, my - KARE // 2) for mx, my in merkezler.values()]
    for ajan in oyun.ajanlar:
        soz, biter = balonlar.get(ajan.ad, ("", 0))
        if oyun.tur > biter:
            continue
        tip = yazi["kucuk"]
        satirlar = _satirlara_bol(f"{ajan.ad}: {soz}", tip, 230)
        g = max(tip.size(s)[0] for s in satirlar) + 16
        yk = len(satirlar) * tip.get_linesize() + 10
        mx, my = merkezler[ajan.ad]
        alan = pygame.Rect(0, 0, g, yk)
        # ajanın üstünden başlayıp bir üste, bir alta doğru boş yer ara
        for adim in range(8):
            for yon in (-1, 1):
                deneme = alan.copy()
                if yon < 0:
                    deneme.midbottom = (mx, my - KARE // 2 - adim * 24)
                else:
                    deneme.midtop = (mx, my + KARE // 2 + adim * 24)
                deneme.clamp_ip(harita)
                if deneme.collidelist(dolu) == -1:
                    break
            else:
                continue
            break
        alan = deneme
        dolu.append(alan)
        pygame.draw.rect(ekran, BEYAZ, alan, border_radius=8)
        pygame.draw.rect(ekran, ajan.renk, alan, 2, border_radius=8)
        for i, satir in enumerate(satirlar):
            ekran.blit(tip.render(satir, True, YAZI_RENGI), (alan.x + 8, alan.y + 5 + i * tip.get_linesize()))


def _ayrinti(ekran, yazi, ajan, dusunce, x, y):
    tip = yazi["kucuk"]
    bloklar = [
        (f"{ajan.ad}: karakter kartı", [f"Mizaç: {ajan.mizac}", f"Amaç: {ajan.amac}", f"Zaaf: {ajan.zaaf}"]),
        ("Güven", [f"{ad}: {puan:+d}" for ad, puan in ajan.iliskiler.items()] or ["henüz yok"]),
        ("Son düşüncesi", [dusunce or "-"]),
        ("Hafızası (en yeni üstte)", ajan.hafiza[::-1] or ["boş"]),
    ]
    for baslik, maddeler in bloklar:
        y += 8
        ekran.blit(yazi["buyuk"].render(baslik, True, PANEL_YAZI), (x, y))
        y += 28
        for madde in maddeler:
            for satir in _satirlara_bol(madde, tip, PANEL_G - 28):
                if y + tip.get_linesize() > EKRAN_BOYUTU[1] - 6:
                    return
                ekran.blit(tip.render(satir, True, PANEL_YAZI), (x, y))
                y += tip.get_linesize()


def _panel(ekran, yazi, oyun, gunluk, secili, dusunceler):
    ekran.fill(PANEL_RENGI, pygame.Rect(HARITA_G, 0, PANEL_G, EKRAN_BOYUTU[1]))
    x, y = HARITA_G + 14, 10
    for ajan in oyun.ajanlar:
        durum = "BAYGIN" if ajan.bayildi else f"yemek: {ajan.yemek}"
        pygame.draw.circle(ekran, ajan.renk, (x + 7, y + 13), 7)
        ekran.blit(yazi["buyuk"].render(f"{ajan.ad}  ({durum})", True, PANEL_YAZI), (x + 22, y))
        ekran.blit(yazi["kucuk"].render(ajan.mizac, True, SOLUK), (x + 22, y + 26))
        cubuk = pygame.Rect(x + 22, y + 50, 250, 8)
        pygame.draw.rect(ekran, DUVAR_RENGI, cubuk)
        pygame.draw.rect(ekran, (214, 112, 72), (cubuk.x, cubuk.y, cubuk.w * ajan.aclik // dunya.ACLIK_SINIRI, cubuk.h))
        ekran.blit(yazi["kucuk"].render(f"açlık {ajan.aclik}", True, SOLUK), (cubuk.right + 10, y + 43))
        y += KART_YK

    pygame.draw.line(ekran, SOLUK, (x, y), (EKRAN_BOYUTU[0] - 14, y))
    if secili is not None:
        _ayrinti(ekran, yazi, secili, dusunceler.get(secili.ad), x, y)
        return
    # günlük: en yeni satır en altta; sığdığı kadar geriye git
    tip, alt = yazi["kucuk"], EKRAN_BOYUTU[1] - 8
    for tur_tipi, metin in reversed(gunluk.satirlar):
        if tur_tipi == "dusunce":  # yalnızca dosyaya ve ajan ayrıntısına
            continue
        satirlar = _satirlara_bol(metin, tip, PANEL_G - 28)
        alt -= len(satirlar) * tip.get_linesize() + 3
        if alt < y + 6:
            break
        for i, satir in enumerate(satirlar):
            ekran.blit(tip.render(satir, True, SATIR_RENKLERI[tur_tipi]), (x, alt + i * tip.get_linesize()))


def ciz(ekran, yazi, oyun, gunluk, balonlar, duraklatildi, secili, dusunceler, uyari=""):
    ekran.fill(PANEL_RENGI)
    _harita(ekran, yazi, oyun)
    merkezler = _ajanlar(ekran, yazi, oyun, secili)
    _balonlar(ekran, yazi, oyun, merkezler, balonlar)
    _panel(ekran, yazi, oyun, gunluk, secili, dusunceler)
    durum = f"Tur {oyun.tur}" + ("  (duraklatıldı)" if duraklatildi else "")
    alt_y = dunya.YUKSEKLIK * KARE
    ekran.blit(yazi["buyuk"].render(durum, True, PANEL_YAZI), (14, alt_y + 4))
    tuslar = "boşluk: duraklat  |  yukarı/aşağı: hız  |  Y: yemek gönder  |  K: kıtlık  |  ESC: çık"
    ekran.blit(yazi["kucuk"].render(uyari, True, SOLUK), (150 if duraklatildi is False else 220, alt_y + 8))
    ekran.blit(yazi["kucuk"].render(tuslar, True, SOLUK), (14, alt_y + 34))
