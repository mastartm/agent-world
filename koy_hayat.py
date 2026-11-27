"""Köy hayatı kuralları: zaman, ihtiyaçlar, gün düzeni, düşünceler, ruh hali.

pygame kullanmaz; ekransız çalıştırılıp ölçülebilir. Yapay zekâ henüz yok (K4).
Zaman birimi oyun saatidir. Sayılar ilk seçimdir; oynayıp değiştirilebilir.
"""

import random
from dataclasses import dataclass

import koy_ekonomi
import koy_gorev
import koy_harita as harita
import koy_karar
import koy_savas

YURUME_HIZI = 24.0  # kare / oyun saati
EN_BUYUK_ADIM = 0.02  # saat; hızlandırınca kurallar atlanmasın

# İhtiyaçlar (0-100)
ACLIK_UYANIK, ACLIK_UYKUDA = 4.0, 2.0  # saatlik artış
ENERJI_UYANIK, ENERJI_UYKUDA = 4.5, 12.0  # saatlik azalış / artış
ACIKTI, COK_ACIKTI = 60, 85
YORULDU, BITKIN = 30, 10
YEMEK_DOYURUR = 55
YEMEK_SURESI = 0.75
OGUNLER = {"öğle yemeği": (12.0, 14.0), "akşam yemeği": (19.0, 21.0)}
OGUN_ICIN_ACLIK = 30  # bundan tokken öğüne gitmez
BEKLEYEMEZ_ACLIK = 75  # öğün saatini beklemez
IS_SAATLERI = (7.0, 18.0)

# Ruh hali
TABAN_RUH = 50
KEYIFSIZ = 30  # altındaysa işe gitmez

# Kiler: handaki ortak yemek
KILER_BASLANGIC = 12
URUN_ARALIGI = 2.4  # bu kadar saat çalışan üretici kilere yemek getirir

# Yara: can bu oranın altındaysa işe gitmez, evinde yatar
AGIR_YARA, HAFIF_YARA = 0.4, 0.75
CAN_YENILEME = {"uyku": 1.5, "yatak": 1.2, "ayakta": 0.5}  # saatlik
SOHBET_YERLERI = ("Han", "Kuyu")
SOFRADAN_EN_COK_GUVEN = 3  # birlikte yemekle bir kişiye en fazla bu kadar güven kazanılır
SOHBETTEN_EN_COK_GUVEN = 3  # akşam sohbetiyle de en fazla bu kadar
SOHBET_ETKISI = {"dostça": 1, "sıradan": 0, "sitem": -1}
# bu düşünceler her gün tekrar eder; hafızaya yazılmaz
SIRADAN_DUSUNCELER = {"yemek", "urun", "uyku", "sofra", "aksam", "is", "kuskulu"}
HAFIZA_BOYU = 25


@dataclass
class Dusunce:
    metin: str
    etki: int
    biter: float  # bu oyun saatinde silinir


class Koylu:
    def __init__(self, sira, ad, sinif, karo, ev, is_yeri, is_adi, aksam_yeri, ozellik,
                 yatis, kalkis, urun):
        self.sira, self.ad, self.sinif, self.karo = sira, ad, sinif, karo
        self.ev, self.is_yeri, self.is_adi, self.aksam_yeri = ev, is_yeri, is_adi, aksam_yeri
        self.ozellik = ozellik
        self.yatis, self.kalkis = yatis, kalkis  # günün saati; yatış 24 = gece yarısı
        self.urun = urun  # (en az, en çok) porsiyon ya da None

        self.azami_can = koy_savas.SINIFLAR[sinif][0]
        self.can = float(self.azami_can)
        self.savasta = False

        self.altin = 0
        self.silah = self.zirh = self.iksir = 0
        self.guven = {}  # ad -> -10..+10
        self.sofra_guveni = {}  # ad -> sofradan kazanılan güven
        self.sofra_gunu = {}  # ad -> en son hangi gün sayıldı
        self.sohbet_guveni = {}  # ad -> sohbetten kazanılan güven
        self.hafiza = []  # "3. gün: ..." önemli olaylar; modele gider
        self.sozlerim = []  # son söylediği cümleler

        self.aclik = 20.0
        self.enerji = 90.0
        self.dusunceler = {}  # anahtar -> Dusunce

        self.kare = harita.YERLER[ev]  # yürürken bulunduğu son tam kare
        self.yer = ev  # durduğu yerin adı; yoldayken None
        self.hedef = None
        self.yol = []
        self.adim = 0.0  # self.kare ile yol[0] arası, 0-1
        self.sola_bakiyor = False

        self.durum = "boşta"  # ekranda yazan iş
        self.uyuyor = False
        self.yemek_kalan = 0.0
        self.sofradakiler = set()
        self.denenen_ogunler = set()  # (gün, öğün)
        self.calisma = 0.0  # son üründen beri
        self.bugun_calisti = 0.0
        self.keyifsiz = False

    def guven_degistir(self, kim, miktar):
        self.guven[kim] = max(-10, min(10, self.guven.get(kim, 0) + miktar))

    def sofrada_tani(self, kim, gun):
        """Birlikte yemek güveni yavaşça artırır: iki günde bir, toplamda sınırlı."""
        if gun % 2 or self.sofra_gunu.get(kim) == gun \
                or self.sofra_guveni.get(kim, 0) >= SOFRADAN_EN_COK_GUVEN:
            return
        self.sofra_gunu[kim] = gun
        self.sofra_guveni[kim] = self.sofra_guveni.get(kim, 0) + 1
        self.guven_degistir(kim, 1)

    def dusun(self, anahtar, metin, etki, simdi, sure):
        """Aynı anahtar yenilenir; aynı düşünce üst üste birikmez."""
        eski = self.dusunceler.get(anahtar)
        if anahtar not in SIRADAN_DUSUNCELER and (eski is None or eski.metin != metin):
            self.hafiza.append(f"{int(simdi // 24) + 1}. gün: {metin}")
            del self.hafiza[:-HAFIZA_BOYU]
        self.dusunceler[anahtar] = Dusunce(metin, etki, simdi + sure)

    def ihtiyac_dusunceleri(self):
        """Süresi olmayanlar: ihtiyaç sürdükçe vardır."""
        sonuc = []
        if self.can < AGIR_YARA * self.azami_can:
            sonuc.append(("Ağır yaralıyım", -12))
        elif self.can < HAFIF_YARA * self.azami_can:
            sonuc.append(("Yaralarım sızlıyor", -5))
        if self.aclik >= COK_ACIKTI:
            sonuc.append(("Çok açım", -20))
        elif self.aclik >= ACIKTI:
            sonuc.append(("Karnım aç", -8))
        if self.enerji <= BITKIN:
            sonuc.append(("Bitkinim", -15))
        elif self.enerji <= YORULDU:
            sonuc.append(("Yorgunum", -6))
        return sonuc

    def tum_dusunceler(self):
        return self.ihtiyac_dusunceleri() + [(d.metin, d.etki) for d in self.dusunceler.values()]

    def ruh_hali(self):
        return max(0, min(100, TABAN_RUH + sum(etki for _, etki in self.tum_dusunceler())))


def koyluleri_olustur():
    yalniz = ("Yalnız kurt", "Sakin ve yalnız yemek ona iyi gelir; kalabalık sofra az sevindirir.")
    sicak = ("Sıcakkanlı", "Birlikte yemek onu çok sevindirir; yalnız yemek üzer.")
    kus = ("Gece kuşu", "Geç yatar, geç kalkar.")
    bilgin = ("Temkinli bilgin", "Tehlikeye zor atılır; savaşta erken kaçabilir.")
    kara = ("Gözü kara", "Göreve hep gelmek ister, savaştan kaçmaz; dışarıda bırakılırsa kırılır.")
    erkenci = ("Erkenci", "Erken yatar, gün doğmadan kalkar.")
    # sıra, ad, sınıf, karo, ev, iş yeri, işin adı, akşam yeri, özellik, yatış, kalkış, ürün
    tablo = [
        ("Ali", "Savaşçı", 96, "Savaşçının evi", "Mağara", "mağara nöbeti", "Savaşçının evi", yalniz, 22, 6, None),
        ("Ayşe", "Şifacı", 99, "Şifacının evi", "Tarla", "tarlada şifalı ot ve sebze", "Han", sicak, 22, 7, (0, 3)),
        ("Can", "Avcı", 112, "Avcının kulübesi", "Orman", "ormanda av", "Kuyu", kus, 24, 8, (0, 3)),
        ("Kerem", "Büyücü", 84, "Büyücünün evi", "Büyücünün evi", "kitaplarını okuyor", "Büyücünün evi", bilgin, 23, 8, None),
        ("Baran", "Baltacı", 87, "Baltacının evi", "Demirci", "demircide balta biliyor", "Han", kara, 22, 7, None),
        ("Zeynep", "Otacı", 100, "Otacının evi", "Tarla", "tarlada ekim biçim", "Kuyu", erkenci, 21, 5, (0, 3)),
    ]
    return [Koylu(sira, *satir[:8], float(satir[8]), float(satir[9]), satir[10])
            for sira, satir in enumerate(tablo)]

class Koy:
    def __init__(self, tohum=None, karar=None):
        self.rasgele = random.Random(tohum)
        self.karar = karar or koy_karar  # model bağlanınca koy_model.ModelKarar
        self.sozler = []  # (saat yazısı, ad, söz)
        self._sohbet_edilen = set()  # (gün, yer)
        _, _, self.kapali = harita.haritayi_kur()
        self.koyluler = koyluleri_olustur()
        self.zaman = 8.0  # oyun başından beri saat; 0 = 1. günün gece yarısı
        self.kiler = KILER_BASLANGIC
        self.olaylar = []
        self.gorevler = koy_gorev.GorevYoneticisi(self)

    # --- zaman ---

    @property
    def gun(self):
        return int(self.zaman // 24) + 1

    @property
    def saat(self):
        return self.zaman % 24

    def saat_yazisi(self):
        dakika = int(self.saat * 60)
        return f"{self.gun}. gün {dakika // 60:02d}:{dakika % 60:02d}"

    def olay(self, metin):
        self.olaylar.append(f"{self.saat_yazisi()}  {metin}")

    def soyle(self, koylu, soz):
        """Bir köylünün yüksek sesle söylediği cümle."""
        koylu.sozlerim.append(soz)
        del koylu.sozlerim[:-3]
        self.sozler.append((self.saat_yazisi(), koylu.ad, soz))
        self.olay(f'{koylu.ad}: "{soz}"')

    def ilerlet(self, sure):
        while sure > 1e-9:
            dt = min(sure, EN_BUYUK_ADIM)
            sure -= dt
            self.zaman += dt
            for k in self.koyluler:
                self._koylu_adimi(k, dt)
            self.gorevler.adim(dt)

    # --- tanrı modu ---

    def yemek_gonder(self, miktar=3):
        self.kiler += miktar
        self.olay(f"TANRI MODU: kilere {miktar} porsiyon geldi.")

    def kileri_bosalt(self):
        self.kiler = 0
        self.olay("TANRI MODU: kilerdeki yemek bozuldu.")

    # --- bir köylünün küçük zaman adımı ---

    def _koylu_adimi(self, k, dt):
        for anahtar in [a for a, d in k.dusunceler.items() if d.biter <= self.zaman]:
            del k.dusunceler[anahtar]
        k.aclik = min(100.0, k.aclik + dt * (ACLIK_UYKUDA if k.uyuyor else ACLIK_UYANIK))
        if k.savasta:  # savaşı görev yöneticisi oynatır
            k.enerji = max(1.0, k.enerji - dt * ENERJI_UYANIK)
            return
        hal = "uyku" if k.uyuyor else "yatak" if k.durum == "yaralı, evde yatıyor" else "ayakta"
        k.can = min(float(k.azami_can), k.can + dt * CAN_YENILEME[hal])
        if k.uyuyor:
            k.enerji = min(100.0, k.enerji + dt * ENERJI_UYKUDA)
            self._uyanma(k)
            return
        k.enerji = max(0.0, k.enerji - dt * ENERJI_UYANIK)
        if k.enerji <= 0:
            self._sizma(k)
        elif k.yemek_kalan > 0:
            self._yemek_yeme(k, dt)
        else:
            self._karar_ve_hareket(k, dt)

    def _uyku_vakti(self, k):
        saat = self.saat
        yatis = k.yatis % 24
        if yatis < k.kalkis:  # gece yarısı ya da sonrası yatar
            return yatis <= saat < k.kalkis
        return saat >= yatis or saat < k.kalkis

    def _uyanma(self, k):
        if self._uyku_vakti(k) or k.enerji < 55:
            return
        k.uyuyor = False
        k.bugun_calisti = 0.0
        if k.enerji >= 90:
            k.dusun("uyku", "İyi uyudum", 6, self.zaman, 10)
        else:
            k.dusun("uyku", "Uykumu alamadım", -8, self.zaman, 8)
        self.olay(f"{k.ad} uyandı.")

    def _sizma(self, k):
        k.uyuyor, k.durum = True, "yerde sızdı"
        k.yol, k.adim, k.hedef, k.yemek_kalan = [], 0.0, None, 0.0
        k.dusun("sizma", "Yorgunluktan yerde sızdım", -12, self.zaman, 14)
        self.olay(f"{k.ad} yorgunluktan olduğu yerde sızdı.")

    def _siradaki_is(self, k):
        """Öncelik sırasıyla: (gidilecek yer, niyet)."""
        if k.aclik >= BEKLEYEMEZ_ACLIK and self.kiler > 0 and k.enerji > 5:
            return "Han", "yemek"
        if self.gorevler.gorevde_mi(k) and k.enerji > 5:
            return "Mağara", "gorev"
        if k.enerji <= BITKIN + 5 or self._uyku_vakti(k):
            return k.ev, "uyku"
        for ad, (bas, son) in OGUNLER.items():
            if bas <= self.saat < son and (self.gun, ad) not in k.denenen_ogunler \
                    and k.aclik >= OGUN_ICIN_ACLIK:
                return "Han", ad
        if k.can < AGIR_YARA * k.azami_can:
            return k.ev, "iyilesme"
        if IS_SAATLERI[0] <= self.saat < IS_SAATLERI[1]:
            if koy_ekonomi.alabilir_mi(k):
                return "Demirci", "alisveris"
            if k.keyifsiz:
                return "Kuyu", "somurtma"
            return k.is_yeri, "is"
        return k.aksam_yeri, "dinlenme"

    def _ruh_denetimi(self, k):
        ruh = k.ruh_hali()
        if not k.keyifsiz and ruh < KEYIFSIZ:
            k.keyifsiz = True
            self.olay(f"{k.ad} çok keyifsiz (ruh hali {ruh}); işi bıraktı.")
        elif k.keyifsiz and ruh >= KEYIFSIZ + 10:
            k.keyifsiz = False
            self.olay(f"{k.ad} toparlandı.")

    def _durak(self, k, yer):
        duraklar = harita.ORTAK_DURAKLAR.get(yer)
        return duraklar[k.sira] if duraklar else harita.YERLER[yer]

    def _karar_ve_hareket(self, k, dt):
        self._ruh_denetimi(k)
        yer, niyet = self._siradaki_is(k)
        # yürürken yön yalnızca tam karedeyken değişir
        if k.adim == 0 and (yer != (k.hedef or k.yer)
                            or (k.hedef is None and k.kare != self._durak(k, yer))):
            k.hedef, k.yer = yer, None
            k.yol = harita.yol_bul(k.kare, self._durak(k, yer), self.kapali)
        if k.hedef is not None:
            k.durum = f"{k.hedef} yolunda"
            self._yuru(k, dt)
            return
        if niyet == "uyku":
            k.uyuyor, k.durum = True, "uyuyor"
            if k.bugun_calisti >= 5:
                k.dusun("is", "Bugün iyi iş çıkardım", 5, self.zaman, 14)
            self.olay(f"{k.ad} yattı.")
        elif niyet == "yemek" or niyet in OGUNLER:
            self._sofraya_otur(k, niyet)
        elif niyet == "alisveris":
            k.durum = "alışveriş yapıyor"
            koy_ekonomi.satin_al(self, k)
        elif niyet == "gorev":
            k.durum = "mağara önünde bekliyor"
        elif niyet == "iyilesme":
            k.durum = "yaralı, evde yatıyor"
        elif niyet == "is":
            k.durum = k.is_adi
            self._calis(k, dt)
        elif niyet == "somurtma":
            k.durum = "kuyu başında somurtuyor"
        else:
            k.durum = "dinleniyor"
            self._aksam_sohbeti(k)
            self._karsilikli_sohbet(k)

    def _yuru(self, k, dt):
        if k.yol:
            if k.yol[0][0] != k.kare[0]:
                k.sola_bakiyor = k.yol[0][0] < k.kare[0]
            k.adim += dt * YURUME_HIZI
            if k.adim >= 1:
                k.kare = k.yol.pop(0)
                k.adim = 0.0  # her karede durup yönü yeniden düşünebilsin
        if not k.yol:
            k.yer, k.hedef = k.hedef, None

    def _calis(self, k, dt):
        k.bugun_calisti += dt
        if k.urun is None:
            return
        k.calisma += dt
        if k.calisma >= URUN_ARALIGI:
            k.calisma -= URUN_ARALIGI
            miktar = self.rasgele.randint(*k.urun)
            if miktar:
                self.kiler += miktar
                self.olay(f"{k.ad} kilere {miktar} porsiyon getirdi.")
                k.dusun("urun", "Kilere yemek getirdim", 4, self.zaman, 6)
            else:
                self.olay(f"{k.ad} bu sefer eli boş.")
                k.dusun("urun", "Emeğim boşa gitti", -4, self.zaman, 5)

    def _sofraya_otur(self, k, niyet):
        if niyet in OGUNLER:
            k.denenen_ogunler.add((self.gun, niyet))
        if self.kiler <= 0:
            k.dusun("kiler", "Handa yemek yoktu", -12, self.zaman, 8)
            self.olay(f"{k.ad} handa yemek bulamadı.")
            return
        self.kiler -= 1
        k.yemek_kalan, k.durum, k.sofradakiler = YEMEK_SURESI, "handa yemek yiyor", set()
        for diger in self.koyluler:
            if diger is not k and diger.yemek_kalan > 0:
                k.sofradakiler.add(diger.ad)
                diger.sofradakiler.add(k.ad)

    def _yemek_yeme(self, k, dt):
        k.yemek_kalan -= dt
        if k.yemek_kalan > 0:
            return
        k.yemek_kalan = 0.0
        k.aclik = max(0.0, k.aclik - YEMEK_DOYURUR)
        k.dusunceler.pop("kiler", None)
        k.dusun("yemek", "Sıcak bir yemek yedim", 6, self.zaman, 6)
        k.dusunceler.pop("sofra", None)
        k.dusunceler.pop("kuskulu", None)
        for ad in k.sofradakiler:
            k.sofrada_tani(ad, self.gun)
        kuskulular = sorted(ad for ad in k.sofradakiler if k.guven.get(ad, 0) <= koy_karar.GUVENSIZLIK)
        if kuskulular:
            k.dusun("kuskulu", f"{', '.join(kuskulular)} ile sofra içime sinmedi", -5, self.zaman, 9)
        kimle = ", ".join(sorted(k.sofradakiler))
        ozellik = k.ozellik[0]
        if kimle:
            etki = {"Sıcakkanlı": 10, "Yalnız kurt": 2}.get(ozellik, 5)
            k.dusun("sofra", f"{kimle} ile aynı sofradaydım", etki, self.zaman, 9)
            self.olay(f"{k.ad} yemek yedi (sofrada: {kimle}).")
        else:
            if ozellik == "Sıcakkanlı":
                k.dusun("sofra", "Tek başıma yemek yedim", -7, self.zaman, 7)
            elif ozellik == "Yalnız kurt":
                k.dusun("sofra", "Kafa dinleyerek yemek yedim", 6, self.zaman, 7)
            self.olay(f"{k.ad} tek başına yemek yedi.")

    def _aksam_sohbeti(self, k):
        if k.yer not in SOHBET_YERLERI:
            return
        yanindakiler = [d.ad for d in self.koyluler
                        if d is not k and not d.uyuyor and d.yer == k.yer]
        if yanindakiler and "aksam" not in k.dusunceler:
            etki = 2 if k.ozellik[0] == "Yalnız kurt" else 5
            k.dusun("aksam", f"Akşam {', '.join(yanindakiler)} ile vakit geçirdim", etki, self.zaman, 8)

    def _karsilikli_sohbet(self, k):
        """Akşam aynı yerde olan iki kişi bir kez konuşur; her sözün tavrı dinleyenin güvenini etkiler."""
        if k.yer not in SOHBET_YERLERI or (self.gun, k.yer) in self._sohbet_edilen or self.saat < IS_SAATLERI[1]:
            return
        yanindakiler = [d for d in self.koyluler
                        if d is not k and not d.uyuyor and not d.savasta
                        and d.yer == k.yer and d.yemek_kalan == 0]
        if not yanindakiler:
            return
        self._sohbet_edilen.add((self.gun, k.yer))
        # aralarında en çok konuşacak şey olan: güveni sıfırdan en uzak olduğu kişi
        diger = max(yanindakiler, key=lambda d: abs(k.guven.get(d.ad, 0)))
        soz = None
        for konusan, dinleyen in ((k, diger), (diger, k)):
            once = len(self.sozler)
            tavir = self.karar.sohbet_sozu(konusan, dinleyen, soz, self.rasgele, self)
            soz = self.sozler[-1][2] if len(self.sozler) > once else None
            self._tavrin_etkisi(konusan, dinleyen, tavir)

    def _tavrin_etkisi(self, konusan, dinleyen, tavir):
        etki = SOHBET_ETKISI.get(tavir, 0)
        if etki > 0:
            if dinleyen.sohbet_guveni.get(konusan.ad, 0) >= SOHBETTEN_EN_COK_GUVEN:
                return
            dinleyen.sohbet_guveni[konusan.ad] = dinleyen.sohbet_guveni.get(konusan.ad, 0) + 1
            dinleyen.dusun("sohbet", f"{konusan.ad} ile güzel konuştuk", 4, self.zaman, 20)
        elif etki < 0:
            dinleyen.dusun("sohbet", f"{konusan.ad} bana sitem etti", -5, self.zaman, 24)
            self.olay(f"{konusan.ad}, {dinleyen.ad} adlı arkadaşına sitem etti.")
        dinleyen.guven_degistir(konusan.ad, etki)
