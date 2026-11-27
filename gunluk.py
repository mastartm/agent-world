"""Günlük: olay ve konuşmaları bellekte tutar, istenirse dosyaya da yazar."""

from datetime import datetime
from pathlib import Path


class Gunluk:
    def __init__(self, klasor=None):
        self.satirlar = []  # (tür, metin)
        self.dosya = None
        if klasor is not None:
            Path(klasor).mkdir(parents=True, exist_ok=True)
            self.dosya = Path(klasor) / f"oyun-{datetime.now():%Y-%m-%d-%H%M%S}.log"

    def yaz(self, tur, tip, metin):
        satir = f"[tur {tur:4}] {metin}"
        self.satirlar.append((tip, satir))
        if self.dosya:
            with open(self.dosya, "a", encoding="utf-8") as f:
                f.write(satir + "\n")
