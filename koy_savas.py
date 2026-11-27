"""Savaş: sıra tabanlı, tamamen kurallı. pygame ve köy hakkında bir şey bilmez.

"Kaçayım mı?" ve "kimi iyileştireyim?" soruları koy_karar.py'ye sorulur.
Sayılar ölçümle ayarlandı; değiştirirsen zorluk değişir.
"""

import koy_karar

# sınıf -> (en çok can, en az hasar, en çok hasar, canavarın ona saldırma ağırlığı)
SINIFLAR = {
    "Savaşçı": (62, 7, 11, 5.0),
    "Baltacı": (54, 8, 13, 3.0),
    "Şifacı": (38, 3, 6, 1.2),
    "Avcı": (34, 8, 13, 1.0),
    "Büyücü": (28, 4, 7, 1.0),
    "Otacı": (36, 4, 7, 1.2),
}
# sınıf -> savaş başına özel güç hakkı
OZEL_HAK = {"Şifacı": 3, "Büyücü": 2, "Otacı": 2}
IYILESTIRME = (16, 24)  # şifacı
MERHEM = (9, 14)  # otacı
ALEV = (6, 10)  # büyücü, bütün düşmanlara
SIS_ETKISI = 0.7  # otacının sisinden sonra düşman hasarı çarpanı
BALTA_SAVURMA = 0.3  # baltacının ikinci düşmana da vurma olasılığı
EN_FAZLA_TUR = 25
SILAH_ETKISI = 2  # her silah seviyesi: +hasar
ZIRH_ETKISI = 2  # her zırh seviyesi: alınan hasardan düşer
IKSIR_ESIGI, IKSIR_MIKTARI = 0.3, 20

# ad -> (can, en az hasar, en çok hasar, karo no)
CANAVARLAR = {
    "Sıçan": (22, 4, 8, 124),
    "Yarasa": (20, 4, 9, 120),
    "Örümcek": (40, 6, 12, 122),
    "Hayalet": (46, 6, 13, 121),
    "Tepegöz": (142, 12, 20, 109),
}


class Savasci:
    def __init__(self, ad, sinif, karo, can=None, silah=0, zirh=0, iksir=0, guven=None):
        self.ad, self.sinif, self.karo = ad, sinif, karo
        self.silah, self.zirh, self.iksir = silah, zirh, iksir
        self.guven = dict(guven or {})  # ad -> güven; şifacının seçimini etkiler
        self.verilen = self.alinan = 0  # savaşta vurduğu ve yediği hasar
        self.soruldu = None  # model: "kaçayım mı" en son hangi canda soruldu
        self.azami, self.en_az, self.en_cok, self.agirlik = SINIFLAR[sinif]
        self.can = self.azami if can is None else max(1, min(self.azami, int(can)))
        self.hak = OZEL_HAK.get(sinif, 0)
        self.kacti = False

    @property
    def ayakta(self):
        return self.can > 0 and not self.kacti


class Canavar:
    def __init__(self, ad, sira=None, kat=1.0):
        self.tur_adi = ad
        self.ad = ad if sira is None else f"{ad} {sira}"
        can, en_az, en_cok, self.karo = CANAVARLAR[ad]
        self.azami, self.en_az, self.en_cok = (round(v * kat) for v in (can, en_az, en_cok))
        self.can = self.azami

    @property
    def ayakta(self):
        return self.can > 0


def canavarlari_olustur(adlar, kat=1.0):
    """kat: sonraki dalgalarda canavarları güçlendirir."""
    sayac, sonuc = {}, []
    for ad in adlar:
        sayac[ad] = sayac.get(ad, 0) + 1
        sonuc.append(Canavar(ad, sayac[ad] if adlar.count(ad) > 1 else None, kat))
    return sonuc


class Savas:
    def __init__(self, kahramanlar, canavarlar, rasgele, karar=koy_karar):
        self.kahramanlar, self.canavarlar, self.rasgele = kahramanlar, canavarlar, rasgele
        self.karar = karar  # kaçma ve iyileştirme seçimini yapan
        self.sonuc = None  # "zafer", "yenilgi", "çekilme"
        self.satirlar = []
        self.yapan = self.hedef = None  # ekranda vurgulanacaklar (adlar)
        self.sis = False
        self.tur = 0
        self.iyilestirdi = {}  # iyileşen adı -> iyileştiren adlar
        self.kacanlar = []
        self._sira = []

    def _yaz(self, metin, yapan=None, hedef=None):
        self.satirlar.append(metin)
        self.yapan, self.hedef = yapan, hedef
        return metin

    def _ayaktakiler(self, liste):
        return [s for s in liste if s.ayakta]

    def _bitti_mi(self):
        if not self._ayaktakiler(self.canavarlar):
            self.sonuc = "zafer"
        elif not self._ayaktakiler(self.kahramanlar):
            self.sonuc = "yenilgi"  # hepsi düştü ya da kaçtı
        return self.sonuc is not None

    def hamle(self):
        """Tek bir savaşçının hamlesini oynar, olanı anlatan cümleyi döner."""
        if self.sonuc:
            return None
        while True:
            if not self._sira:
                self.tur += 1
                if self.tur > EN_FAZLA_TUR:
                    self.sonuc = "çekilme"
                    return self._yaz("Savaş uzadı; grup geri çekildi.")
                self._sira = self._ayaktakiler(self.kahramanlar) + self._ayaktakiler(self.canavarlar)
            sirali = self._sira.pop(0)
            if sirali.ayakta:
                break
        if isinstance(sirali, Savasci):
            metin = self._kahraman_hamlesi(sirali)
        else:
            metin = self._canavar_hamlesi(sirali)
        self._bitti_mi()
        return metin

    def _vur(self, saldiran, hedef, hasar):
        if isinstance(saldiran, Savasci):
            hasar += saldiran.silah * SILAH_ETKISI
            saldiran.verilen += min(hasar, hedef.can)
        else:
            hasar = max(1, hasar - hedef.zirh * ZIRH_ETKISI)
            hedef.alinan += min(hasar, hedef.can)
        hedef.can = max(0, hedef.can - hasar)
        son = f" {hedef.ad} düştü!" if hedef.can == 0 else ""
        return f"{saldiran.ad} → {hedef.ad}: {hasar} hasar.{son}"

    def _kahraman_hamlesi(self, k):
        yoldaslar = [d for d in self._ayaktakiler(self.kahramanlar) if d is not k]
        if yoldaslar and self.karar.kacar_mi(k, self.rasgele):
            k.kacti = True
            self.kacanlar.append(k.ad)
            return self._yaz(f"{k.ad} savaştan KAÇTI!", k.ad)
        if k.iksir and k.can < IKSIR_ESIGI * k.azami:
            k.iksir -= 1
            miktar = min(IKSIR_MIKTARI, k.azami - k.can)
            k.can += miktar
            return self._yaz(f"{k.ad} iksir içti (+{miktar}).", k.ad)
        if k.hak and k.sinif in ("Şifacı", "Otacı"):
            if k.sinif == "Otacı" and not self.sis:
                k.hak -= 1
                self.sis = True
                return self._yaz(f"{k.ad} acı ot dumanı yaktı; canavarlar zayıfladı.", k.ad)
            hasta = self.karar.kimi_iyilestirir(k, self._ayaktakiler(self.kahramanlar))
            if hasta is not None:
                k.hak -= 1
                aralik = IYILESTIRME if k.sinif == "Şifacı" else MERHEM
                miktar = min(self.rasgele.randint(*aralik), hasta.azami - hasta.can)
                hasta.can += miktar
                if hasta is not k:
                    self.iyilestirdi.setdefault(hasta.ad, set()).add(k.ad)
                kime = "kendini" if hasta is k else hasta.ad
                return self._yaz(f"{k.ad}, {kime} iyileştirdi (+{miktar}).", k.ad, hasta.ad)
        dusmanlar = self._ayaktakiler(self.canavarlar)
        if k.hak and k.sinif == "Büyücü" and len(dusmanlar) >= 2:
            k.hak -= 1
            for d in dusmanlar:
                yanik = min(d.can, self.rasgele.randint(*ALEV) + k.silah * SILAH_ETKISI)
                d.can -= yanik
                k.verilen += yanik
            dusen = sum(1 for d in dusmanlar if d.can == 0)
            ek = f" {dusen} düşman düştü!" if dusen else ""
            return self._yaz(f"{k.ad} alev saçtı; bütün düşmanlar yandı.{ek}", k.ad)
        hedef = min(dusmanlar, key=lambda d: d.can)  # zayıfı bitir
        metin = self._vur(k, hedef, self.rasgele.randint(k.en_az, k.en_cok))
        digerleri = [d for d in self._ayaktakiler(self.canavarlar) if d is not hedef]
        if k.sinif == "Baltacı" and digerleri and self.rasgele.random() < BALTA_SAVURMA:
            metin += " Savurdu: " + self._vur(k, self.rasgele.choice(digerleri), k.en_az)
        return self._yaz(metin, k.ad, hedef.ad)

    def _canavar_hamlesi(self, c):
        adaylar = self._ayaktakiler(self.kahramanlar)
        hedef = self.rasgele.choices(adaylar, weights=[a.agirlik for a in adaylar])[0]
        hasar = self.rasgele.randint(c.en_az, c.en_cok)
        if self.sis:
            hasar = max(1, round(hasar * SIS_ETKISI))
        return self._yaz(self._vur(c, hedef, hasar), c.ad, hedef.ad)
