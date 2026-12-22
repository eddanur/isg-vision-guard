from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from fpdf import FPDF
from fpdf.enums import XPos, YPos

PROJE_DIZINI = Path(__file__).resolve().parent
DB_YOLU = PROJE_DIZINI / "database" / "ihlal_kayitlari.db"

_FONT_ADAYLARI = [
    (
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\arialbd.ttf"),
    ),
    (
        PROJE_DIZINI / "fonts" / "DejaVuSans.ttf",
        PROJE_DIZINI / "fonts" / "DejaVuSans-Bold.ttf",
    ),
]


def _turkce_sadelestir(metin: str) -> str:
    donusum = str.maketrans("çğıİöşüÇĞÖŞÜ—–→", "cgiIosuCGOSU-->")
    return metin.translate(donusum)


def _goruntu_yolunu_coz(yol_metni: str) -> Path | None:
    temiz = str(yol_metni).strip()
    if not temiz or temiz.lower() == "nan":
        return None
    aday = Path(temiz)
    if aday.is_file():
        return aday
    proje_ici = PROJE_DIZINI / aday
    if proje_ici.is_file():
        return proje_ici
    return None


def _durumlari_getir() -> dict[str, dict]:
    if not DB_YOLU.exists():
        return {}
    conn = sqlite3.connect(DB_YOLU)
    conn.row_factory = sqlite3.Row
    try:
        satirlar = conn.execute(
            """
            SELECT kayit_anahtari, durum, sorumlu, aksiyon_notu,
                   yanlis_alarm, guncelleyen, guncelleme_tarihi
            FROM ihlal_durumlari
            """
        ).fetchall()
        return {s["kayit_anahtari"]: dict(s) for s in satirlar}
    except sqlite3.OperationalError:
        return {}
    finally:
        conn.close()


class _TutanakPDF(FPDF):
    def __init__(self, belge_no: str) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.belge_no = belge_no
        self.font_adi = "helvetica"
        self.unicode_aktif = False

        for normal_yol, kalin_yol in _FONT_ADAYLARI:
            if normal_yol.is_file():
                self.add_font(family="ISGFont", style="", fname=str(normal_yol))
                if kalin_yol.is_file():
                    self.add_font(family="ISGFont", style="B", fname=str(kalin_yol))
                else:
                    self.add_font(family="ISGFont", style="B", fname=str(normal_yol))
                self.font_adi = "ISGFont"
                self.unicode_aktif = True
                break

        self.set_margins(12, 12, 12)
        self.set_auto_page_break(auto=True, margin=15)

    def _metin(self, deger: object) -> str:
        metin = "" if deger is None else str(deger)
        return metin if self.unicode_aktif else _turkce_sadelestir(metin)

    def header(self) -> None:
        self.set_fill_color(24, 34, 48)
        self.rect(12, 10, 186, 20, style="F")

        self.set_xy(16, 13)
        self.set_text_color(255, 255, 255)
        self.set_font(self.font_adi, style="B", size=13)
        self.cell(
            122,
            7,
            text=self._metin("İSG VISION GUARD — İHLAL TUTANAĞI"),
            new_x=XPos.RIGHT,
            new_y=YPos.TOP,
        )
        self.set_font(self.font_adi, style="", size=9)
        self.cell(
            56,
            7,
            text=self._metin(f"Belge No: {self.belge_no}"),
            align="R",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.set_x(16)
        self.set_font(self.font_adi, style="", size=8)
        self.set_text_color(210, 220, 232)
        self.cell(
            178,
            5,
            text=self._metin("İş Sağlığı ve Güvenliği Görsel İhlal Tespit ve Takip Sistemi"),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.set_text_color(25, 25, 25)
        self.set_y(36)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_draw_color(200, 205, 212)
        self.line(12, self.get_y(), 198, self.get_y())
        self.ln(2)
        self.set_font(self.font_adi, style="", size=8)
        self.set_text_color(100, 105, 112)
        simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
        self.cell(
            120,
            5,
            text=self._metin(f"Oluşturulma Tarihi: {simdi}"),
            new_x=XPos.RIGHT,
            new_y=YPos.TOP,
        )
        self.cell(
            66,
            5,
            text=self._metin(f"Sayfa {self.page_no()}"),
            align="R",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )


def tutanak_pdf_olustur(
    kayit: dict,
    durum_bilgisi: dict,
    olusturan_ad: str,
) -> bytes:
    kayit_no = kayit.get("Kayıt No", "-")
    belge_no = f"ISG-{kayit_no}"

    pdf = _TutanakPDF(belge_no=belge_no)
    pdf.add_page()

    # 1) İhlal Bilgileri Tablosu
    pdf.set_font(pdf.font_adi, style="B", size=11)
    pdf.set_text_color(24, 34, 48)
    pdf.cell(
        186,
        7,
        text=pdf._metin("1. İhlal Kayıt Bilgileri"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1)

    durum = durum_bilgisi.get("durum") or "Açık"
    sorumlu = (durum_bilgisi.get("sorumlu") or "").strip() or "Belirtilmedi"
    yanlis_alarm = "Evet" if durum_bilgisi.get("yanlis_alarm", 0) == 1 else "Hayır"
    guncelleme_tarihi = (durum_bilgisi.get("guncelleme_tarihi") or "").strip()
    guncelleyen = (durum_bilgisi.get("guncelleyen") or "").strip()
    son_guncelleme = (
        f"{guncelleme_tarihi} ({guncelleyen})"
        if guncelleme_tarihi and guncelleyen
        else "Henüz güncellenmedi"
    )
    guven = kayit.get("Güven Oranı (%)", "-")

    satirlar = [
        ("Kayıt No", f"ID-{kayit_no}"),
        ("Tespit Tarihi / Saati", kayit.get("Tarih", "-")),
        ("İhlal Türü", kayit.get("İhlal Türü", "-")),
        ("Model Güven Oranı", f"%{guven}"),
        ("İhlal Durumu", durum),
        ("Sorumlu Kişi", sorumlu),
        ("Yanlış Alarm (False Positive)", yanlis_alarm),
        ("Son Güncelleme", son_guncelleme),
    ]

    pdf.set_draw_color(205, 210, 218)
    pdf.set_text_color(25, 25, 25)
    for etiket, deger in satirlar:
        pdf.set_fill_color(240, 243, 247)
        pdf.set_font(pdf.font_adi, style="B", size=9.5)
        pdf.cell(
            58,
            7.5,
            text=pdf._metin(f"  {etiket}"),
            border=1,
            fill=True,
            new_x=XPos.RIGHT,
            new_y=YPos.TOP,
        )
        pdf.set_font(pdf.font_adi, style="", size=9.5)
        pdf.cell(
            128,
            7.5,
            text=pdf._metin(f"  {deger}"),
            border=1,
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

    pdf.ln(5)

    # 2) Alınan Aksiyon / İnceleme Notu
    pdf.set_font(pdf.font_adi, style="B", size=11)
    pdf.set_text_color(24, 34, 48)
    pdf.cell(
        186,
        7,
        text=pdf._metin("2. Alınan Aksiyon ve İnceleme Notu"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1)

    aksiyon_notu = (durum_bilgisi.get("aksiyon_notu") or "").strip()
    if not aksiyon_notu:
        aksiyon_notu = "Henüz aksiyon veya inceleme notu girilmedi."

    pdf.set_font(pdf.font_adi, style="", size=9.5)
    pdf.set_text_color(30, 30, 30)
    pdf.multi_cell(
        186,
        6.5,
        text=pdf._metin(aksiyon_notu),
        border=1,
        align="L",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.ln(5)

    # 3) Kanıt Görüntüsü
    if pdf.get_y() > 170:
        pdf.add_page()

    pdf.set_font(pdf.font_adi, style="B", size=11)
    pdf.set_text_color(24, 34, 48)
    pdf.cell(
        186,
        7,
        text=pdf._metin("3. Kanıt Görüntüsü"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1)

    kutu_y = pdf.get_y()
    pdf.set_draw_color(205, 210, 218)
    pdf.rect(12, kutu_y, 186, 88)

    goruntu_yolu = _goruntu_yolunu_coz(str(kayit.get("Görüntü Dosyası", "")))
    goruntu_eklendi = False
    if goruntu_yolu is not None:
        try:
            pdf.image(
                str(goruntu_yolu),
                x=14,
                y=kutu_y + 2,
                w=182,
                h=84,
                keep_aspect_ratio=True,
            )
            goruntu_eklendi = True
        except Exception:
            goruntu_eklendi = False

    if not goruntu_eklendi:
        pdf.set_xy(12, kutu_y + 40)
        pdf.set_font(pdf.font_adi, style="", size=9.5)
        pdf.set_text_color(120, 125, 132)
        pdf.cell(
            186,
            8,
            text=pdf._metin("Kanıt görüntüsü dosyası bulunamadı veya okunamadı."),
            align="C",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

    pdf.set_y(kutu_y + 94)

    # 4) Onay ve İmza Alanı
    if pdf.get_y() > 235:
        pdf.add_page()

    pdf.set_font(pdf.font_adi, style="B", size=11)
    pdf.set_text_color(24, 34, 48)
    pdf.cell(
        186,
        7,
        text=pdf._metin("4. Onay ve İmzalar"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1)

    imza_y = pdf.get_y()
    imza_kutulari = [
        (12, "Tutanak Düzenleyen", olusturan_ad),
        (108, "Saha Sorumlusu / Onaylayan", sorumlu if sorumlu != "Belirtilmedi" else ""),
    ]

    for kutu_x, baslik, isim in imza_kutulari:
        pdf.set_draw_color(190, 196, 205)
        pdf.rect(kutu_x, imza_y, 90, 30)
        pdf.set_xy(kutu_x + 3, imza_y + 3)
        pdf.set_font(pdf.font_adi, style="B", size=9.5)
        pdf.set_text_color(24, 34, 48)
        pdf.cell(84, 5.5, text=pdf._metin(baslik))

        pdf.set_xy(kutu_x + 3, imza_y + 10)
        pdf.set_font(pdf.font_adi, style="", size=9)
        pdf.set_text_color(50, 55, 60)
        ad_satiri = f"Ad Soyad: {isim}" if isim else "Ad Soyad: _______________________"
        pdf.cell(84, 5.5, text=pdf._metin(ad_satiri))

        pdf.set_xy(kutu_x + 3, imza_y + 21)
        pdf.cell(84, 5.5, text=pdf._metin("Tarih / İmza: ____________________"))

    return bytes(pdf.output())


def pdf_rapor_paneli(rapor_df: pd.DataFrame, aktif_kullanici: dict) -> None:
    st.subheader("PDF İhlal Tutanağı")
    if rapor_df.empty:
        st.info("Tutanak oluşturulacak ihlal kaydı bulunmuyor.")
        return

    durumlar = _durumlari_getir()
    kayitlar = rapor_df.to_dict(orient="records")

    secenekler = list(range(len(kayitlar)))

    def _etiket(i: int) -> str:
        k = kayitlar[i]
        anahtar = f"ID-{k.get('Kayıt No', '')}"
        durum = durumlar.get(anahtar, {}).get("durum", "Açık")
        return f"ID-{k.get('Kayıt No', '-')} | {k.get('Tarih', '-')} | {k.get('İhlal Türü', '-')} ({durum})"

    secilen_index = st.selectbox(
        "Tutanağı Hazırlanacak İhlal Kaydını Seç",
        options=secenekler,
        format_func=_etiket,
        key="pdf_kayit_secimi",
    )

    secili_kayit = kayitlar[secilen_index]
    anahtar = f"ID-{secili_kayit.get('Kayıt No', '')}"
    durum_bilgisi = durumlar.get(anahtar, {})

    pdf_bytes = tutanak_pdf_olustur(
        kayit=secili_kayit,
        durum_bilgisi=durum_bilgisi,
        olusturan_ad=aktif_kullanici.get("ad_soyad", aktif_kullanici.get("kullanici_adi", "")),
    )

    st.download_button(
        label="📄 Seçili Kaydın PDF İhlal Tutanağını İndir",
        data=pdf_bytes,
        file_name=f"isg_tutanak_ID{secili_kayit.get('Kayıt No', 'kayit')}.pdf",
        mime="application/pdf",
        width="stretch",
        key="pdf_tutanak_indir",
    )