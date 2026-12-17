import cv2
import sqlite3
from datetime import datetime
from ultralytics import YOLO

# 1. Veritabanını hazırla (database/ihlal_kayitlari.db)
conn = sqlite3.connect("database/ihlal_kayitlari.db")
cursor = conn.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS ihlaller (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tarih TEXT,
        ihlal_turu TEXT,
        guven_skoru REAL,
        goruntu_yolu TEXT
    )
""")
conn.commit()

# 2. Modeli yükle ve tahmin yap
model = YOLO("models/best.pt")
image_path = "videos/test_saha.jpg"
results = model(image_path, conf=0.50)

# 3. İhlal sınıflarını kontrol et ve veritabanına kaydet
ihlal_siniflari = ["NO-Hardhat", "NO-Safety Vest", "NO-Mask"]
tarih = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
kayit_yolu = "snapshots/isg_sonuc_v2.jpg"

ihlal_sayisi = 0
for box in results[0].boxes:
    sinif = model.names[int(box.cls)]
    guven = float(box.conf)
    if sinif in ihlal_siniflari:
        cursor.execute(
            "INSERT INTO ihlaller (tarih, ihlal_turu, guven_skoru, goruntu_yolu) VALUES (?, ?, ?, ?)",
            (tarih, sinif, round(guven, 2), kayit_yolu)
        )
        ihlal_sayisi += 1

conn.commit()
conn.close()

# 4. Sonuç görüntüsünü kaydet
annotated_frame = results[0].plot()
cv2.imwrite(kayit_yolu, annotated_frame)

print(f"Analiz tamam! {ihlal_sayisi} adet ihlal veritabanina kaydedildi.")