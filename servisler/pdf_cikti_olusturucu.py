import csv
from pathlib import Path
from typing import Any
import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from modeller.kisi import Musteri
from modeller.oda import Oda
from modeller.rezervasyon import Odeme, Rezervasyon, RezervasyonHizmet


class PdfCiktiOlusturucu:
    _FONT_NORMAL = "TurkceNormal"
    _FONT_KALIN = "TurkceKalin"
    _FONTLAR_YUKLENDI = False
    _LOGO_YOLU = Path(__file__).resolve().parent.parent / "tasarim" / "logo.png"

    def __init__(self):
        self._fontlari_hazirla()

    @classmethod
    def _fontlari_hazirla(cls) -> None:
        if cls._FONTLAR_YUKLENDI:
            return
        mpl_font_klasoru = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        adaylar = [
            (mpl_font_klasoru / "DejaVuSans.ttf", mpl_font_klasoru / "DejaVuSans-Bold.ttf"),
            (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
            (Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/segoeuib.ttf")),
        ]
        for normal_yol, kalin_yol in adaylar:
            if normal_yol.exists() and kalin_yol.exists():
                pdfmetrics.registerFont(TTFont(cls._FONT_NORMAL, str(normal_yol)))
                pdfmetrics.registerFont(TTFont(cls._FONT_KALIN, str(kalin_yol)))
                cls._FONTLAR_YUKLENDI = True
                return
        cls._FONT_NORMAL = "Helvetica"
        cls._FONT_KALIN = "Helvetica-Bold"
        cls._FONTLAR_YUKLENDI = True

    @staticmethod
    def _para_bicimle(tutar: float) -> str:
        metin = f"{float(tutar):,.2f}"
        metin = metin.replace(",", "_").replace(".", ",").replace("_", ".")
        return f"₺{metin}"

    def _stiller(self) -> dict[str, ParagraphStyle]:
        temel = getSampleStyleSheet()
        return {
            "baslik": ParagraphStyle(
                "Baslik",
                parent=temel["Heading1"],
                fontName=self._FONT_KALIN,
                fontSize=15,
                textColor=colors.HexColor("#1D4435"),
                spaceAfter=3,
            ),
            "alt_baslik": ParagraphStyle(
                "AltBaslik",
                parent=temel["Normal"],
                fontName=self._FONT_NORMAL,
                fontSize=9.5,
                textColor=colors.HexColor("#54665D"),
                spaceAfter=4,
            ),
            "bolum": ParagraphStyle(
                "Bolum",
                parent=temel["Heading2"],
                fontName=self._FONT_KALIN,
                fontSize=11,
                textColor=colors.HexColor("#1D4435"),
                spaceBefore=10,
                spaceAfter=6,
            ),
            "metin": ParagraphStyle(
                "Metin",
                parent=temel["Normal"],
                fontName=self._FONT_NORMAL,
                fontSize=9.5,
                textColor=colors.HexColor("#1F2937"),
                leading=14,
            ),
        }

    def _ust_baslik_elemanlari(
        self,
        baslik: str,
        alt_baslik: str,
        stiller: dict[str, ParagraphStyle],
        toplam_genislik: float,
    ) -> list[Any]:
        if self._LOGO_YOLU.exists():
            logo = RLImage(str(self._LOGO_YOLU), width=2.4 * cm, height=2.0 * cm)
            metinler = [
                Paragraph(baslik, stiller["baslik"]),
                Paragraph(alt_baslik, stiller["alt_baslik"]),
            ]
            tablo = Table([[logo, metinler]], colWidths=[2.8 * cm, toplam_genislik - 2.8 * cm])
            tablo.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("LINEBELOW", (0, 0), (-1, 0), 1.0, colors.HexColor("#D2DDD6")),
                    ]
                )
            )
            return [tablo, Spacer(1, 10)]
        return [
            Paragraph(baslik, stiller["baslik"]),
            Paragraph(alt_baslik, stiller["alt_baslik"]),
            Spacer(1, 6),
        ]

    def rezervasyon_belgesi_olustur(
        self,
        dosya_yolu: str | Path,
        rezervasyon: Rezervasyon,
        musteri: Musteri,
        oda: Oda,
        hizmetler: list[RezervasyonHizmet],
        odemeler: list[Odeme],
    ) -> str:
        hedef = str(dosya_yolu)
        stiller = self._stiller()
        belge = SimpleDocTemplate(
            hedef,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm,
        )
        elemanlar: list[Any] = self._ust_baslik_elemanlari(
            "REZERVASYON BELGESİ",
            f"Belge No: {rezervasyon.rezervasyon_no} · Durum: {rezervasyon.durum}",
            stiller,
            17.0 * cm,
        )

        ozet_verisi = [
            ["Rezervasyon Numarası", rezervasyon.rezervasyon_no, "Oluşturma Zamanı", rezervasyon.olusturma_zamani],
            ["Giriş Tarihi", rezervasyon.giris_tarihi.strftime("%d.%m.%Y"), "Çıkış Tarihi", rezervasyon.cikis_tarihi.strftime("%d.%m.%Y")],
            ["Gece Sayısı", f"{rezervasyon.gece_sayisi} gece", "Misafir Sayısı", f"{rezervasyon.yetiskin_sayisi} yetişkin, {rezervasyon.cocuk_sayisi} çocuk"],
        ]
        ozet_tablo = Table(ozet_verisi, colWidths=[3.8 * cm, 4.7 * cm, 3.8 * cm, 4.7 * cm])
        ozet_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF4F1")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EFF4F1")),
                    ("FONTNAME", (0, 0), (-1, -1), self._FONT_NORMAL),
                    ("FONTNAME", (0, 0), (0, -1), self._FONT_KALIN),
                    ("FONTNAME", (2, 0), (2, -1), self._FONT_KALIN),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elemanlar.append(ozet_tablo)
        elemanlar.append(Spacer(1, 10))

        elemanlar.append(Paragraph("Misafir ve Oda Bilgileri", stiller["bolum"]))
        detay_verisi = [
            ["Misafir Ad Soyad", musteri.ad_soyad, "Oda Numarası", oda.oda_no],
            ["TC / Pasaport No", musteri.tc_pasaport_no, "Oda Tipi", oda.oda_tipi_adi],
            ["Telefon", musteri.telefon, "Kat / Kapasite", f"{oda.kat}. Kat · {oda.kapasite} Kişi"],
            ["E-posta / Uyruk", f"{musteri.eposta or '-'} ({musteri.uyruk})", "Özellikler", oda.ozellikler or "-"],
        ]
        detay_tablo = Table(detay_verisi, colWidths=[3.8 * cm, 4.7 * cm, 3.8 * cm, 4.7 * cm])
        detay_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F8FAFC")),
                    ("FONTNAME", (0, 0), (-1, -1), self._FONT_NORMAL),
                    ("FONTNAME", (0, 0), (0, -1), self._FONT_KALIN),
                    ("FONTNAME", (2, 0), (2, -1), self._FONT_KALIN),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elemanlar.append(detay_tablo)
        elemanlar.append(Spacer(1, 10))

        elemanlar.append(Paragraph("Fiyat Dökümü", stiller["bolum"]))
        hizmet_toplami = round(sum(h.toplam_tutar for h in hizmetler), 2)
        konaklama_tutari = round(
            rezervasyon.toplam_tutar + rezervasyon.indirim - hizmet_toplami, 2
        )
        fiyat_satirlari = [["Kalem", "Açıklama", "Tutar"]]
        fiyat_satirlari.append(
            [
                "Konaklama",
                f"{rezervasyon.gece_sayisi} gece · {oda.oda_tipi_adi} (Oda {oda.oda_no})",
                self._para_bicimle(max(0.0, konaklama_tutari)),
            ]
        )
        for h in hizmetler:
            fiyat_satirlari.append(
                [
                    h.hizmet_adi,
                    f"{h.adet} × {self._para_bicimle(h.uygulanan_birim_fiyat)} ({h.fiyatlama_turu})",
                    self._para_bicimle(h.toplam_tutar),
                ]
            )
        if rezervasyon.indirim > 0:
            fiyat_satirlari.append(
                ["İndirim", "Uygulanan indirim tutarı", f"-{self._para_bicimle(rezervasyon.indirim)}"]
            )
        fiyat_satirlari.append(["Toplam Tutar", "", self._para_bicimle(rezervasyon.toplam_tutar)])

        fiyat_tablo = Table(fiyat_satirlari, colWidths=[4.5 * cm, 8.8 * cm, 3.7 * cm])
        fiyat_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4435")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), self._FONT_KALIN),
                    ("FONTNAME", (0, 1), (-1, -2), self._FONT_NORMAL),
                    ("FONTNAME", (0, -1), (-1, -1), self._FONT_KALIN),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EFF4F1")),
                    ("ALIGN", (2, 0), (2, -1), "RIGHT"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elemanlar.append(fiyat_tablo)
        elemanlar.append(Spacer(1, 10))

        elemanlar.append(Paragraph("Ödeme Durumu ve Tahsilat Geçmişi", stiller["bolum"]))
        odenen_toplam = round(sum(o.tutar for o in odemeler), 2)
        kalan = rezervasyon.kalan_tutar_hesapla(odenen_toplam)
        odeme_durumu = rezervasyon.odeme_durumu_hesapla(odenen_toplam)

        odeme_ozet = [
            ["Ödeme Durumu", odeme_durumu, "Toplam Tutar", self._para_bicimle(rezervasyon.toplam_tutar)],
            ["Ödenen Toplam", self._para_bicimle(odenen_toplam), "Kalan Tutar", self._para_bicimle(kalan)],
        ]
        odeme_ozet_tablo = Table(odeme_ozet, colWidths=[3.8 * cm, 4.7 * cm, 3.8 * cm, 4.7 * cm])
        odeme_ozet_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F8FAFC")),
                    ("FONTNAME", (0, 0), (-1, -1), self._FONT_NORMAL),
                    ("FONTNAME", (0, 0), (0, -1), self._FONT_KALIN),
                    ("FONTNAME", (2, 0), (2, -1), self._FONT_KALIN),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elemanlar.append(odeme_ozet_tablo)

        if odemeler:
            elemanlar.append(Spacer(1, 8))
            odeme_satirlari = [["Tarih", "Ödeme Türü", "Açıklama", "Tutar"]]
            for o in odemeler:
                odeme_satirlari.append(
                    [o.tarih, o.odeme_turu, o.aciklama or "-", self._para_bicimle(o.tutar)]
                )
            odeme_tablo = Table(odeme_satirlari, colWidths=[3.5 * cm, 3.0 * cm, 7.0 * cm, 3.5 * cm])
            odeme_tablo.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2D5B47")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), self._FONT_KALIN),
                        ("FONTNAME", (0, 1), (-1, -1), self._FONT_NORMAL),
                        ("ALIGN", (3, 0), (3, -1), "RIGHT"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            elemanlar.append(odeme_tablo)

        if rezervasyon.notlar:
            elemanlar.append(Spacer(1, 10))
            elemanlar.append(Paragraph("Rezervasyon Notu", stiller["bolum"]))
            elemanlar.append(Paragraph(rezervasyon.notlar, stiller["metin"]))

        belge.build(elemanlar)
        return hedef

    def rapor_pdf_olustur(
        self, dosya_yolu: str | Path, rapor: dict[str, Any]
    ) -> str:
        hedef = str(dosya_yolu)
        stiller = self._stiller()
        belge = SimpleDocTemplate(
            hedef,
            pagesize=A4,
            leftMargin=1.8 * cm,
            rightMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm,
        )
        bas = rapor["baslangic_tarihi"].strftime("%d.%m.%Y")
        bit = rapor["bitis_tarihi"].strftime("%d.%m.%Y")

        elemanlar: list[Any] = self._ust_baslik_elemanlari(
            "GELİR VE DOLULUK RAPORU",
            f"Dönem: {bas} – {bit}",
            stiller,
            17.4 * cm,
        )
        elemanlar.append(Paragraph("Özet Göstergeler", stiller["bolum"]))

        kpi_verisi = [
            ["Toplam Gelir", "Doluluk Oranı", "Ort. Gecelik Fiyat (ADR)", "Toplam Geceleme", "İptal Oranı"],
            [
                self._para_bicimle(rapor["toplam_gelir"]),
                f"%{rapor['doluluk_orani']:.1f}",
                self._para_bicimle(rapor["adr"]),
                f"{rapor['toplam_geceleme']} gece",
                f"%{rapor['iptal_orani']:.1f} ({rapor['iptal_sayisi']}/{rapor['toplam_rezervasyon']})",
            ],
        ]
        kpi_tablo = Table(kpi_verisi, colWidths=[3.5 * cm, 2.9 * cm, 4.1 * cm, 3.2 * cm, 3.7 * cm])
        kpi_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4435")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), self._FONT_KALIN),
                    ("FONTNAME", (0, 1), (-1, 1), self._FONT_KALIN),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elemanlar.append(kpi_tablo)
        elemanlar.append(Spacer(1, 10))

        elemanlar.append(Paragraph("Aylık Gelir Dağılımı", stiller["bolum"]))
        ay_verisi = [["Ay", "Gelir"]]
        for etiket, tutar in rapor["aylik_gelirler"]:
            ay_verisi.append([etiket, self._para_bicimle(tutar)])
        ay_tablo = Table(ay_verisi, colWidths=[8.7 * cm, 8.7 * cm])
        ay_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2D5B47")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), self._FONT_KALIN),
                    ("FONTNAME", (0, 1), (-1, -1), self._FONT_NORMAL),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elemanlar.append(ay_tablo)
        elemanlar.append(Spacer(1, 10))

        if rapor["oda_tipi_gelirleri"]:
            elemanlar.append(Paragraph("Oda Tipine Göre Gelir Dağılımı", stiller["bolum"]))
            tip_verisi = [["Oda Tipi", "Gelir", "Pay (%)"]]
            for tip_adi, tutar, pay in rapor["oda_tipi_gelirleri"]:
                tip_verisi.append([tip_adi, self._para_bicimle(tutar), f"%{pay:.1f}"])
            tip_tablo = Table(tip_verisi, colWidths=[7.4 * cm, 6.0 * cm, 4.0 * cm])
            tip_tablo.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2D5B47")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), self._FONT_KALIN),
                        ("FONTNAME", (0, 1), (-1, -1), self._FONT_NORMAL),
                        ("ALIGN", (1, 0), (2, -1), "RIGHT"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            elemanlar.append(tip_tablo)
            elemanlar.append(Spacer(1, 10))

        elemanlar.append(Paragraph("Dönem Rezervasyon Listesi", stiller["bolum"]))
        tum_rez = rapor["rezervasyonlar"]
        pdf_rez = tum_rez[:150]
        if len(tum_rez) > 150:
            elemanlar.append(
                Paragraph(
                    f"Dönemde toplam {len(tum_rez)} kayıt bulunmakta olup en güncel 150 kayıt listelenmiştir.",
                    stiller["metin"],
                )
            )
            elemanlar.append(Spacer(1, 4))
        rez_verisi = [["Rez. No", "Misafir", "Oda", "Giriş", "Çıkış", "Durum", "Tutar"]]
        for r in pdf_rez:
            rez_verisi.append(
                [
                    r.rezervasyon_no,
                    r.musteri_ad_soyad,
                    f"{r.oda_no} ({r.oda_tipi_adi})",
                    r.giris_tarihi.strftime("%d.%m.%Y"),
                    r.cikis_tarihi.strftime("%d.%m.%Y"),
                    r.durum,
                    self._para_bicimle(r.toplam_tutar),
                ]
            )
        rez_tablo = Table(
            rez_verisi,
            colWidths=[2.0 * cm, 3.7 * cm, 3.1 * cm, 2.1 * cm, 2.1 * cm, 2.1 * cm, 2.3 * cm],
        )
        rez_tablo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4435")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), self._FONT_KALIN),
                    ("FONTNAME", (0, 1), (-1, -1), self._FONT_NORMAL),
                    ("ALIGN", (6, 0), (6, -1), "RIGHT"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elemanlar.append(rez_tablo)

        belge.build(elemanlar)
        return hedef

    def rapor_csv_olustur(
        self, dosya_yolu: str | Path, rapor: dict[str, Any]
    ) -> str:
        hedef = str(dosya_yolu)
        with open(hedef, mode="w", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            yazici.writerow(
                [
                    "Rezervasyon No",
                    "Misafir",
                    "Oda No",
                    "Oda Tipi",
                    "Giriş Tarihi",
                    "Çıkış Tarihi",
                    "Gece",
                    "Yetişkin",
                    "Çocuk",
                    "Durum",
                    "Toplam Tutar",
                    "İndirim",
                    "Ödenen Tutar",
                    "Kalan Tutar",
                    "Ödeme Durumu",
                ]
            )
            for r in rapor["rezervasyonlar"]:
                yazici.writerow(
                    [
                        r.rezervasyon_no,
                        r.musteri_ad_soyad,
                        r.oda_no,
                        r.oda_tipi_adi,
                        r.giris_tarihi.strftime("%d.%m.%Y"),
                        r.cikis_tarihi.strftime("%d.%m.%Y"),
                        r.gece_sayisi,
                        r.yetiskin_sayisi,
                        r.cocuk_sayisi,
                        r.durum,
                        f"{r.toplam_tutar:.2f}",
                        f"{r.indirim:.2f}",
                        f"{r.odenen_tutar:.2f}",
                        f"{r.kalan_tutar:.2f}",
                        r.odeme_durumu,
                    ]
                )
        return hedef
