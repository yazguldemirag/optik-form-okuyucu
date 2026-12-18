import os
import sys
import json
import cv2
import numpy as np
import on_isleme


VARSAYILAN_ESIK = 0.55


def json_yukle(dosya_yolu):
    with open(dosya_yolu, "r", encoding="utf-8") as f:
        return json.load(f)


def dairesel_maske_olustur(yukseklik, genislik, yaricap_x, yaricap_y):
    y_ind, x_ind = np.ogrid[:yukseklik, :genislik]
    merkez_y = (yukseklik - 1) / 2.0
    merkez_x = (genislik - 1) / 2.0
    norm = ((x_ind - merkez_x) / max(1.0, yaricap_x)) ** 2 + (
        (y_ind - merkez_y) / max(1.0, yaricap_y)
    ) ** 2
    return norm <= 1.0


def doluluk_oranlarini_hesapla(temiz_ikili, koord):
    h, w = temiz_ikili.shape[:2]
    rx = int(round(koord["yaricap_oran_x"] * w * 0.72))
    ry = int(round(koord["yaricap_oran_y"] * h * 0.72))

    sonuclar = {}
    for soru_no, siklar in koord["sorular"].items():
        oranlar = {}
        for harf, konum in siklar.items():
            cx = int(round(konum["x_oran"] * w))
            cy = int(round(konum["y_oran"] * h))
            x1 = max(0, cx - rx)
            x2 = min(w, cx + rx + 1)
            y1 = max(0, cy - ry)
            y2 = min(h, cy + ry + 1)

            dilim = temiz_ikili[y1:y2, x1:x2]
            dh, dw = dilim.shape[:2]
            maske = dairesel_maske_olustur(dh, dw, rx, ry)
            secili_pikseller = dilim[maske]
            dolu_piksel = int(np.sum(secili_pikseller > 0))
            toplam_piksel = int(secili_pikseller.size)
            oran = dolu_piksel / float(toplam_piksel) if toplam_piksel > 0 else 0.0
            oranlar[harf] = round(oran, 4)
        sonuclar[soru_no] = oranlar
    return sonuclar


def cevaplari_belirle(doluluklar, esik=VARSAYILAN_ESIK):
    secimler = {}
    for soru_no, oranlar in doluluklar.items():
        esik_ustu = [h for h, o in oranlar.items() if o >= esik]
        if len(esik_ustu) == 0:
            secimler[soru_no] = "BOŞ"
        elif len(esik_ustu) > 1:
            secimler[soru_no] = "ÇİFT İŞARET"
        else:
            secimler[soru_no] = max(oranlar, key=oranlar.get)
    return secimler


def puanla(secimler, cevap_anahtari):
    dogru = 0
    yanlis = 0
    bos = 0
    cift = 0
    detay = {}

    for soru_no, dogru_sik in cevap_anahtari.items():
        tahmin = secimler.get(soru_no, "BOŞ")
        if tahmin == "BOŞ":
            bos += 1
            durum = "BOŞ"
        elif tahmin == "ÇİFT İŞARET":
            cift += 1
            durum = "ÇİFT"
        elif tahmin == dogru_sik:
            dogru += 1
            durum = "DOĞRU"
        else:
            yanlis += 1
            durum = "YANLIŞ"
        detay[soru_no] = {
            "tahmin": tahmin,
            "dogru_sik": dogru_sik,
            "durum": durum,
        }

    toplam = len(cevap_anahtari)
    puan = round((dogru / float(toplam)) * 100.0, 1) if toplam > 0 else 0.0
    return {
        "dogru": dogru,
        "yanlis": yanlis,
        "bos": bos,
        "cift": cift,
        "toplam": toplam,
        "puan": puan,
        "detay": detay,
    }


def sonuc_gorselini_ciz(hizali_renkli, koord, degerlendirme, esik):
    cikti = hizali_renkli.copy()
    h, w = cikti.shape[:2]
    r = int(round(koord["yaricap_oran_x"] * w * 1.05))

    yesil = (46, 160, 67)
    kirmizi = (40, 40, 220)
    turuncu = (0, 145, 255)

    for soru_no, bilgi in degerlendirme["detay"].items():
        dogru_sik = bilgi["dogru_sik"]
        tahmin = bilgi["tahmin"]
        durum = bilgi["durum"]

        dogru_konum = koord["sorular"][soru_no][dogru_sik]
        dx = int(round(dogru_konum["x_oran"] * w))
        dy = int(round(dogru_konum["y_oran"] * h))

        if durum == "DOĞRU":
            cv2.circle(cikti, (dx, dy), r, yesil, 4)
        elif durum == "YANLIŞ":
            yanlis_konum = koord["sorular"][soru_no][tahmin]
            yx = int(round(yanlis_konum["x_oran"] * w))
            yy = int(round(yanlis_konum["y_oran"] * h))
            cv2.circle(cikti, (yx, yy), r, kirmizi, 4)
            cv2.circle(cikti, (dx, dy), r, yesil, 2)
        elif durum == "BOŞ":
            cv2.circle(cikti, (dx, dy), r, turuncu, 3)
        elif durum == "ÇİFT":
            cv2.putText(
                cikti,
                "CIFT",
                (w - 115, dy + 7),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                kirmizi,
                2,
            )
            cv2.circle(cikti, (dx, dy), r, yesil, 2)

    ust_metin = (
        f"Puan: {degerlendirme['puan']}  "
        f"D:{degerlendirme['dogru']} Y:{degerlendirme['yanlis']} "
        f"B:{degerlendirme['bos']} C:{degerlendirme['cift']}  "
        f"(Esik:{esik:.2f})"
    )
    cv2.rectangle(cikti, (0, 0), (w, 46), (30, 30, 30), -1)
    cv2.putText(
        cikti,
        ust_metin,
        (20, 31),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.72,
        (255, 255, 255),
        2,
    )
    return cikti


def form_oku(dosya_yolu, koord, cevap_anahtari, esik=VARSAYILAN_ESIK):
    islem = on_isleme.goruntu_isle(dosya_yolu)
    doluluklar = doluluk_oranlarini_hesapla(islem["temiz"], koord)
    secimler = cevaplari_belirle(doluluklar, esik=esik)
    degerlendirme = puanla(secimler, cevap_anahtari)
    gorsel = sonuc_gorselini_ciz(islem["hizali_renkli"], koord, degerlendirme, esik)
    return {
        "doluluklar": doluluklar,
        "secimler": secimler,
        "degerlendirme": degerlendirme,
        "gorsel": gorsel,
    }


def main():
    koord = json_yukle("form_koordinatlari.json")
    etiket = json_yukle(os.path.join("test_verileri", "test_etiketleri.json"))
    cevap_anahtari = etiket["cevap_anahtari"]

    esik = VARSAYILAN_ESIK
    if len(sys.argv) >= 2:
        try:
            esik = float(sys.argv[1])
            dosyalar = sys.argv[2:]
        except ValueError:
            dosyalar = sys.argv[1:]
    else:
        dosyalar = []

    if not dosyalar:
        uzantilar = (".jpg", ".jpeg", ".png")
        dosyalar = sorted(
            os.path.join("test_verileri", d)
            for d in os.listdir("test_verileri")
            if d.lower().endswith(uzantilar)
        )

    os.makedirs("ciktilar", exist_ok=True)
    for yol in dosyalar:
        ad = os.path.splitext(os.path.basename(yol))[0]
        sonuc = form_oku(yol, koord, cevap_anahtari, esik=esik)
        cikti_yolu = os.path.join("ciktilar", f"{ad}_sonuc.png")
        cv2.imwrite(cikti_yolu, sonuc["gorsel"])
        d = sonuc["degerlendirme"]
        print(
            f"{ad:26s} | Puan: {d['puan']:5.1f} | "
            f"D:{d['dogru']} Y:{d['yanlis']} B:{d['bos']} C:{d['cift']} -> {cikti_yolu}"
        )


if __name__ == "__main__":
    main()