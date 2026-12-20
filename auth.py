from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st

PROJE_DIZINI = Path(__file__).resolve().parent
DB_YOLU = PROJE_DIZINI / "database" / "ihlal_kayitlari.db"
ITERASYON = 600_000  # OWASP PBKDF2-HMAC-SHA256 onerisi
ROLLER = ("admin", "uzman", "izleyici")


def _baglanti_al() -> sqlite3.Connection:
    DB_YOLU.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_YOLU)
    conn.row_factory = sqlite3.Row
    return conn


def tablo_hazirla() -> None:
    conn = _baglanti_al()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kullanicilar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_adi TEXT UNIQUE NOT NULL,
                ad_soyad TEXT NOT NULL,
                rol TEXT NOT NULL CHECK(rol IN ('admin', 'uzman', 'izleyici')),
                tuz_hex TEXT NOT NULL,
                sifre_hash_hex TEXT NOT NULL,
                iterasyon INTEGER NOT NULL,
                aktif INTEGER NOT NULL DEFAULT 1,
                olusturma_tarihi TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def sifre_ozetle(
    sifre: str,
    tuz: bytes | None = None,
    iterasyon: int = ITERASYON,
) -> tuple[str, str, int]:
    secili_tuz = tuz if tuz is not None else os.urandom(16)
    ozet = hashlib.pbkdf2_hmac(
        "sha256",
        sifre.encode("utf-8"),
        secili_tuz,
        iterasyon,
    )
    return secili_tuz.hex(), ozet.hex(), iterasyon


def sifre_dogrula(
    sifre: str,
    tuz_hex: str,
    kayitli_hash_hex: str,
    iterasyon: int,
) -> bool:
    _, hesaplanan_hash_hex, _ = sifre_ozetle(
        sifre,
        tuz=bytes.fromhex(tuz_hex),
        iterasyon=iterasyon,
    )
    return hmac.compare_digest(hesaplanan_hash_hex, kayitli_hash_hex)


def kullanici_sayisi() -> int:
    conn = _baglanti_al()
    try:
        satir = conn.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()
        return int(satir[0]) if satir else 0
    finally:
        conn.close()


def kullanici_olustur(
    kullanici_adi: str,
    ad_soyad: str,
    sifre: str,
    rol: str,
) -> tuple[bool, str]:
    temiz_kadi = kullanici_adi.strip().lower()
    temiz_ad = ad_soyad.strip()
    if len(temiz_kadi) < 3:
        return False, "Kullanıcı adı en az 3 karakter olmalı."
    if not temiz_ad:
        return False, "Ad Soyad boş bırakılamaz."
    if len(sifre) < 6 or len(sifre) > 1024:
        return False, "Şifre 6 ile 1024 karakter arasında olmalı."
    if rol not in ROLLER:
        return False, "Geçersiz rol seçimi."

    tuz_hex, hash_hex, iterasyon = sifre_ozetle(sifre)
    simdi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _baglanti_al()
    try:
        conn.execute(
            """
            INSERT INTO kullanicilar
                (kullanici_adi, ad_soyad, rol, tuz_hex, sifre_hash_hex, iterasyon, aktif, olusturma_tarihi)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (temiz_kadi, temiz_ad, rol, tuz_hex, hash_hex, iterasyon, simdi),
        )
        conn.commit()
        return True, f"'{temiz_kadi}' kullanıcısı ({rol}) oluşturuldu."
    except sqlite3.IntegrityError:
        return False, "Bu kullanıcı adı zaten kayıtlı."
    finally:
        conn.close()


def giris_dogrula(kullanici_adi: str, sifre: str) -> dict | None:
    if not kullanici_adi or not sifre or len(sifre) > 1024:
        return None
    temiz_kadi = kullanici_adi.strip().lower()
    conn = _baglanti_al()
    try:
        kayit = conn.execute(
            """
            SELECT kullanici_adi, ad_soyad, rol, tuz_hex, sifre_hash_hex, iterasyon, aktif
            FROM kullanicilar
            WHERE kullanici_adi = ?
            """,
            (temiz_kadi,),
        ).fetchone()
    finally:
        conn.close()

    if kayit is None or kayit["aktif"] != 1:
        return None

    if sifre_dogrula(
        sifre,
        kayit["tuz_hex"],
        kayit["sifre_hash_hex"],
        int(kayit["iterasyon"]),
    ):
        return {
            "kullanici_adi": kayit["kullanici_adi"],
            "ad_soyad": kayit["ad_soyad"],
            "rol": kayit["rol"],
        }
    return None


def kullanicilari_listele() -> list[dict]:
    conn = _baglanti_al()
    try:
        satirlar = conn.execute(
            """
            SELECT kullanici_adi, ad_soyad, rol, olusturma_tarihi
            FROM kullanicilar
            ORDER BY id ASC
            """
        ).fetchall()
        return [dict(s) for s in satirlar]
    finally:
        conn.close()


def _ilk_kurulum_ekrani() -> None:
    st.title("🦺 İSG Vision Guard — İlk Kurulum")
    st.info(
        "Sistemde henüz kayıtlı kullanıcı yok. Başlamak için ilk yönetici (admin) hesabını oluşturun."
    )
    with st.form("ilk_admin_formu"):
        ad_soyad = st.text_input("Ad Soyad")
        kullanici_adi = st.text_input("Kullanıcı Adı")
        sifre = st.text_input("Şifre (en az 6 karakter)", type="password")
        sifre_tekrar = st.text_input("Şifre (Tekrar)", type="password")
        kaydet = st.form_submit_button(
            "Yönetici Hesabını Oluştur",
            type="primary",
            width="stretch",
        )

    if kaydet:
        if sifre != sifre_tekrar:
            st.error("Şifreler birbiriyle eşleşmiyor.")
            return
        basarili, mesaj = kullanici_olustur(kullanici_adi, ad_soyad, sifre, "admin")
        if basarili:
            st.session_state["kullanici"] = {
                "kullanici_adi": kullanici_adi.strip().lower(),
                "ad_soyad": ad_soyad.strip(),
                "rol": "admin",
            }
            st.rerun()
        else:
            st.error(mesaj)


def _giris_ekrani() -> None:
    st.title("🦺 İSG Vision Guard — Giriş")
    st.caption("Devam etmek için yetkili kullanıcı girişi yapın.")
    with st.form("giris_formu"):
        kullanici_adi = st.text_input("Kullanıcı Adı")
        sifre = st.text_input("Şifre", type="password")
        giris = st.form_submit_button("Giriş Yap", type="primary", width="stretch")

    if giris:
        kullanici = giris_dogrula(kullanici_adi, sifre)
        if kullanici:
            st.session_state["kullanici"] = kullanici
            st.rerun()
        else:
            st.error("Kullanıcı adı veya şifre hatalı.")


def _yan_panel_kullanici_kutusu(kullanici: dict) -> None:
    rol_etiket = {
        "admin": "Yönetici (admin)",
        "uzman": "İSG Uzmanı (uzman)",
        "izleyici": "İzleyici (izleyici)",
    }
    with st.sidebar:
        st.divider()
        st.markdown(f"**👤 {kullanici['ad_soyad']}**")
        st.caption(rol_etiket.get(kullanici["rol"], kullanici["rol"]))

        if st.button("Çıkış Yap", type="secondary"):
            st.session_state.pop("kullanici", None)
            st.rerun()

        if kullanici["rol"] == "admin":
            with st.expander("Kullanıcı Yönetimi"):
                with st.form("yeni_kullanici_formu", clear_on_submit=True):
                    yeni_ad = st.text_input("Ad Soyad")
                    yeni_kadi = st.text_input("Kullanıcı Adı")
                    yeni_sifre = st.text_input("Şifre", type="password")
                    yeni_rol = st.selectbox("Rol", ROLLER, index=1)
                    ekle = st.form_submit_button("Kullanıcı Ekle", width="stretch")
                if ekle:
                    basarili, mesaj = kullanici_olustur(
                        yeni_kadi, yeni_ad, yeni_sifre, yeni_rol
                    )
                    if basarili:
                        st.success(mesaj)
                    else:
                        st.error(mesaj)

                st.caption("Kayıtlı Kullanıcılar")
                for u in kullanicilari_listele():
                    st.write(f"- **{u['kullanici_adi']}** ({u['rol']})")


def giris_kontrolu() -> dict:
    tablo_hazirla()
    kullanici = st.session_state.get("kullanici")
    if kullanici is None:
        if kullanici_sayisi() == 0:
            _ilk_kurulum_ekrani()
        else:
            _giris_ekrani()
        st.stop()

    _yan_panel_kullanici_kutusu(kullanici)
    return kullanici