# Ajan Dünyası

## Yeni: köy (K1, görüntü denemesi)

```powershell
.\.venv\Scripts\python.exe koy.py
```

Yalnızca görünüş: köy haritası ve dolaşan 3 karakter. Boşluk duraklatır, E yer adlarını açıp kapatır, ESC çıkar.
Dosyalar: `koy_harita.py` (harita, yol bulma), `koy.py` (çizim, yürüme).
Çizimler: `varliklar/` içindeki Kenney "Tiny Town" ve "Tiny Dungeon" paketleri (CC0, her paketin `License.txt` dosyasında).

Aşağıdaki bölümler ilk sürüme (`main.py`) aittir.

Küçük bir 2B dünyada yaşayan ajanlar. İki beyin var:

- **Sahte beyin** (varsayılan): basit kurallar ve elle yazılmış cümleler. Hızlıdır, yapay zekâ yoktur.
- **Yerel model** (`--model`): Ollama üzerinde `qwen3.5:9b`. Konuşmaları ve kararları model üretir.

## Yerel modelle çalıştırma

```powershell
.\.venv\Scripts\python.exe main.py --model
```

- Ollama açık olmalı. Model ekran kartı belleğinin büyük kısmını kullanır; oyun gibi ağır programları kapat.
- İlk cevap, model belleğe yüklenirken uzun sürer (ilk denemede yaklaşık 90 sn). Sonrakiler birkaç saniye.
- Oyun yavaştır: iki denemede 70 tur 7,5 dakika ve 3,3 dakika sürdü; ajanlar ne kadar karşılaşırsa o kadar yavaşlar.
- Modele yalnızca o an yapılabilecek eylemler sunulur. Konuşan ajan 3 tur geçmeden yeniden konuşamaz (`istem.py` > `KONUSMA_ARASI`).
- Her kararın gerekçesi günlük dosyasında `düşünüyor` satırlarında durur.
- Örnek kayıtlar: `kayitlar/ornek-model-oyunu.log` (iyileştirmeden önce), `kayitlar/ornek-model-oyunu-2.log` (sonra)
- Model boş kalınca 10 dakika sonra bellekten çıkar.

## Sahte beyinle çalıştırma

```powershell
.\.venv\Scripts\python.exe main.py
```

```powershell
.\.venv\Scripts\python.exe main.py 158
```

**158 numaralı oyun** (yukarı oka iki kez bas, hızlansın):
- 242. tur: Ali açken Can son porsiyonu alır. Ali'nin Can'a güveni düşer.
- 442. tur: Can "açım" der, Ali'nin elinde yemek vardır ama **vermez.**

Kural ya da cümle değiştirirsen aynı numara farklı bir oyun üretir. Bu davranış seyrektir.

| Tuş | İş |
|---|---|
| Ajana ya da kartına tıkla (1, 2, 3) | Karakter kartı, güven, son düşünce, hafıza |
| P (ajan seçiliyken) | Modele gidecek metni `kayitlar/` içine yazar |
| Boşluk | Duraklat |
| Yukarı / aşağı | Hızlandır / yavaşlat |
| Y / K | Tanrı modu: yemek gönder / kıtlık |
| ESC | Çık |

Her oyunun günlüğü `kayitlar/` klasörüne yazılır.

## Dosyalar (okuma sırası)

| Dosya | Ne yapar |
|---|---|
| `ajan.py` | Karakter kartı, açlık, envanter, hafıza, güven |
| `beyin.py` | Sahte beyin: gözlemden kuralla karar üretir |
| `yz_beyin.py` | Gerçek beyin: modele ne zaman sorulacağı ve Ollama bağlantısı |
| `istem.py` | Modele giden metin ve cevabın çözülmesi. `python istem.py` örnek basar |
| `dunya.py` | Harita, kurallar, algı. Durumu yalnızca burası değiştirir |
| `gunluk.py` | Olay ve konuşma kaydı |
| `cizim.py` | pygame çizimi |
| `main.py` | Tur döngüsü ve tuşlar |

## Deney için oynanacak ayarlar

- `dunya.py`: `YEMEK_ARALIGI`, `YEMEK_MIKTARI`, `BASLANGIC_YEMEGI`
- `main.py` > `ajanlari_olustur`: karakter kartları ve başlangıç açlığı

Karakter kartları sahte beyni **etkilemez**; yalnızca yerel modele gönderilir.
