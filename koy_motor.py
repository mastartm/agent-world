"""Oyunu, model cevabı beklenirken pencere donmayacak şekilde ilerletir.

Kurallar ayrı bir iş parçacığında çalışır ama iki taraf asla AYNI ANDA çalışmaz:
ana döngü sıra verir ve oyun ya "bitti" ya da "modeli bekliyorum" diyene kadar durur.
Oyun yalnızca model beklerken (hiçbir şeyi değiştirmezken) çizim yapılır.
"""

import queue
import threading


class Motor:
    def __init__(self, koy):
        self.koy = koy
        self.dusunen = None  # cevabı beklenen köylünün adı
        self._komutlar = []  # tuşlardan gelen, sırası gelince oyunda çalışacak işler
        self._sira = queue.Queue()  # ana döngü -> oyun
        self._haber = queue.Queue()  # oyun -> ana döngü
        self._hazir = None  # beklenen cevap gelince işaretlenir
        threading.Thread(target=self._calis, daemon=True).start()

    # --- ana döngü tarafı ---

    def komut(self, is_):
        """Oyunu değiştiren bir işi sıraya koyar (örneğin tanrı modu tuşu)."""
        self._komutlar.append(is_)

    def ilerlet(self, sure):
        """Oyunu ilerletir. Model bekleniyorsa hemen döner ve oyun zamanı akmaz."""
        if self.dusunen is not None:
            if not self._hazir.is_set():
                return
            self.dusunen = None
            self._sira.put("devam")
        else:
            komutlar, self._komutlar = self._komutlar, []
            self._sira.put((komutlar, sure))
        tur, deger = self._haber.get()
        if tur == "bekliyor":
            self.dusunen, self._hazir = deger
        elif tur == "hata":
            raise deger

    # --- oyun tarafı ---

    def _calis(self):
        while True:
            komutlar, sure = self._sira.get()
            try:
                for is_ in komutlar:
                    is_()
                self.koy.ilerlet(sure)
                self._haber.put(("bitti", None))
            except BaseException as hata:  # ana döngüde görünsün
                self._haber.put(("hata", hata))

    def bekle(self, ad, is_):
        """ModelKarar bunu çağırır: yavaş işi yaparken sırayı ana döngüye verir."""
        hazir = threading.Event()
        self._haber.put(("bekliyor", (ad, hazir)))
        sonuc = is_()
        hazir.set()
        self._sira.get()  # ana döngü "devam" diyene kadar hiçbir şeyi değiştirme
        return sonuc
