# Optik Form Okuyucu

**Ders:** Dijital Görüntü Çözümleme — Mehmet Akif Ersoy Üniversitesi (2026–2027 Güz)  
**Hazırlayan:** Yazgül Demirağ (`2312506020`)

Kurşun kalemle doldurulmuş 10 soru × 5 şık (A–E) düzenindeki optik cevap kağıdının telefon fotoğrafından işaretli şıkları okuyan, cevap anahtarıyla karşılaştırıp puanlayan görüntü işleme projesidir. Tüm uygulama `optik_form_projesi.py` dosyasında **171 satır** ve **yorum satırsız** olarak toplanmıştır.

## Sistem Akışı (`optik_form_projesi.py`)

1. **Şablon ve Koordinat Üretimi (`sablon_olustur`):** Yazdırılabilir A4 PDF şablonu (`optik_form_sablon.pdf`) ile her şıkkın 0.0–1.0 arası normalize koordinatlarını (`form_koordinatlari.json`) oluşturur.
2. **Görüntü Yükleme ve Gri Tonlama (`goruntu_yukle`, `on_isle`):** Türkçe karakter içeren dosya yollarında hata vermemesi için `np.fromfile` + `cv2.imdecode` ile görüntüyü okur ve `cv2.cvtColor` ile gri tona çevirir.
3. **Eşikleme (`esikle`):** `GaussianBlur((5,5))` sonrası global Otsu eşikleme ile yerel Adaptif (Mean ve Gaussian, `blockSize=101, C=18`) eşiklemeyi hesaplar. Gölge ve ışık farklarına karşı dayanıklı olduğu için ana işlemde Adaptif Mean kullanılır.
4. **Köşe Tespiti ve Perspektif Düzeltme (`noktalar_sirala`, `kose_bul`, `on_isle`):** Formun dört köşesindeki 12×12 mm siyah kareleri kontur alanı, en-boy oranı (`0.65–1.55`) ve doluluk (`>= 0.70`) filtreleriyle bulup `cv2.warpPerspective` ile formu `800 × 1095` boyutuna düzleştirir.
5. **Morfolojik Temizleme (`on_isle`):** Elips çekirdekli **Açma (`3×3`)** ile küçük nokta gürültülerini temizler, **Kapama (`5×5`)** ile karalanmış şık içindeki boşlukları doldurur.
6. **Doluluk Ölçümü ve Karar (`doluluk_hesapla`, `cevaplari_sec`):** NumPy dilimleme ile her şıkkı keser; basılı çember çizgisini hariç tutmak için yarıçapı `0.72` ile küçültülmüş dairesel maske uygular. Doluluk oranı eşiği (`0.55`) geçen şık sayısına göre `BOŞ`, `ÇİFT İŞARET` veya tek şık kararı verir.
7. **Puanlama ve Görselleştirme (`degerlendir_ve_ciz`):** Cevap anahtarıyla karşılaştırıp puanı hesaplar; doğruları yeşil, yanlışları kırmızı, boş soruların doğru şıkkını turuncu daireyle işaretleyip `ciktilar/<ad>_sonuc.png` olarak kaydeder.

## Kullanılan Yöntemler

| Aşama | Derste İşlenen Fonksiyonlar | Ek Araç ve Nedeni |
| :--- | :--- | :--- |
| Şablon Üretimi | Sabit ızgara koordinatları | `reportlab` (OpenCV vektörel PDF üretmediği için) |
| Görüntü Yükleme | `cv2.cvtColor` | `np.fromfile` + `cv2.imdecode` (Türkçe dosya yolu desteği için) |
| Eşikleme | `cv2.threshold` (Otsu), `cv2.adaptiveThreshold` (Mean, Gaussian) | `cv2.GaussianBlur` (eşikleme öncesi gürültü yumuşatma) |
| Hizalama | `cv2.resize` | `cv2.findContours`, `cv2.minAreaRect`, `cv2.getPerspectiveTransform`, `cv2.warpPerspective` (eğik fotoğrafı düzleştirmek için) |
| Morfoloji | `cv2.morphologyEx` (Açma, Kapama) | — |
| Okuma ve Puanlama | NumPy indeksleme ve dilimleme | Dairesel maske (`np.ogrid`, `0.72` ölçek — çember kenarını dışlamak için) |

## Deney Sonuçları

| Görüntü | Tür | Puan | D / Y / B / C |
| :--- | :--- | :---: | :---: |
| `gercek_1_normal` | Gerçek (düz) | `80.0` | 8 / 2 / 0 / 0 |
| `gercek_2_hafif_silnmis` | Gerçek (silinmiş/hafif) | `50.0` | 5 / 1 / 1 / 3 |
| `gercek_3_bulanik` | Gerçek (bulanık) | `80.0` | 8 / 2 / 0 / 0 |
| `gercek_4_golgeli` | Gerçek (sert gölge) | `50.0` | 5 / 1 / 0 / 4 |
| `test_1_normal` | Sentetik | `80.0` | 8 / 2 / 0 / 0 |
| `test_2_hafif_ve_silinmis` | Sentetik | `70.0` | 7 / 0 / 2 / 1 |
| `test_3_golgeli_egik` | Sentetik | `90.0` | 9 / 1 / 0 / 0 |
| `test_4_bos_ve_cift` | Sentetik | `30.0` | 3 / 0 / 4 / 3 |

- **Eşik analizi (80 soru):** `0.10–0.90` arası yapılan taramada `0.55–0.85` aralığında **%91.2** (73/80), `0.90` eşiğinde **%92.5** (74/80) doğruluk elde edildi.
- **Gözlenen sınırlar:** `gercek_2_hafif_silnmis` görüntüsünde adaptif eşikleme (`C=18`) silgi izlerini de yerel kontrasta göre koyu saydı; `gercek_4_golgeli` görüntüsünde keskin güneş–gölge sınırı B sütunu üzerinden geçtiği için 4 soruda yanlış çift işaret oluştu.

## Çalıştırma

```bash
pip install opencv-python numpy matplotlib reportlab
python optik_form_projesi.py
```

Tek bir görüntü çalıştırmak için:

```bash
python optik_form_projesi.py test_verileri/test_1_normal.jpg
```

## Örnek Çıktılar





## Kod (`optik_form_projesi.py` — 171 satır)

```python
import os
import sys
import json
import cv2
import numpy as np
import matplotlib
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
SORU_SAYISI = 10
SIK_HARFLERI = ["A", "B", "C", "D", "E"]
SAYFA_W, SAYFA_H = A4
KOSE_BOYUT = 12 * mm
FORM_SOL, FORM_SAG = 25 * mm, SAYFA_W - 25 * mm
FORM_UST, FORM_ALT = SAYFA_H - 48 * mm, 30 * mm
DAIRE_R = 4.2 * mm
ILK_Y, SATIR_A = FORM_UST - 32 * mm, 18 * mm
ILK_X, SUTUN_A = FORM_SOL + 44 * mm, 22 * mm
HEDEF_W, HEDEF_H = 800, 1095
VARSAYILAN_ESIK = 0.55
def sablon_olustur(pdf_yolu="optik_form_sablon.pdf", json_yolu="form_koordinatlari.json"):
    font_dizin = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    f_norm, f_kal = os.path.join(font_dizin, "DejaVuSans.ttf"), os.path.join(font_dizin, "DejaVuSans-Bold.ttf")
    if os.path.exists(f_norm) and os.path.exists(f_kal):
        pdfmetrics.registerFont(TTFont("DejaVu", f_norm))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", f_kal))
        fn, fk = "DejaVu", "DejaVu-Bold"
    else:
        fn, fk = "Helvetica", "Helvetica-Bold"
    c = canvas.Canvas(pdf_yolu, pagesize=A4)
    c.setFont(fk, 15)
    c.drawCentredString(SAYFA_W / 2, SAYFA_H - 22 * mm, "OPTİK CEVAP FORMU")
    c.setFont(fn, 10)
    c.drawString(FORM_SOL, SAYFA_H - 34 * mm, "Ad Soyad: _____________________________")
    c.drawString(FORM_SOL + 92 * mm, SAYFA_H - 34 * mm, "Öğrenci No: ___________________")
    c.setFillColorRGB(0, 0, 0)
    for x, y in [(FORM_SOL, FORM_UST - KOSE_BOYUT), (FORM_SAG - KOSE_BOYUT, FORM_UST - KOSE_BOYUT), (FORM_SOL, FORM_ALT), (FORM_SAG - KOSE_BOYUT, FORM_ALT)]:
        c.rect(x, y, KOSE_BOYUT, KOSE_BOYUT, stroke=0, fill=1)
    c.setFont(fk, 12)
    for j, harf in enumerate(SIK_HARFLERI):
        c.drawCentredString(ILK_X + j * SUTUN_A, ILK_Y + 13 * mm, harf)
    kutu_w, kutu_h = FORM_SAG - FORM_SOL, FORM_UST - FORM_ALT
    koord = {"soru_sayisi": SORU_SAYISI, "sik_harfleri": SIK_HARFLERI, "yaricap_oran_x": round(DAIRE_R / kutu_w, 5), "yaricap_oran_y": round(DAIRE_R / kutu_h, 5), "sorular": {}}
    c.setLineWidth(1.2)
    for s in range(1, SORU_SAYISI + 1):
        y = ILK_Y - (s - 1) * SATIR_A
        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.setFont(fk, 11)
        c.drawRightString(ILK_X - 14 * mm, y - 3.5, f"{s}.")
        siklar = {}
        c.setFillColorRGB(1, 1, 1)
        for j, harf in enumerate(SIK_HARFLERI):
            x = ILK_X + j * SUTUN_A
            c.circle(x, y, DAIRE_R, stroke=1, fill=1)
            siklar[harf] = {"x_oran": round((x - FORM_SOL) / kutu_w, 5), "y_oran": round((FORM_UST - y) / kutu_h, 5)}
        koord["sorular"][str(s)] = siklar
    c.save()
    with open(json_yolu, "w", encoding="utf-8") as f:
        json.dump(koord, f, ensure_ascii=False, indent=2)
    return koord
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
def kose_bul(esik):
    alan_g = esik.shape[0] * esik.shape[1]
    konturlar, _ = cv2.findContours(esik, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    adaylar = []
    for k in konturlar:
        a = cv2.contourArea(k)
        _, _, w, h = cv2.boundingRect(k)
        if h > 0 and alan_g * 0.0005 <= a <= alan_g * 0.05 and 0.65 <= w / float(h) <= 1.55 and a / float(w * h) >= 0.70:
            adaylar.append((a, k))
    adaylar.sort(key=lambda t: t[0], reverse=True)
    if len(adaylar) < 4:
        raise ValueError(f"4 köşe karesi bulunamadı ({len(adaylar)})")
    merkez, kutular = [], []
    for _, k in adaylar[:4]:
        m = cv2.moments(k)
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
def on_isle(yol):
    ham = goruntu_yukle(yol)
    _, _, k_esik = esikle(cv2.cvtColor(ham, cv2.COLOR_BGR2GRAY))
    hedef = np.array([[0, 0], [HEDEF_W - 1, 0], [HEDEF_W - 1, HEDEF_H - 1], [0, HEDEF_H - 1]], dtype="float32")
    hizali = cv2.warpPerspective(ham, cv2.getPerspectiveTransform(kose_bul(k_esik), hedef), (HEDEF_W, HEDEF_H))
    otsu, mean, gauss = esikle(cv2.cvtColor(hizali, cv2.COLOR_BGR2GRAY))
    acma = cv2.morphologyEx(mean, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    temiz = cv2.morphologyEx(acma, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return hizali, otsu, mean, gauss, acma, temiz
def doluluk_hesapla(temiz, koord):
    h, w = temiz.shape[:2]
    rx, ry = int(round(koord["yaricap_oran_x"] * w * 0.72)), int(round(koord["yaricap_oran_y"] * h * 0.72))
    sonuc = {}
    for sno, siklar in koord["sorular"].items():
        sonuc[sno] = {}
        for harf, k in siklar.items():
            cx, cy = int(round(k["x_oran"] * w)), int(round(k["y_oran"] * h))
            dilim = temiz[max(0, cy - ry):min(h, cy + ry + 1), max(0, cx - rx):min(w, cx + rx + 1)]
            yi, xi = np.ogrid[:dilim.shape[0], :dilim.shape[1]]
            maske = ((xi - (dilim.shape[1] - 1) / 2.0) / max(1.0, rx)) ** 2 + ((yi - (dilim.shape[0] - 1) / 2.0) / max(1.0, ry)) ** 2 <= 1.0
            pik = dilim[maske]
            sonuc[sno][harf] = round(float(np.sum(pik > 0)) / pik.size, 4) if pik.size else 0.0
    return sonuc
def cevaplari_sec(doluluk, esik=VARSAYILAN_ESIK):
    secim = {}
    for sno, oranlar in doluluk.items():
        ustu = [h for h, o in oranlar.items() if o >= esik]
        secim[sno] = "BOŞ" if len(ustu) == 0 else ("ÇİFT İŞARET" if len(ustu) > 1 else max(oranlar, key=oranlar.get))
    return secim
def degerlendir_ve_ciz(hizali, koord, secim, anahtar, esik):
    cikti, (h, w) = hizali.copy(), hizali.shape[:2]
    r = int(round(koord["yaricap_oran_x"] * w * 1.05))
    d = y = b = c = 0
    for sno, dogru_h in anahtar.items():
        tah = secim.get(sno, "BOŞ")
        dx, dy = int(round(koord["sorular"][sno][dogru_h]["x_oran"] * w)), int(round(koord["sorular"][sno][dogru_h]["y_oran"] * h))
        if tah == "BOŞ":
            b += 1
            cv2.circle(cikti, (dx, dy), r, (0, 145, 255), 3)
        elif tah == "ÇİFT İŞARET":
            c += 1
            cv2.putText(cikti, "CIFT", (w - 115, dy + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 220), 2)
            cv2.circle(cikti, (dx, dy), r, (46, 160, 67), 2)
        elif tah == dogru_h:
            d += 1
            cv2.circle(cikti, (dx, dy), r, (46, 160, 67), 4)
        else:
            y += 1
            tx, ty = int(round(koord["sorular"][sno][tah]["x_oran"] * w)), int(round(koord["sorular"][sno][tah]["y_oran"] * h))
            cv2.circle(cikti, (tx, ty), r, (40, 40, 220), 4)
            cv2.circle(cikti, (dx, dy), r, (46, 160, 67), 2)
    puan = round((d / float(len(anahtar))) * 100.0, 1) if anahtar else 0.0
    cv2.rectangle(cikti, (0, 0), (w, 46), (30, 30, 30), -1)
    cv2.putText(cikti, f"Puan: {puan}  D:{d} Y:{y} B:{b} C:{c}  (Esik:{esik:.2f})", (20, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2)
    return cikti, puan, d, y, b, c
def main():
    koord = json.load(open("form_koordinatlari.json", encoding="utf-8")) if os.path.exists("form_koordinatlari.json") else sablon_olustur()
    anahtar = json.load(open(os.path.join("test_verileri", "test_etiketleri.json"), encoding="utf-8"))["cevap_anahtari"]
    os.makedirs("ciktilar", exist_ok=True)
    dosyalar = sys.argv[1:] or sorted(os.path.join("test_verileri", d) for d in os.listdir("test_verileri") if d.lower().endswith((".jpg", ".jpeg", ".png")))
    for yol in dosyalar:
        ad = os.path.splitext(os.path.basename(yol))[0]
        hizali, _, _, _, _, temiz = on_isle(yol)
        secim = cevaplari_sec(doluluk_hesapla(temiz, koord), VARSAYILAN_ESIK)
        gorsel, puan, d, y, b, c = degerlendir_ve_ciz(hizali, koord, secim, anahtar, VARSAYILAN_ESIK)
        cv2.imwrite(os.path.join("ciktilar", f"{ad}_sonuc.png"), gorsel)
        print(f"{ad:26s} | Puan: {puan:5.1f} | D:{d} Y:{y} B:{b} C:{c}")
if __name__ == "__main__":
    main()
```
