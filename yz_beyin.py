"""GERÇEK BEYİN: yerel Ollama modeline sorar.

Her turda sormaz. Bir şey değişmediyse ajan yoluna devam eder ya da bekler.
Cevap arka planda beklenir; pencere donmaz.
"""

import json
import threading
import urllib.request
from concurrent.futures import Future

import istem

ADRES = "http://127.0.0.1:11434/api/chat"  # yalnızca bu bilgisayar
MODEL = "qwen3.5:9b"
ZAMAN_ASIMI = 240  # sn; ilk cevapta model belleğe yüklenir, uzun sürebilir
EN_FAZLA_CIKIS = 400  # token; model sapıtırsa sonsuza kadar yazmasın
SESSIZ_ARASI = 5  # hiçbir şey değişmiyorsa boşta duran ajana en erken bu kadar turda bir sor


def ollama_sor(metin, bicim, model=MODEL):
    """Modele metni ve cevap biçimini gönderir, cevap metnini döner. Ulaşamazsa hata fırlatır."""
    govde = {
        "model": model,
        "messages": [{"role": "user", "content": metin}],
        "stream": False,
        "think": False,
        "format": bicim,
        "keep_alive": "10m",
        "options": {"num_ctx": 4096, "num_predict": EN_FAZLA_CIKIS},
    }
    istek = urllib.request.Request(ADRES, json.dumps(govde).encode(), {"Content-Type": "application/json"})
    acici = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # vekil sunucuya gitmesin
    with acici.open(istek, timeout=ZAMAN_ASIMI) as cevap:
        return json.load(cevap)["message"]["content"]


class ModelBeyni:
    def __init__(self, sor=ollama_sor):
        self.sor = sor
        self.cagri = 0
        self._son = {}  # ajan adı -> (tur, görülenler, durum)

    def _sormali_mi(self, ajan, gozlem):
        gorulen = frozenset((k["ad"], k["bayildi"]) for k in gozlem["gorulenler"])
        durum = (gozlem["oda"], gozlem["oda_yemegi"], gozlem["yemek"], gozlem["aclik"] // 20, gorulen)
        son = self._son.get(ajan.ad)
        sor = (
            son is None
            or bool(gozlem["duyulanlar"])
            or bool(gorulen - son[1])  # yeni biri göründü ya da biri bayıldı/ayıldı
            or (ajan.hedef is None and (durum != son[2] or gozlem["tur"] - son[0] >= SESSIZ_ARASI))
        )
        # görülenleri her tur güncelle: ayrılıp geri gelen "yeni" sayılsın
        self._son[ajan.ad] = (gozlem["tur"], gorulen, durum) if sor else (son[0], gorulen, son[2])
        return sor

    def karar(self, ajan, gozlem):
        """Sormaya gerek yoksa hazır karar (sözlük), gerekiyorsa Future döner."""
        if not self._sormali_mi(ajan, gozlem):
            if ajan.hedef is not None:
                return {"eylem": "git", "hedef": ajan.hedef}
            return {"eylem": "bekle"}

        metin = istem.istem_olustur(ajan, gozlem)  # ana iş parçacığında hazırlanır
        bicim = istem.sema(istem.mumkun_eylemler(gozlem))
        gelecek = Future()
        self.cagri += 1

        def calis():
            try:
                gelecek.set_result(istem.cevap_coz(self.sor(metin, bicim)))
            except Exception as hata:  # model kapalı, zaman aşımı, bozuk yanıt: oyun sürsün
                gelecek.set_result(
                    {"eylem": "bekle", "dusunce": "", "hata": f"{type(hata).__name__}: {hata}"[:150]}
                )

        # daemon: ESC'ye basınca cevabı beklemeden kapanır
        threading.Thread(target=calis, daemon=True).start()
        return gelecek
