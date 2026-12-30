import sqlite3
import pytest
from modeller.calisan import DepartmanGorevi
from modeller.kisi import Personel
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from veritabani.veritabani_yoneticisi import VeritabaniYoneticisi


def test_yonetici_tum_departmanlara_erisebilir_ve_yonetebilir(sistem):
    kimlik = sistem["kimlik"]
    calisan = sistem["calisan"]
    kimlik.giris_yap("yonetici@otel.com", "yonetici123")

    departmanlar = calisan.erisilebilir_departmanlar()
    assert departmanlar == ["resepsiyon", *Personel.DEPARTMAN_ROLLERI]
    assert len(departmanlar) == 9

    assert len(calisan.departman_personellerini_listele("resepsiyon")) == 8
    assert len(calisan.departman_personellerini_listele("muhasebe")) == 6
    assert len(calisan.departman_personellerini_listele("teknik_departman")) == 10
    assert len(calisan.departman_personellerini_listele("bellboy")) == 8
    assert len(calisan.departman_personellerini_listele("sef")) == 6
    assert len(calisan.departman_personellerini_listele("komi")) == 16
    assert len(calisan.departman_personellerini_listele("garson")) == 22
    assert len(calisan.departman_personellerini_listele("asci")) == 14
    assert len(calisan.departman_personellerini_listele("house_keeper")) == 32
    assert calisan.toplam_calisan_sayisi() >= 123

    for dep in departmanlar:
        personeller = calisan.departman_personellerini_listele(dep)
        assert len(personeller) >= 1
        ozet = calisan.departman_ozet_bilgisi(dep)
        assert ozet["departman"] == dep

    yeni = calisan.calisan_ekle(
        ad_soyad="Burcu Demir",
        eposta="burcu.muhasebe@otel.com",
        telefon="05328887766",
        sifre="burcu123",
        departman="muhasebe",
        vardiya="Akşam",
    )
    assert yeni.rol == "muhasebe"
    assert yeni.vardiya == "Akşam"

    gorev = calisan.gorev_ekle(
        departman="bellboy",
        baslik="VIP bagaj karşılama",
        aciklama="Oda 304 misafiri için",
        oda_no="304",
        durum=DepartmanGorevi.DURUM_BEKLIYOR,
    )
    assert gorev.departman == "bellboy"
    calisan.gorev_guncelle(
        gorev_id=gorev.id,
        baslik="VIP bagaj karşılama",
        aciklama="Tamamlandı",
        oda_no="304",
        durum=DepartmanGorevi.DURUM_TAMAMLANDI,
    )
    calisan.gorev_sil(gorev.id)
    calisan.calisan_sil(yeni.id)


def test_muhasebe_sadece_muhasebe_bolumune_erisebilir(sistem):
    kimlik = sistem["kimlik"]
    calisan = sistem["calisan"]
    oda_servisi = sistem["oda"]
    musteri_servisi = sistem["musteri"]
    rez_servisi = sistem["rezervasyon"]

    kimlik.giris_yap("muhasebe@otel.com", "muhasebe123")
    assert calisan.erisilebilir_departmanlar() == ["muhasebe"]

    muhasebe_personel = calisan.departman_personellerini_listele("muhasebe")
    assert len(muhasebe_personel) >= 1
    ozet = calisan.departman_ozet_bilgisi("muhasebe")
    assert "toplam_tahsilat" in ozet

    yeni_gorev = calisan.gorev_ekle(
        departman="muhasebe",
        baslik="Haftalık fatura mutabakatı",
        durum=DepartmanGorevi.DURUM_DEVAM,
    )
    assert yeni_gorev.departman == "muhasebe"

    diger_departmanlar = [d for d in Personel.DEPARTMAN_ROLLERI if d != "muhasebe"]
    for diger in diger_departmanlar:
        with pytest.raises(YetkiHatasi):
            calisan.departman_personellerini_listele(diger)
        with pytest.raises(YetkiHatasi):
            calisan.gorevleri_listele(diger)
        with pytest.raises(YetkiHatasi):
            calisan.gorev_ekle(departman=diger, baslik="Yetkisiz görev")
        with pytest.raises(YetkiHatasi):
            calisan.departman_ozet_bilgisi(diger)

    with pytest.raises(YetkiHatasi):
        calisan.calisan_ekle(
            "Yeni Kişi", "yeni@otel.com", "05327776611", "sifre123", "muhasebe"
        )
    with pytest.raises(YetkiHatasi):
        oda_servisi.oda_tipi_guncelle(1, "Standart Tek", 1, 9999.0)
    with pytest.raises(YetkiHatasi):
        musteri_servisi.musterileri_listele()
    with pytest.raises(YetkiHatasi):
        rez_servisi.rezervasyonlari_listele()


def test_house_keeper_ve_diger_departman_kisitlamalari(sistem):
    kimlik = sistem["kimlik"]
    calisan = sistem["calisan"]
    kimlik.giris_yap("hk@otel.com", "hk1234")

    assert calisan.erisilebilir_departmanlar() == ["house_keeper"]
    ozet = calisan.departman_ozet_bilgisi("house_keeper")
    assert "Temizlik Bekleyen Odalar" in ozet["ek_bilgi"]

    with pytest.raises(YetkiHatasi):
        calisan.gorevleri_listele("muhasebe")
    with pytest.raises(YetkiHatasi):
        calisan.gorevleri_listele("teknik_departman")


def test_oda_fiyatlarini_sadece_yonetici_degistirebilir(sistem):
    kimlik = sistem["kimlik"]
    oda_servisi = sistem["oda"]

    kimlik.giris_yap("resepsiyon@otel.com", "resepsiyon123")
    tipler = oda_servisi.oda_tiplerini_listele()
    ilk_tip = tipler[0]
    with pytest.raises(YetkiHatasi):
        oda_servisi.oda_tipi_guncelle(
            ilk_tip.id, ilk_tip.ad, ilk_tip.kapasite, ilk_tip.gecelik_taban_fiyat + 500
        )
    with pytest.raises(YetkiHatasi):
        sistem["calisan"].gorevleri_listele("muhasebe")

    kimlik.cikis_yap()
    kimlik.giris_yap("yonetici@otel.com", "yonetici123")
    guncel = oda_servisi.oda_tipi_guncelle(
        ilk_tip.id, ilk_tip.ad, ilk_tip.kapasite, ilk_tip.gecelik_taban_fiyat + 200
    )
    assert guncel.gecelik_taban_fiyat == ilk_tip.gecelik_taban_fiyat + 200


def test_eski_kullanici_tablosu_otomatik_guncellenir(tmp_path):
    vt_yolu = tmp_path / "eski_sema.db"
    ham = sqlite3.connect(str(vt_yolu))
    ham.execute(
        """
        CREATE TABLE kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad_soyad TEXT NOT NULL,
            kullanici_adi TEXT NOT NULL UNIQUE,
            sifre_ozeti TEXT NOT NULL,
            rol TEXT NOT NULL CHECK (rol IN ('resepsiyon', 'yonetici')),
            telefon TEXT NOT NULL DEFAULT '',
            eposta TEXT NOT NULL DEFAULT '',
            aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
        )
        """
    )
    ham.execute(
        """
        INSERT INTO kullanicilar (ad_soyad, kullanici_adi, sifre_ozeti, rol, telefon, eposta, aktif)
        VALUES ('Eski Yönetici', 'eski@otel.com', 'ozet', 'yonetici', '05321000099', 'eski@otel.com', 1)
        """
    )
    ham.commit()
    ham.close()

    vt = VeritabaniYoneticisi(vt_yolu)
    vt.tablolari_olustur()
    with vt.islem() as baglanti:
        baglanti.execute(
            """
            INSERT INTO kullanicilar (ad_soyad, kullanici_adi, sifre_ozeti, rol, telefon, eposta, vardiya, aktif)
            VALUES ('Yeni HK', 'hk_yeni@otel.com', 'ozet2', 'house_keeper', '05321000088', 'hk_yeni@otel.com', 'Gündüz', 1)
            """
        )
    satirlar = vt.baglan().execute("SELECT * FROM kullanicilar ORDER BY id ASC").fetchall()
    assert len(satirlar) == 2
    assert satirlar[0]["ad_soyad"] == "Eski Yönetici"
    assert satirlar[1]["rol"] == "house_keeper"
    vt.kapat()
