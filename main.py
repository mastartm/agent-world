"""Giriş noktası: dünyayı kurar, tur döngüsünü çalıştırır.

    python main.py             sahte beyin, rastgele oyun
    python main.py 158         sahte beyin, 158 numaralı oyun (tekrar izlenebilir)
    python main.py --model     yerel yapay zekâ modeli (Ollama açık olmalı)
"""

import random
import sys
from concurrent.futures import Future
from pathlib import Path

import pygame

import beyin
import cizim
import dunya
import istem
import yz_beyin
from ajan import Ajan
from gunluk import Gunluk

TUR_SURESI_MS = 400
BALON_TURU = 6  # konuşma balonu kaç tur ekranda kalır
KAYIT_KLASORU = Path(__file__).parent / "kayitlar"


def ajanlari_olustur():
    kartlar = [
        ("Ali", "Yatakhane", (192, 70, 60), "temkinli, az güvenen",
         "kimseye muhtaç kalmamak", "açken sinirlenir", 20),
        ("Ayşe", "Yemekhane", (60, 100, 180), "sıcak, uzlaştırıcı",
         "kimsenin aç kalmaması", "hayır diyemez", 10),
        ("Can", "Avlu", (226, 168, 40), "meraklı, dağınık",
         "her odada ne olduğunu bilmek", "sır tutamaz", 35),
    ]
    return [
        Ajan(ad, *dunya.oda_merkezi(oda), renk, mizac=mizac, amac=amac, zaaf=zaaf, aclik=aclik)
        for ad, oda, renk, mizac, amac, zaaf, aclik in kartlar
    ]


def tur_adimlari(oyun, gunluk, balonlar, dusunceler, karar_ver=beyin.karar):
    """Bir turu oynatır. Model cevabı beklenirken düşünen ajanın adını yield eder.

    Ajanlar sırayla oynar: her biri öncekinin yaptığını görür.
    """
    for ajan in oyun.ajanlar:
        if ajan.bayildi:
            continue
        secim = karar_ver(ajan, oyun.gozlem(ajan))
        modelden = isinstance(secim, Future)
        if modelden:
            while not secim.done():
                yield ajan.ad
            secim = secim.result()
        if secim.get("hata"):
            gunluk.yaz(oyun.tur, "red", f"{ajan.ad}: modele ulaşılamadı ({secim['hata']})")
        if "dusunce" in secim:  # modele sorulmayan turlarda eski düşünce kalır
            dusunceler[ajan.ad] = secim["dusunce"]
            if modelden and secim["dusunce"]:
                gunluk.yaz(oyun.tur, "dusunce", f"{ajan.ad} düşünüyor [{secim['eylem']}]: {secim['dusunce']}")
        basarili, aciklama, duyanlar = oyun.uygula(ajan, secim)
        if not basarili:
            gunluk.yaz(oyun.tur, "red", f"{ajan.ad}: '{secim.get('eylem')}' reddedildi ({aciklama})")
        elif secim["eylem"] == "konus":
            kime = ", ".join(duyanlar) or "kimse duymadı"
            gunluk.yaz(oyun.tur, "soz", f"{ajan.ad} ({kime}): {aciklama}")
            balonlar[ajan.ad] = (aciklama, oyun.tur + BALON_TURU)
        elif secim["eylem"] in ("al", "ye", "ver"):
            gunluk.yaz(oyun.tur, "olay", f"{ajan.ad} {aciklama}.")
    for olay in oyun.zaman_ilerlet():
        gunluk.yaz(oyun.tur, "dunya", olay)


def tur_oynat(oyun, gunluk, balonlar, dusunceler, karar_ver=beyin.karar):
    """Bir turu sonuna kadar oynatır (ekransız kullanım)."""
    for _ in tur_adimlari(oyun, gunluk, balonlar, dusunceler, karar_ver):
        pygame.time.wait(50)


def main():
    argumanlar = sys.argv[1:]
    model_acik = "--model" in argumanlar
    numara = next((a for a in argumanlar if a.isdigit()), None)
    if numara:
        random.seed(int(numara))  # sahte beyinde aynı numara + aynı tuşlar = aynı oyun
    model = yz_beyin.ModelBeyni() if model_acik else None
    karar_ver = model.karar if model else beyin.karar

    pygame.init()
    ekran = pygame.display.set_mode(cizim.EKRAN_BOYUTU)
    pygame.display.set_caption("Ajan Dünyası")
    yazi = cizim.yazi_tipleri()
    saat = pygame.time.Clock()
    oyun = dunya.Dunya(ajanlari_olustur())
    gunluk = Gunluk(KAYIT_KLASORU)
    balonlar = {}  # ad -> (söz, biteceği tur)
    dusunceler = {}  # ad -> son kararın gerekçesi
    secili = None  # ayrıntısı açık ajan

    calisiyor, duraklatildi, gecen_ms, tur_suresi = True, False, 0, TUR_SURESI_MS
    tur_isi, dusunen, bekleme_ms = None, None, 0  # yarım kalan tur ve cevabı beklenen ajan
    while calisiyor:
        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                calisiyor = False
            elif olay.type == pygame.KEYDOWN:
                if olay.key == pygame.K_ESCAPE:
                    calisiyor = False
                elif olay.key == pygame.K_SPACE:
                    duraklatildi = not duraklatildi
                elif olay.key == pygame.K_UP:
                    tur_suresi = max(50, tur_suresi // 2)
                elif olay.key == pygame.K_DOWN:
                    tur_suresi = min(1600, tur_suresi * 2)
                elif olay.key == pygame.K_y:
                    gunluk.yaz(oyun.tur, "dunya", oyun.yemek_gonder())
                elif olay.key == pygame.K_k:
                    gunluk.yaz(oyun.tur, "dunya", oyun.kitlik())
                elif olay.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    tiklanan = oyun.ajanlar[olay.key - pygame.K_1]
                    secili = None if secili is tiklanan else tiklanan
                elif olay.key == pygame.K_p and secili is not None:
                    metin = istem.istem_olustur(secili, oyun.gozlem(secili, tuket=False))
                    KAYIT_KLASORU.mkdir(parents=True, exist_ok=True)
                    dosya = KAYIT_KLASORU / f"istem-{secili.ad}.txt"
                    dosya.write_text(metin, encoding="utf-8")
                    gunluk.yaz(oyun.tur, "dunya", f"Modele gidecek metin yazıldı: kayitlar/{dosya.name}")
            elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
                tiklanan = cizim.tiklanan_ajan(oyun, olay.pos)
                secili = None if tiklanan is secili else tiklanan

        adim_ms = saat.tick(30)
        gecen_ms += adim_ms
        if tur_isi is None and gecen_ms >= tur_suresi and not duraklatildi:
            gecen_ms = 0
            tur_isi = tur_adimlari(oyun, gunluk, balonlar, dusunceler, karar_ver)
        # duraklatılsa da başlamış tur tamamlanır
        if tur_isi is not None:
            onceki = dusunen
            dusunen = next(tur_isi, None)
            bekleme_ms = bekleme_ms + adim_ms if dusunen and dusunen == onceki else 0
            if dusunen is None:
                tur_isi = None

        if model:
            durum = f"YEREL MODEL ({yz_beyin.MODEL})  |  çağrı: {model.cagri}"
            if dusunen:
                durum += f"  |  {dusunen} düşünüyor... {bekleme_ms // 1000} sn"
        else:
            durum = "SAHTE BEYİN (hazır cümleler)  |  ajana tıkla: ayrıntı, P: model metnini yaz"
        cizim.ciz(ekran, yazi, oyun, gunluk, balonlar, duraklatildi, secili, dusunceler, durum)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
