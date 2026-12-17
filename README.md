# 🦺 İSG Vision Guard

İş Sağlığı ve Güvenliği (İSG) takibi için geliştirilmiş, YOLO tabanlı görüntü ve video analiz sistemi.

## Özellikler
- **Baret, Yelek ve Maske Tespiti:** Şantiye fotoğrafı ve videolarında KKD (Kişisel Koruyucu Donanım) ihlallerini otomatik yakalar.
- **KVKK Yüz Bulanıklaştırma:** Tespit edilen kişilerin baş/yüz bölgesini Gaussian Blur ile bulanıklaştırır.
- **SQLite Veritabanı:** Tüm ihlal kayıtlarını tarih, tür ve güven skoruyla saklar.
- **Streamlit Dashboard:** İnteraktif grafikler, özet metrikler ve canlı video analiz önizlemesi sunar.
- **Türkçe Excel Raporu:** İhlal tablosunu otomatik sütun genişlikli `.xlsx` dosyası olarak dışa aktarır.

## Kurulum ve Çalıştırma
```bash
pip install -r requirements.txt
streamlit run app.py