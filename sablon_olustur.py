import os
import json
import matplotlib
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# Sabit form parametreleri (Adım 3 ve Adım 5'te kullanılacak referans değerler)
SORU_SAYISI = 10
SIK_SAYISI = 5
SIK_HARFLERI = ["A", "B", "C", "D", "E"]

# A4 boyutları (210 mm x 297 mm)
SAYFA_GENISLIK, SAYFA_YUKSEKLIK = A4

# 4 köşe hizalama karesinin konumları ve boyutu (sayfa kenarlarından güvenli boşlukla)
KOSE_BOYUT = 12 * mm
FORM_SOL = 25 * mm
FORM_SAG = SAYFA_GENISLIK - 25 * mm
FORM_UST = SAYFA_YUKSEKLIK - 48 * mm   # Başlık ve öğrenci bilgisi üstte kalacak
FORM_ALT = 30 * mm

# Şık dairelerinin ve satır/sütun ızgarasının konumu (köşe karelerinin içindeki alan)
DAIRE_YARICAP = 4.2 * mm
ILK_SATIR_Y = FORM_UST - 32 * mm
SATIR_ARALIK = 18 * mm
ILK_SUTUN_X = FORM_SOL + 44 * mm
SUTUN_ARALIK = 22 * mm


def turkce_font_yukle():
    """Matplotlib ile gelen DejaVuSans fontunu yükler (Windows/Linux uyumlu)."""
    font_dizini = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    normal_yol = os.path.join(font_dizini, "DejaVuSans.ttf")
    kalin_yol = os.path.join(font_dizini, "DejaVuSans-Bold.ttf")

    if os.path.exists(normal_yol) and os.path.exists(kalin_yol):
        pdfmetrics.registerFont(TTFont("DejaVu", normal_yol))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", kalin_yol))
        return "DejaVu", "DejaVu-Bold"
    return "Helvetica", "Helvetica-Bold"


def koordinatlari_hesapla():
    """
    4 köşe karesinin dış sınırlarına göre normalize edilmiş (0.0 - 1.0)
    şık merkez koordinatlarını hesaplar.
    Not: Görüntü işlemede (OpenCV) y ekseni yukarıdan aşağıya artar.
    """
    kutu_sol = FORM_SOL
    kutu_sag = FORM_SAG
    kutu_ust = FORM_UST
    kutu_alt = FORM_ALT

    kutu_genislik = kutu_sag - kutu_sol
    kutu_yukseklik = kutu_ust - kutu_alt

    koordinatlar = {
        "soru_sayisi": SORU_SAYISI,
        "sik_harfleri": SIK_HARFLERI,
        "yaricap_oran_x": round(DAIRE_YARICAP / kutu_genislik, 5),
        "yaricap_oran_y": round(DAIRE_YARICAP / kutu_yukseklik, 5),
        "sorular": {}
    }

    for soru_no in range(1, SORU_SAYISI + 1):
        y_pdf = ILK_SATIR_Y - (soru_no - 1) * SATIR_ARALIK
        y_oran = (kutu_ust - y_pdf) / kutu_yukseklik  # Üstten aşağıya oran

        siklar = {}
        for j, harf in enumerate(SIK_HARFLERI):
            x_pdf = ILK_SUTUN_X + j * SUTUN_ARALIK
            x_oran = (x_pdf - kutu_sol) / kutu_genislik
            siklar[harf] = {
                "x_oran": round(x_oran, 5),
                "y_oran": round(y_oran, 5),
            }
        koordinatlar["sorular"][str(soru_no)] = siklar

    return koordinatlar


def optik_form_olustur(pdf_yolu="optik_form_sablon.pdf", json_yolu="form_koordinatlari.json"):
    font_normal, font_kalin = turkce_font_yukle()
    c = canvas.Canvas(pdf_yolu, pagesize=A4)

    # 1. Üst Başlık ve Öğrenci Bilgi Alanı (Köşe karelerinin DIŞINDA ve ÜSTÜNDE)
    c.setFont(font_kalin, 15)
    c.drawCentredString(SAYFA_GENISLIK / 2, SAYFA_YUKSEKLIK - 22 * mm, "OPTİK CEVAP FORMU")

    c.setFont(font_normal, 10)
    c.drawString(FORM_SOL, SAYFA_YUKSEKLIK - 34 * mm, "Ad Soyad: _____________________________")
    c.drawString(FORM_SOL + 92 * mm, SAYFA_YUKSEKLIK - 34 * mm, "Öğrenci No: ___________________")

    c.setFont(font_normal, 8.5)
    c.setFillColorRGB(0.35, 0.35, 0.35)
    c.drawCentredString(
        SAYFA_GENISLIK / 2,
        SAYFA_YUKSEKLIK - 41 * mm,
        "Not: Şıkları kurşun kalemle taşmadan doldurunuz. Çekimde 4 köşedeki siyah kareler tam görünmelidir.",
    )

    # 2. Dört Köşedeki Siyah Hizalama Kareleri (En büyük 4 siyah bölge olacak)
    c.setFillColorRGB(0, 0, 0)
    kose_konumlari = [
        (FORM_SOL, FORM_UST - KOSE_BOYUT),               # Sol Üst
        (FORM_SAG - KOSE_BOYUT, FORM_UST - KOSE_BOYUT),  # Sağ Üst
        (FORM_SOL, FORM_ALT),                            # Sol Alt
        (FORM_SAG - KOSE_BOYUT, FORM_ALT),               # Sağ Alt
    ]
    for x, y in kose_konumlari:
        c.rect(x, y, KOSE_BOYUT, KOSE_BOYUT, stroke=0, fill=1)

    # 3. Sütun Başlıkları (A, B, C, D, E)
    c.setFillColorRGB(0.1, 0.1, 0.1)
    c.setFont(font_kalin, 12)
    baslik_y = ILK_SATIR_Y + 13 * mm
    for j, harf in enumerate(SIK_HARFLERI):
        x = ILK_SUTUN_X + j * SUTUN_ARALIK
        c.drawCentredString(x, baslik_y, harf)

    # 4. 10 Soru x 5 Şık Daireleri
    c.setLineWidth(1.2)
    c.setStrokeColorRGB(0.15, 0.15, 0.15)

    for soru_no in range(1, SORU_SAYISI + 1):
        y = ILK_SATIR_Y - (soru_no - 1) * SATIR_ARALIK

        # Soru numarası
        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.setFont(font_kalin, 11)
        c.drawRightString(ILK_SUTUN_X - 14 * mm, y - 3.5, f"{soru_no}.")

        # Şık daireleri (içi tamamen beyaz, doluluk oranı hesabını bozmaz)
        c.setFillColorRGB(1, 1, 1)
        for j in range(SIK_SAYISI):
            x = ILK_SUTUN_X + j * SUTUN_ARALIK
            c.circle(x, y, DAIRE_YARICAP, stroke=1, fill=1)

    c.save()

    # Koordinat haritasını kaydet
    koordinatlar = koordinatlari_hesapla()
    with open(json_yolu, "w", encoding="utf-8") as f:
        json.dump(koordinatlar, f, ensure_ascii=False, indent=2)

    print(f"PDF şablonu oluşturuldu: {pdf_yolu}")
    print(f"Koordinat dosyası oluşturuldu: {json_yolu}")


if __name__ == "__main__":
    optik_form_olustur()