"""Karakterlerin KARAR anları. Şimdilik kural; K4'te yapay zekâ modeli buraya bağlanacak.

Her işlev yalnızca bir seçim döner. Seçimin sonucunu (savaş, yara, düşünce) oyun kuralları belirler.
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


def katil_mi(koylu, rasgele):
    """(katılıyor mu, katılmıyorsa gerekçe) döner."""
    if koylu.can < 0.65 * koylu.azami_can:
        return False, "yaralı"
    if koylu.enerji < 30:
        return False, "çok yorgun"
    if koylu.aclik >= 75:
        return False, "çok aç"
    istek = CESARET[koylu.ozellik[0]] + (koylu.ruh_hali() - 55) / 100
    if rasgele.random() < istek:
        return True, ""
    return False, "keyfi yok" if koylu.ruh_hali() < 45 else "istemiyor"


def grubu_sec(istekliler, boyut):
    """İstekli çoksa liderin seçimi. Lider listenin başındadır.

    Önce bir iyileştirici ve bir önde duran, sonra canı en sağlam olanlar.
    """
    lider, *digerleri = istekliler
    digerleri.sort(key=lambda k: -k.can / k.azami_can)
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
    """Canı en düşük orandaki kişi; kimse eşiğin altında değilse None."""
    hastalar = [s for s in ayaktakiler if s.can < IYILESTIRME_ESIGI * s.azami]
    return min(hastalar, key=lambda s: s.can / s.azami) if hastalar else None
