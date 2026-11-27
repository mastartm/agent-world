"""Ajan: karakter kartı ve durum. Karar vermez; kararı beyin.py verir."""

from dataclasses import dataclass, field


@dataclass
class Ajan:
    ad: str
    x: int
    y: int
    renk: tuple

    # Karakter kartı. Sahte beyin bunları OKUMAZ; gerçek modele gönderilecek (5. aşama).
    mizac: str = ""
    amac: str = ""
    zaaf: str = ""

    # Dünyadaki durum: yalnızca dunya.py değiştirir.
    hedef: str | None = None  # gitmekte olduğu oda
    aclik: int = 0  # 0 tok, 100 bayılır
    yemek: int = 0  # envanterdeki porsiyon
    bayildi: bool = False
    duyulanlar: list = field(default_factory=list)  # son sırasından beri duydukları

    sozlerim: list = field(default_factory=list)  # (tur, söz): kendi son sözleri

    # Yaşadıklarından oluşan kısım: karakterin "gelişmesi" burada birikir.
    hafiza: list = field(default_factory=list)
    iliskiler: dict = field(default_factory=dict)  # ad -> güven (-10 .. +10)

    def hatirla(self, tur, metin):
        self.hafiza.append(f"tur {tur}: {metin}")
        # shortcut: yalnızca son 30 anı tutulur; önemli anıyı seçme 7. aşamada
        del self.hafiza[:-30]

    def guven_degistir(self, kim, miktar):
        self.iliskiler[kim] = max(-10, min(10, self.iliskiler.get(kim, 0) + miktar))
