# 🦺 İSG Vision Guard

İş Sağlığı ve Güvenliği (İSG) takibi için geliştirilmiş, YOLO tabanlı görüntü ve video analiz sistemi.

## Özellikler
- **Baret, Yelek ve Maske Tespiti:** Şantiye fotoğrafı ve videolarında KKD (Kişisel Koruyucu Donanım) ihlallerini otomatik yakalar.
- **KVKK Yüz Bulanıklaştırma:** Tespit edilen kişilerin baş/yüz bölgesini Gaussian Blur ile bulanıklaştırır.
- **SQLite Veritabanı:** Tüm ihlal kayıtlarını tarih, tür ve güven skoruyla saklar.
- **Streamlit Dashboard:** İnteraktif grafikler, özet metrikler ve canlı video analiz önizlemesi sunar.
- **Türkçe Excel Raporu:** İhlal tablosunu otomatik sütun genişlikli `.xlsx` dosyası olarak dışa aktarır.
- 
<img width="4905" height="3270" alt="pexels-ron-lach-8829869" src="https://github.com/user-attachments/assets/e22c5e00-3547-4198-baf4-01bbac23b353" />

## Kurulum ve Çalıştırma
```bash
pip install -r requirements.txt
streamlit run app.py
