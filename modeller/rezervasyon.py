from datetime import date, datetime
from modeller.oda import Oda


class EkHizmet:
    TUR_KISI_GUN = "kişi/gün"
    TUR_ADET = "adet"
    GECERLI_TURLER = (TUR_KISI_GUN, TUR_ADET)

    def __init__(
        self,
        ad: str,
        birim_fiyat: float,
        fiyatlama_turu: str,
        id: int | None = None,
    ):
        if fiyatlama_turu not in self.GECERLI_TURLER:
            raise ValueError("Geçersiz fiyatlama türü.")
        self._id = id
        self._ad = ad.strip()
        self._birim_fiyat = float(birim_fiyat)
        self._fiyatlama_turu = fiyatlama_turu

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, deger: int | None) -> None:
        self._id = deger

    @property
    def ad(self) -> str:
        return self._ad

    @ad.setter
    def ad(self, deger: str) -> None:
        self._ad = deger.strip()

    @property
    def birim_fiyat(self) -> float:
        return self._birim_fiyat

    @birim_fiyat.setter
    def birim_fiyat(self, deger: float) -> None:
        if float(deger) < 0:
            raise ValueError("Birim fiyat negatif olamaz.")
        self._birim_fiyat = float(deger)

    @property
    def fiyatlama_turu(self) -> str:
        return self._fiyatlama_turu

    @fiyatlama_turu.setter
    def fiyatlama_turu(self, deger: str) -> None:
        if deger not in self.GECERLI_TURLER:
            raise ValueError("Geçersiz fiyatlama türü.")
        self._fiyatlama_turu = deger

    def tutar_hesapla(self, kisi_sayisi: int, gece_sayisi: int, adet: int = 1) -> tuple[int, float]:
        if self._fiyatlama_turu == self.TUR_KISI_GUN:
            toplam_adet = max(1, int(kisi_sayisi) * int(gece_sayisi))
            return toplam_adet, round(toplam_adet * self._birim_fiyat, 2)
        secilen_adet = max(1, int(adet))
        return secilen_adet, round(secilen_adet * self._birim_fiyat, 2)


class RezervasyonHizmet:
    def __init__(
        self,
        rezervasyon_id: int | None,
        ek_hizmet_id: int,
        adet: int,
        uygulanan_birim_fiyat: float,
        hizmet_adi: str = "",
        fiyatlama_turu: str = EkHizmet.TUR_ADET,
        id: int | None = None,
    ):
        self.id = id
        self.rezervasyon_id = rezervasyon_id
        self.ek_hizmet_id = int(ek_hizmet_id)
        self.adet = int(adet)
        self.uygulanan_birim_fiyat = float(uygulanan_birim_fiyat)
        self.hizmet_adi = hizmet_adi
        self.fiyatlama_turu = fiyatlama_turu

    @property
    def toplam_tutar(self) -> float:
        return round(self.adet * self.uygulanan_birim_fiyat, 2)


class SezonAyari:
    def __init__(
        self,
        ad: str,
        baslangic_tarihi: str,
        bitis_tarihi: str,
        fiyat_katsayisi: float,
        id: int | None = None,
    ):
        self.id = id
        self.ad = ad.strip()
        self.baslangic_tarihi = baslangic_tarihi.strip()
        self.bitis_tarihi = bitis_tarihi.strip()
        self.fiyat_katsayisi = float(fiyat_katsayisi)

    def _ay_gun_cifti(self, tarih_metni: str) -> tuple[int, int]:
        parcalar = tarih_metni.split("-")
        if len(parcalar) == 3:
            return int(parcalar[1]), int(parcalar[2])
        if len(parcalar) == 2:
            return int(parcalar[0]), int(parcalar[1])
        raise ValueError("Geçersiz sezon tarihi biçimi.")

    def tarih_kapsiyor_mu(self, hedef_tarih: date) -> bool:
        bas = self._ay_gun_cifti(self.baslangic_tarihi)
        bit = self._ay_gun_cifti(self.bitis_tarihi)
        hedef = (hedef_tarih.month, hedef_tarih.day)
        if bas <= bit:
            return bas <= hedef <= bit
        return hedef >= bas or hedef <= bit

    def gun_genisligi(self) -> int:
        bas_ay, bas_gun = self._ay_gun_cifti(self.baslangic_tarihi)
        bit_ay, bit_gun = self._ay_gun_cifti(self.bitis_tarihi)
        bas_tarih = date(2026, bas_ay, bas_gun)
        bit_tarih = date(2026, bit_ay, bit_gun)
        if bas_tarih <= bit_tarih:
            return (bit_tarih - bas_tarih).days + 1
        bit_tarih = date(2027, bit_ay, bit_gun)
        return (bit_tarih - bas_tarih).days + 1


class Odeme:
    TUR_NAKIT = "Nakit"
    TUR_KART = "Kart"
    TUR_HAVALE = "Havale"
    GECERLI_TURLER = (TUR_NAKIT, TUR_KART, TUR_HAVALE)

    def __init__(
        self,
        rezervasyon_id: int,
        kullanici_id: int,
        tutar: float,
        odeme_turu: str,
        tarih: str | None = None,
        aciklama: str = "",
        id: int | None = None,
        kullanici_adi: str = "",
    ):
        if odeme_turu not in self.GECERLI_TURLER:
            raise ValueError("Geçersiz ödeme türü.")
        if float(tutar) <= 0:
            raise ValueError("Ödeme tutarı sıfırdan büyük olmalıdır.")
        self._id = id
        self._rezervasyon_id = int(rezervasyon_id)
        self._kullanici_id = int(kullanici_id)
        self._tutar = round(float(tutar), 2)
        self._odeme_turu = odeme_turu
        self._tarih = tarih or datetime.now().strftime("%Y-%m-%d %H:%M")
        self._aciklama = aciklama.strip()
        self._kullanici_adi = kullanici_adi

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, deger: int | None) -> None:
        self._id = deger

    @property
    def rezervasyon_id(self) -> int:
        return self._rezervasyon_id

    @property
    def kullanici_id(self) -> int:
        return self._kullanici_id

    @property
    def tutar(self) -> float:
        return self._tutar

    @property
    def odeme_turu(self) -> str:
        return self._odeme_turu

    @property
    def tarih(self) -> str:
        return self._tarih

    @property
    def aciklama(self) -> str:
        return self._aciklama

    @property
    def kullanici_adi(self) -> str:
        return self._kullanici_adi


class Rezervasyon:
    DURUM_BEKLEMEDE = "Beklemede"
    DURUM_ONAYLANDI = "Onaylandı"
    DURUM_KONAKLIYOR = "Konaklıyor"
    DURUM_TAMAMLANDI = "Tamamlandı"
    DURUM_IPTAL = "İptal"
    GECERLI_DURUMLAR = (
        DURUM_BEKLEMEDE,
        DURUM_ONAYLANDI,
        DURUM_KONAKLIYOR,
        DURUM_TAMAMLANDI,
        DURUM_IPTAL,
    )

    ODEME_BEKLIYOR = "Bekliyor"
    ODEME_KISMI = "Kısmi"
    ODEME_ODENDI = "Ödendi"

    def __init__(
        self,
        rezervasyon_no: str,
        musteri_id: int,
        oda_id: int,
        kullanici_id: int,
        giris_tarihi: date | str,
        cikis_tarihi: date | str,
        yetiskin_sayisi: int,
        cocuk_sayisi: int = 0,
        durum: str = DURUM_BEKLEMEDE,
        toplam_tutar: float = 0.0,
        indirim: float = 0.0,
        notlar: str = "",
        olusturma_zamani: str | None = None,
        id: int | None = None,
        musteri_ad_soyad: str = "",
        oda_no: str = "",
        oda_tipi_adi: str = "",
        odenen_tutar: float = 0.0,
    ):
        if durum not in self.GECERLI_DURUMLAR:
            raise ValueError("Geçersiz rezervasyon durumu.")
        self._id = id
        self._rezervasyon_no = rezervasyon_no.strip()
        self._musteri_id = int(musteri_id)
        self._oda_id = int(oda_id)
        self._kullanici_id = int(kullanici_id)
        self._giris_tarihi = (
            date.fromisoformat(giris_tarihi)
            if isinstance(giris_tarihi, str)
            else giris_tarihi
        )
        self._cikis_tarihi = (
            date.fromisoformat(cikis_tarihi)
            if isinstance(cikis_tarihi, str)
            else cikis_tarihi
        )
        self._yetiskin_sayisi = int(yetiskin_sayisi)
        self._cocuk_sayisi = int(cocuk_sayisi)
        self._durum = durum
        self._toplam_tutar = round(float(toplam_tutar), 2)
        self._indirim = round(float(indirim), 2)
        self._notlar = notlar.strip()
        self._olusturma_zamani = olusturma_zamani or datetime.now().strftime("%Y-%m-%d %H:%M")
        self.musteri_ad_soyad = musteri_ad_soyad
        self.oda_no = oda_no
        self.oda_tipi_adi = oda_tipi_adi
        self.odenen_tutar = round(float(odenen_tutar), 2)

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, deger: int | None) -> None:
        self._id = deger

    @property
    def rezervasyon_no(self) -> str:
        return self._rezervasyon_no

    @property
    def musteri_id(self) -> int:
        return self._musteri_id

    @musteri_id.setter
    def musteri_id(self, deger: int) -> None:
        self._musteri_id = int(deger)

    @property
    def oda_id(self) -> int:
        return self._oda_id

    @oda_id.setter
    def oda_id(self, deger: int) -> None:
        self._oda_id = int(deger)

    @property
    def kullanici_id(self) -> int:
        return self._kullanici_id

    @property
    def giris_tarihi(self) -> date:
        return self._giris_tarihi

    @giris_tarihi.setter
    def giris_tarihi(self, deger: date | str) -> None:
        self._giris_tarihi = (
            date.fromisoformat(deger) if isinstance(deger, str) else deger
        )

    @property
    def cikis_tarihi(self) -> date:
        return self._cikis_tarihi

    @cikis_tarihi.setter
    def cikis_tarihi(self, deger: date | str) -> None:
        self._cikis_tarihi = (
            date.fromisoformat(deger) if isinstance(deger, str) else deger
        )

    @property
    def yetiskin_sayisi(self) -> int:
        return self._yetiskin_sayisi

    @yetiskin_sayisi.setter
    def yetiskin_sayisi(self, deger: int) -> None:
        self._yetiskin_sayisi = int(deger)

    @property
    def cocuk_sayisi(self) -> int:
        return self._cocuk_sayisi

    @cocuk_sayisi.setter
    def cocuk_sayisi(self, deger: int) -> None:
        self._cocuk_sayisi = int(deger)

    @property
    def toplam_kisi(self) -> int:
        return self._yetiskin_sayisi + self._cocuk_sayisi

    @property
    def durum(self) -> str:
        return self._durum

    @property
    def toplam_tutar(self) -> float:
        return self._toplam_tutar

    def toplam_tutari_ayarla(self, tutar: float, indirim: float = 0.0) -> None:
        self._toplam_tutar = round(max(0.0, float(tutar)), 2)
        self._indirim = round(max(0.0, float(indirim)), 2)

    @property
    def indirim(self) -> float:
        return self._indirim

    @property
    def notlar(self) -> str:
        return self._notlar

    @notlar.setter
    def notlar(self, deger: str) -> None:
        self._notlar = deger.strip()

    @property
    def olusturma_zamani(self) -> str:
        return self._olusturma_zamani

    @property
    def gece_sayisi(self) -> int:
        return self.gece_sayisi_hesapla()

    def gece_sayisi_hesapla(self) -> int:
        fark = (self._cikis_tarihi - self._giris_tarihi).days
        return max(0, fark)

    def kalan_tutar_hesapla(self, odenen_toplam: float | None = None) -> float:
        odenen = self.odenen_tutar if odenen_toplam is None else float(odenen_toplam)
        kalan = round(self._toplam_tutar - odenen, 2)
        return max(0.0, kalan)

    def odeme_durumu_hesapla(self, odenen_toplam: float | None = None) -> str:
        odenen = self.odenen_tutar if odenen_toplam is None else float(odenen_toplam)
        if odenen <= 0.009:
            return self.ODEME_BEKLIYOR
        if odenen + 0.009 >= self._toplam_tutar:
            return self.ODEME_ODENDI
        return self.ODEME_KISMI

    @property
    def kalan_tutar(self) -> float:
        return self.kalan_tutar_hesapla()

    @property
    def odeme_durumu(self) -> str:
        return self.odeme_durumu_hesapla()

    def onayla(self) -> None:
        if self._durum != self.DURUM_BEKLEMEDE:
            raise ValueError("Yalnızca 'Beklemede' durumundaki rezervasyonlar onaylanabilir.")
        self._durum = self.DURUM_ONAYLANDI

    def check_in(self, oda: Oda) -> None:
        if self._durum != self.DURUM_ONAYLANDI:
            raise ValueError("Check-in yalnızca 'Onaylandı' durumundaki rezervasyonlarda yapılabilir.")
        if not oda.check_in_icin_hazir_mi():
            raise ValueError("Check-in için odanın aktif ve 'Boş' durumda olması gerekir.")
        oda.dolu_yap()
        self._durum = self.DURUM_KONAKLIYOR

    def check_out(self, oda: Oda) -> None:
        if self._durum != self.DURUM_KONAKLIYOR:
            raise ValueError("Check-out yalnızca 'Konaklıyor' durumundaki rezervasyonlarda yapılabilir.")
        oda.temizlige_al()
        self._durum = self.DURUM_TAMAMLANDI

    def iptal_et(self) -> None:
        if self._durum not in (self.DURUM_BEKLEMEDE, self.DURUM_ONAYLANDI):
            raise ValueError("Yalnızca 'Beklemede' veya 'Onaylandı' durumundaki rezervasyonlar iptal edilebilir.")
        self._durum = self.DURUM_IPTAL
