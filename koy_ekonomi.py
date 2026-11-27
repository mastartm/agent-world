"""Altın: ödül, paylaşıma verilen tepkiler ve demircide alışveriş.

Kimin ne kadar alacağını ve neyi almak istediğini koy_karar.py seçer; sonuçları burası işler.
"""

import koy_karar

ODULLER = {
    "Sıçan istilası": 48,
    "Karanlık geçit": 80,
    "Örümcek yuvası": 120,
    "Tepegöz": 180,
    "Uyanan tepegözler": 240,
}
EK_GANIMET = 60  # tanrı modu (B)
# eşya -> sırayla seviye fiyatları (uzunluk = en yüksek adet)
FIYATLAR = {"silah": (30, 70, 120), "zirh": (35, 90), "iksir": (20, 20)}
ESYA_ADI = {"silah": "silah geliştirmesi", "zirh": "zırh", "iksir": "iksir"}


def siradaki_alim(koylu):
    """(eşya, fiyat) ya da alınacak bir şey kalmadıysa None."""
    esya = koy_karar.ne_almak_ister(koylu, {ad: len(f) for ad, f in FIYATLAR.items()})
    if esya is None:
        return None
    return esya, FIYATLAR[esya][getattr(koylu, esya)]


def alabilir_mi(koylu):
    alim = siradaki_alim(koylu)
    return alim is not None and koylu.altin >= alim[1]


def satin_al(koy, koylu):
    esya, fiyat = siradaki_alim(koylu)
    koylu.altin -= fiyat
    setattr(koylu, esya, getattr(koylu, esya) + 1)
    koylu.dusun("alisveris", f"Demirciden {ESYA_ADI[esya]} aldım", 5, koy.zaman, 24)
    koy.olay(f"{koylu.ad} {ESYA_ADI[esya]} aldı ({fiyat} altın).")


def _hak_algisi(koylu, savas):
    """Köylünün "bu işte payım ne kadar büyük olmalı" duygusu. 1.0 = herkes kadar."""
    s = next(x for x in savas.kahramanlar if x.ad == koylu.ad)
    if s.kacti:
        return 0.6
    hak = 1.0
    if s.alinan and s.alinan == max(x.alinan for x in savas.kahramanlar):
        hak = 1.2  # "en çok darbeyi ben yedim"
    if any(koylu.ad in kimler for kimler in savas.iyilestirdi.values()):
        hak = max(hak, 1.15)  # "sizi ayakta ben tuttum"
    if koylu.ozellik[0] == "Gözü kara" and s.verilen == max(x.verilen for x in savas.kahramanlar):
        hak = max(hak, 1.2)  # "en çok ben vurdum"
    return hak


def paylastir(koy, grup, lider, savas, toplam):
    """Lider paylaştırır, herkes payını kendi beklentisiyle karşılaştırır."""
    paylar = koy_karar.paylasim(lider, grup, savas, toplam)
    assert sum(paylar.values()) == toplam and min(paylar.values()) >= 0
    for k in grup:
        k.altin += paylar[k.ad]
    ozet = ", ".join(f"{k.ad} {paylar[k.ad]}" for k in grup)
    satir = f"{lider.ad} {toplam} altını paylaştırdı: {ozet}."
    koy.olay(satir)
    savas.satirlar.append(satir)

    esit = toplam / len(grup)
    haklar = {k.ad: _hak_algisi(k, savas) for k in grup}
    kendine_fazla = paylar[lider.ad] > 1.2 * esit
    simdi = koy.zaman
    for k in grup:
        if k is lider:
            continue
        beklenen = toplam * haklar[k.ad] / sum(haklar.values())
        oran = paylar[k.ad] / beklenen
        if oran < 0.6:
            k.dusun("pay", f"{lider.ad} hakkımı yedi", -12, simdi, 72)
            k.guven_degistir(lider.ad, -3)
            savas.satirlar.append(f"{k.ad} payına çok içerledi.")
        elif oran < 0.85:
            k.dusun("pay", f"{lider.ad} bana az verdi", -7, simdi, 60)
            k.guven_degistir(lider.ad, -2)
            savas.satirlar.append(f"{k.ad} payını az buldu.")
        elif kendine_fazla:
            k.dusun("pay", f"{lider.ad} kendine fazla ayırdı", -5, simdi, 48)
            k.guven_degistir(lider.ad, -2)
        elif oran >= 1.12:
            k.dusun("pay", f"{lider.ad} hakkımı fazlasıyla verdi", 6, simdi, 48)
            k.guven_degistir(lider.ad, 2)
        else:
            k.dusun("pay", "Paylaşım adildi", 3, simdi, 36)  # beklenen buydu; güven değişmez
    if kendine_fazla:
        lider.dusun("pay", "Büyük payı hak ettim", 5, simdi, 48)
