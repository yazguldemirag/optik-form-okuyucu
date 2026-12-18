import os
import json
import numpy as np
import matplotlib.pyplot as plt
import on_isleme
import optik_okuyucu


def gercek_etiketleri_olustur(etiket_veri):
    tanimlar = {s["dosya"]: s for s in etiket_veri["test_gorselleri"]}

    normal_isaretler = {
        "1": [("A", "normal")],
        "2": [("D", "normal")],
        "3": [("C", "normal")],
        "4": [("A", "normal")],
        "5": [("E", "normal")],
        "6": [("A", "normal")],
        "7": [("C", "normal")],
        "8": [("B", "normal")],
        "9": [("B", "normal")],
        "10": [("E", "normal")],
    }
    normal_beklenen = {k: v[0][0] for k, v in normal_isaretler.items()}

    hafif_isaretler = {
        "1": [("A", "normal")],
        "2": [("B", "silinmis"), ("D", "normal")],
        "3": [("C", "hafif")],
        "4": [("B", "normal")],
        "5": [],
        "6": [("A", "hafif")],
        "7": [("C", "normal"), ("D", "silinmis")],
        "8": [("A", "silinmis")],
        "9": [("B", "normal"), ("E", "normal")],
        "10": [("E", "hafif")],
    }
    hafif_beklenen = {
        "1": "A",
        "2": "D",
        "3": "C",
        "4": "B",
        "5": "BOŞ",
        "6": "A",
        "7": "C",
        "8": "BOŞ",
        "9": "ÇİFT İŞARET",
        "10": "E",
    }

    gercek_set = [
        ("gercek_1_normal", normal_isaretler, normal_beklenen),
        ("gercek_2_hafif_silnmis", hafif_isaretler, hafif_beklenen),
        ("gercek_2_hafif_silinmis", hafif_isaretler, hafif_beklenen),
        ("gercek_3_bulanik", normal_isaretler, normal_beklenen),
        ("gercek_4_golgeli", normal_isaretler, normal_beklenen),
    ]

    for kok, isaretler, beklenen in gercek_set:
        for uzanti in (".jpg", ".jpeg", ".png"):
            dosya = kok + uzanti
            yol = os.path.join("test_verileri", dosya)
            if os.path.exists(yol):
                tanimlar[dosya] = {
                    "dosya": dosya,
                    "isaretler": isaretler,
                    "beklenen_sonuc": beklenen,
                }
                break
    return tanimlar


def kategori_doluluklarini_topla(doluluklar, isaret_haritasi, kategori_kovalari):
    for soru_no, oranlar in doluluklar.items():
        durum_sozluk = {h: t for h, t in isaret_haritasi.get(soru_no, [])}
        for harf, oran in oranlar.items():
            tur = durum_sozluk.get(harf, "bos")
            kategori_kovalari[tur].append(oran)


def main():
    koord = optik_okuyucu.json_yukle("form_koordinatlari.json")
    etiket_veri = optik_okuyucu.json_yukle(
        os.path.join("test_verileri", "test_etiketleri.json")
    )
    tanimlar = gercek_etiketleri_olustur(etiket_veri)

    veri_kayitlari = []
    kategori_kovalari = {"normal": [], "hafif": [], "silinmis": [], "bos": []}

    for dosya, bilgi in sorted(tanimlar.items()):
        yol = os.path.join("test_verileri", dosya)
        if not os.path.exists(yol):
            continue
        islem = on_isleme.goruntu_isle(yol)
        doluluklar = optik_okuyucu.doluluk_oranlarini_hesapla(islem["temiz"], koord)
        veri_kayitlari.append((dosya, doluluklar, bilgi["beklenen_sonuc"]))
        kategori_doluluklarini_topla(doluluklar, bilgi["isaretler"], kategori_kovalari)

    esikler = np.round(np.arange(0.10, 0.91, 0.05), 2)
    dogruluklar = []
    toplam_soru = sum(len(b) for _, _, b in veri_kayitlari)

    print(f"Toplam test görüntüsü: {len(veri_kayitlari)} ({toplam_soru} soru)")
    print("-" * 46)
    print(f"{'Eşik':>6s} | {'Doğru Soru':>10s} | {'Doğruluk (%)':>12s}")
    print("-" * 46)

    for esik in esikler:
        dogru_sayisi = 0
        for _, doluluklar, beklenen in veri_kayitlari:
            secimler = optik_okuyucu.cevaplari_belirle(doluluklar, esik=float(esik))
            for soru_no, gercek in beklenen.items():
                if secimler.get(soru_no) == gercek:
                    dogru_sayisi += 1
        oran = (dogru_sayisi / float(toplam_soru)) * 100.0 if toplam_soru > 0 else 0.0
        dogruluklar.append(oran)
        print(f"{esik:6.2f} | {dogru_sayisi:4d} / {toplam_soru:<3d} | {oran:11.1f}%")

    en_yuksek = max(dogruluklar)
    en_iyi_esikler = [
        float(e) for e, d in zip(esikler, dogruluklar) if d == en_yuksek
    ]
    print("-" * 46)
    print(f"En yüksek doğruluk: %{en_yuksek:.1f} | En iyi eşik aralığı: {en_iyi_esikler}")

    print("\nKategori bazında ortalama doluluk oranları:")
    for ad in ("bos", "silinmis", "hafif", "normal"):
        degerler = kategori_kovalari[ad]
        if degerler:
            print(
                f"  {ad:8s}: ort={np.mean(degerler):.3f}  "
                f"min={np.min(degerler):.3f}  max={np.max(degerler):.3f}  (n={len(degerler)})"
            )

    os.makedirs("ciktilar", exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))

    ax1.plot(esikler, dogruluklar, marker="o", color="#1e3a5f", linewidth=2)
    ax1.axhline(en_yuksek, color="#0f766e", linestyle="--", linewidth=1)
    ax1.set_title("Doluluk Eşiği - Doğruluk Eğrisi")
    ax1.set_xlabel("Doluluk Eşiği")
    ax1.set_ylabel("Doğru Okuma Oranı (%)")
    ax1.set_ylim(0, 105)
    ax1.grid(True, alpha=0.3)

    etiketler = ["Boş", "Silinmiş", "Hafif", "Normal"]
    veriler = [
        kategori_kovalari["bos"],
        kategori_kovalari["silinmis"],
        kategori_kovalari["hafif"],
        kategori_kovalari["normal"],
    ]
    ax2.boxplot(veriler, tick_labels=etiketler, patch_artist=True)
    ax2.set_title("İşaret Türlerine Göre Doluluk Oranları")
    ax2.set_ylabel("Doluluk Oranı (0 - 1)")
    ax2.set_ylim(-0.05, 1.05)
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    grafik_yolu = os.path.join("ciktilar", "esik_analizi.png")
    fig.savefig(grafik_yolu, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"\nGrafik kaydedildi: {grafik_yolu}")


if __name__ == "__main__":
    main()