import pytest
from modeller.kisi import Kisi, Musteri, Personel
from modeller.oda import Oda
from servisler.hatalar import IsKuraliHatasi


def test_kalitim_ve_polimorfizm_kisi(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    musteri = sistem["musteri"].musterileri_listele()[0]
    personel = sistem["kimlik"].aktif_kullanici
    assert isinstance(musteri, Kisi)
    assert isinstance(musteri, Musteri)
    assert isinstance(personel, Kisi)
    assert isinstance(personel, Personel)
    assert musteri.tc_pasaport_no in musteri.kimlik_ozeti()
    assert personel.kullanici_adi in personel.kimlik_ozeti()


def test_musteri_crud_ve_k8_dogrulama(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    ms = sistem["musteri"]

    with pytest.raises(IsKuraliHatasi):
        ms.musteri_ekle("", "Yılmaz", "12345678901", "05321112233")
    with pytest.raises(IsKuraliHatasi):
        ms.musteri_ekle("Ali", "Yılmaz", "12345", "05321112233", uyruk="T.C.")
    with pytest.raises(IsKuraliHatasi):
        ms.musteri_ekle("Ali", "Yılmaz", "12345678901", "0532111", uyruk="T.C.")
    with pytest.raises(IsKuraliHatasi):
        ms.musteri_ekle("Ali", "Yılmaz", "12345678901", "05321112233", eposta="hatali_eposta")

    yeni = ms.musteri_ekle(
        ad="Can",
        soyad="Yıldız",
        tc_pasaport_no="98765432101",
        telefon="0532 555 44 33",
        eposta="can.yildiz@ornek.com",
        uyruk="T.C.",
        dogum_tarihi="1992-03-15",
    )
    assert yeni.telefon == "05325554433"

    guncel = ms.musteri_guncelle(
        musteri_id=yeni.id,
        ad="Caner",
        soyad="Yıldız",
        tc_pasaport_no="98765432101",
        telefon="05325554499",
        eposta="caner@ornek.com",
        uyruk="T.C.",
    )
    assert guncel.ad == "Caner"

    bulunanlar = ms.musterileri_listele(arama="Caner")
    assert len(bulunanlar) == 1
    assert bulunanlar[0].id == yeni.id

    ms.musteri_sil(yeni.id)
    assert ms.musteri_getir(yeni.id) is None


def test_k7_aktif_rezervasyonlu_musteri_ve_oda_silinemez(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    ms = sistem["musteri"]
    os_ = sistem["oda"]

    with pytest.raises(IsKuraliHatasi):
        ms.musteri_sil(1)
    pasif_musteri = ms.musteri_pasif_yap(1)
    assert pasif_musteri.aktif is False

    odalar = os_.odalari_listele(arama="204")
    oda_204 = odalar[0]
    with pytest.raises(IsKuraliHatasi):
        os_.oda_sil(oda_204.id)
    pasif_oda = os_.oda_pasif_yap(oda_204.id)
    assert pasif_oda.aktif is False


def test_oda_ve_oda_tipi_crud_ve_k8_benzersizlik(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    os_ = sistem["oda"]

    yeni_tip = os_.oda_tipi_ekle("Teras Suit", 4, 9800.0, "Geniş teraslı suit")
    assert yeni_tip.id is not None

    yeni_oda = os_.oda_ekle("1101", yeni_tip.id, 11, Oda.DURUM_BOS, "Balkon, Klima")
    assert yeni_oda.oda_no == "1101"

    with pytest.raises(IsKuraliHatasi):
        os_.oda_ekle("1101", yeni_tip.id, 11, Oda.DURUM_BOS)

    with pytest.raises(IsKuraliHatasi):
        os_.oda_tipi_sil(yeni_tip.id)

    os_.oda_durumu_guncelle(yeni_oda.id, Oda.DURUM_DOLU)
    with pytest.raises(IsKuraliHatasi):
        os_.oda_durumu_guncelle(yeni_oda.id, Oda.DURUM_BAKIMDA)

    os_.oda_durumu_guncelle(yeni_oda.id, Oda.DURUM_TEMIZLIKTE)
    os_.oda_durumu_guncelle(yeni_oda.id, Oda.DURUM_BOS)

    os_.oda_sil(yeni_oda.id)
    os_.oda_tipi_sil(yeni_tip.id)


def test_dort_yuz_oda_ve_gelismis_oda_filtreleme(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    os_ = sistem["oda"]

    tum_odalar = os_.odalari_listele()
    assert len(tum_odalar) == 400

    kat_3 = os_.odalari_listele(kat=3)
    assert len(kat_3) == 40
    assert all(o.kat == 3 for o in kat_3)

    jakuzili = os_.odalari_listele(ozellik="Jakuzi")
    assert len(jakuzili) == 30
    assert all("Jakuzi" in o.ozellikler for o in jakuzili)

    bakimda = os_.odalari_listele(durum=Oda.DURUM_BAKIMDA)
    assert len(bakimda) == 10
    assert all(o.durum == Oda.DURUM_BAKIMDA for o in bakimda)

    aktifler = os_.odalari_listele(aktiflik="Aktif")
    assert len(aktifler) == 400
