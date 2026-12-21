from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

PROJE_DIZINI = Path(__file__).resolve().parent
DB_YOLU = PROJE_DIZINI / "database" / "ihlal_kayitlari.db"
DURUMLAR = ("Açık", "İnceleniyor", "Kapatıldı")


def _baglanti_al() -> sqlite3.Connection:
    DB_YOLU.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_YOLU)
    conn.row_factory = sqlite3.Row
    return conn


def tablolari_hazirla() -> None:
    conn = _baglanti_al()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ihlal_durumlari (
                kayit_anahtari TEXT PRIMARY KEY,
                durum TEXT NOT NULL CHECK(durum IN ('Açık', 'İnceleniyor', 'Kapatıldı')) DEFAULT 'Açık',
                sorumlu TEXT NOT NULL DEFAULT '',
                aksiyon_notu TEXT NOT NULL DEFAULT '',
                yanlis_alarm INTEGER NOT NULL DEFAULT 0,
                guncelleyen TEXT NOT NULL,
                guncelleme_tarihi TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS islem_gecmisi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarih_saat TEXT NOT NULL,
                kullanici_adi TEXT NOT NULL,
                rol TEXT NOT NULL,
                islem TEXT NOT NULL,
                kayit_anahtari TEXT,
                detay TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def islem_kaydet(
    kullanici: dict,
    islem: str,
    detay: str = "",
    kayit_anahtari: str = "",
) -> None:
    simdi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _baglanti_al()
    try:
        conn.execute(
            """
            INSERT INTO islem_gecmisi
                (tarih_saat, kullanici_adi, rol, islem, kayit_anahtari, detay)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                simdi,
                kullanici["kullanici_adi"],
                kullanici["rol"],
                islem,
                kayit_anahtari,
                detay.strip(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _tum_durumlari_getir() -> dict[str, dict]:
    conn = _baglanti_al()
    try:
        satirlar = conn.execute(
            """
            SELECT kayit_anahtari, durum, sorumlu, aksiyon_notu,
                   yanlis_alarm, guncelleyen, guncelleme_tarihi
            FROM ihlal_durumlari
            """
        ).fetchall()
        return {s["kayit_anahtari"]: dict(s) for s in satirlar}
    finally:
        conn.close()


def _durum_kaydet(
    kayit_anahtari: str,
    durum: str,
    sorumlu: str,
    aksiyon_notu: str,
    yanlis_alarm: bool,
    kullanici: dict,
    eski_durum: str,
) -> None:
    simdi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    temiz_sorumlu = sorumlu.strip()
    temiz_not = aksiyon_notu.strip()

    conn = _baglanti_al()
    try:
        conn.execute(
            """
            INSERT INTO ihlal_durumlari
                (kayit_anahtari, durum, sorumlu, aksiyon_notu, yanlis_alarm, guncelleyen, guncelleme_tarihi)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(kayit_anahtari) DO UPDATE SET
                durum = excluded.durum,
                sorumlu = excluded.sorumlu,
                aksiyon_notu = excluded.aksiyon_notu,
                yanlis_alarm = excluded.yanlis_alarm,
                guncelleyen = excluded.guncelleyen,
                guncelleme_tarihi = excluded.guncelleme_tarihi
            """,
            (
                kayit_anahtari,
                durum,
                temiz_sorumlu,
                temiz_not,
                int(yanlis_alarm),
                kullanici["kullanici_adi"],
                simdi,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    detay_parcalari = [f"Durum: {eski_durum} → {durum}"]
    if temiz_sorumlu:
        detay_parcalari.append(f"Sorumlu: {temiz_sorumlu}")
    detay_parcalari.append(f"Yanlış Alarm: {'Evet' if yanlis_alarm else 'Hayır'}")
    if temiz_not:
        detay_parcalari.append(f"Not: {temiz_not}")

    islem_kaydet(
        kullanici=kullanici,
        islem="İhlal Durumu Güncellendi",
        detay=" | ".join(detay_parcalari),
        kayit_anahtari=kayit_anahtari,
    )


def _islem_gecmisi_getir(limit: int = 200) -> pd.DataFrame:
    conn = _baglanti_al()
    try:
        satirlar = conn.execute(
            """
            SELECT tarih_saat, kullanici_adi, rol, islem, kayit_anahtari, detay
            FROM islem_gecmisi
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    finally:
        conn.close()

    if not satirlar:
        return pd.DataFrame()

    df = pd.DataFrame([dict(s) for s in satirlar])
    return df.rename(
        columns={
            "tarih_saat": "Tarih / Saat",
            "kullanici_adi": "Kullanıcı",
            "rol": "Rol",
            "islem": "İşlem",
            "kayit_anahtari": "Kayıt Anahtarı",
            "detay": "Detay",
        }
    )


def _anahtar_uret(df: pd.DataFrame) -> list[str]:
    id_adaylari = ("id", "ID", "Id", "Kayıt ID", "Kayit ID", "Kayıt No", "Kayit No", "No")
    for sutun in id_adaylari:
        if sutun in df.columns and df[sutun].notna().all() and df[sutun].is_unique:
            return [f"ID-{v}" for v in df[sutun].tolist()]

    sayac: dict[str, int] = {}
    anahtarlar: list[str] = []
    for _, satir in df.iterrows():
        ham = "|".join(str(v) for v in satir.tolist())
        ozet = hashlib.sha256(ham.encode("utf-8")).hexdigest()[:10].upper()
        tekrar = sayac.get(ozet, 0) + 1
        sayac[ozet] = tekrar
        anahtarlar.append(f"K-{ozet}-{tekrar}")
    return anahtarlar


def durum_takip_paneli(rapor_df: pd.DataFrame, aktif_kullanici: dict) -> None:
    tablolari_hazirla()

    if st.session_state.get("_son_loglanan_kullanici") != aktif_kullanici["kullanici_adi"]:
        islem_kaydet(
            aktif_kullanici,
            "Oturum Açıldı",
            f"{aktif_kullanici['ad_soyad']} panele giriş yaptı.",
        )
        st.session_state["_son_loglanan_kullanici"] = aktif_kullanici["kullanici_adi"]

    st.subheader("İhlal Takip & İşlem Geçmişi")
    sekme_takip, sekme_log = st.tabs(["Durum Takibi", "İşlem Geçmişi (Audit Log)"])

    with sekme_takip:
        if rapor_df.empty:
            st.info("Henüz takip edilecek ihlal kaydı bulunmuyor.")
        else:
            durumlar = _tum_durumlari_getir()
            takip_df = rapor_df.copy().reset_index(drop=True)
            anahtarlar = _anahtar_uret(takip_df)

            takip_df.insert(0, "Kayıt Anahtarı", anahtarlar)
            takip_df["Durum"] = [durumlar.get(k, {}).get("durum", "Açık") for k in anahtarlar]
            takip_df["Sorumlu"] = [durumlar.get(k, {}).get("sorumlu", "") for k in anahtarlar]
            takip_df["Yanlış Alarm"] = [
                "Evet" if durumlar.get(k, {}).get("yanlis_alarm", 0) == 1 else "Hayır"
                for k in anahtarlar
            ]
            takip_df["Aksiyon Notu"] = [
                durumlar.get(k, {}).get("aksiyon_notu", "") for k in anahtarlar
            ]

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Açık", int((takip_df["Durum"] == "Açık").sum()))
            col2.metric("İnceleniyor", int((takip_df["Durum"] == "İnceleniyor").sum()))
            col3.metric("Kapatıldı", int((takip_df["Durum"] == "Kapatıldı").sum()))
            col4.metric("Yanlış Alarm", int((takip_df["Yanlış Alarm"] == "Evet").sum()))

            st.dataframe(takip_df, width="stretch", hide_index=True)

            if aktif_kullanici["rol"] in ("admin", "uzman"):
                etiketler: dict[str, str] = {}
                for _, satir in takip_df.iterrows():
                    anahtar = satir["Kayıt Anahtarı"]
                    tur = f" | {satir['İhlal Türü']}" if "İhlal Türü" in takip_df.columns else ""
                    etiketler[anahtar] = f"{anahtar}{tur} ({satir['Durum']})"

                secilen_anahtar = st.selectbox(
                    "Güncellenecek İhlal Kaydını Seç",
                    options=anahtarlar,
                    format_func=lambda k: etiketler.get(k, k),
                )

                secili_kayit = durumlar.get(secilen_anahtar, {})
                mevcut_durum = secili_kayit.get("durum", "Açık")
                mevcut_index = DURUMLAR.index(mevcut_durum) if mevcut_durum in DURUMLAR else 0

                with st.form("durum_guncelle_formu"):
                    c_form1, c_form2 = st.columns(2)
                    with c_form1:
                        yeni_durum = st.selectbox(
                            "Yeni Durum",
                            options=DURUMLAR,
                            index=mevcut_index,
                            key=f"durum_{secilen_anahtar}",
                        )
                    with c_form2:
                        yeni_sorumlu = st.text_input(
                            "Sorumlu Kişi",
                            value=secili_kayit.get("sorumlu", "") or "",
                            key=f"sorumlu_{secilen_anahtar}",
                        )
                    yeni_yanlis_alarm = st.checkbox(
                        "Yanlış Alarm (False Positive) olarak işaretle",
                        value=bool(secili_kayit.get("yanlis_alarm", 0)),
                        key=f"yanlis_{secilen_anahtar}",
                    )
                    yeni_not = st.text_area(
                        "Alınan Aksiyon / İnceleme Notu",
                        value=secili_kayit.get("aksiyon_notu", "") or "",
                        key=f"not_{secilen_anahtar}",
                    )
                    kaydet = st.form_submit_button(
                        "Durumu Kaydet",
                        type="primary",
                        width="stretch",
                    )

                if kaydet:
                    _durum_kaydet(
                        kayit_anahtari=secilen_anahtar,
                        durum=yeni_durum,
                        sorumlu=yeni_sorumlu,
                        aksiyon_notu=yeni_not,
                        yanlis_alarm=yeni_yanlis_alarm,
                        kullanici=aktif_kullanici,
                        eski_durum=mevcut_durum,
                    )
                    st.success(f"{secilen_anahtar} kaydı güncellendi ve işlem geçmişine yazıldı.")
                    st.rerun()
            else:
                st.info(
                    "İzleyici rolü yalnızca görüntüleme yapabilir. Durum güncellemek için 'uzman' veya 'admin' hesabı gerekir."
                )

    with sekme_log:
        if aktif_kullanici["rol"] != "admin":
            st.warning("İşlem geçmişi (Audit Log) yalnızca yönetici (admin) rolüne açıktır.")
            return

        log_df = _islem_gecmisi_getir()
        if log_df.empty:
            st.info("Henüz kaydedilmiş bir işlem geçmişi yok.")
        else:
            st.caption(f"Son {len(log_df)} işlem listeleniyor (en yeniden eskiye).")
            st.dataframe(log_df, width="stretch", hide_index=True)