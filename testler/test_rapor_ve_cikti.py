import csv
from datetime import date, timedelta


def test_ana_panel_ve_k10_uyarilari(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    panel = sistem["rapor"].ana_panel_verileri()

    assert panel["toplam_oda"] > 0
    assert len(panel["son_7_gun_doluluk"]) == 7
    assert len(panel["bugun_girisler"]) >= 1
    assert len(panel["uyarilar"]) >= 3

    uyari_metinleri = " ".join(u["mesaj"].lower() for u in panel["uyarilar"])
    assert "onay" in uyari_metinleri
    assert "ödeme" in uyari_metinleri
    assert "bakımda" in uyari_metinleri


def test_donem_raporu_ve_pdf_csv_cikti(sistem, tmp_path):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    bugun = date.today()
    rapor = sistem["rapor"].donem_raporu_olustur(
        baslangic_tarihi=bugun - timedelta(days=150),
        bitis_tarihi=bugun + timedelta(days=15),
    )

    assert rapor["toplam_gelir"] > 0
    assert rapor["toplam_geceleme"] > 0
    assert rapor["adr"] > 0
    assert rapor["iptal_sayisi"] >= 1
    assert rapor["iptal_orani"] > 0
    assert len(rapor["aylik_gelirler"]) >= 4
    assert len(rapor["oda_tipi_gelirleri"]) >= 1
    assert len(rapor["haftalik_doluluk"]) >= 4

    pdf_cikti = sistem["pdf"]

    rapor_pdf = tmp_path / "rapor.pdf"
    pdf_cikti.rapor_pdf_olustur(rapor_pdf, rapor)
    assert rapor_pdf.exists()
    assert rapor_pdf.read_bytes().startswith(b"%PDF")

    rapor_csv = tmp_path / "rapor.csv"
    pdf_cikti.rapor_csv_olustur(rapor_csv, rapor)
    assert rapor_csv.exists()
    with open(rapor_csv, "r", encoding="utf-8-sig") as f:
        satirlar = list(csv.reader(f, delimiter=";"))
    assert len(satirlar) == len(rapor["rezervasyonlar"]) + 1
    assert satirlar[0][0] == "Rezervasyon No"

    rez = rapor["rezervasyonlar"][0]
    musteri = sistem["musteri"].musteri_getir(rez.musteri_id)
    oda = sistem["oda"].oda_getir(rez.oda_id)
    hizmetler = sistem["rezervasyon"].rezervasyon_hizmetleri_getir(rez.id)
    odemeler = sistem["rezervasyon"].rezervasyon_odemeleri_getir(rez.id)
    belge_pdf = tmp_path / "rezervasyon_belgesi.pdf"
    pdf_cikti.rezervasyon_belgesi_olustur(
        belge_pdf, rez, musteri, oda, hizmetler, odemeler
    )
    assert belge_pdf.exists()
    assert belge_pdf.read_bytes().startswith(b"%PDF")


def test_2024_gunumuz_gelir_gecmisi(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    bugun = date.today()
    rapor = sistem["rapor"].donem_raporu_olustur(
        baslangic_tarihi=date(2024, 1, 1),
        bitis_tarihi=bugun,
    )
    aylar = dict(rapor["aylik_gelirler"])
    assert len(aylar) >= 36
    assert aylar["Oca 24"] > 0
    assert aylar["Tem 24"] > aylar["Oca 24"]
    assert aylar["Oca 25"] > 0
    assert aylar["Tem 25"] > aylar["Oca 25"]
    assert aylar["Oca 26"] > 0
    assert rapor["toplam_gelir"] > 400_000_000
