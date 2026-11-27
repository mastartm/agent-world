# agent-world

Küçük bir 2B dünyada yaşayan yapay zekâ ajanları. Amaç, ajanların karakterlerinin davranışa nasıl yansıdığını ve kendi aralarında ne konuştuklarını gözlemek.

**Durum:** geliştirme aşamasında.

- **İlk sürüm (`main.py`):** 3 ajan, yemek kıtlığı, görme ve duyma, hafıza, güven. Sahte beyinle ya da yerel bir modelle (Ollama) çalışır.
- **Yeni yön, köy (`koy.py`):** Şimdilik yalnızca görünüş: köy haritası ve dolaşan 3 karakter. Köy hayatı, görevler ve model sonraki aşamalarda.

## Kurulum (Windows PowerShell, Python 3.12)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe koy.py
```

Ayrıntılar ve tuşlar: [OKU.md](OKU.md)

## Çizimler

[Kenney](https://kenney.nl) "Tiny Town" ve "Tiny Dungeon" paketleri, CC0. Lisans metinleri `varliklar/` içinde, her paketin `License.txt` dosyasında.
