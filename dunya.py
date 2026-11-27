"""Dünya: harita ve kurallar. Ekranla ilgili hiçbir şey bilmez (pygame kullanmaz)."""

from collections import deque

DUVAR = "#"
ZEMIN = "."

# Her karakter bir kare. Duvardaki boşluklar (".") kapıdır.
HARITA = [
    "####################",
    "#........#.........#",
    "#........#.........#",
    "#..................#",
    "#........#.........#",
    "#........#.........#",
    "####.#########.#####",
    "#..................#",
    "#..................#",
    "####.#########.#####",
    "#........#.........#",
    "#........#.........#",
    "#........#.........#",
    "####################",
]

GENISLIK = len(HARITA[0])
YUKSEKLIK = len(HARITA)

# Oda adı -> (sol x, üst y, genişlik, yükseklik), kare cinsinden.
ODALAR = {
    "Yatakhane": (1, 1, 8, 5),
    "Yemekhane": (10, 1, 9, 5),
    "Koridor": (1, 7, 18, 2),
    "Depo": (1, 10, 8, 3),
    "Avlu": (10, 10, 9, 3),
}

# Kıtlık ayarları. Deney yaparken bunlarla oyna.
BASLANGIC_YEMEGI = {"Yemekhane": 3, "Depo": 2}
YEMEK_ARALIGI = 40  # kaç turda bir Yemekhane'ye yemek gelir
YEMEK_MIKTARI = 2  # 3 ajana 40 turda yaklaşık 3 porsiyon gerekir: bilerek az
EN_FAZLA_YEMEK = 2  # bir ajanın taşıyabileceği
ACLIK_SINIRI = 100
YEMEK_DOYURUR = 40
EN_UZUN_SOZ = 200


def gecilebilir(x, y):
    """Bu kareye girilebilir mi? Harita dışı ve duvar: hayır."""
    return 0 <= x < GENISLIK and 0 <= y < YUKSEKLIK and HARITA[y][x] != DUVAR


def oda_adi(x, y):
    """Karenin bulunduğu odanın adı; kapı, duvar ve harita dışı için None."""
    for ad, (ox, oy, g, yk) in ODALAR.items():
        if ox <= x < ox + g and oy <= y < oy + yk:
            return ad
    return None


def oda_merkezi(ad):
    ox, oy, g, yk = ODALAR[ad]
    return (ox + g // 2, oy + yk // 2)


def yol_bul(baslangic, bitis):
    """En kısa yol (BFS). Başlangıç hariç kare listesi; yol yoksa boş liste."""
    onceki = {baslangic: None}
    kuyruk = deque([baslangic])
    while kuyruk:
        kare = kuyruk.popleft()
        if kare == bitis:
            yol = []
            while kare != baslangic:
                yol.append(kare)
                kare = onceki[kare]
            return yol[::-1]
        x, y = kare
        for komsu in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if komsu not in onceki and gecilebilir(*komsu):
                onceki[komsu] = kare
                kuyruk.append(komsu)
    return []


def yakin_mi(a, b):
    """Birbirini görüp duyabilirler mi? Aynı oda; kapıdaysa en fazla 1 kare uzaklık."""
    oda_a, oda_b = oda_adi(a.x, a.y), oda_adi(b.x, b.y)
    if oda_a is not None and oda_a == oda_b:
        return True
    return abs(a.x - b.x) + abs(a.y - b.y) <= 1


class Dunya:
    """Oyunun o anki durumu. Durumu değiştirmenin tek yolu bu sınıftır."""

    def __init__(self, ajanlar):
        self.ajanlar = ajanlar
        self.tur = 0
        self.yemek = {oda: BASLANGIC_YEMEGI.get(oda, 0) for oda in ODALAR}

    def gozlem(self, ajan, tuket=True):
        """Ajanın bildikleri: bulunduğu yer, duydukları, hafızası. Başkasının içi yok.

        tuket=False: yalnızca bakmak için; duyulanlar silinmez.
        """
        oda = oda_adi(ajan.x, ajan.y)
        duyulanlar = list(ajan.duyulanlar)
        if tuket:
            ajan.duyulanlar = []
        return {
            "tur": self.tur,
            "oda": oda,
            "odalar": list(ODALAR),
            "oda_yemegi": self.yemek.get(oda, 0),
            "aclik": ajan.aclik,
            "yemek": ajan.yemek,
            "gorulenler": [
                {"ad": d.ad, "bayildi": d.bayildi}
                for d in self.ajanlar
                if d is not ajan and yakin_mi(ajan, d)
            ],
            "duyulanlar": duyulanlar,
            "sozlerim": ajan.sozlerim[-3:],
            "hafiza": ajan.hafiza[-8:],
            "iliskiler": dict(ajan.iliskiler),
        }

    def _taniklar(self, *haric):
        """İlk verilen ajanı görebilen, ayık, diğer ajanlar."""
        return [d for d in self.ajanlar if d not in haric and not d.bayildi and yakin_mi(haric[0], d)]

    # --- tanrı modu ---

    def yemek_gonder(self, miktar=3):
        self.yemek["Yemekhane"] += miktar
        return f"TANRI MODU: Yemekhane'ye {miktar} porsiyon gönderildi."

    def kitlik(self):
        self.yemek = {oda: 0 for oda in self.yemek}
        return "TANRI MODU: odalardaki bütün yemek yok oldu."

    def uygula(self, ajan, karar):
        """Kararı denetler, geçerliyse uygular. (başarılı mı, açıklama, duyanlar) döner."""
        if ajan.bayildi:
            return False, "baygın", []
        if not isinstance(karar, dict):
            return False, "karar sözlük değil", []
        eylemler = {
            "git": self._git,
            "al": self._al,
            "ye": self._ye,
            "ver": self._ver,
            "konus": self._konus,
            "bekle": self._bekle,
        }
        eylem = karar.get("eylem")
        if not isinstance(eylem, str) or eylem not in eylemler:
            return False, "bilinmeyen eylem", []
        return eylemler[eylem](ajan, karar)

    def zaman_ilerlet(self):
        """Tur sonu: açlık artar, yemek gelir. Olan önemli olayların listesini döner."""
        self.tur += 1
        olaylar = []
        for ajan in self.ajanlar:
            if ajan.bayildi:
                continue
            ajan.aclik = min(ACLIK_SINIRI, ajan.aclik + 1)
            if ajan.aclik >= ACLIK_SINIRI:
                ajan.bayildi, ajan.hedef = True, None
                ajan.hatirla(self.tur, "Açlıktan bayıldım.")
                olaylar.append(f"{ajan.ad} açlıktan bayıldı.")
        if self.tur % YEMEK_ARALIGI == 0:
            self.yemek["Yemekhane"] += YEMEK_MIKTARI
            olaylar.append(f"Yemekhane'ye {YEMEK_MIKTARI} porsiyon yemek geldi.")
        return olaylar

    # --- eylemler ---

    def _git(self, ajan, karar):
        hedef = karar.get("hedef")
        if not isinstance(hedef, str) or hedef not in ODALAR:
            return False, "böyle bir oda yok", []
        merkez = oda_merkezi(hedef)
        yol = yol_bul((ajan.x, ajan.y), merkez)
        if yol:
            ajan.x, ajan.y = yol[0]  # turda tek kare
        # shortcut: ajanlar aynı karede durabilir, çarpışma kuralı gerekirse eklenecek
        vardi = (ajan.x, ajan.y) == merkez
        ajan.hedef = None if vardi else hedef
        return True, "vardı" if vardi else "yolda", []

    def _al(self, ajan, karar):
        oda = oda_adi(ajan.x, ajan.y)
        if self.yemek.get(oda, 0) <= 0:
            return False, "burada yemek yok", []
        if ajan.yemek >= EN_FAZLA_YEMEK:
            return False, "daha fazla taşıyamaz", []
        self.yemek[oda] -= 1
        ajan.yemek += 1
        ajan.hedef = None
        if self.yemek[oda] == 0:  # son porsiyon: aç ve eli boş tanıklar bunu unutmaz
            for tanik in self._taniklar(ajan):
                if tanik.yemek == 0 and tanik.aclik >= ACLIK_SINIRI // 2:
                    tanik.guven_degistir(ajan.ad, -2)
                    tanik.hatirla(self.tur, f"Ben açken {ajan.ad} son porsiyonu aldı.")
        return True, f"{oda} içinden 1 porsiyon aldı", []

    def _ye(self, ajan, karar):
        if ajan.yemek <= 0:
            return False, "yiyecek bir şeyi yok", []
        ajan.yemek -= 1
        ajan.aclik = max(0, ajan.aclik - YEMEK_DOYURUR)
        ajan.hedef = None
        return True, "yemek yedi", []

    def _ver(self, ajan, karar):
        alici = next((d for d in self.ajanlar if d.ad == karar.get("hedef") and d is not ajan), None)
        if alici is None or not yakin_mi(ajan, alici):
            return False, "o kişi yakında değil", []
        if ajan.yemek <= 0:
            return False, "verecek yemeği yok", []
        if alici.bayildi:  # baygın olan verileni hemen yer ve ayılır
            alici.bayildi = False
            alici.aclik = ACLIK_SINIRI - YEMEK_DOYURUR
            ajan.yemek -= 1
            ajan.hedef = None
            self._paylasimi_hatirla(ajan, alici, "beni bayılmışken kurtardı", 5)
            return True, f"{alici.ad} adlı kişiye yemek verip ayılttı", []
        if alici.yemek >= EN_FAZLA_YEMEK:
            return False, "alıcının yeri yok", []
        ajan.yemek -= 1
        alici.yemek += 1
        ajan.hedef = None
        self._paylasimi_hatirla(ajan, alici, "bana yemek verdi", 3)
        return True, f"{alici.ad} adlı kişiye 1 porsiyon verdi", []

    def _paylasimi_hatirla(self, veren, alici, ne_yapti, puan):
        alici.guven_degistir(veren.ad, puan)
        alici.hatirla(self.tur, f"{veren.ad} {ne_yapti}.")
        veren.hatirla(self.tur, f"{alici.ad} adlı kişiye yemek verdim.")
        for tanik in self._taniklar(veren, alici):
            tanik.guven_degistir(veren.ad, 1)
            tanik.hatirla(self.tur, f"{veren.ad}, {alici.ad} ile yemeğini paylaştı.")

    def _konus(self, ajan, karar):
        soz = karar.get("soz")
        if not isinstance(soz, str) or not soz.strip():
            return False, "boş söz", []
        soz = " ".join(soz.split())[:EN_UZUN_SOZ]
        duyanlar = [d for d in self.ajanlar if d is not ajan and not d.bayildi and yakin_mi(ajan, d)]
        for dinleyen in duyanlar:
            dinleyen.duyulanlar.append({"kim": ajan.ad, "soz": soz})
            dinleyen.hatirla(self.tur, f'{ajan.ad} dedi: "{soz}"')
        ajan.hatirla(self.tur, f'Ben dedim: "{soz}"')
        ajan.sozlerim.append((self.tur, soz))
        del ajan.sozlerim[:-3]
        return True, soz, [d.ad for d in duyanlar]

    def _bekle(self, ajan, karar):
        return True, "bekledi", []
