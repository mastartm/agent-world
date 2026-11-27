"""Görev döngüsü: ilan -> grup kurma -> mağarada toplanma -> savaş -> dönüş.

Görev bitince altını lider paylaştırır (koy_ekonomi.py) ve güven değişir.
"""

import koy_ekonomi
import koy_karar
import koy_savas

# Kolaydan zora sırayla asılır, bitince başa döner. Zorluk ölçümle ayarlandı.
GOREVLER = [
    ("Sıçan istilası", "Mağaranın ağzını sıçanlar sarmış.", ["Sıçan"] * 5),
    ("Karanlık geçit", "Geçitte yarasalar ve örümcekler var.", ["Yarasa"] * 3 + ["Örümcek"] * 3),
    ("Örümcek yuvası", "Derinde kalabalık bir yuva var.",
     ["Yarasa"] * 3 + ["Örümcek"] * 3 + ["Hayalet"]),
    ("Tepegöz", "Mağaraya bir tepegöz yerleşmiş.", ["Tepegöz", "Hayalet", "Hayalet", "Yarasa", "Yarasa"]),
]
GUCLU_GOREV = ("Uyanan tepegözler", "Derinden korkunç sesler geliyor.", ["Tepegöz", "Tepegöz"])
GRUP_SINIRI = 4
EN_AZ_GRUP = 3
ILAN_SAATI = 9.0
TOPLANMA_SAATI = 14.0
EN_UZUN_BEKLEME = 2.0  # saat; gelmeyen beklenmez
SAVAS_HAMLESI = 0.15  # saat; 1x hızda yaklaşık 1,2 saniye
ARA_GUN = 2  # bir görevden sonra yeni ilan kaç gün sonra
DALGA_ARTISI, EN_COK_ARTIS = 0.18, 0.8  # liste başa döndükçe canavarlar güçlenir
DALGA_ODUL_ARTISI = 0.25


class GorevYoneticisi:
    def __init__(self, koy):
        self.koy = koy
        self.durum = "yok"  # yok, ilan, toplanma, savas
        self.sonraki_ilan = ILAN_SAATI
        self.siradaki = 0  # GOREVLER içinde
        self.guclu_bekliyor = False
        self.gorev = None
        self.grup, self.lider = [], None
        self.katilmayanlar = {}  # ad -> (gerekçe, o anda sağlam mıydı)
        self.toplanma_zamani = 0.0
        self.lider_sirasi = 0
        self.savas = None
        self.son_savas, self.son_savas_bitis = None, -99.0
        self._savas_birikimi = 0.0
        self.gecmis = []  # (görev adı, sonuç, katılan sayısı)
        self.dalga = 0  # asılı görevin dalgası (0 = ilk tur)
        self.ek_ganimet = 0  # tanrı modu: sıradaki zaferin ödülüne eklenir

    def ganimet_ekle(self):
        self.ek_ganimet += koy_ekonomi.EK_GANIMET
        self.koy.olay(f"TANRI MODU: sıradaki zaferin ödülüne {koy_ekonomi.EK_GANIMET} altın eklendi.")

    def odul(self):
        temel = koy_ekonomi.ODULLER[self.gorev[0]] * (1 + DALGA_ODUL_ARTISI * self.dalga)
        return int(temel) + self.ek_ganimet

    def baslik(self):
        return self.gorev[0] + (f" ({self.dalga + 1}. dalga)" if self.dalga else "")

    # --- dışarıdan ---

    def aciklama(self):
        if self.durum == "yok" and self.gorev is not None:
            return f"{self.baslik()}: karar veriliyor", f"Ödül {self.odul()} altın"
        if self.durum == "yok":
            gun = int(self.sonraki_ilan // 24) + 1
            return "İlan yok.", f"Yeni ilan: {gun}. gün {int(self.sonraki_ilan % 24):02d}:00"
        grup = ", ".join(k.ad + ("*" if k is self.lider else "") for k in self.grup)
        asama = {"ilan": f"{int(self.toplanma_zamani % 24):02d}:00'te toplanılacak",
                 "toplanma": "mağara önünde toplanılıyor", "savas": "SAVAŞ sürüyor"}[self.durum]
        return f"{self.baslik()}: {asama}", f"Ödül {self.odul()} · {grup}"

    def hemen_ilan(self):
        """Tanrı modu: ilanı öne çeker."""
        if self.durum != "yok":
            return
        if 8 <= self.koy.saat < 15:
            self._ilan_et(self.koy.zaman + 1.0)
        else:
            self.sonraki_ilan = (self.koy.gun - (self.koy.saat < 8)) * 24 + ILAN_SAATI
            self.koy.olay("TANRI MODU: sabah yeni bir görev ilanı asılacak.")

    def guclu_canavar_gonder(self):
        self.guclu_bekliyor = True
        self.koy.olay("TANRI MODU: mağarada güçlü bir şey uyandı (sıradaki görev).")

    def gorevde_mi(self, koylu):
        return self.durum in ("toplanma", "savas") and koylu in self.grup

    # --- zaman ---

    def adim(self, dt):
        if self.durum == "yok" and self.koy.zaman >= self.sonraki_ilan:
            gecikme = self.koy.saat - ILAN_SAATI
            ayni_gun = self.koy.zaman - gecikme + (TOPLANMA_SAATI - ILAN_SAATI)
            self._ilan_et(ayni_gun)
        elif self.durum == "ilan" and self.koy.zaman >= self.toplanma_zamani:
            self.durum = "toplanma"
            self.koy.olay("Grup mağaranın önünde toplanıyor.")
        elif self.durum == "toplanma":
            self._toplanma()
        elif self.durum == "savas":
            self._savas_birikimi += dt
            if self._savas_birikimi >= SAVAS_HAMLESI:
                self._savas_birikimi -= SAVAS_HAMLESI
                self.savas.hamle()
                if self.savas.sonuc:
                    self._bitir()

    # --- aşamalar ---

    def _ilan_et(self, toplanma_zamani):
        if self.guclu_bekliyor:
            self.gorev, self.guclu_bekliyor, self.dalga = GUCLU_GOREV, False, 0
        else:
            self.gorev = GOREVLER[self.siradaki % len(GOREVLER)]
            self.dalga = self.siradaki // len(GOREVLER)
            self.siradaki += 1
        self.toplanma_zamani = toplanma_zamani
        self.koy.olay(f"PANO: {self.baslik()}. {self.gorev[1]} Ödül: {self.odul()} altın.")

        istekliler, self.katilmayanlar = [], {}
        for k in self.koy.koyluler:
            if k.uyuyor:
                katiliyor, neden = False, "uyuyordu"
            else:
                katiliyor, neden = self.koy.karar.katil_mi(k, self.koy.rasgele, self.koy, self.gorev)
            if katiliyor:
                istekliler.append(k)
            else:
                self.katilmayanlar[k.ad] = (neden, k.can >= 0.7 * k.azami_can)
                self.koy.olay(f"{k.ad} katılmıyor ({neden}).")
        if len(istekliler) < EN_AZ_GRUP:
            for k in istekliler:
                k.dusun("gorev", "Göreve kimse gelmedi", -6, self.koy.zaman, 24)
            self._iptal("yeterince gönüllü yok")
            return
        # liderlik sırayla geçer
        adet = len(self.koy.koyluler)
        self.lider = min(istekliler, key=lambda k: (k.sira - self.lider_sirasi) % adet)
        self.lider_sirasi = (self.lider.sira + 1) % adet
        istekliler.remove(self.lider)
        for k in list(istekliler):
            if koy_karar.gruptan_cekilir_mi(k, self.lider):
                istekliler.remove(k)
                self.katilmayanlar[k.ad] = ("güvenmiyor", False)
                self.koy.olay(f"{k.ad}, {self.lider.ad} liderken gitmiyor (güvenmiyor).")
        if len(istekliler) + 1 < EN_AZ_GRUP:
            self.lider.dusun("gorev", "Peşimden kimse gelmedi", -8, self.koy.zaman, 30)
            self._iptal("lidere yeterince kişi katılmadı")
            return
        self.grup = koy_karar.grubu_sec([self.lider] + istekliler, GRUP_SINIRI)
        for k in istekliler:
            if k not in self.grup:
                etki = -8 if k.ozellik[0] == "Gözü kara" else -3
                k.dusun("gorev", f"{self.lider.ad} beni gruba almadı", etki, self.koy.zaman, 30)
                k.guven_degistir(self.lider.ad, -2 if k.ozellik[0] == "Gözü kara" else -1)
        self.durum = "ilan"
        self.koy.olay(f"Grup: {', '.join(k.ad for k in self.grup)} (lider {self.lider.ad}).")

    def _hazir(self, k):
        return not k.uyuyor and k.yer == "Mağara" and k.yemek_kalan == 0

    def _toplanma(self):
        hazirlar = [k for k in self.grup if self._hazir(k)]
        sure_doldu = self.koy.zaman >= self.toplanma_zamani + EN_UZUN_BEKLEME
        if len(hazirlar) < len(self.grup) and not sure_doldu:
            return
        for k in self.grup:
            if k not in hazirlar:
                self.koy.olay(f"{k.ad} toplanmaya yetişemedi.")
        self.grup = hazirlar
        if len(hazirlar) < EN_AZ_GRUP:
            self._iptal("grup toplanamadı")
            return
        if self.lider not in hazirlar:
            self.lider = hazirlar[0]
        savascilar = [koy_savas.Savasci(k.ad, k.sinif, k.karo, k.can, k.silah, k.zirh, k.iksir, k.guven)
                      for k in hazirlar]
        kat = 1 + min(EN_COK_ARTIS, DALGA_ARTISI * self.dalga)
        self.savas = koy_savas.Savas(savascilar, koy_savas.canavarlari_olustur(self.gorev[2], kat),
                                     self.koy.rasgele, self.koy.karar)
        self.savas.baslik = self.baslik()
        for k in hazirlar:
            k.savasta, k.durum = True, "mağarada savaşıyor"
        self.durum, self._savas_birikimi = "savas", 0.0
        self.koy.olay(f"{', '.join(k.ad for k in hazirlar)} mağaraya girdi.")

    def _iptal(self, neden):
        self.koy.olay(f"Görev iptal: {neden}.")
        self.gecmis.append((self.gorev[0], "iptal", 0))
        self._kapat()

    def _kapat(self):
        self.durum, self.gorev, self.grup, self.lider, self.savas = "yok", None, [], None, None
        bugun = int(self.koy.zaman // 24)
        self.sonraki_ilan = (bugun + ARA_GUN) * 24 + ILAN_SAATI

    def _bitir(self):
        savas, simdi = self.savas, self.koy.zaman
        zafer = savas.sonuc == "zafer"
        sonuc_yazisi = {"zafer": "ZAFER", "yenilgi": "YENİLGİ", "çekilme": "GERİ ÇEKİLME"}[savas.sonuc]
        savas.satirlar.append(f"--- {sonuc_yazisi} ---")
        self.koy.olay(f"{self.gorev[0]}: {sonuc_yazisi}.")
        by_ad = {s.ad: s for s in savas.kahramanlar}
        yarali_var = False
        for k in self.grup:
            s = by_ad[k.ad]
            k.savasta = False
            k.enerji = max(5.0, k.enerji - 15)
            kayip = k.can - s.can
            k.can = float(max(8, s.can))  # ölüm yok: düşen ağır yaralı döner
            k.iksir = s.iksir
            if s.can == 0:
                self.koy.olay(f"{k.ad} ağır yaralı; köye taşındı.")
                k.dusun("yara", "Savaşta yere serildim", -10, simdi, 36)
                yarali_var = True
            elif kayip >= 0.35 * k.azami_can:
                k.dusun("yara", "Savaşta kötü yara aldım", -6, simdi, 30)
                yarali_var = True
            if s.kacti:
                k.dusun("sonuc", "Savaştan kaçtım, utanıyorum", -8, simdi, 48)
            elif zafer:
                k.dusun("sonuc", "Görevi başardık", 12, simdi, 48)
            else:
                k.dusun("sonuc", "Görevde başaramadık", -12, simdi, 48)
            iyilestirenler = savas.iyilestirdi.get(k.ad)
            if iyilestirenler:
                k.dusun("sifa", f"{', '.join(sorted(iyilestirenler))} beni iyileştirdi", 8, simdi, 48)
                for ad in iyilestirenler:
                    k.guven_degistir(ad, 2)
            kacanlar = [ad for ad in savas.kacanlar if ad != k.ad]
            if kacanlar and not s.kacti:
                k.dusun("kacan", f"{', '.join(kacanlar)} savaşta bizi bırakıp kaçtı", -10, simdi, 48)
            for diger in self.grup:
                if diger is k:
                    continue
                if diger.ad in kacanlar:
                    k.guven_degistir(diger.ad, -4)
                elif zafer:
                    k.guven_degistir(diger.ad, 1)
            if not zafer and k is not self.lider:
                k.guven_degistir(self.lider.ad, -1)

        digerleri = [k for k in self.koy.koyluler if k not in self.grup]
        for k in digerleri:
            if zafer:
                k.dusun("koy", "Köy artık daha güvenli", 4, simdi, 30)
            else:
                k.dusun("koy", "Arkadaşlarım mağaradan yenik döndü", -4, simdi, 30)
        # sağlam olduğu hâlde istemeyip gelmeyene, yaralananlar kırılır
        gelmeyen = [ad for ad, (neden, saglam) in self.katilmayanlar.items()
                    if saglam and neden in ("istemiyor", "keyfi yok")]
        if gelmeyen and (yarali_var or not zafer):
            for k in self.grup:
                if "yara" in k.dusunceler or not zafer:
                    k.dusun("yalniz", f"{', '.join(gelmeyen)} bizi yalnız bıraktı", -6, simdi, 48)
                    for ad in gelmeyen:
                        k.guven_degistir(ad, -2)

        if zafer:  # altın yalnızca zaferde gelir
            toplam, self.ek_ganimet = self.odul(), 0
            koy_ekonomi.paylastir(self.koy, self.grup, self.lider, savas, toplam)

        self.gecmis.append((self.gorev[0], savas.sonuc, len(self.grup)))
        self.son_savas, self.son_savas_bitis = savas, simdi
        self._kapat()
