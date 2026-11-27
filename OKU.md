# Ajan Dünyası

## Köy (K4: yapay zekâ bağlı)

```powershell
.\.venv\Scripts\python.exe koy.py
```

```powershell
.\.venv\Scripts\python.exe koy.py --model
```

İlk komut **kural modu**: hızlıdır, kimse konuşmaz. `--model` ile kararların bir kısmını ve konuşmaları yerel model (`qwen3.5:9b`, Ollama) üretir.

### Model ne zaman devreye girer?
| An | Modelin seçimi |
|---|---|
| Görev ilanı | katıl / katılma (yaralı, çok yorgun, çok aç olana sorulmaz) |
| Zafer | lider: eşit / emeğe göre / yaralıya fazla / kendime fazla |
| Payını az bulan | itiraz / sus |
| İtiraz | lider: telafi (kesesinden verir) / açıkla / umursama |
| Akşam, handa ya da kuyuda (yer başına günde bir) | iki kişi sırayla: dostça / sıradan / sitem |
| Savaşta canı azalınca | kal / kaç |
| İyileştirirken birden çok yaralı varsa | kimi |

Her seçimle birlikte bir cümle söyler. **Altın hesabı, savaş hesabı ve güven puanları kuralda kalır.** Model cevap vermezse ya da anlaşılmazsa o karar kurala düşer. Beklerken oyun zamanı durur, pencere donmaz.

- **L** tuşu konuşmaları tam metin gösterir. Gerekçeler (`düşünüyor` satırları) `kayitlar/koy-*.log` dosyasında.
- **Model modunda ağır oyunları kapat.** World of Warcraft açıkken yapılan denemede cevaplar 23-67 saniye sürdü, ilk cevap yaklaşık 3 dakika. Ekran kartı boşken ölçülen eski sürede cevaplar 3,5-8 saniyeydi (o ölçüm eski küçük oyundaydı).
- Küçük modelin Türkçesi yer yer bozuk.

### İncelemeye nereden başlanır?
1. `koy_karar.py`: karakterlerin kural kararları
2. `koy_model.py`: modele giden metin (`istem_olustur`) ve karakter kartları (`KARTLAR`)
3. `koy_ekonomi.py`: paylaşım, tepki, itiraz
4. `koy_gorev.py`, `koy_savas.py`, `koy_hayat.py`: görev, savaş, köy kuralları
5. `koy_motor.py`: model beklerken pencerenin donmaması

- **6 köylü:** Ali (Savaşçı), Ayşe (Şifacı), Can (Avcı), Kerem (Büyücü), Baran (Baltacı), Zeynep (Otacı).
- **İhtiyaçlar:** açlık, enerji, can. Enerjisi biten olduğu yerde sızar.
- **Gün:** iş, 12-14 ve 19-21 handa yemek, akşam dinlenme, gece uyku. 1x hızda bir oyun saati 8 saniye.
- **Kiler:** handaki ortak yemek. Ayşe, Can ve Zeynep 2,4 saatlik işte 0-3 porsiyon getirir.
- **Ruh hali:** 50 + düşünceler. 30'un altına düşen işe gitmez, 40'a çıkınca toparlanır.
- **Görev:** sabah 09:00'da panoya asılır, 14:00'te mağara önünde toplanılır. Gönüllülerden en çok 4, en az 3 kişi gider. Liderlik sırayla geçer. Görevden iki gün sonra yenisi asılır.
- **Görevler (kolaydan zora):** Sıçan istilası, Karanlık geçit, Örümcek yuvası, Tepegöz; sonra başa döner.
- **Savaş:** sıra tabanlı, mağara ekranında izlenir. Savaş başlayınca hız 1x olur. Köy o sırada yaşamaya devam eder.
- **Ölüm yok:** yere serilen ağır yaralı döner. Canı %40'ın altında olan işe gitmez, evinde yatar.

### Altın ve paylaşım
- Altın yalnızca zaferde gelir; **seferin lideri paylaştırır**. Tarzı özelliğinden gelir: Ayşe eşit böler, artanı en çok hırpalanana verir. Ali eşit böler, kaçana az verir. Kerem ve Can kendine fazla ayırır. Baran vurulan hasara göre, Zeynep yaralıya fazla verir.
- Herkes payını kendi beklentisiyle karşılaştırır (en çok darbeyi yiyen, iyileştiren daha fazlasını bekler).
- Altın demircide harcanır: silah (+2 hasar, 3 seviye), zırh (-2 alınan hasar, 2 seviye), iksir (canı %30'un altında içilir, en çok 2).
- Görev listesi başa döndükçe canavarlar güçlenir, ödül artar.

### Güven (-10 ile +10)
| Artıran | Azaltan |
|---|---|
| İyileştirilmek, birlikte zafer, hakkından fazla pay | Az pay, liderin kendine fazla ayırması |
| Birlikte yemek (yavaş, en çok +3) | Savaşta kaçan, gruba alınmamak, yenilgide lider |
| | Sağlamken gelmeyen (yaralananlar ve yenilenler kırılır) |

Etkisi: güveni -4 ve altında olan, o kişi liderken gruba girmez. Lider güvendiğini gruba öncelikle alır ve kin tuttuğuna az pay verebilir. Şifacı güvendiğine öncelik verir. Güvenmediğiyle aynı sofra keyif kaçırır.

| Tuş | İş |
|---|---|
| Köylüye ya da kartına tıkla (1-6) | İhtiyaçlar, eşya, güven, özellik, "neden böyle hissediyor" |
| L | Konuşmalar |
| I | Güven tablosu: kim kime ne kadar güveniyor |
| B | Tanrı modu: sıradaki zaferin ödülüne 60 altın ekle |
| V | Savaş sırasında mağara / köy görünümü |
| Boşluk | Duraklat |
| Yukarı / aşağı | Hız: 1x-16x |
| G / T | Tanrı modu: görev ilan et / sıradaki göreve güçlü canavar gönder |
| Y / K | Tanrı modu: kilere yemek gönder / kilerdeki yemek bozulsun |
| E | Yer adları |
| ESC | Çık |
Olaylar `kayitlar/koy-<tarih>.log` dosyasına yazılır.
Dosyalar: `koy_harita.py` (harita, yol bulma), `koy_hayat.py` (köy kuralları), `koy_gorev.py` (görev döngüsü), `koy_savas.py` (savaş), `koy_karar.py` (karar anları; K4'te model buraya bağlanacak), `koy.py`, `koy_savas_ekrani.py`, `koy_cizim_araclari.py` (çizim). Altın tarafı: `koy_ekonomi.py` (ödül, paylaşım tepkileri, alışveriş).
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
