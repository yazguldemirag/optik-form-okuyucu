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
## Proje Kapsamı ve Tasarım Kararları

Bu proje, **tek sütunlu** (10 soruluk, A–E şıklı) standart optik formların yüksek doğrulukla okunması, hizalanması ve puanlanması üzerine odaklanmıştır.

* **Çok Sütunlu Formlar (Kapsam Dışı):** İki veya daha fazla sütunlu optik formlar, bu çalışma kapsamında **bilinçli olarak kapsam dışında** bırakılmıştır. Projenin temel amacı, belirli bir şablon mimarisinde görüntü ön işleme, eşikleme, morfolojik işlemler ve doluluk oranı analizinin güvenilirliğini optimize etmektir.
* **Genişletilebilirlik:** Kod yapısı koordinat tabanlı (`form_koordinatlari.json`) olarak modüler tasarlandığından, ilerleyen aşamalarda yeni şablon tanımları eklenerek çok sütunlu formları ve farklı soru sayılarını destekleyecek şekilde kolayca genişletilebilir.

Farklı bir tek fotoğraf üzerinde çalıştırmak için:

```bash
python optik_form_projesi.py yeni_form.jpg
```

## Örnek Çıktılar

<img src="eski_vs_yeni_karsilastirma.png" width="100%">
<img src="ciktilar/gercek_4_golgeli_karsilastirma.png" width="100%">
<img src="ciktilar/gercek_1_normal_sonuc.png" width="100%">
<img src="ciktilar/esik_analizi.png" width="100%">
