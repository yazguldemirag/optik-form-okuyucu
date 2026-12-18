# Optik Form Okuyucu (Dijital Görüntü Çözümleme)

**Burdur Mehmet Akif Ersoy Üniversitesi — 2026-2027 Güz Dönem Projesi**

Kurşun kalemle doldurulmuş 10 soruluk (A–E şıklı) optik cevap kağıtlarının telefon fotoğraflarından işaretli şıkları otomatik olarak okuyan, cevap anahtarıyla karşılaştırıp puanlayan ve doluluk eşiği analizi yapan görüntü işleme uygulaması.

## Kullanılan Yöntemler
- **Şablon Üretimi (`sablon_olustur.py`):** NumPy dilimleme ile 4 köşede siyah hizalama kareleri ve sabit koordinatlı (`form_koordinatlari.json`) 10×5 optik kutucuklu form şablonu.
- **Ön İşleme (`on_isleme.py`):** Gri tonlamaya dönüşüm, eşikleme (Otsu ve Adaptif eşikleme karşılaştırması), köşe karelerinin tespiti, hizalama/kırpma ve morfolojik açma–kapama işlemleri.
- **Okuma ve Puanlama (`optik_okuyucu.py`):** NumPy dilimleme ile her şık kutusunun doluluk oranının hesaplanması, boş ve çift işaretleme tespiti, doğruların yeşil / yanlışların kırmızı ile işaretlenip `ciktilar/` klasörüne kaydedilmesi.
- **Eşik Analizi (`esik_analizi.py`):** Farklı doluluk eşiklerinin `bos`, `silinmis`, `hafif` ve `normal` işaret kategorileri üzerindeki doğruluk oranlarının test edilip grafiklenmesi (`ciktilar/esik_analizi.png`).

## Deney ve Eşik Analizi Sonuçları
Toplam 8 görsel (4 gerçek fotoğraf, 4 sentetik test görseli — toplam 80 soru) üzerinde yapılan analiz sonuçları:

| Görsel | Puan | Doğru (D) | Yanlış (Y) | Boş (B) | Çift (C) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `gercek_1_normal` | 80.0 | 8 | 2 | 0 | 0 |
| `gercek_2_hafif_silinmis` | 50.0 | 5 | 1 | 1 | 3 |
| `gercek_3_bulanik` | 80.0 | 8 | 2 | 0 | 0 |
| `gercek_4_golgeli` | 50.0 | 5 | 1 | 0 | 4 |
| `test_1_normal` | 80.0 | 8 | 2 | 0 | 0 |
| `test_2_hafif_ve_silinmis` | 70.0 | 7 | 0 | 2 | 1 |
| `test_3_golgeli_egik` | 90.0 | 9 | 1 | 0 | 0 |
| `test_4_bos_ve_cift` | 30.0 | 3 | 0 | 4 | 3 |

- **En yüksek doğruluk:** **%92.5** (74 / 80 soru)
- **En iyi doluluk eşiği aralığı:** **`[0.85, 0.90]`**
- **Kategori bazında ortalama doluluk oranları:**
  - `bos` (`n=316`): ortalama **0.025** (min: 0.000, max: 0.972)
  - `silinmis` (`n=7`): ortalama **0.429** (min: 0.000, max: 1.000)
  - `hafif` (`n=9`): ortalama **1.000** (min: 1.000, max: 1.000)
  - `normal` (`n=68`): ortalama **1.000** (min: 1.000, max: 1.000)

![Eşik Analizi Grafiği](ciktilar/esik_analizi.png)
