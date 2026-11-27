"""Karakterlerin KARAR anları: kural sürümü.

Her işlev yalnızca bir seçim döner. Seçimin sonucunu (savaş, yara, altın, güven) oyun kuralları belirler.
Oyun bu işlevleri `koy.karar` üzerinden çağırır; koy_model.ModelKarar aynı adlarla yerine geçer.
"""

# özellik -> göreve katılma isteği (0-1), durumu iyiyken
CESARET = {
    "Gözü kara": 0.97,
    "Yalnız kurt": 0.70,
    "Sıcakkanlı": 0.80,
    "Gece kuşu": 0.65,
    "Temkinli bilgin": 0.45,
    "Erkenci": 0.70,
}
# sınıf -> (canının bu oranın altına düşünce kaçmayı düşünür, her sırada kaçma olasılığı)
KACIS = {
    "Savaşçı": (0.18, 0.4),
    "Baltacı": (0.0, 0.0),
    "Şifacı": (0.25, 0.45),
    "Avcı": (0.35, 0.55),
    "Büyücü": (0.40, 0.6),
    "Otacı": (0.30, 0.5),
}
IYILESTIRME_ESIGI = 0.55


def katilamaz(koylu):
    """Bedeni izin vermiyorsa gerekçe, veriyorsa None. Bu karar modele sorulmaz."""
    if koylu.can < 0.65 * koylu.azami_can:
        return "yaralı"
    if koylu.enerji < 30:
        return "çok yorgun"
    if koylu.aclik >= 75:
        return "çok aç"
    return None


def katil_mi(koylu, rasgele, koy=None, gorev=None):
    """(katılıyor mu, katılmıyorsa gerekçe) döner."""
    engel = katilamaz(koylu)
    if engel:
        return False, engel
    istek = CESARET[koylu.ozellik[0]] + (koylu.ruh_hali() - 55) / 100
    if rasgele.random() < istek:
        return True, ""
    return False, "keyfi yok" if koylu.ruh_hali() < 45 else "istemiyor"


GUVENSIZLIK = -4  # güven bu ya da altıysa: onun grubuna girmez, ona az pay verir
# özellik -> demircide alışveriş öncelik sırası
ALISVERIS_SIRASI = {
    "Gözü kara": ("silah", "zirh", "silah", "iksir"),
    "Yalnız kurt": ("zirh", "silah", "zirh", "iksir"),
    "Temkinli bilgin": ("iksir", "zirh", "silah", "iksir"),
    "Sıcakkanlı": ("iksir", "zirh", "iksir", "silah"),
    "Gece kuşu": ("silah", "silah", "iksir", "zirh"),
    "Erkenci": ("iksir", "zirh", "silah", "iksir"),
}


def gruptan_cekilir_mi(koylu, lider):
    return koylu.guven.get(lider.ad, 0) <= GUVENSIZLIK


def pay_tepkisi(koylu, lider, pay, beklenen, rasgele, koy=None):
    """Payını az bulan: "itiraz" ya da "sus"."""
    egilim = {"Gözü kara": 0.9, "Gece kuşu": 0.7, "Temkinli bilgin": 0.4,
              "Erkenci": 0.4, "Sıcakkanlı": 0.25, "Yalnız kurt": 0.2}[koylu.ozellik[0]]
    if pay < 0.6 * beklenen:
        egilim += 0.2
    return "itiraz" if rasgele.random() < egilim else "sus"


def itiraza_cevap(lider, itirazci, fark, koy=None):
    """Lider: "telafi" (aradaki farkı kendi kesesinden verir), "acikla" ya da "umursama"."""
    if lider.guven.get(itirazci.ad, 0) <= GUVENSIZLIK:
        return "umursama"
    return {"Sıcakkanlı": "telafi", "Erkenci": "telafi", "Yalnız kurt": "acikla",
            "Temkinli bilgin": "acikla", "Gece kuşu": "umursama", "Gözü kara": "umursama"}[lider.ozellik[0]]


def sohbet_sozu(konusan, dinleyen, gelen_soz, rasgele, koy=None):
    """Akşam sohbetinde konuşanın tavrı: "dostça", "sıradan" ya da "sitem". Kural sürümü konuşmaz."""
    puan = konusan.guven.get(dinleyen.ad, 0)
    return "dostça" if puan >= 3 else "sitem" if puan <= -3 else "sıradan"


def paylasim(lider, grup, savas, toplam, koy=None, tarz=None):
    """Lider altını bölüştürür: ad -> miktar. Toplam tam dağıtılır. Tarzı özelliğinden gelir."""
    savascilar = {s.ad: s for s in savas.kahramanlar}
    tarz = tarz or lider.ozellik[0]
    agirlik = {k.ad: 1.0 for k in grup}
    ortalama_vurus = sum(s.verilen for s in savascilar.values()) / len(savascilar) or 1
    for k in grup:
        s = savascilar[k.ad]
        if tarz == "Gözü kara":  # emeğe göre
            agirlik[k.ad] = 0.4 + 0.6 * s.verilen / ortalama_vurus
        elif tarz == "Erkenci" and s.alinan >= 0.35 * s.azami:  # yaralıya fazla
            agirlik[k.ad] = 1.35
        if s.kacti and tarz != "Sıcakkanlı":
            agirlik[k.ad] *= {"Gözü kara": 0.25, "Yalnız kurt": 0.4}.get(tarz, 0.7)
        if tarz != "Sıcakkanlı" and lider.guven.get(k.ad, 0) <= GUVENSIZLIK:
            agirlik[k.ad] *= 0.6  # kin tutar
    agirlik[lider.ad] *= {"Temkinli bilgin": 1.6, "Gece kuşu": 1.35}.get(tarz, 1.0)

    butun = sum(agirlik.values())
    paylar = {ad: int(toplam * a / butun) for ad, a in agirlik.items()}
    if tarz == "Sıcakkanlı":  # artanı en çok hırpalanana verir
        kalan_kime = max(grup, key=lambda k: savascilar[k.ad].alinan / savascilar[k.ad].azami).ad
    else:
        kalan_kime = lider.ad
    paylar[kalan_kime] += toplam - sum(paylar.values())
    return paylar


def ne_almak_ister(koylu, en_fazla):
    """Sıradaki istediği eşya; her şeyi tamamsa None. en_fazla: eşya -> en yüksek adet."""
    sayac = {}
    for esya in ALISVERIS_SIRASI[koylu.ozellik[0]]:
        sayac[esya] = sayac.get(esya, 0) + 1
        if getattr(koylu, esya) < sayac[esya]:
            return esya
    return next((e for e in ("silah", "zirh", "iksir") if getattr(koylu, e) < en_fazla[e]), None)


def grubu_sec(istekliler, boyut):
    """İstekli çoksa liderin seçimi. Lider listenin başındadır.

    Önce bir iyileştirici ve bir önde duran, sonra canı en sağlam olanlar.
    """
    lider, *digerleri = istekliler
    # sağlam olan ve liderin güvendiği öne geçer
    digerleri.sort(key=lambda k: -(k.can / k.azami_can + 0.04 * lider.guven.get(k.ad, 0)))
    secilen = [lider]
    for siniflar in (("Şifacı", "Otacı"), ("Savaşçı", "Baltacı")):
        if len(secilen) < boyut and not any(k.sinif in siniflar for k in secilen):
            aday = next((k for k in digerleri if k.sinif in siniflar and k not in secilen), None)
            if aday:
                secilen.append(aday)
    for k in digerleri:
        if len(secilen) < boyut and k not in secilen:
            secilen.append(k)
    return secilen


def kacar_mi(savasci, rasgele):
    esik, olasilik = KACIS[savasci.sinif]
    return savasci.can < esik * savasci.azami and rasgele.random() < olasilik


def kimi_iyilestirir(iyilestiren, ayaktakiler):
    """Eşiğin altındakilerden canı en düşük olan; güvendiği öne geçer. Yoksa None."""
    hastalar = [s for s in ayaktakiler if s.can < IYILESTIRME_ESIGI * s.azami]
    if not hastalar:
        return None
    return min(hastalar, key=lambda s: s.can / s.azami - 0.025 * iyilestiren.guven.get(s.ad, 0))
