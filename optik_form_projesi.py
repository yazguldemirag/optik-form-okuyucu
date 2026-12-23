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
