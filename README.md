<div align="center">

# 🦺 İSG Vision Guard

**Yapay Zekâ Destekli İş Sağlığı ve Güvenliği (İSG) İhlal Tespit, KVKK Koruma ve Tutanak Yönetim Paneli**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=OpenCV&logoColor=white)
![Ultralytics YOLO](https://img.shields.io/badge/Ultralytics_YOLO-111F68?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge)
![fpdf2](https://img.shields.io/badge/PDF-fpdf2-B31B1B?style=for-the-badge)

</div>

---

## 🎯 Problem ve Çözüm

Şantiye ve saha ortamlarında kişisel koruyucu donanım (baret, yelek, maske) ihlallerinin manuel olarak izlenmesi zaman alıcıdır ve kayıtların geriye dönük takibi zorlaşır. **İSG Vision Guard**, fotoğraf ve videolardaki ihlalleri YOLO modeliyle otomatik tespit eder, KVKK uyumu için çalışanların yüzlerini bulanıklaştırır ve tespitten PDF tutanağına kadar tüm süreci rol bazlı tek bir panelde toplar.

---

## ✨ Temel Özellikler

- **Fotoğraf ve Video Üzerinden İhlal Tespiti:** `jpg`, `jpeg`, `png` fotoğraflar ve `mp4`, `avi`, `mov` videolar üzerinde `NO-Hardhat` (**Baretsiz Çalışma**), `NO-Safety Vest` (**Yeleksiz Çalışma**) ve `NO-Mask` (**Maskesiz Çalışma**) sınıflarının tespiti.
- **KVKK Uyumlu Yüz Bulanıklaştırma:** `Person` sınıfı algılandığında üst %25'lik yüz bölgesi OpenCV `GaussianBlur` `(51, 51)` ile **etiket çiziminden önce** bulanıklaştırılır; böylece uyarı kutuları ve yazılar net kalır (sol menüden açılıp kapatılabilir).
- **Canlı Analiz Ayarları:** Güven eşiği (`0.15–0.90`, varsayılan `0.50`) ve video kare atlama hızı (`5–60`, varsayılan `15`) kontrolleri.
- **Görselleştirme ve Canlı Filtreleme:** Plotly dağılım grafiği, son kanıt görüntüsü, güven oranı ilerleme çubuğu (`0–100%`), ihlal türü ve minimum güven oranına göre anlık filtreleme.
- **Durum Takibi ve İşlem Geçmişi (`takip.py`):** Her kayıt için `Açık`, `İnceleniyor`, `Kapatıldı` durum takibi, sorumlu kişi, aksiyon notu, **Yanlış Alarm (False Positive)** işaretleme ve `islem_gecmisi` tablosunda oturum/güncelleme kayıtları (**Audit Log**, son 200 işlem).
- **Excel Raporlama (`openpyxl`):** Filtrelenmiş kayıtları otomatik sütun genişlikli `.xlsx` dosyası (`Ihlal_Kayitlari` sayfası) olarak indirme.
- **Türkçe PDF İhlal Tutanağı (`rapor_pdf.py`):** Seçilen kayıt için **1. İhlal Kayıt Bilgileri**, **2. Alınan Aksiyon ve İnceleme Notu**, **3. Kanıt Görüntüsü** ve **4. Onay ve İmzalar** bölümlerinden oluşan A4 PDF tutanak üretimi (Windows Arial Unicode fontu ve `fonts/DejaVuSans.ttf` yedeği ile).
- **Koyu İSG Teması & Hızlı Başlatma:** `.streamlit/config.toml` tema yapılandırması ve Windows için tek tıkla çalıştırılan `baslat.bat`.

---

## 🔐 Güvenlik ve Rol Bazlı Yetkilendirme (`auth.py`)

Şifreler düz metin olarak tutulmaz; SQLite üzerinde **PBKDF2-HMAC-SHA256 (600.000 iterasyon)** ile özetlenerek saklanır. İlk açılışta sistemde kullanıcı olmadığı için **İlk Kurulum** ekranı açılır ve ilk yönetici hesabı oluşturulur.

| Rol | Tablo & Grafik Görüntüleme | Durum / Not / Yanlış Alarm Güncelleme | Kullanıcı Yönetimi & Audit Log |
| :--- | :---: | :---: | :---: |
| **`izleyici`** | ✅ | ❌ | ❌ |
| **`uzman`** | ✅ | ✅ | ❌ |
| **`admin`** | ✅ | ✅ | ✅ |

> **Veri Gizliliği Notu:** `database/ihlal_kayitlari.db` dosyası `.gitignore` ile GitHub dışında tutulur; gerçek kullanıcı hesapları ve yerel test kayıtları repoya dahil edilmez.

---

## 🖼️ Ekran Görüntüleri

| Giriş ve İlk Kurulum | Analiz Paneli ve Filtreleme |
| :---: | :---: |
| ![Giriş Ekranı](docs/screenshots/01-giris.png) | ![Analiz Paneli](docs/screenshots/02-panel.png) |

| Durum Takibi ve Audit Log | Türkçe PDF İhlal Tutanağı |
| :---: | :---: |
| ![Durum Takibi ve Audit Log](docs/screenshots/03-takip-audit.png) | ![PDF İhlal Tutanağı](docs/screenshots/04-pdf-tutanak.png) |

---

## 🧱 Proje Yapısı

```text
isg-vision-guard/
├── app.py                  # Ana Streamlit arayüzü, YOLO analizi ve Excel raporu
├── auth.py                 # Giriş ekranı, ilk kurulum, PBKDF2 doğrulama ve roller
├── takip.py                # İhlal durum takibi ve İşlem Geçmişi (Audit Log)
├── rapor_pdf.py            # Türkçe PDF İhlal Tutanağı üretimi (fpdf2)
├── baslat.bat              # Windows tek tıkla başlatıcı
├── requirements.txt        # Python bağımlılıkları
├── .streamlit/
│   └── config.toml         # Koyu İSG tema ayarları
├── docs/
│   └── screenshots/        # README ekran görüntüleri
├── database/               # SQLite veritabanı (.gitignore ile hariç tutulur)
├── models/                 # Eğitilmiş model dosyası (best.pt)
├── snapshots/              # Analiz sonrası kanıt görüntüleri
└── videos/                 # Test medyaları
```

---

## ⚙️ Kurulum ve Çalıştırma

```bash
git clone [https://github.com/eddanur/isg-vision-guard.git](https://github.com/eddanur/isg-vision-guard.git)
cd isg-vision-guard
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Eğitilmiş YOLO ağırlık dosyasını **`models/best.pt`** konumuna yerleştirdikten sonra paneli başlatın:

```bash
streamlit run app.py
```

Windows üzerinde doğrudan **`baslat.bat`** dosyasına çift tıklayarak da uygulamayı başlatabilirsiniz.

### İlk Giriş ve Yönetici Şifresini Sıfırlama

Uygulama ilk kez açıldığında **İlk Kurulum: Yönetici Hesabı Oluştur** ekranı gelir. Yönetici hesabıyla giriş yaptıktan sonra sol menüden `uzman` veya `izleyici` hesapları eklenebilir.

Şifre unutulursa ihlal kayıtlarına ve fotoğraflara dokunmadan yalnızca kullanıcı tablosu temizlenerek ilk kurulum ekranına dönülebilir:

```bash
python -c "import sqlite3; c=sqlite3.connect('database/ihlal_kayitlari.db'); c.execute('DELETE FROM kullanicilar'); c.commit(); c.close()"
```

---

## 🗺️ Geliştirme Yol Haritası

- [ ] Tarih aralığı filtresi, saha/kamera etiketi ve günlük/haftalık trend grafiği
- [ ] Windows dışı / bulut dağıtımı için repo içinde `fonts/DejaVuSans.ttf` font dosyası
- [ ] Üst bilgi kartındaki ortalama güven skorunun `%` biçimiyle eşitlenmesi
- [ ] KVKK saklama süresi ayarı (belirli günden eski kanıt görüntülerinin temizlenmesi)
- [ ] `pytest` ile temel birim testleri

---

## 👤 Geliştirici

**Edanur Dede**
- GitHub: [eddanur](https://github.com/eddanur)
- LinkedIn: [linkedin.com/in/eda-dede-182037454](https://www.linkedin.com/in/eda-dede-182037454)