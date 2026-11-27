"""Köy haritası: hangi karede ne var, nereden yürünür. pygame kullanmaz.

Karo numaraları Kenney "Tiny Town" ve "Tiny Dungeon" paketlerindeki dosya numaralarıdır
(varliklar/<paket>/Tiles/tile_0000.png). "T" = Tiny Town, "D" = Tiny Dungeon.
"""

import random

GENISLIK, YUKSEKLIK = 24, 15

# Ev: (sol x, üst y, genişlik, çatı, duvar, kapının sütunu). Her ev 3 kare yüksekliğinde.
EVLER = {
    "Han": (8, 1, 5, "kirmizi", "tas", 2),
    "Savaşçının evi": (2, 2, 3, "gri", "ahsap", 1),
    "Şifacının evi": (14, 2, 3, "kirmizi", "ahsap", 1),
    "Avcının kulübesi": (2, 9, 3, "gri", "ahsap", 1),
    "Demirci": (17, 8, 4, "gri", "tas", 1),
}
# (üst sol, üst orta, üst sağ, alt sol, alt orta, alt sağ, baca, üçgen alınlık)
CATILAR = {
    "gri": (48, 49, 50, 60, 61, 62, 51, 63),
    "kirmizi": (52, 53, 54, 64, 65, 66, 55, 67),
}
# (sol, orta, sağ, kapı, pencere)
DUVARLAR = {"ahsap": (72, 73, 75, 85, 84), "tas": (76, 77, 79, 89, 88)}

TARLA = (7, 10, 13, 13)  # çitin sol x, üst y, sağ x, alt y
TARLA_KAPISI = (10, 10)

# Taş yollar: (x1, y1, x2, y2) düz parçalar
YOLLAR = [
    (3, 5, 20, 5),
    (10, 4, 10, 9),
    (20, 3, 20, 5),
    (6, 6, 6, 12),
    (3, 12, 5, 12),
    (15, 6, 15, 11),
    (16, 11, 18, 11),
]

# Karakterlerin gidebileceği yerler: ad -> önünde durulan kare
YERLER = {
    "Han": (10, 4),
    "Savaşçının evi": (3, 5),
    "Şifacının evi": (15, 5),
    "Avcının kulübesi": (3, 12),
    "Demirci": (18, 11),
    "Kuyu": (12, 8),
    "Tarla": (10, 11),
    "Mağara": (20, 3),
    "Orman": (21, 7),
}

# Haritada yazacak adlar: ad -> (orta noktanın x'i, y'si), kare cinsinden
ETIKETLER = {
    "Han": (10.5, 1),
    "Savaşçının evi": (3.5, 2),
    "Şifacının evi": (15.5, 2),
    "Avcının kulübesi": (3.5, 9),
    "Demirci": (19, 8),
    "Tarla": (10.5, 11),
    "Mağara": (20.5, 0),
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
        if x != TARLA_KAPISI[0]:
            koy((x, y2 - 1), 17, gecilir=True)
    for y in range(y1 + 1, y2):
        koy((x1, y), 59)
        koy((x2, y), 59)
    for kare, no in (((x1, y1), 44), ((x2, y1), 46), ((x1, y2), 68), ((x2, y2), 70)):
        koy(kare, no)
    del nesneler[TARLA_KAPISI]  # çitte açıklık
    kapali.discard(TARLA_KAPISI)

    # Mağara: kaya yığını ve karanlık ağız
    for x in range(19, 23):
        for y in range(0, 3):
            if (x, y) not in ((19, 0), (22, 0)):
                koy((x, y), 40, "D")
    koy((20, 2), 9, "D")
    koy((21, 2), 11, "D")

    # Kuyu, tabela, eşyalar
    koy((11, 6), 92)
    koy((11, 7), 104)
    zemin[11, 5] = ("T", 43)
    koy((13, 3), 83)  # han tabelası
    koy((7, 3), 130)  # fıçılar
    koy((7, 2), 131)
    koy((21, 10), 74, "D")  # örs
    koy((21, 9), 107)
    koy((16, 10), 106)  # kütük
    koy((5, 11), 95)  # avcının hedef tahtası
    koy((5, 3), 94)  # arı kovanı
    koy((13, 8), 57)  # el arabası

    # Orman: kenarlar ve birkaç küme
    yol_kareleri = {k for k, v in zemin.items() if v == ("T", 43)} | set(YERLER.values())
    kenar = [
        (x, y) for x in range(GENISLIK) for y in range(YUKSEKLIK)
        if x in (0, GENISLIK - 1) or y in (0, YUKSEKLIK - 1)
    ]
    kumeler = [(1, 1), (1, 3), (1, 6), (1, 7), (1, 8), (2, 7), (1, 13), (2, 13), (4, 13),
               (5, 1), (6, 1), (18, 1), (18, 2), (22, 3), (22, 4), (22, 6), (22, 7),
               (22, 12), (22, 13), (21, 13), (19, 13), (16, 13), (15, 13), (5, 7), (8, 7),
               (13, 1), (17, 6), (21, 6)]
    for kare in kenar + kumeler:
        if kare not in nesneler and kare not in yol_kareleri:
            koy(kare, rasgele.choices((4, 28, 16, 5, 27, 15), weights=(32, 32, 20, 10, 4, 2))[0])
    for kare in [(7, 6), (13, 6), (1, 5), (17, 13), (21, 4), (5, 8), (8, 9)]:
        if kare not in nesneler and kare not in yol_kareleri:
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
