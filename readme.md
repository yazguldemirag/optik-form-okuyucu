# Optik Form Okuyucu

**Ders:** Dijital Görüntü Çözümleme — Mehmet Akif Ersoy Üniversitesi (2026–2027 Güz)  
**Hazırlayan:** Yazgül Demirağ (`2312506020`)

Kurşun kalemle doldurulmuş optik cevap formlarının telefon fotoğrafından şık dairelerini **sabit koordinat dosyasına bağlı kalmadan otomatik olarak tespit eden**, işaretli şıkları okuyan ve varsa cevap anahtarıyla karşılaştırıp puanlayan görüntü işleme projesidir. Tüm uygulama `optik_form_projesi.py` dosyasında **195 satır** ve **yorum satırsız** olarak toplanmıştır.

## Sistem Akışı (`optik_form_projesi.py`)

1. **Görüntü Yükleme (`goruntu_yukle`):** Türkçe karakterli dosya yollarında hata vermemesi için `np.fromfile` + `cv2.imdecode` kullanır.
2. **Eşikleme (`esikle`):** `GaussianBlur((5,5))` sonrası global Otsu ile yerel Adaptif (Mean ve Gaussian, `blockSize=101, C=18`) eşiklemeyi hesaplar.
3. **3 Kademeli Hizalama (`formu_hizala`, `kose_kare_bul`, `kagit_dortgeni_bul`):**
   - Önce `minAreaRect` doluluğu `>= 0.82` ve `4–6` köşeli **4 siyah köşe karesini** arar (`kose_kare`) — bu şart dolu dairelerin (`≈ 0.785`) kare sanılmasını engeller.
   - Köşe karesi yoksa `Canny + approxPolyDP` ile en büyük kağıt dörtgenini bulur (`kagit_dortgeni`).
   - İkisi de yoksa görüntüyü `cv2.resize` ile doğrudan `800 × 1095` boyutuna ölçekler (`dogrudan_olcek`).
4. **Morfolojik Temizleme (`on_isle`):** Adaptif Mean çıktısına elips çekirdekli **Açma (`3×3`)** ve **Kapama (`5×5`)** uygulayarak gürültüleri siler ve karalama içi boşlukları kapatır.
5. **Otomatik Şık Tespiti (`otomatik_sik_bul`):** `form_koordinatlari.json` kullanmadan `cv2.findContours` ile çemberleri en-boy (`0.72–1.38`), yuvarlaklık (`>= 0.50`) ve medyan yarıçapa göre filtreler; **y** eksenine göre satırlara (sorulara), **x** eksenine göre sütunlara (`A, B, C, ...`) sıralar. Baskın şık sayısı otomatik bulunur.
6. **Doluluk Ölçümü ve Karar (`doluluk_ve_sec`):** NumPy dilimleme ve yarıçapı `0.72` ile küçültülmüş dairesel maske ile çember çizgisini hariç tutar; eşik (`0.55`) üstü şık sayısına göre `BOŞ`, `ÇİFT İŞARET` veya tek şık kararı verir.
7. **Puanlama ve Görselleştirme (`sonuc_ciz`):** Cevap anahtarı varsa D/Y/B/C ve puan hesaplar; yoksa tespit edilen soru sayısını ve okunan şıkları `ciktilar_genel/<ad>_genel.png` üzerine çizer.

## Kullanılan Yöntemler

| Aşama | Derste İşlenen Fonksiyonlar | Ek Araç ve Nedeni |
| :--- | :--- | :--- |
| Görüntü Yükleme | `cv2.cvtColor` | `np.fromfile` + `cv2.imdecode` (Türkçe dosya yolu desteği için) |
| Eşikleme | `cv2.threshold` (Otsu), `cv2.adaptiveThreshold` (Mean, Gaussian) | `cv2.GaussianBlur` (eşikleme öncesi gürültü yumuşatma) |
| Hizalama | `cv2.resize` | `cv2.findContours`, `cv2.minAreaRect`, `cv2.Canny`, `cv2.approxPolyDP`, `cv2.getPerspectiveTransform`, `cv2.warpPerspective` |
| Morfoloji | `cv2.morphologyEx` (Açma, Kapama) | — |
| Otomatik Okuma | NumPy indeksleme ve dilimleme | Yuvarlaklık filtresi (`4πA/P²`) ve dairesel maske (`np.ogrid`, `0.72` ölçek) |

## Deney Sonuçları (JSON Olmadan)

| Görüntü | Hizalama | Tespit | Puan / Sonuç |
| :--- | :---: | :---: | :---: |
| `gercek_1_normal` | `kose_kare` | 10 soru | `80.0` (D:8 Y:2 B:0 C:0) |
| `gercek_2_hafif_silnmis` | `kose_kare` | 10 soru | `50.0` (D:5 Y:1 B:1 C:3) |
| `gercek_3_bulanik` | `kose_kare` | 9 soru | `0.0` (D:0 Y:9 B:0 C:0) |
| `gercek_4_golgeli` | `kose_kare` | 7 soru | `28.6` (D:2 Y:4 B:0 C:0) |
| `test_1_normal` | `kose_kare` | 10 soru | `80.0` (D:8 Y:2 B:0 C:0) |
| `test_2_hafif_ve_silinmis` | `kose_kare` | 10 soru | `70.0` (D:7 Y:0 B:2 C:1) |
| `test_3_golgeli_egik` | `kose_kare` | 10 soru | `90.0` (D:9 Y:1 B:0 C:0) |
| `test_4_bos_ve_cift` | `kose_kare` | 10 soru | `30.0` (D:3 Y:0 B:4 C:3) |
| Farklı form (`12 soru × 4 şık`, köşe karesiz) | `dogrudan_olcek` | 12 soru | **12 / 12 tam doğru** |

- **Gözlenen sınırlar:** `gercek_3_bulanik` fotoğrafında bulanıklık 1 soru satırını eksik bıraktığı için soru numaraları kaydı ve sabit cevap anahtarıyla eşleşmede `0.0` çıktı. `gercek_4_golgeli` fotoğrafında keskin güneş–gölge sınırı 3 satırda çember konturunu bozdu. Yan yana çok sütunlu sınav formları ek sütun bölme mantığı gerektirir.

## Çalıştırma

```bash
pip install opencv-python numpy
python optik_form_projesi.py
```

Farklı bir tek fotoğraf üzerinde çalıştırmak için:

```bash
python optik_form_projesi.py yeni_form.jpg
```

## Örnek Çıktılar

<img src="eski_vs_yeni_karsilastirma.png" width="100%">
<img src="ciktilar/gercek_4_golgeli_karsilastirma.png" width="100%">
<img src="ciktilar/gercek_1_normal_sonuc.png" width="100%">
<img src="ciktilar/esik_analizi.png" width="100%">




## Kod (`optik_form_projesi.py` — 195 satır)

```python
import os
import sys
import json
import cv2
import numpy as np

HEDEF_W, HEDEF_H = 800, 1095
VARSAYILAN_ESIK = 0.55

def goruntu_yukle(yol):
    goruntu = cv2.imdecode(np.fromfile(yol, dtype=np.uint8), cv2.IMREAD_COLOR)
    if goruntu is None:
        raise FileNotFoundError(f"Görüntü okunamadı: {yol}")
    return goruntu

def esikle(gri):
    bul = cv2.GaussianBlur(gri, (5, 5), 0)
    _, otsu = cv2.threshold(bul, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    mean = cv2.adaptiveThreshold(bul, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 101, 18)
    gauss = cv2.adaptiveThreshold(bul, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 101, 18)
    return otsu, mean, gauss

def noktalar_sirala(pts):
    pts = np.array(pts, dtype="float32")
    s, d = pts.sum(axis=1), np.diff(pts, axis=1)
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], dtype="float32")

def kose_kare_bul(esik):
    alan_g = esik.shape[0] * esik.shape[1]
    konturlar, _ = cv2.findContours(esik, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    adaylar = []
    for k in konturlar:
        a = cv2.contourArea(k)
        (_, _), (rw, rh), _ = cv2.minAreaRect(k)
        if rw > 0 and rh > 0 and alan_g * 0.0005 <= a <= alan_g * 0.05 and 0.65 <= rw / rh <= 1.55 and a / (rw * rh) >= 0.82 and 4 <= len(cv2.approxPolyDP(k, 0.04 * cv2.arcLength(k, True), True)) <= 6:
            adaylar.append((a, k))
    adaylar.sort(key=lambda t: t[0], reverse=True)
    if len(adaylar) < 4:
        return None
    merkez, kutular = [], []
    for _, k in adaylar[:4]:
        m = cv2.moments(k)
        if m["m00"] == 0:
            return None
        merkez.append([m["m10"] / m["m00"], m["m01"] / m["m00"]])
        kutular.append(cv2.boxPoints(cv2.minAreaRect(k)))
    m_arr = np.array(merkez, dtype="float32")
    sirali = noktalar_sirala(m_arr)
    dis, kull = np.zeros((4, 2), dtype="float32"), set()
    for i in range(4):
        idx = min((j for j in range(4) if j not in kull), key=lambda j: np.linalg.norm(m_arr[j] - sirali[i]))
        kull.add(idx)
        dis[i] = noktalar_sirala(kutular[idx])[i]
    return dis

def kagit_dortgeni_bul(gri):
    kenar = cv2.Canny(cv2.GaussianBlur(gri, (5, 5), 0), 50, 150)
    konturlar, _ = cv2.findContours(kenar, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    alan_g = gri.shape[0] * gri.shape[1]
    for k in sorted(konturlar, key=cv2.contourArea, reverse=True)[:5]:
        a = cv2.contourArea(k)
        if a < alan_g * 0.25:
            continue
        cevre = cv2.arcLength(k, True)
        yaklasik = cv2.approxPolyDP(k, 0.02 * cevre, True)
        if len(yaklasik) == 4:
            return noktalar_sirala(yaklasik.reshape(4, 2))
    return None

def formu_hizala(ham):
    gri = cv2.cvtColor(ham, cv2.COLOR_BGR2GRAY)
    _, _, k_esik = esikle(gri)
    koseler = kose_kare_bul(k_esik)
    yontem = "kose_kare"
    if koseler is None:
        koseler = kagit_dortgeni_bul(gri)
        yontem = "kagit_dortgeni"
    if koseler is not None:
        hedef = np.array([[0, 0], [HEDEF_W - 1, 0], [HEDEF_W - 1, HEDEF_H - 1], [0, HEDEF_H - 1]], dtype="float32")
        hizali = cv2.warpPerspective(ham, cv2.getPerspectiveTransform(koseler, hedef), (HEDEF_W, HEDEF_H))
        return hizali, yontem
    return cv2.resize(ham, (HEDEF_W, HEDEF_H)), "dogrudan_olcek"

def on_isle(yol):
    ham = goruntu_yukle(yol)
    hizali, yontem = formu_hizala(ham)
    otsu, mean, gauss = esikle(cv2.cvtColor(hizali, cv2.COLOR_BGR2GRAY))
    acma = cv2.morphologyEx(mean, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    temiz = cv2.morphologyEx(acma, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return hizali, temiz, yontem

def otomatik_sik_bul(temiz):
    h, w = temiz.shape[:2]
    konturlar, _ = cv2.findContours(temiz, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    daireler = []
    for k in konturlar:
        x, y, kw, kh = cv2.boundingRect(k)
        if kh < 14 or kw < 14 or kw > w * 0.14 or kh > h * 0.14:
            continue
        if not (0.72 <= kw / float(kh) <= 1.38):
            continue
        alan = cv2.contourArea(k)
        cevre = cv2.arcLength(k, True)
        if cevre == 0:
            continue
        yuvarlaklik = 4 * np.pi * alan / (cevre * cevre)
        if yuvarlaklik >= 0.50 and alan >= 180:
            daireler.append((x + kw / 2.0, y + kh / 2.0, (kw + kh) / 4.0))
    if not daireler:
        return {}
    ort_r = float(np.median([d[2] for d in daireler]))
    filtreli = [d for d in daireler if 0.60 * ort_r <= d[2] <= 1.45 * ort_r]
    filtreli.sort(key=lambda d: d[1])
    satirlar = []
    for d in filtreli:
        if not satirlar or abs(d[1] - satirlar[-1][0][1]) > ort_r * 1.15:
            satirlar.append([d])
        else:
            satirlar[-1].append(d)
    sayilar = [len(s) for s in satirlar if len(s) >= 2]
    if not sayilar:
        return {}
    baskin_sik = max(set(sayilar), key=sayilar.count)
    temiz_satirlar = [sorted(s, key=lambda d: d[0]) for s in satirlar if len(s) == baskin_sik]
    sonuc = {}
    for i, satir in enumerate(temiz_satirlar, 1):
        sonuc[str(i)] = {chr(65 + j): (int(round(cx)), int(round(cy)), int(round(r))) for j, (cx, cy, r) in enumerate(satir)}
    return sonuc

def doluluk_ve_sec(temiz, soru_haritasi, esik=VARSAYILAN_ESIK):
    h, w = temiz.shape[:2]
    oranlar, secimler = {}, {}
    for sno, siklar in soru_haritasi.items():
        oranlar[sno] = {}
        for harf, (cx, cy, r) in siklar.items():
            ri = max(3, int(round(r * 0.72)))
            dilim = temiz[max(0, cy - ri):min(h, cy + ri + 1), max(0, cx - ri):min(w, cx + ri + 1)]
            yi, xi = np.ogrid[:dilim.shape[0], :dilim.shape[1]]
            maske = ((xi - (dilim.shape[1] - 1) / 2.0) / float(ri)) ** 2 + ((yi - (dilim.shape[0] - 1) / 2.0) / float(ri)) ** 2 <= 1.0
            pik = dilim[maske]
            oranlar[sno][harf] = round(float(np.sum(pik > 0)) / pik.size, 4) if pik.size else 0.0
        ustu = [h_ for h_, o in oranlar[sno].items() if o >= esik]
        secimler[sno] = "BOŞ" if len(ustu) == 0 else ("ÇİFT İŞARET" if len(ustu) > 1 else max(oranlar[sno], key=oranlar[sno].get))
    return oranlar, secimler

def sonuc_ciz(hizali, soru_haritasi, secimler, anahtar=None, esik=VARSAYILAN_ESIK):
    cikti, (h, w) = hizali.copy(), hizali.shape[:2]
    d = y = b = c = 0
    for sno, siklar in soru_haritasi.items():
        tah = secimler.get(sno, "BOŞ")
        if anahtar and sno in anahtar and anahtar[sno] in siklar:
            dogru = anahtar[sno]
            dx, dy, dr = siklar[dogru]
            rr = int(round(dr * 1.08))
            if tah == "BOŞ":
                b += 1
                cv2.circle(cikti, (dx, dy), rr, (0, 145, 255), 3)
            elif tah == "ÇİFT İŞARET":
                c += 1
                cv2.putText(cikti, "CIFT", (w - 110, dy + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 220), 2)
                cv2.circle(cikti, (dx, dy), rr, (46, 160, 67), 2)
            elif tah == dogru:
                d += 1
                cv2.circle(cikti, (dx, dy), rr, (46, 160, 67), 4)
            else:
                y += 1
                tx, ty, tr = siklar[tah]
                cv2.circle(cikti, (tx, ty), int(round(tr * 1.08)), (40, 40, 220), 4)
                cv2.circle(cikti, (dx, dy), rr, (46, 160, 67), 2)
        elif tah in siklar:
            tx, ty, tr = siklar[tah]
            cv2.circle(cikti, (tx, ty), int(round(tr * 1.08)), (220, 120, 20), 3)
    puan = round((d / float(len(soru_haritasi))) * 100.0, 1) if anahtar and soru_haritasi else None
    cv2.rectangle(cikti, (0, 0), (w, 46), (30, 30, 30), -1)
    metin = f"Puan:{puan} D:{d} Y:{y} B:{b} C:{c} ({len(soru_haritasi)} soru)" if puan is not None else f"Tespit edilen: {len(soru_haritasi)} soru (Esik:{esik:.2f})"
    cv2.putText(cikti, metin, (18, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 255, 255), 2)
    return cikti, puan, d, y, b, c

def main():
    anahtar_yol = os.path.join("test_verileri", "test_etiketleri.json")
    anahtar = json.load(open(anahtar_yol, encoding="utf-8"))["cevap_anahtari"] if os.path.exists(anahtar_yol) else None
    os.makedirs("ciktilar_genel", exist_ok=True)
    dosyalar = sys.argv[1:] or sorted(os.path.join("test_verileri", d) for d in os.listdir("test_verileri") if d.lower().endswith((".jpg", ".jpeg", ".png")))
    for yol in dosyalar:
        ad = os.path.splitext(os.path.basename(yol))[0]
        hizali, temiz, yontem = on_isle(yol)
        harita = otomatik_sik_bul(temiz)
        _, secimler = doluluk_ve_sec(temiz, harita, VARSAYILAN_ESIK)
        gorsel, puan, d, y, b, c = sonuc_ciz(hizali, harita, secimler, anahtar, VARSAYILAN_ESIK)
        cv2.imwrite(os.path.join("ciktilar_genel", f"{ad}_genel.png"), gorsel)
        ozet = f"Puan:{puan:5.1f} D:{d} Y:{y} B:{b} C:{c}" if puan is not None else f"Cevaplar:{secimler}"
        print(f"{ad:26s} | {yontem:14s} | {len(harita):2d} soru | {ozet}")
        cv2.imshow(ad, cv2.resize(gorsel, (520, 710)))
        cv2.waitKey(0)
    cv2.destroyAllWindows()
if __name__ == "__main__":
    main()
```
