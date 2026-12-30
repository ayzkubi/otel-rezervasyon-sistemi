from datetime import date, timedelta
import pytest
from modeller.fiyatlandirma import (
    DusukSezonFiyat,
    FiyatHesaplayici,
    NormalSezonFiyat,
    YuksekSezonFiyat,
)
from modeller.oda import Oda
from modeller.rezervasyon import EkHizmet, Odeme, Rezervasyon
from servisler.hatalar import IsKuraliHatasi
from main import servisleri_hazirla


def test_k4_k5_fiyat_hesaplama_ve_polimorfizm(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    rez_servisi = sistem["rezervasyon"]
    hesaplayici = rez_servisi.fiyat_hesaplayici_getir()

    assert isinstance(hesaplayici.strateji_sec(date(2027, 2, 10)), DusukSezonFiyat)
    assert isinstance(hesaplayici.strateji_sec(date(2027, 10, 23)), NormalSezonFiyat)
    assert isinstance(hesaplayici.strateji_sec(date(2027, 7, 15)), YuksekSezonFiyat)
    assert isinstance(hesaplayici.strateji_sec(date(2026, 12, 31)), YuksekSezonFiyat)

    kahvalti = EkHizmet("Kahvaltı", 250.0, EkHizmet.TUR_KISI_GUN, id=1)
    dokum_normal = hesaplayici.hesapla(
        giris_tarihi=date(2027, 10, 23),
        cikis_tarihi=date(2027, 10, 26),
        taban_fiyat=3200.0,
        kisi_sayisi=2,
        secilen_hizmetler=[(kahvalti, 1)],
        indirim_orani=5.0,
    )
    assert dokum_normal.gece_sayisi == 3
    assert dokum_normal.konaklama_tutari == 9600.0
    assert dokum_normal.ek_hizmet_toplami == 1500.0
    assert dokum_normal.indirim_tutari == 555.0
    assert dokum_normal.toplam_tutar == 10545.0

    dokum_dusuk = hesaplayici.hesapla(
        giris_tarihi=date(2027, 2, 10),
        cikis_tarihi=date(2027, 2, 12),
        taban_fiyat=2000.0,
        kisi_sayisi=2,
    )
    assert dokum_dusuk.toplam_tutar == 3400.0

    dokum_yuksek = hesaplayici.hesapla(
        giris_tarihi=date(2027, 7, 10),
        cikis_tarihi=date(2027, 7, 12),
        taban_fiyat=2000.0,
        kisi_sayisi=2,
    )
    assert dokum_yuksek.toplam_tutar == 5200.0


def test_k1_k2_k3_rezervasyon_cakisma_ayni_gun_ve_kapasite(sistem):
    sistem["kimlik"].giris_yap("resepsiyon@otel.com", "resepsiyon123")
    rs = sistem["rezervasyon"]
    os_ = sistem["oda"]

    oda_105 = os_.odalari_listele(arama="105")[0]
    oda_204 = os_.odalari_listele(arama="204")[0]
    bas = date.today() + timedelta(days=20)
    bit = bas + timedelta(days=3)

    with pytest.raises(IsKuraliHatasi):
        rs.rezervasyon_olustur(1, oda_204.id, bas, bas, 2, 0)
    with pytest.raises(IsKuraliHatasi):
        rs.rezervasyon_olustur(1, oda_204.id, date.today() - timedelta(days=1), bas, 2, 0)
    with pytest.raises(IsKuraliHatasi):
        rs.rezervasyon_olustur(1, oda_105.id, bas, bit, 2, 0)
    with pytest.raises(IsKuraliHatasi):
        rs.rezervasyon_olustur(1, oda_204.id, bas, bit, 0, 1)

    rez1 = rs.rezervasyon_olustur(
        musteri_id=1,
        oda_id=oda_204.id,
        giris_tarihi=bas,
        cikis_tarihi=bit,
        yetiskin_sayisi=2,
        cocuk_sayisi=1,
    )
    assert rez1.rezervasyon_no.startswith("R-")

    with pytest.raises(IsKuraliHatasi):
        rs.rezervasyon_olustur(
            musteri_id=2,
            oda_id=oda_204.id,
            giris_tarihi=bas + timedelta(days=1),
            cikis_tarihi=bit + timedelta(days=2),
            yetiskin_sayisi=2,
        )

    rez2 = rs.rezervasyon_olustur(
        musteri_id=2,
        oda_id=oda_204.id,
        giris_tarihi=bit,
        cikis_tarihi=bit + timedelta(days=2),
        yetiskin_sayisi=2,
    )
    assert rez2.giris_tarihi == rez1.cikis_tarihi

    guncel = rs.rezervasyon_guncelle(
        rezervasyon_id=rez1.id,
        musteri_id=1,
        oda_id=oda_204.id,
        giris_tarihi=bas,
        cikis_tarihi=bit,
        yetiskin_sayisi=2,
        cocuk_sayisi=0,
        notlar="Güncellendi",
    )
    assert guncel.notlar == "Güncellendi"

    rs.rezervasyon_iptal_et(rez1.id)
    rez3 = rs.rezervasyon_olustur(
        musteri_id=3,
        oda_id=oda_204.id,
        giris_tarihi=bas,
        cikis_tarihi=bit,
        yetiskin_sayisi=2,
    )
    assert rez3.id is not None


def test_k6_check_in_ve_check_out(sistem):
    sistem["kimlik"].giris_yap("resepsiyon@otel.com", "resepsiyon123")
    rs = sistem["rezervasyon"]
    os_ = sistem["oda"]

    oda_306 = os_.odalari_listele(arama="306")[0]
    assert oda_306.durum == Oda.DURUM_BOS

    bas = date.today() + timedelta(days=10)
    rez = rs.rezervasyon_olustur(
        musteri_id=1,
        oda_id=oda_306.id,
        giris_tarihi=bas,
        cikis_tarihi=bas + timedelta(days=2),
        yetiskin_sayisi=2,
        baslangic_durumu=Rezervasyon.DURUM_BEKLEMEDE,
    )

    with pytest.raises(IsKuraliHatasi):
        rs.check_in_yap(rez.id)

    rs.rezervasyon_onayla(rez.id)
    konaklayan = rs.check_in_yap(rez.id)
    assert konaklayan.durum == Rezervasyon.DURUM_KONAKLIYOR
    assert os_.oda_getir(oda_306.id).durum == Oda.DURUM_DOLU

    tamamlanan = rs.check_out_yap(rez.id)
    assert tamamlanan.durum == Rezervasyon.DURUM_TAMAMLANDI
    assert os_.oda_getir(oda_306.id).durum == Oda.DURUM_TEMIZLIKTE


def test_k9_odeme_kontrolu_ve_hesaplanan_alanlar(sistem):
    sistem["kimlik"].giris_yap("resepsiyon@otel.com", "resepsiyon123")
    rs = sistem["rezervasyon"]
    os_ = sistem["oda"]
    vt = sistem["vt"]

    sutunlar = {
        s["name"]
        for s in vt.baglan().execute("PRAGMA table_info(rezervasyonlar)").fetchall()
    }
    assert "odeme_durumu" not in sutunlar
    assert "kalan_tutar" not in sutunlar
    assert "gece_sayisi" not in sutunlar

    oda_306 = os_.odalari_listele(arama="306")[0]
    bas = date.today() + timedelta(days=30)
    rez = rs.rezervasyon_olustur(
        musteri_id=1,
        oda_id=oda_306.id,
        giris_tarihi=bas,
        cikis_tarihi=bas + timedelta(days=2),
        yetiskin_sayisi=2,
    )
    assert rez.odeme_durumu == Rezervasyon.ODEME_BEKLIYOR
    assert rez.kalan_tutar == rez.toplam_tutar

    yarisi = round(rez.toplam_tutar / 2.0, 2)
    rs.odeme_kaydet(rez.id, yarisi, Odeme.TUR_KART, "Peşinat")
    rez = rs.rezervasyon_getir(rez.id)
    assert rez.odeme_durumu == Rezervasyon.ODEME_KISMI

    with pytest.raises(IsKuraliHatasi):
        rs.odeme_kaydet(rez.id, rez.kalan_tutar + 10.0, Odeme.TUR_NAKIT)

    rs.odeme_kaydet(rez.id, rez.kalan_tutar, Odeme.TUR_HAVALE, "Kalan")
    rez = rs.rezervasyon_getir(rez.id)
    assert rez.odeme_durumu == Rezervasyon.ODEME_ODENDI
    assert rez.kalan_tutar == 0.0


def test_veritabani_kalicilik(tmp_path):
    vt_yolu = tmp_path / "kalicilik.db"
    vt1, srv1 = servisleri_hazirla(vt_yolu)
    srv1["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    yeni_musteri = srv1["musteri"].musteri_ekle(
        ad="Test",
        soyad="Kalici",
        tc_pasaport_no="11223344556",
        telefon="05327776655",
    )
    kayit_id = yeni_musteri.id
    vt1.kapat()

    vt2, srv2 = servisleri_hazirla(vt_yolu)
    srv2["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    okunan = srv2["musteri"].musteri_getir(kayit_id)
    assert okunan is not None
    assert okunan.ad_soyad == "Test Kalici"
    vt2.kapat()


def test_takvim_rezervasyon_detay_kac_gundur_odada(sistem):
    sistem["kimlik"].giris_yap("yonetici@otel.com", "yonetici123")
    rs = sistem["rezervasyon"]
    konaklayanlar = rs.rezervasyonlari_listele(durum=Rezervasyon.DURUM_KONAKLIYOR)
    assert len(konaklayanlar) > 0

    ornek = konaklayanlar[0]
    detay = rs.rezervasyon_detay_getir(ornek.id)
    assert detay["rezervasyon"].id == ornek.id
    assert detay["musteri"] is not None
    assert detay["oda"] is not None
    assert detay["gecen_gun"] >= 0
    assert ("gündür odada" in detay["konaklama_ozeti"]) or ("Bugün giriş yaptı" in detay["konaklama_ozeti"])
