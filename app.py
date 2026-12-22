import io
import os
import sqlite3
import tempfile
from datetime import datetime

import cv2
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from ultralytics import YOLO

from auth import giris_kontrolu
from rapor_pdf import pdf_rapor_paneli
from takip import durum_takip_paneli

st.set_page_config(page_title="İSG Vision Guard", layout="wide")
aktif_kullanici = giris_kontrolu()
st.title("🦺 İSG Vision Guard - İhlal Takip Paneli")

DB_PATH = "database/ihlal_kayitlari.db"
MODEL_PATH = "models/best.pt"
IHLAL_SINIFLARI = ["NO-Hardhat", "NO-Safety Vest", "NO-Mask"]

os.makedirs("snapshots", exist_ok=True)
os.makedirs("database", exist_ok=True)


def db_hazirla():
    conn = sqlite3.connect(DB_PATH)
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
    conn.close()


@st.cache_resource
def model_yukle():
    return YOLO(MODEL_PATH)


def yuzleri_bulaniklastir(frame, results, model):
    bulanik_sayisi = 0
    for box in results[0].boxes:
        sinif = model.names[int(box.cls)]
        if sinif == "Person":
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            yukseklik = y2 - y1
            yuz_y2 = y1 + int(yukseklik * 0.25)
            y1, yuz_y2 = max(0, y1), min(frame.shape[0], yuz_y2)
            x1, x2 = max(0, x1), min(frame.shape[1], x2)
            if yuz_y2 > y1 and x2 > x1:
                bolge = frame[y1:yuz_y2, x1:x2]
                frame[y1:yuz_y2, x1:x2] = cv2.GaussianBlur(bolge, (51, 51), 30)
                bulanik_sayisi += 1
    return frame, bulanik_sayisi


def ihlalleri_kaydet(results, model, kayit_yolu):
    tarih = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    eklenen = 0
    for box in results[0].boxes:
        sinif = model.names[int(box.cls)]
        guven = float(box.conf)
        if sinif in IHLAL_SINIFLARI:
            cursor.execute(
                "INSERT INTO ihlaller (tarih, ihlal_turu, guven_skoru, goruntu_yolu) VALUES (?, ?, ?, ?)",
                (tarih, sinif, round(guven, 2), kayit_yolu),
            )
            eklenen += 1
    conn.commit()
    conn.close()
    return eklenen


db_hazirla()
model = model_yukle()

# --- SOL MENÜ ---
st.sidebar.header("⚙️ Analiz Ayarları")
guven_esigi = st.sidebar.slider("Güven Eşiği (conf)", 0.15, 0.90, 0.50, 0.05)
kvkk_aktif = st.sidebar.checkbox("KVKK Yüz Bulanıklaştırma", value=True)
analiz_modu = st.sidebar.radio("Dosya Türü Seç", ["Fotoğraf", "Video"])

st.sidebar.divider()

if analiz_modu == "Fotoğraf":
    st.sidebar.header("📤 Yeni Fotoğraf Analiz Et")
    yuklenen_foto = st.sidebar.file_uploader(
        "Şantiye fotoğrafı seç", type=["jpg", "jpeg", "png"]
    )

    if yuklenen_foto is not None and st.sidebar.button("Analizi Başlat", type="primary"):
        with st.spinner("Fotoğraf analiz ediliyor..."):
            dosya_bytes = np.asarray(bytearray(yuklenen_foto.read()), dtype=np.uint8)
            frame = cv2.imdecode(dosya_bytes, cv2.IMREAD_COLOR)

            results = model(frame, conf=guven_esigi)

            # Yüzleri çizimden ÖNCE bulanıklaştır ki etiket yazıları net kalsın
            bulanik_yuz = 0
            if kvkk_aktif:
                frame, bulanik_yuz = yuzleri_bulaniklastir(frame, results, model)

            annotated_frame = results[0].plot(img=frame)

            zaman_etiketi = datetime.now().strftime("%Y%m%d_%H%M%S")
            kayit_yolu = f"snapshots/analiz_{zaman_etiketi}.jpg"
            cv2.imwrite(kayit_yolu, annotated_frame)

            eklenen = ihlalleri_kaydet(results, model, kayit_yolu)
            st.sidebar.success(
                f"Tamam! {eklenen} ihlal kaydedildi. ({bulanik_yuz} yüz bulanıklaştırıldı.)"
            )

else:
    st.sidebar.header("🎬 Yeni Video Analiz Et")
    yuklenen_video = st.sidebar.file_uploader(
        "Şantiye videosu seç", type=["mp4", "avi", "mov"]
    )
    kare_atlama = st.sidebar.slider("Kare Atlama (hız için)", 5, 60, 15, 5)

    if yuklenen_video is not None and st.sidebar.button("Video Analizini Başlat", type="primary"):
        gecici_dosya = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        gecici_dosya.write(yuklenen_video.read())
        gecici_dosya.close()

        cap = cv2.VideoCapture(gecici_dosya.name)
        toplam_kare = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1

        st.subheader("🎥 Canlı Video Analizi")
        onizleme = st.empty()
        ilerleme = st.progress(0)

        kare_no = 0
        toplam_ihlal = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            kare_no += 1
            if kare_no % kare_atlama != 0:
                continue

            results = model(frame, conf=guven_esigi)

            # Yüzleri çizimden ÖNCE bulanıklaştır ki etiket yazıları net kalsın
            if kvkk_aktif:
                frame, _ = yuzleri_bulaniklastir(frame, results, model)

            annotated_frame = results[0].plot(img=frame)

            onizleme.image(
                cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB),
                width="stretch",
            )

            ihlal_var_mi = any(
                model.names[int(b.cls)] in IHLAL_SINIFLARI for b in results[0].boxes
            )
            if ihlal_var_mi:
                zaman_etiketi = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                kayit_yolu = f"snapshots/video_{zaman_etiketi}.jpg"
                cv2.imwrite(kayit_yolu, annotated_frame)
                toplam_ihlal += ihlalleri_kaydet(results, model, kayit_yolu)

            ilerleme.progress(min(kare_no / toplam_kare, 1.0))

        cap.release()
        os.unlink(gecici_dosya.name)
        ilerleme.progress(1.0)
        st.sidebar.success(f"Video tamamlandı! Toplam {toplam_ihlal} ihlal kaydedildi.")

# --- ANA PANEL ---
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM ihlaller ORDER BY id DESC", conn)
conn.close()

if df.empty:
    st.warning("Henüz veritabanında kayıtlı ihlal bulunmuyor.")
    st.divider()
    durum_takip_paneli(pd.DataFrame(), aktif_kullanici)
else:
    col1, col2, col3 = st.columns(3)
    col1.metric("Toplam İhlal", len(df))
    col2.metric("Farklı İhlal Türü", df["ihlal_turu"].nunique())
    col3.metric("Ortalama Güven Skoru", f"{df['guven_skoru'].mean():.2f}")

    st.divider()

    sol, sag = st.columns(2)
    with sol:
        st.subheader("İhlal Türlerine Göre Dağılım")
        sayim = df["ihlal_turu"].value_counts().reset_index()
        sayim.columns = ["İhlal Türü", "Sayı"]
        fig = px.bar(sayim, x="İhlal Türü", y="Sayı", color="İhlal Türü", text="Sayı")
        st.plotly_chart(fig, width="stretch")

    with sag:
        st.subheader("Son Analiz Görüntüsü")
        son_yol = df.iloc[0]["goruntu_yolu"]
        if os.path.exists(son_yol):
            st.image(
                son_yol,
                caption=f"Tarih: {df.iloc[0]['tarih']}",
                width="stretch",
            )
        else:
            st.info("Görüntü dosyası bulunamadı.")

    # Türkçe isimlendirme ve Excel raporu hazırlama
    turkce_isimler = {
        "NO-Hardhat": "Baretsiz Çalışma",
        "NO-Safety Vest": "Yeleksiz Çalışma",
        "NO-Mask": "Maskesiz Çalışma",
    }

    rapor_df = df.copy()
    rapor_df["ihlal_turu"] = rapor_df["ihlal_turu"].map(turkce_isimler).fillna(rapor_df["ihlal_turu"])
    rapor_df["guven_skoru"] = (rapor_df["guven_skoru"] * 100).round(0).astype(int)
    rapor_df.columns = ["Kayıt No", "Tarih", "İhlal Türü", "Güven Oranı (%)", "Görüntü Dosyası"]

    st.subheader("İhlal Kayıtları Tablosu")

    # Canlı filtreleme alanları
    col_filtre1, col_filtre2 = st.columns([2, 1])
    with col_filtre1:
        tum_turler = sorted(rapor_df["İhlal Türü"].dropna().unique())
        secilen_turler = st.multiselect(
            "İhlal Türüne Göre Filtrele",
            options=tum_turler,
            default=tum_turler,
        )
    with col_filtre2:
        min_guven = st.slider(
            "Minimum Güven Oranı (%)",
            min_value=0,
            max_value=100,
            value=0,
            step=5,
        )

    filtreli_df = rapor_df[
        (rapor_df["İhlal Türü"].isin(secilen_turler))
        & (rapor_df["Güven Oranı (%)"] >= min_guven)
    ]

    st.caption(f"Gösterilen kayıt: {len(filtreli_df)} / {len(rapor_df)}")
    st.dataframe(
        filtreli_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Güven Oranı (%)": st.column_config.ProgressColumn(
                "Güven Oranı (%)",
                min_value=0,
                max_value=100,
                format="%d%%",
            )
        },
    )

    # Otomatik sütun genişlikli Excel (.xlsx) çıktısı
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        filtreli_df.to_excel(writer, index=False, sheet_name="Ihlal_Kayitlari")
        sayfa = writer.sheets["Ihlal_Kayitlari"]
        for sutun in sayfa.columns:
            en_uzun = max(len(str(hucre.value or "")) for hucre in sutun)
            sayfa.column_dimensions[sutun[0].column_letter].width = en_uzun + 4

    st.download_button(
        label="📥 İhlal Raporunu Excel (.xlsx) Olarak İndir",
        data=excel_buffer.getvalue(),
        file_name=f"isg_ihlal_raporu_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    st.divider()
    durum_takip_paneli(rapor_df, aktif_kullanici)

    st.divider()
    pdf_rapor_paneli(rapor_df, aktif_kullanici)