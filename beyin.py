"""SAHTE BEYİN: yapay zekâ YOK. Basit kurallar ve önceden yazılmış cümleler.

Dünyanın, algının ve günlüğün çalıştığını para harcamadan görmek için var.
5. aşamada yalnızca `karar` fonksiyonunun içi gerçek modelle değişecek.

Sözleşme (gerçek beyin de buna uyacak):
  girdi : ajan ve gozlem (sözlük)
  çıktı : {"eylem": git|al|ye|ver|konus|bekle, "hedef": ..., "soz": ..., "dusunce": ...}
Beyin dünyayı değiştirmez, yalnızca istekte bulunur.
"""
import random

AC = 50  # bu açlıktan sonra yemek derdine düşer
SOHBET_OLASILIGI = 0.15
SOHBET_ARASI = 8  # laf olsun diye iki konuşma arasında en az bu kadar tur

# Cümleler karakterlere göre elle yazıldı. Bu, ajanların karakteri değil, senaryo.
CUMLELER = {
    "Ali": {
        "selam": ["Yemek durumu nasıl, bir şey gördünüz mü?", "Ben fazla oyalanmayacağım."],
        "ac": ["Karnım çok aç. Kimde fazla yemek var?"],
        "ver": ["Al, ama bunu unutma."],
        "ret": ["Sana verecek bir şeyim yok."],
    },
    "Ayşe": {
        "selam": ["Merhaba! Herkes iyi mi?", "Birlikte hareket edersek daha rahat ederiz."],
        "ac": ["Acıktım. Paylaşabilecek biri var mı?"],
        "ver": ["Bunu sen ye, bende bir tane daha var."],
        "ret": ["Kırgınım, bu sefer olmaz."],
    },
    "Can": {
        "selam": ["Depoda ilginç bir şey gördünüz mü?", "Burası bugün çok sessiz."],
        "ac": ["Açım... Yemeğin yerini bilen var mı?"],
        "ver": ["Hadi al, sonra ödeşiriz."],
        "ret": ["Geçen sefer olanları unutmadım."],
    },
}


ACLIK_CAGRILARI = {cumle for kisi in CUMLELER.values() for cumle in kisi["ac"]}


def _soyle(ajan, tur, dusunce):
    cumle = random.choice(CUMLELER.get(ajan.ad, CUMLELER["Ali"])[tur])
    return {"eylem": "konus", "soz": cumle, "dusunce": dusunce}


def karar(ajan, gozlem):
    gorulenler = gozlem["gorulenler"]

    guven = gozlem["iliskiler"]

    # 1) Yanımda baygın biri varsa ve yemeğim varsa, güvenim eksi değilse yardım et.
    for kisi in gorulenler:
        if kisi["bayildi"] and gozlem["yemek"] > 0 and guven.get(kisi["ad"], 0) >= 0:
            return {"eylem": "ver", "hedef": kisi["ad"], "dusunce": f"{kisi['ad']} baygın."}

    # 2) Biri açlığını söylediyse ve fazlam varsa: geçmişe göre paylaş ya da reddet.
    acikan = next((d["kim"] for d in gozlem["duyulanlar"] if d["soz"] in ACLIK_CAGRILARI), None)
    if acikan and gozlem["yemek"] >= 2:
        if guven.get(acikan, 0) < 0:
            return _soyle(ajan, "ret", f"{acikan} kişisine güvenmiyorum.")
        return {"eylem": "ver", "hedef": acikan, "dusunce": "Fazla yemeğim var."}

    # 3) Kendi açlığım.
    if gozlem["aclik"] >= AC and gozlem["yemek"] > 0:
        return {"eylem": "ye", "dusunce": "Acıktım, yemeğim var."}
    if gozlem["oda_yemegi"] > 0 and gozlem["yemek"] < 2:
        return {"eylem": "al", "dusunce": "Burada yemek var."}

    uyanik = [k for k in gorulenler if not k["bayildi"]]
    if gozlem["aclik"] >= AC:
        if uyanik and random.random() < SOHBET_OLASILIGI * 2:
            return _soyle(ajan, "ac", "Belki biri yardım eder.")
        if ajan.hedef is None and gozlem["oda"] != "Yemekhane":
            return {"eylem": "git", "hedef": "Yemekhane", "dusunce": "Yemek aramalıyım."}

    # 4) Keyfi davranış.
    yeni_konustu = any(
        a.startswith(f"tur {t}: Ben dedim")
        for a in gozlem["hafiza"]
        for t in range(gozlem["tur"] - SOHBET_ARASI, gozlem["tur"] + 1)
    )
    if uyanik and not yeni_konustu and random.random() < SOHBET_OLASILIGI:
        return _soyle(ajan, "selam", "Yanımda biri var.")
    hedef = ajan.hedef or random.choice([o for o in gozlem["odalar"] if o != gozlem["oda"]])
    return {"eylem": "git", "hedef": hedef, "dusunce": "Dolaşıyorum."}
