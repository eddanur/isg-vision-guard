# 🦺 İSG Vision Guard

Fotoğraf ve videolar üzerinden İş Sağlığı ve Güvenliği (İSG) ihlallerini YOLO modeliyle tespit eden, KVKK kapsamında yüzleri bulanıklaştıran, rol bazlı giriş, işlem geçmişi (Audit Log) ve Türkçe PDF tutanak çıktısı sunan Streamlit tabanlı takip paneli.

## Özellikler

- **İhlal Tespiti (Fotoğraf & Video):** `jpg`, `jpeg`, `png` fotoğraflar ve `mp4`, `avi`, `mov` videolar üzerinden `NO-Hardhat` (Baretsiz Çalışma), `NO-Safety Vest` (Yeleksiz Çalışma) ve `NO-Mask` (Maskesiz Çalışma) tespiti.
- **KVKK Uyumlu Yüz Bulanıklaştırma:** `Person` sınıfı tespit edildiğinde üst %25'lik yüz bölgesi OpenCV `GaussianBlur` ile etiket çiziminden önce bulanıklaştırılır (sol menüden açılıp kapatılabilir).
- **Analiz Paneli ve Filtreleme:** Plotly ile ihlal dağılım grafiği, son kanıt görüntüsü, güven oranı ilerleme çubuğu, ihlal türü ve minimum güven oranına göre canlı filtreleme.
- **Excel Raporlama:** Filtrelenmiş kayıtları otomatik sütun genişlikli `.xlsx` dosyası olarak dışa aktarma (`openpyxl`).
- **Türkçe PDF İhlal Tutanağı (`rapor_pdf.py`):** `fpdf2` ile seçilen ihlal kaydı için kanıt görüntüsü, durum/sorumlu bilgisi, aksiyon notu ve imza alanları içeren A4 PDF raporu üretme (Windows Unicode Arial fontu, `fonts/DejaVuSans.ttf` yedeği ile).
- **Giriş ve Rol Bazlı Yetkilendirme (`auth.py`):** SQLite üzerinde PBKDF2-HMAC-SHA256 (600.000 iterasyon, 16 bayt rastgele tuz) ve `hmac.compare_digest` ile parola doğrulama. İlk açılışta yönetici hesabı kurulum ekranı gelir.
  - `izleyici`: Tabloyu ve durumları görüntüler.
  - `uzman`: Görüntüleme + ihlal durumu, sorumlu, yanlış alarm ve aksiyon notu güncelleme.
  - `admin`: Tüm yetkilere ek olarak Kullanıcı Yönetimi ve İşlem Geçmişi (Audit Log) görüntüleme.
- **İhlal Durum Takibi ve İşlem Geçmişi (`takip.py`):** `Açık`, `İnceleniyor` ve `Kapatıldı` durum takibi, yanlış alarm (false positive) işaretleme ve `islem_gecmisi` tablosunda oturum/güncelleme kayıtları.
- **Koyu İSG Teması & Hızlı Başlatma:** `.streamlit/config.toml` tema ayarları ve Windows için `baslat.bat` başlatıcısı.

## Kullanılan Teknolojiler

- Python, Streamlit
- Ultralytics YOLO (`models/best.pt`)
- OpenCV, NumPy, Pandas, Plotly Express, openpyxl, fpdf2
- SQLite (`database/ihlal_kayitlari.db`)
- `hashlib` (PBKDF2-HMAC-SHA256) ve `hmac`

## Proje Yapısı

```text
isg-vision-guard/
├── app.py                  # Ana Streamlit arayüzü, YOLO analizi ve Excel çıktısı
├── auth.py                 # Giriş, ilk kurulum, PBKDF2 parola doğrulama ve roller
├── takip.py                # İhlal durum takibi ve İşlem Geçmişi (Audit Log)
├── rapor_pdf.py            # Türkçe PDF İhlal Tutanağı oluşturma modülü (fpdf2)
├── baslat.bat              # Windows tek tıkla başlatıcı
├── requirements.txt        # Gerekli Python paketleri
├── .streamlit/
│   └── config.toml         # Koyu İSG tema ayarları
├── database/               # SQLite veritabanı (GitHub dışında tutulur)
├── models/                 # Eğitilmiş model dosyası (best.pt)
├── snapshots/              # Analiz sonrası kanıt görüntüleri
└── videos/                 # Test medyaları
```

## Kurulum ve Çalıştırma

```bash
git clone [https://github.com/eddanur/isg-vision-guard.git](https://github.com/eddanur/isg-vision-guard.git)
cd isg-vision-guard
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Eğitilmiş model dosyasını **`models/best.pt`** yoluna yerleştirdikten sonra uygulamayı başlatın:

```bash
streamlit run app.py
```

Windows'ta doğrudan **`baslat.bat`** dosyasına çift tıklayarak da başlatabilirsiniz.

### İlk Giriş

Uygulama ilk kez açıldığında kayıtlı kullanıcı olmadığı için **İlk Kurulum: Yönetici Hesabı Oluştur** ekranı açılır. Yönetici hesabınızı oluşturduktan sonra sol menüdeki **Kullanıcı Yönetimi** bölümünden `uzman` veya `izleyici` hesapları ekleyebilirsiniz.

*(Şifre unutulursa ihlal kayıtlarına dokunmadan yalnızca kullanıcı tablosunu temizleyip İlk Kurulum ekranına dönülebilir:)*

```bash
python -c "import sqlite3; c=sqlite3.connect('database/ihlal_kayitlari.db'); c.execute('DELETE FROM kullanicilar'); c.commit(); c.close()"
```