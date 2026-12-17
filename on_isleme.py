import os
import sys
import cv2
import numpy as np
import matplotlib.pyplot as plt


HEDEF_GENISLIK = 800
HEDEF_YUKSEKLIK = 1095


def goruntu_yukle(dosya_yolu):
    veri = np.fromfile(dosya_yolu, dtype=np.uint8)
    goruntu = cv2.imdecode(veri, cv2.IMREAD_COLOR)
    if goruntu is None:
        raise FileNotFoundError(f"Görüntü okunamadı: {dosya_yolu}")
    return goruntu


def gri_cevir(goruntu):
    return cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)


def esikleme_karsilastir(gri):
    bul = cv2.GaussianBlur(gri, (5, 5), 0)
    _, otsu = cv2.threshold(bul, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    adaptif_mean = cv2.adaptiveThreshold(
        bul, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 101, 18
    )
    adaptif_gauss = cv2.adaptiveThreshold(
        bul, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 101, 18
    )
    return otsu, adaptif_mean, adaptif_gauss


def noktalari_sirala(noktalar):
    noktalar = np.array(noktalar, dtype="float32")
    sirali = np.zeros((4, 2), dtype="float32")
    toplam = noktalar.sum(axis=1)
    fark = np.diff(noktalar, axis=1)
    sirali[0] = noktalar[np.argmin(toplam)]
    sirali[2] = noktalar[np.argmax(toplam)]
    sirali[1] = noktalar[np.argmin(fark)]
    sirali[3] = noktalar[np.argmax(fark)]
    return sirali


def dis_kose_sec(kose_kutusu, konum_indeksi):
    noktalar = np.array(kose_kutusu, dtype="float32")
    toplam = noktalar.sum(axis=1)
    fark = np.diff(noktalar, axis=1)
    if konum_indeksi == 0:
        return noktalar[np.argmin(toplam)]
    if konum_indeksi == 1:
        return noktalar[np.argmin(fark)]
    if konum_indeksi == 2:
        return noktalar[np.argmax(toplam)]
    return noktalar[np.argmax(fark)]


def kose_karelerini_bul(esik_goruntu):
    yukseklik, genislik = esik_goruntu.shape[:2]
    goruntu_alani = yukseklik * genislik
    konturlar, _ = cv2.findContours(
        esik_goruntu, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    adaylar = []
    for k in konturlar:
        alan = cv2.contourArea(k)
        if alan < goruntu_alani * 0.0005 or alan > goruntu_alani * 0.05:
            continue
        x, y, w, h = cv2.boundingRect(k)
        if h == 0:
            continue
        en_boy = w / float(h)
        if en_boy < 0.65 or en_boy > 1.55:
            continue
        doluluk = alan / float(w * h)
        if doluluk < 0.70:
            continue
        adaylar.append((alan, k))

    adaylar.sort(key=lambda item: item[0], reverse=True)
    if len(adaylar) < 4:
        raise ValueError(f"4 köşe karesi bulunamadı (bulunan: {len(adaylar)})")

    secilen_merkezler = []
    secilen_dortgenler = []
    for _, kontur in adaylar[:4]:
        m = cv2.moments(kontur)
        cx = m["m10"] / m["m00"]
        cy = m["m01"] / m["m00"]
        secilen_merkezler.append([cx, cy])
        rect = cv2.minAreaRect(kontur)
        box = cv2.boxPoints(rect)
        secilen_dortgenler.append(box)

    merkez_arr = np.array(secilen_merkezler, dtype="float32")
    sirali_merkez = noktalari_sirala(merkez_arr)

    dis_koseler = np.zeros((4, 2), dtype="float32")
    kullanilan = set()
    for i in range(4):
        en_yakin_idx = None
        en_kucuk_mesafe = float("inf")
        for j in range(4):
            if j in kullanilan:
                continue
            mesafe = np.linalg.norm(merkez_arr[j] - sirali_merkez[i])
            if mesafe < en_kucuk_mesafe:
                en_kucuk_mesafe = mesafe
                en_yakin_idx = j
        kullanilan.add(en_yakin_idx)
        dis_koseler[i] = dis_kose_sec(secilen_dortgenler[en_yakin_idx], i)

    return dis_koseler


def formu_hizala(goruntu, koseler):
    hedef = np.array(
        [
            [0, 0],
            [HEDEF_GENISLIK - 1, 0],
            [HEDEF_GENISLIK - 1, HEDEF_YUKSEKLIK - 1],
            [0, HEDEF_YUKSEKLIK - 1],
        ],
        dtype="float32",
    )
    matris = cv2.getPerspectiveTransform(koseler, hedef)
    duz_goruntu = cv2.warpPerspective(
        goruntu, matris, (HEDEF_GENISLIK, HEDEF_YUKSEKLIK)
    )
    return cv2.resize(duz_goruntu, (HEDEF_GENISLIK, HEDEF_YUKSEKLIK))


def morfoloji_uygula(esik_goruntu):
    cekirdek_acma = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    cekirdek_kapama = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    acma = cv2.morphologyEx(esik_goruntu, cv2.MORPH_OPEN, cekirdek_acma)
    kapama = cv2.morphologyEx(acma, cv2.MORPH_CLOSE, cekirdek_kapama)
    return acma, kapama


def goruntu_isle(dosya_yolu):
    orijinal = goruntu_yukle(dosya_yolu)
    gri = gri_cevir(orijinal)
    _, _, kose_esik = esikleme_karsilastir(gri)
    koseler = kose_karelerini_bul(kose_esik)
    hizali_renkli = formu_hizala(orijinal, koseler)
    hizali_gri = gri_cevir(hizali_renkli)
    otsu, adaptif_mean, adaptif_gauss = esikleme_karsilastir(hizali_gri)
    acma, temiz = morfoloji_uygula(adaptif_mean)
    return {
        "orijinal": orijinal,
        "hizali_renkli": hizali_renkli,
        "hizali_gri": hizali_gri,
        "otsu": otsu,
        "adaptif_mean": adaptif_mean,
        "adaptif_gauss": adaptif_gauss,
        "acma": acma,
        "temiz": temiz,
        "koseler": koseler,
    }


def karsilastirma_kaydet(sonuc, baslik, cikti_yolu):
    fig, eksenler = plt.subplots(2, 3, figsize=(12, 9))
    fig.suptitle(baslik, fontsize=13, fontweight="bold")

    paneller = [
        (cv2.cvtColor(sonuc["hizali_renkli"], cv2.COLOR_BGR2RGB), "Hizalanmış Form", None),
        (sonuc["otsu"], "Otsu Eşikleme", "gray"),
        (sonuc["adaptif_mean"], "Adaptif (Mean)", "gray"),
        (sonuc["adaptif_gauss"], "Adaptif (Gaussian)", "gray"),
        (sonuc["acma"], "Morfoloji: Açma", "gray"),
        (sonuc["temiz"], "Morfoloji: Açma + Kapama", "gray"),
    ]

    for ax, (gorsel, ad, cmap) in zip(eksenler.flat, paneller):
        ax.imshow(gorsel, cmap=cmap)
        ax.set_title(ad, fontsize=10)
        ax.axis("off")

    plt.tight_layout()
    fig.savefig(cikti_yolu, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    if len(sys.argv) < 2:
        girdi_dizini = "test_verileri"
        uzantilar = (".jpg", ".jpeg", ".png")
        dosyalar = sorted(
            os.path.join(girdi_dizini, d)
            for d in os.listdir(girdi_dizini)
            if d.lower().endswith(uzantilar)
        )
    else:
        dosyalar = sys.argv[1:]

    os.makedirs("ciktilar", exist_ok=True)
    for yol in dosyalar:
        ad = os.path.splitext(os.path.basename(yol))[0]
        sonuc = goruntu_isle(yol)
        karsilastirma_yolu = os.path.join("ciktilar", f"{ad}_karsilastirma.png")
        hizali_yol = os.path.join("ciktilar", f"{ad}_hizali.png")
        temiz_yol = os.path.join("ciktilar", f"{ad}_temiz.png")
        karsilastirma_kaydet(sonuc, ad, karsilastirma_yolu)
        cv2.imwrite(hizali_yol, sonuc["hizali_renkli"])
        cv2.imwrite(temiz_yol, sonuc["temiz"])
        print(f"Tamamlandı: {ad} -> {karsilastirma_yolu}")


if __name__ == "__main__":
    main()