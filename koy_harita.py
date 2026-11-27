"""Köy haritası: hangi karede ne var, nereden yürünür. pygame kullanmaz.

Karo numaraları Kenney "Tiny Town" ve "Tiny Dungeon" paketlerindeki dosya numaralarıdır
(varliklar/<paket>/Tiles/tile_0000.png). "T" = Tiny Town, "D" = Tiny Dungeon.
"""

import random

GENISLIK, YUKSEKLIK = 30, 19

# Ev: (sol x, üst y, genişlik, çatı, duvar, kapının sütunu). Her ev 3 kare yüksekliğinde.
EVLER = {
    "Han": (11, 1, 5, "kirmizi", "tas", 2),
    "Savaşçının evi": (2, 2, 3, "gri", "ahsap", 1),
    "Büyücünün evi": (6, 2, 3, "gri", "tas", 1),
    "Şifacının evi": (18, 2, 3, "kirmizi", "ahsap", 1),
    "Avcının kulübesi": (2, 9, 3, "gri", "ahsap", 1),
    "Baltacının evi": (2, 14, 3, "kirmizi", "ahsap", 1),
    "Demirci": (22, 9, 4, "gri", "tas", 1),
    "Otacının evi": (22, 14, 3, "kirmizi", "ahsap", 1),
}
# (üst sol, üst orta, üst sağ, alt sol, alt orta, alt sağ, baca, üçgen alınlık)
CATILAR = {
    "gri": (48, 49, 50, 60, 61, 62, 51, 63),
    "kirmizi": (52, 53, 54, 64, 65, 66, 55, 67),
}
# (sol, orta, sağ, kapı, pencere)
DUVARLAR = {"ahsap": (72, 73, 75, 85, 84), "tas": (76, 77, 79, 89, 88)}

TARLA = (10, 12, 18, 16)  # çitin sol x, üst y, sağ x, alt y
TARLA_KAPISI = (13, 12)

# Taş yollar: (x1, y1, x2, y2) düz parçalar
YOLLAR = [
    (3, 5, 25, 5),
    (25, 4, 25, 5),
    (13, 4, 13, 11),
    (7, 6, 7, 17),
    (3, 12, 7, 12),
    (3, 17, 7, 17),
    (7, 10, 20, 10),
    (20, 6, 20, 17),
    (20, 12, 23, 12),
    (20, 17, 23, 17),
]

# Karakterlerin gidebileceği yerler: ad -> önünde durulan kare
YERLER = {
    "Han": (13, 4),
    "Savaşçının evi": (3, 5),
    "Büyücünün evi": (7, 5),
    "Şifacının evi": (19, 5),
    "Avcının kulübesi": (3, 12),
    "Baltacının evi": (3, 17),
    "Demirci": (23, 12),
    "Otacının evi": (23, 17),
    "Kuyu": (15, 9),
    "Tarla": (13, 13),
    "Mağara": (25, 4),
    "Orman": (27, 8),
}

# Aynı yere gidenler üst üste durmasın: yer -> köylü sırasına göre kareler
ORTAK_DURAKLAR = {
    "Han": [(11, 4), (12, 4), (13, 4), (14, 4), (15, 4), (16, 4)],
    "Kuyu": [(15, 9), (13, 9), (12, 9), (16, 9), (12, 8), (16, 8)],
    "Mağara": [(23, 4), (24, 4), (25, 4), (26, 4), (27, 4), (26, 5)],
    "Tarla": [(12, 13), (13, 13), (14, 13), (15, 13), (16, 13), (17, 13)],
    "Demirci": [(21, 12), (22, 12), (23, 12), (24, 12), (25, 12), (26, 12)],
}

# Haritada yazacak adlar: ad -> (orta noktanın x'i, y'si), kare cinsinden
ETIKETLER = {
    "Han": (13.5, 1),
    "Savaşçının evi": (3.5, 2),
    "Büyücünün evi": (7.5, 2),
    "Şifacının evi": (19.5, 2),
    "Avcının kulübesi": (3.5, 9),
    "Baltacının evi": (3.5, 14),
    "Demirci": (24, 9),
    "Otacının evi": (23.5, 14),
    "Tarla": (14.5, 14),
    "Mağara": (25.5, 0),
}


def haritayi_kur(tohum=7):
    """(zemin, nesneler, kapali) döner.

    zemin: {kare: (paket, no)}, nesneler: zeminin üstüne çizilenler,
    kapali: yürünemeyen kareler.
    """
    rasgele = random.Random(tohum)  # süs dağılımı her açılışta aynı
    zemin, nesneler, kapali = {}, {}, set()

    for y in range(YUKSEKLIK):
        for x in range(GENISLIK):
            zemin[x, y] = ("T", rasgele.choices((0, 1, 2), weights=(80, 17, 3))[0])

    def koy(kare, no, paket="T", gecilir=False):
        nesneler[kare] = (paket, no)
        if not gecilir:
            kapali.add(kare)

    for x1, y1, x2, y2 in YOLLAR:
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                zemin[x, y] = ("T", 43)

    for sol, ust, genislik, cati, duvar, kapi in EVLER.values():
        u_sol, u_orta, u_sag, a_sol, a_orta, a_sag, baca, alinlik = CATILAR[cati]
        d_sol, d_orta, d_sag, kapi_karo, pencere = DUVARLAR[duvar]
        for i in range(genislik):
            uc = 0 if i == 0 else 2 if i == genislik - 1 else 1
            koy((sol + i, ust), (u_sol, u_orta, u_sag)[uc])
            koy((sol + i, ust + 1), (a_sol, a_orta, a_sag)[uc])
            koy((sol + i, ust + 2), (d_sol, d_orta, d_sag)[uc])
        koy((sol + kapi, ust + 1), alinlik)
        koy((sol + genislik - 2, ust), baca)
        koy((sol + kapi, ust + 2), kapi_karo)
        if genislik >= 4:
            koy((sol + genislik - 2, ust + 2), pencere)
        if genislik >= 5:
            koy((sol + 1, ust + 2), pencere)

    # Tarla: toprak, filizler ve kapılı çit
    x1, y1, x2, y2 = TARLA
    for y in range(y1 + 1, y2):
        for x in range(x1 + 1, x2):
            sutun = 0 if x == x1 + 1 else 2 if x == x2 - 1 else 1
            satir = 0 if y == y1 + 1 else 2 if y == y2 - 1 else 1
            zemin[x, y] = ("T", 12 + satir * 12 + sutun)
    for x in range(x1 + 1, x2):
        koy((x, y1), 81)
        koy((x, y2), 81)
        koy((x, y2 - 1), 17, gecilir=True)
    for y in range(y1 + 1, y2):
        koy((x1, y), 59)
        koy((x2, y), 59)
    for kare, no in (((x1, y1), 44), ((x2, y1), 46), ((x1, y2), 68), ((x2, y2), 70)):
        koy(kare, no)
    del nesneler[TARLA_KAPISI]  # çitte açıklık
    kapali.discard(TARLA_KAPISI)

    # Mağara: kaya yığını ve karanlık ağız
    for x in range(23, 28):
        for y in range(0, 4):
            if (x, y) not in ((23, 0), (27, 0), (23, 3), (27, 3)):
                koy((x, y), 40, "D")
    koy((24, 3), 40, "D")
    koy((25, 3), 10, "D")
    koy((26, 3), 40, "D")
    kapali.discard((25, 4))

    # Kuyu, tabela, eşyalar
    koy((14, 7), 92)
    koy((14, 8), 104)
    koy((16, 3), 83)  # han tabelası
    koy((10, 3), 130)  # fıçılar
    koy((10, 2), 131)
    koy((26, 11), 74, "D")  # örs
    koy((26, 10), 107)
    koy((21, 11), 106)  # kütük
    koy((5, 11), 95)  # avcının hedef tahtası
    koy((21, 3), 94)  # arı kovanı
    koy((16, 7), 57)  # el arabası
    koy((5, 16), 127)  # baltacının baltası
    koy((25, 16), 131)  # otacının su fıçısı

    # Orman: kenarlar ve birkaç küme
    duraklar = set(YERLER.values()) | {k for liste in ORTAK_DURAKLAR.values() for k in liste}
    bos_kalsin = {k for k, v in zemin.items() if v == ("T", 43)} | duraklar
    kenar = [
        (x, y) for x in range(GENISLIK) for y in range(YUKSEKLIK)
        if x in (0, GENISLIK - 1) or y in (0, YUKSEKLIK - 1)
    ]
    kumeler = [
        (1, 1), (1, 3), (1, 6), (1, 7), (1, 8), (2, 7), (1, 13), (1, 17), (5, 8), (9, 1),
        (17, 1), (17, 2), (21, 1), (22, 1), (22, 2), (28, 1), (28, 2), (28, 3), (28, 4),
        (28, 6), (28, 7), (28, 9), (28, 10), (28, 13), (28, 14), (28, 16), (28, 17),
        (27, 13), (27, 17), (26, 7), (24, 7), (9, 7), (10, 8), (18, 7), (9, 14), (8, 15),
        (19, 15), (5, 7), (11, 17), (17, 17),
    ]
    for kare in kenar + kumeler:
        if kare not in nesneler and kare not in bos_kalsin:
            koy(kare, rasgele.choices((4, 28, 16, 5, 27, 15), weights=(32, 32, 20, 10, 4, 2))[0])
    for kare in [(9, 3), (17, 6), (1, 5), (19, 17), (21, 6), (5, 13), (11, 7), (27, 15), (9, 16)]:
        if kare not in nesneler and kare not in bos_kalsin:
            koy(kare, 29 if rasgele.random() < 0.4 else 17, gecilir=True)

    return zemin, nesneler, kapali


def yol_bul(baslangic, bitis, kapali):
    """Köy için en kısa yol: dunya.yol_bul ile aynı yöntem, farklı harita."""
    onceki = {baslangic: None}
    kuyruk = [baslangic]
    for kare in kuyruk:  # liste büyüdükçe döngü de ilerler
        if kare == bitis:
            yol = []
            while kare != baslangic:
                yol.append(kare)
                kare = onceki[kare]
            return yol[::-1]
        x, y = kare
        for komsu in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            nx, ny = komsu
            if komsu not in onceki and komsu not in kapali and 0 <= nx < GENISLIK and 0 <= ny < YUKSEKLIK:
                onceki[komsu] = kare
                kuyruk.append(komsu)
    return []
