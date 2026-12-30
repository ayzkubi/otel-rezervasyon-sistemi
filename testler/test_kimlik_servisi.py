from datetime import date, timedelta
import pytest
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi


def test_giris_eposta_ve_telefon_ve_sifre_ozetleme(sistem):
    kimlik = sistem["kimlik"]
    yonetici = kimlik.giris_yap("yonetici@otel.com", "yonetici123")
    assert yonetici.yonetici_mi is True
    assert yonetici.sifre_ozeti != "yonetici123"
    assert yonetici.sifre_ozeti.startswith("pbkdf2_sha256$")
    assert KimlikServisi.sifre_dogrula("yonetici123", yonetici.sifre_ozeti) is True
    assert KimlikServisi.sifre_dogrula("yanlis", yonetici.sifre_ozeti) is False

    kimlik.cikis_yap()
    tel_giris = kimlik.giris_yap("0532 100 00 01", "yonetici123")
    assert tel_giris.id == yonetici.id

    kimlik.cikis_yap()
    res = kimlik.giris_yap("05321000002", "resepsiyon123")
    assert res.rol == "resepsiyon"


def test_hesap_olusturma_ve_dogrulama(sistem):
    kimlik = sistem["kimlik"]

    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("", "yeni@otel.com", "05327778899", "sifre123", "sifre123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("Mert Ak", "gecersiz_eposta", "05327778899", "sifre123", "sifre123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("Mert Ak", "mert@otel.com", "0532777", "sifre123", "sifre123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("Mert Ak", "mert@otel.com", "05327778899", "123", "123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("Mert Ak", "mert@otel.com", "05327778899", "sifre123", "farkli123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("Mert Ak", "yonetici@otel.com", "05327778899", "sifre123", "sifre123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.kayit_ol("Mert Ak", "mert@otel.com", "05321000001", "sifre123", "sifre123")

    yeni = kimlik.kayit_ol(
        ad_soyad="Mert Ak",
        eposta="mert@otel.com",
        telefon="0532 777 88 99",
        sifre="mert1234",
        sifre_tekrar="mert1234",
        rol="resepsiyon",
    )
    assert yeni.id is not None
    assert yeni.telefon == "05327778899"
    assert yeni.sifre_ozeti.startswith("pbkdf2_sha256$")

    giris1 = kimlik.giris_yap("mert@otel.com", "mert1234")
    assert giris1.id == yeni.id
    kimlik.cikis_yap()

    giris2 = kimlik.giris_yap("05327778899", "mert1234")
    assert giris2.id == yeni.id


def test_hatali_giris_engellenir(sistem):
    kimlik = sistem["kimlik"]
    with pytest.raises(IsKuraliHatasi):
        kimlik.giris_yap("yonetici@otel.com", "yanlis_sifre")
    with pytest.raises(IsKuraliHatasi):
        kimlik.giris_yap("", "")


def test_sifre_degistirme(sistem):
    kimlik = sistem["kimlik"]
    kimlik.giris_yap("resepsiyon@otel.com", "resepsiyon123")
    with pytest.raises(IsKuraliHatasi):
        kimlik.sifre_degistir("yanlis", "yeni1234", "yeni1234")
    with pytest.raises(IsKuraliHatasi):
        kimlik.sifre_degistir("resepsiyon123", "123", "123")

    kimlik.sifre_degistir("resepsiyon123", "yeniSifre99", "yeniSifre99")
    kimlik.cikis_yap()

    with pytest.raises(IsKuraliHatasi):
        kimlik.giris_yap("resepsiyon@otel.com", "resepsiyon123")
    personel = kimlik.giris_yap("05321000002", "yeniSifre99")
    assert personel.eposta == "resepsiyon@otel.com"


def test_rol_yetkilendirmesi(sistem):
    kimlik = sistem["kimlik"]
    oda_servisi = sistem["oda"]
    musteri_servisi = sistem["musteri"]
    rapor_servisi = sistem["rapor"]
    rez_servisi = sistem["rezervasyon"]

    kimlik.giris_yap("resepsiyon@otel.com", "resepsiyon123")

    with pytest.raises(YetkiHatasi):
        kimlik.personelleri_listele()
    with pytest.raises(YetkiHatasi):
        oda_servisi.oda_tipi_ekle("Kral", 4, 8000.0)
    with pytest.raises(YetkiHatasi):
        oda_servisi.oda_ekle("999", 1, 9)
    with pytest.raises(YetkiHatasi):
        musteri_servisi.musteri_sil(1)
    with pytest.raises(YetkiHatasi):
        rapor_servisi.donem_raporu_olustur(date.today() - timedelta(days=30), date.today())
    with pytest.raises(YetkiHatasi):
        rez_servisi.sezon_ekle("Test", "2026-01-01", "2026-01-10", 1.1)

    odalar = oda_servisi.odalari_listele()
    assert len(odalar) > 0
    panel = rapor_servisi.ana_panel_verileri()
    assert "doluluk_orani" in panel


def test_personel_crud_yonetici(sistem):
    kimlik = sistem["kimlik"]
    yonetici = kimlik.giris_yap("yonetici@otel.com", "yonetici123")

    yeni = kimlik.personel_ekle(
        ad_soyad="Deniz Kaya",
        kullanici_adi="deniz@otel.com",
        sifre="deniz123",
        rol="resepsiyon",
        telefon="05329998877",
        eposta="deniz@otel.com",
    )
    assert yeni.id is not None

    with pytest.raises(IsKuraliHatasi):
        kimlik.personel_sil(yonetici.id)

    kimlik.personel_guncelle(
        personel_id=yeni.id,
        ad_soyad="Deniz Ak",
        kullanici_adi="deniz@otel.com",
        rol="resepsiyon",
        aktif=False,
        telefon="05329998877",
        eposta="deniz@otel.com",
    )
    kimlik.cikis_yap()
    with pytest.raises(IsKuraliHatasi):
        kimlik.giris_yap("deniz@otel.com", "deniz123")

    kimlik.giris_yap("yonetici@otel.com", "yonetici123")
    kimlik.personel_sil(yeni.id)
