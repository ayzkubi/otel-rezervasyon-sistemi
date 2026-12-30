from datetime import date, datetime
from modeller.fiyatlandirma import FiyatDokumu, FiyatHesaplayici
from modeller.oda import Oda
from modeller.rezervasyon import EkHizmet, Odeme, Rezervasyon, RezervasyonHizmet, SezonAyari
from repository.ayar_repository import EkHizmetRepository, SezonRepository
from repository.musteri_repository import MusteriRepository
from repository.oda_repository import OdaRepository
from repository.odeme_repository import OdemeRepository
from repository.rezervasyon_repository import RezervasyonRepository
from servisler.hatalar import IsKuraliHatasi
from servisler.kimlik_servisi import KimlikServisi


class RezervasyonServisi:
    def __init__(
        self,
        rezervasyon_repo: RezervasyonRepository,
        oda_repo: OdaRepository,
        musteri_repo: MusteriRepository,
        odeme_repo: OdemeRepository,
        ek_hizmet_repo: EkHizmetRepository,
        sezon_repo: SezonRepository,
        kimlik_servisi: KimlikServisi,
    ):
        self._rezervasyon_repo = rezervasyon_repo
        self._oda_repo = oda_repo
        self._musteri_repo = musteri_repo
        self._odeme_repo = odeme_repo
        self._ek_hizmet_repo = ek_hizmet_repo
        self._sezon_repo = sezon_repo
        self._kimlik = kimlik_servisi

    def fiyat_hesaplayici_getir(self) -> FiyatHesaplayici:
        sezonlar = self._sezon_repo.tumunu_getir()
        return FiyatHesaplayici(sezon_ayarlari=sezonlar)

    def _hizmet_secimlerini_coz(
        self, hizmet_secimleri: list[tuple[int, int]] | None
    ) -> list[tuple[EkHizmet, int]]:
        sonuc: list[tuple[EkHizmet, int]] = []
        for hizmet_id, adet in (hizmet_secimleri or []):
            hizmet = self._ek_hizmet_repo.getir(hizmet_id)
            if hizmet is None:
                raise IsKuraliHatasi("Seçilen ek hizmet bulunamadı.")
            if int(adet) <= 0:
                raise IsKuraliHatasi("Ek hizmet adedi sıfırdan büyük olmalıdır.")
            sonuc.append((hizmet, int(adet)))
        return sonuc

    def fiyat_hesapla(
        self,
        oda_id: int,
        giris_tarihi: date,
        cikis_tarihi: date,
        yetiskin_sayisi: int,
        cocuk_sayisi: int = 0,
        hizmet_secimleri: list[tuple[int, int]] | None = None,
        indirim_orani: float = 0.0,
    ) -> FiyatDokumu:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        oda = self._oda_repo.getir(oda_id)
        if oda is None:
            raise IsKuraliHatasi("Oda bulunamadı.")
        if cikis_tarihi <= giris_tarihi:
            raise IsKuraliHatasi("Çıkış tarihi giriş tarihinden sonra olmalıdır.")
        hizmetler = self._hizmet_secimlerini_coz(hizmet_secimleri)
        hesaplayici = self.fiyat_hesaplayici_getir()
        return hesaplayici.hesapla(
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            taban_fiyat=oda.gecelik_fiyat,
            kisi_sayisi=int(yetiskin_sayisi) + int(cocuk_sayisi),
            secilen_hizmetler=hizmetler,
            indirim_orani=indirim_orani,
        )

    def cakisma_kontrol_et(
        self,
        oda_id: int,
        giris_tarihi: date,
        cikis_tarihi: date,
        haric_rezervasyon_id: int | None = None,
    ) -> Rezervasyon | None:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        if cikis_tarihi <= giris_tarihi:
            return None
        cakisanlar = self._rezervasyon_repo.cakisan_rezervasyonlari_getir(
            oda_id=oda_id,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            haric_rezervasyon_id=haric_rezervasyon_id,
        )
        return cakisanlar[0] if cakisanlar else None

    def cakisan_oda_haritasi_getir(
        self,
        giris_tarihi: date,
        cikis_tarihi: date,
        haric_rezervasyon_id: int | None = None,
    ) -> dict[int, str]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        if cikis_tarihi <= giris_tarihi:
            return {}
        return self._rezervasyon_repo.cakisan_oda_haritasi_getir(
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            haric_rezervasyon_id=haric_rezervasyon_id,
        )

    def rezervasyon_detay_getir(
        self, rezervasyon_id: int, referans_tarih: date | None = None
    ) -> dict:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        rez = self._rezervasyon_repo.getir(rezervasyon_id)
        if rez is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        musteri = self._musteri_repo.getir(rez.musteri_id)
        oda = self._oda_repo.getir(rez.oda_id)
        hizmetler = self._rezervasyon_repo.hizmetleri_getir(rezervasyon_id)
        odemeler = self._odeme_repo.rezervasyona_gore_getir(rezervasyon_id)
        bugun = referans_tarih or date.today()
        toplam_gece = rez.gece_sayisi

        if rez.durum == Rezervasyon.DURUM_KONAKLIYOR:
            gecen_gun = max(0, (bugun - rez.giris_tarihi).days)
            kalan_gun = max(0, (rez.cikis_tarihi - bugun).days)
            if gecen_gun == 0:
                konaklama_ozeti = (
                    f"Bugün giriş yaptı (1. gün · çıkışa {kalan_gun} gün kaldı)"
                )
            elif kalan_gun == 0:
                konaklama_ozeti = (
                    f"{gecen_gun} gündür odada (bugün çıkış günü)"
                )
            else:
                konaklama_ozeti = (
                    f"{gecen_gun} gündür odada ({gecen_gun + 1}. gün · çıkışa {kalan_gun} gün kaldı)"
                )
        elif rez.durum in (Rezervasyon.DURUM_ONAYLANDI, Rezervasyon.DURUM_BEKLEMEDE):
            giris_kalan = (rez.giris_tarihi - bugun).days
            if giris_kalan > 0:
                konaklama_ozeti = f"Girişe {giris_kalan} gün kaldı ({toplam_gece} gece konaklayacak)"
            elif giris_kalan == 0:
                konaklama_ozeti = f"Bugün giriş bekleniyor ({toplam_gece} gece konaklayacak)"
            else:
                konaklama_ozeti = f"Giriş tarihi {abs(giris_kalan)} gün geçti ({toplam_gece} gece)"
            gecen_gun = 0
            kalan_gun = toplam_gece
        elif rez.durum == Rezervasyon.DURUM_TAMAMLANDI:
            konaklama_ozeti = f"Konaklama tamamlandı ({toplam_gece} gece konakladı)"
            gecen_gun = toplam_gece
            kalan_gun = 0
        else:
            konaklama_ozeti = "Rezervasyon iptal edildi"
            gecen_gun = 0
            kalan_gun = 0

        return {
            "rezervasyon": rez,
            "musteri": musteri,
            "oda": oda,
            "hizmetler": hizmetler,
            "odemeler": odemeler,
            "gecen_gun": gecen_gun,
            "kalan_gun": kalan_gun,
            "konaklama_ozeti": konaklama_ozeti,
        }

    def _tarih_ve_kapasite_dogrula(
        self,
        oda: Oda,
        giris_tarihi: date,
        cikis_tarihi: date,
        yetiskin_sayisi: int,
        cocuk_sayisi: int,
        gecmis_tarih_kontrolu: bool,
    ) -> None:
        if cikis_tarihi <= giris_tarihi:
            raise IsKuraliHatasi("Çıkış tarihi giriş tarihinden sonra olmalıdır.")
        if gecmis_tarih_kontrolu and giris_tarihi < date.today():
            raise IsKuraliHatasi("Yeni rezervasyonun giriş tarihi geçmişte olamaz.")
        if int(yetiskin_sayisi) < 1:
            raise IsKuraliHatasi("En az bir yetişkin misafir zorunludur.")
        if int(cocuk_sayisi) < 0:
            raise IsKuraliHatasi("Çocuk sayısı negatif olamaz.")
        toplam_kisi = int(yetiskin_sayisi) + int(cocuk_sayisi)
        if toplam_kisi > oda.kapasite:
            raise IsKuraliHatasi(
                f"Toplam misafir sayısı ({toplam_kisi}) oda kapasitesini ({oda.kapasite}) aşamaz."
            )

    def rezervasyon_olustur(
        self,
        musteri_id: int,
        oda_id: int,
        giris_tarihi: date,
        cikis_tarihi: date,
        yetiskin_sayisi: int,
        cocuk_sayisi: int = 0,
        hizmet_secimleri: list[tuple[int, int]] | None = None,
        indirim_orani: float = 0.0,
        notlar: str = "",
        pesinat_tutari: float = 0.0,
        pesinat_turu: str = Odeme.TUR_KART,
        baslangic_durumu: str = Rezervasyon.DURUM_BEKLEMEDE,
    ) -> Rezervasyon:
        kullanici = self._kimlik.yetki_kontrol(sadece_yonetici=False)
        musteri = self._musteri_repo.getir(musteri_id)
        if musteri is None or not musteri.aktif:
            raise IsKuraliHatasi("Geçerli ve aktif bir müşteri seçilmelidir.")
        oda = self._oda_repo.getir(oda_id)
        if oda is None or not oda.aktif:
            raise IsKuraliHatasi("Geçerli ve aktif bir oda seçilmelidir.")
        if oda.durum == Oda.DURUM_BAKIMDA:
            raise IsKuraliHatasi("Bakımdaki oda için rezervasyon oluşturulamaz.")

        self._tarih_ve_kapasite_dogrula(
            oda=oda,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            yetiskin_sayisi=yetiskin_sayisi,
            cocuk_sayisi=cocuk_sayisi,
            gecmis_tarih_kontrolu=True,
        )

        cakisan = self.cakisma_kontrol_et(oda_id, giris_tarihi, cikis_tarihi)
        if cakisan is not None:
            raise IsKuraliHatasi(
                f"Oda {oda.oda_no}, {cakisan.giris_tarihi.strftime('%d.%m.%Y')}–"
                f"{cakisan.cikis_tarihi.strftime('%d.%m.%Y')} tarihlerinde "
                f"{cakisan.rezervasyon_no} numaralı rezervasyonla çakışıyor. "
                f"Lütfen başka bir oda veya tarih seçin."
            )

        if baslangic_durumu not in (Rezervasyon.DURUM_BEKLEMEDE, Rezervasyon.DURUM_ONAYLANDI):
            raise IsKuraliHatasi("Yeni rezervasyon yalnızca Beklemede veya Onaylandı olabilir.")

        dokum = self.fiyat_hesapla(
            oda_id=oda_id,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            yetiskin_sayisi=yetiskin_sayisi,
            cocuk_sayisi=cocuk_sayisi,
            hizmet_secimleri=hizmet_secimleri,
            indirim_orani=indirim_orani,
        )

        pesinat = round(float(pesinat_tutari), 2)
        if pesinat < 0:
            raise IsKuraliHatasi("Peşinat tutarı negatif olamaz.")
        if pesinat > dokum.toplam_tutar + 0.009:
            raise IsKuraliHatasi("Peşinat tutarı rezervasyon toplamını aşamaz.")

        rezervasyon_no = self._rezervasyon_repo.yeni_rezervasyon_no_uret()
        rezervasyon = Rezervasyon(
            rezervasyon_no=rezervasyon_no,
            musteri_id=musteri_id,
            oda_id=oda_id,
            kullanici_id=kullanici.id,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            yetiskin_sayisi=int(yetiskin_sayisi),
            cocuk_sayisi=int(cocuk_sayisi),
            durum=baslangic_durumu,
            toplam_tutar=dokum.toplam_tutar,
            indirim=dokum.indirim_tutari,
            notlar=notlar.strip(),
            olusturma_zamani=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )
        yeni_id = self._rezervasyon_repo.ekle(rezervasyon)

        hizmet_kayitlari = [
            RezervasyonHizmet(
                rezervasyon_id=yeni_id,
                ek_hizmet_id=kalem.ek_hizmet_id,
                adet=kalem.adet,
                uygulanan_birim_fiyat=kalem.birim_fiyat,
                hizmet_adi=kalem.hizmet_adi,
                fiyatlama_turu=kalem.fiyatlama_turu,
            )
            for kalem in dokum.hizmet_kalemleri
        ]
        self._rezervasyon_repo.hizmetleri_kaydet(yeni_id, hizmet_kayitlari)

        if pesinat > 0:
            self.odeme_kaydet(
                rezervasyon_id=yeni_id,
                tutar=pesinat,
                odeme_turu=pesinat_turu,
                aciklama="Peşinat ödemesi",
            )

        return self._rezervasyon_repo.getir(yeni_id)

    def rezervasyon_guncelle(
        self,
        rezervasyon_id: int,
        musteri_id: int,
        oda_id: int,
        giris_tarihi: date,
        cikis_tarihi: date,
        yetiskin_sayisi: int,
        cocuk_sayisi: int = 0,
        hizmet_secimleri: list[tuple[int, int]] | None = None,
        indirim_orani: float = 0.0,
        notlar: str = "",
    ) -> Rezervasyon:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        mevcut = self._rezervasyon_repo.getir(rezervasyon_id)
        if mevcut is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        if mevcut.durum in (Rezervasyon.DURUM_TAMAMLANDI, Rezervasyon.DURUM_IPTAL):
            raise IsKuraliHatasi("Tamamlanmış veya iptal edilmiş rezervasyon düzenlenemez.")

        musteri = self._musteri_repo.getir(musteri_id)
        if musteri is None:
            raise IsKuraliHatasi("Geçerli bir müşteri seçilmelidir.")
        oda = self._oda_repo.getir(oda_id)
        if oda is None or not oda.aktif:
            raise IsKuraliHatasi("Geçerli ve aktif bir oda seçilmelidir.")
        if oda.durum == Oda.DURUM_BAKIMDA and oda.id != mevcut.oda_id:
            raise IsKuraliHatasi("Bakımdaki oda seçilemez.")
        if mevcut.durum == Rezervasyon.DURUM_KONAKLIYOR and oda.id != mevcut.oda_id:
            raise IsKuraliHatasi("Konaklama başlamış rezervasyonun odası değiştirilemez.")

        gecmis_kontrol = giris_tarihi != mevcut.giris_tarihi
        self._tarih_ve_kapasite_dogrula(
            oda=oda,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            yetiskin_sayisi=yetiskin_sayisi,
            cocuk_sayisi=cocuk_sayisi,
            gecmis_tarih_kontrolu=gecmis_kontrol,
        )

        cakisan = self.cakisma_kontrol_et(
            oda_id=oda_id,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            haric_rezervasyon_id=rezervasyon_id,
        )
        if cakisan is not None:
            raise IsKuraliHatasi(
                f"Oda {oda.oda_no}, {cakisan.giris_tarihi.strftime('%d.%m.%Y')}–"
                f"{cakisan.cikis_tarihi.strftime('%d.%m.%Y')} tarihlerinde "
                f"{cakisan.rezervasyon_no} numaralı rezervasyonla çakışıyor. "
                f"Lütfen başka bir oda veya tarih seçin."
            )

        dokum = self.fiyat_hesapla(
            oda_id=oda_id,
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            yetiskin_sayisi=yetiskin_sayisi,
            cocuk_sayisi=cocuk_sayisi,
            hizmet_secimleri=hizmet_secimleri,
            indirim_orani=indirim_orani,
        )

        odenen = self._odeme_repo.rezervasyon_odenen_toplam(rezervasyon_id)
        if dokum.toplam_tutar + 0.009 < odenen:
            raise IsKuraliHatasi(
                f"Yeni toplam tutar (₺{dokum.toplam_tutar:,.2f}) bugüne kadar ödenen "
                f"tutardan (₺{odenen:,.2f}) düşük olamaz."
            )

        mevcut.musteri_id = musteri_id
        mevcut.oda_id = oda_id
        mevcut.giris_tarihi = giris_tarihi
        mevcut.cikis_tarihi = cikis_tarihi
        mevcut.yetiskin_sayisi = int(yetiskin_sayisi)
        mevcut.cocuk_sayisi = int(cocuk_sayisi)
        mevcut.toplam_tutari_ayarla(dokum.toplam_tutar, dokum.indirim_tutari)
        mevcut.notlar = notlar.strip()
        self._rezervasyon_repo.guncelle(mevcut)

        hizmet_kayitlari = [
            RezervasyonHizmet(
                rezervasyon_id=rezervasyon_id,
                ek_hizmet_id=kalem.ek_hizmet_id,
                adet=kalem.adet,
                uygulanan_birim_fiyat=kalem.birim_fiyat,
                hizmet_adi=kalem.hizmet_adi,
                fiyatlama_turu=kalem.fiyatlama_turu,
            )
            for kalem in dokum.hizmet_kalemleri
        ]
        self._rezervasyon_repo.hizmetleri_kaydet(rezervasyon_id, hizmet_kayitlari)
        return self._rezervasyon_repo.getir(rezervasyon_id)

    def rezervasyon_onayla(self, rezervasyon_id: int) -> Rezervasyon:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        rezervasyon = self._rezervasyon_repo.getir(rezervasyon_id)
        if rezervasyon is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        try:
            rezervasyon.onayla()
        except ValueError as hata:
            raise IsKuraliHatasi(str(hata)) from hata
        self._rezervasyon_repo.guncelle(rezervasyon)
        return self._rezervasyon_repo.getir(rezervasyon_id)

    def check_in_yap(self, rezervasyon_id: int) -> Rezervasyon:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        rezervasyon = self._rezervasyon_repo.getir(rezervasyon_id)
        if rezervasyon is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        oda = self._oda_repo.getir(rezervasyon.oda_id)
        if oda is None:
            raise IsKuraliHatasi("Rezervasyona ait oda bulunamadı.")
        try:
            rezervasyon.check_in(oda)
        except ValueError as hata:
            raise IsKuraliHatasi(str(hata)) from hata
        self._oda_repo.guncelle(oda)
        self._rezervasyon_repo.guncelle(rezervasyon)
        return self._rezervasyon_repo.getir(rezervasyon_id)

    def check_out_yap(self, rezervasyon_id: int) -> Rezervasyon:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        rezervasyon = self._rezervasyon_repo.getir(rezervasyon_id)
        if rezervasyon is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        oda = self._oda_repo.getir(rezervasyon.oda_id)
        if oda is None:
            raise IsKuraliHatasi("Rezervasyona ait oda bulunamadı.")
        try:
            rezervasyon.check_out(oda)
        except ValueError as hata:
            raise IsKuraliHatasi(str(hata)) from hata
        self._oda_repo.guncelle(oda)
        self._rezervasyon_repo.guncelle(rezervasyon)
        return self._rezervasyon_repo.getir(rezervasyon_id)

    def rezervasyon_iptal_et(self, rezervasyon_id: int) -> Rezervasyon:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        rezervasyon = self._rezervasyon_repo.getir(rezervasyon_id)
        if rezervasyon is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        try:
            rezervasyon.iptal_et()
        except ValueError as hata:
            raise IsKuraliHatasi(str(hata)) from hata
        self._rezervasyon_repo.guncelle(rezervasyon)
        return self._rezervasyon_repo.getir(rezervasyon_id)

    def odeme_kaydet(
        self,
        rezervasyon_id: int,
        tutar: float,
        odeme_turu: str,
        aciklama: str = "",
        tarih: str | None = None,
    ) -> Odeme:
        kullanici = self._kimlik.yetki_kontrol(sadece_yonetici=False)
        rezervasyon = self._rezervasyon_repo.getir(rezervasyon_id)
        if rezervasyon is None:
            raise IsKuraliHatasi("Rezervasyon bulunamadı.")
        if rezervasyon.durum == Rezervasyon.DURUM_IPTAL:
            raise IsKuraliHatasi("İptal edilen rezervasyona ödeme kaydedilemez.")
        tutar_degeri = round(float(tutar), 2)
        if tutar_degeri <= 0:
            raise IsKuraliHatasi("Ödeme tutarı sıfırdan büyük olmalıdır.")
        if odeme_turu not in Odeme.GECERLI_TURLER:
            raise IsKuraliHatasi("Geçersiz ödeme türü.")

        odenen = self._odeme_repo.rezervasyon_odenen_toplam(rezervasyon_id)
        kalan = round(rezervasyon.toplam_tutar - odenen, 2)
        if tutar_degeri > kalan + 0.009:
            raise IsKuraliHatasi(
                f"Ödenen toplam tutar rezervasyon toplamını aşamaz. Kalan tutar: ₺{max(0.0, kalan):,.2f}"
            )

        odeme = Odeme(
            rezervasyon_id=rezervasyon_id,
            kullanici_id=kullanici.id,
            tutar=tutar_degeri,
            odeme_turu=odeme_turu,
            tarih=tarih or datetime.now().strftime("%Y-%m-%d %H:%M"),
            aciklama=aciklama.strip(),
        )
        self._odeme_repo.ekle(odeme)
        return self._odeme_repo.getir(odeme.id)

    def odeme_sil(self, odeme_id: int) -> None:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if self._odeme_repo.getir(odeme_id) is None:
            raise IsKuraliHatasi("Ödeme kaydı bulunamadı.")
        self._odeme_repo.sil(odeme_id)

    def rezervasyon_odemeleri_getir(self, rezervasyon_id: int) -> list[Odeme]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._odeme_repo.rezervasyona_gore_getir(rezervasyon_id)

    def rezervasyon_hizmetleri_getir(self, rezervasyon_id: int) -> list[RezervasyonHizmet]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._rezervasyon_repo.hizmetleri_getir(rezervasyon_id)

    def rezervasyon_getir(self, rezervasyon_id: int) -> Rezervasyon | None:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._rezervasyon_repo.getir(rezervasyon_id)

    def rezervasyonlari_listele(
        self,
        arama: str = "",
        durum: str = "",
        oda_tipi_id: int | None = None,
        baslangic_tarihi: date | None = None,
        bitis_tarihi: date | None = None,
    ) -> list[Rezervasyon]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._rezervasyon_repo.filtrele(
            arama=arama,
            durum=durum,
            oda_tipi_id=oda_tipi_id,
            baslangic_tarihi=baslangic_tarihi,
            bitis_tarihi=bitis_tarihi,
        )

    def takvim_rezervasyonlari_getir(
        self,
        baslangic: date,
        bitis: date,
        oda_tipi_id: int | None = None,
        kat: int | None = None,
    ) -> list[Rezervasyon]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._rezervasyon_repo.tarih_araligindaki_rezervasyonlar(
            baslangic=baslangic,
            bitis=bitis,
            oda_tipi_id=oda_tipi_id,
            kat=kat,
            iptalleri_dahil_et=False,
        )

    def ek_hizmetleri_listele(self) -> list[EkHizmet]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._ek_hizmet_repo.tumunu_getir()

    def ek_hizmet_ekle(
        self, ad: str, birim_fiyat: float, fiyatlama_turu: str
    ) -> EkHizmet:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if not ad.strip():
            raise IsKuraliHatasi("Ek hizmet adı boş bırakılamaz.")
        if float(birim_fiyat) < 0:
            raise IsKuraliHatasi("Birim fiyat negatif olamaz.")
        if fiyatlama_turu not in EkHizmet.GECERLI_TURLER:
            raise IsKuraliHatasi("Geçersiz fiyatlama türü.")
        if self._ek_hizmet_repo.ada_gore_getir(ad.strip()):
            raise IsKuraliHatasi("Bu isimde bir ek hizmet zaten mevcut.")
        hizmet = EkHizmet(
            ad=ad.strip(),
            birim_fiyat=float(birim_fiyat),
            fiyatlama_turu=fiyatlama_turu,
        )
        self._ek_hizmet_repo.ekle(hizmet)
        return hizmet

    def ek_hizmet_guncelle(
        self, hizmet_id: int, ad: str, birim_fiyat: float, fiyatlama_turu: str
    ) -> EkHizmet:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        hizmet = self._ek_hizmet_repo.getir(hizmet_id)
        if hizmet is None:
            raise IsKuraliHatasi("Ek hizmet bulunamadı.")
        if not ad.strip():
            raise IsKuraliHatasi("Ek hizmet adı boş bırakılamaz.")
        if float(birim_fiyat) < 0:
            raise IsKuraliHatasi("Birim fiyat negatif olamaz.")
        if fiyatlama_turu not in EkHizmet.GECERLI_TURLER:
            raise IsKuraliHatasi("Geçersiz fiyatlama türü.")
        mevcut = self._ek_hizmet_repo.ada_gore_getir(ad.strip())
        if mevcut is not None and mevcut.id != hizmet_id:
            raise IsKuraliHatasi("Bu isimde başka bir ek hizmet zaten mevcut.")
        hizmet.ad = ad.strip()
        hizmet.birim_fiyat = float(birim_fiyat)
        hizmet.fiyatlama_turu = fiyatlama_turu
        self._ek_hizmet_repo.guncelle(hizmet)
        return hizmet

    def ek_hizmet_sil(self, hizmet_id: int) -> None:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if self._ek_hizmet_repo.getir(hizmet_id) is None:
            raise IsKuraliHatasi("Ek hizmet bulunamadı.")
        if self._ek_hizmet_repo.kullaniliyor_mu(hizmet_id):
            raise IsKuraliHatasi("Rezervasyonlarda kullanılan ek hizmet silinemez.")
        self._ek_hizmet_repo.sil(hizmet_id)

    def sezonlari_listele(self) -> list[SezonAyari]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._sezon_repo.tumunu_getir()

    def sezon_ekle(
        self,
        ad: str,
        baslangic_tarihi: str,
        bitis_tarihi: str,
        fiyat_katsayisi: float,
    ) -> SezonAyari:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if not ad.strip():
            raise IsKuraliHatasi("Sezon adı boş bırakılamaz.")
        if float(fiyat_katsayisi) <= 0:
            raise IsKuraliHatasi("Fiyat katsayısı sıfırdan büyük olmalıdır.")
        sezon = SezonAyari(
            ad=ad.strip(),
            baslangic_tarihi=baslangic_tarihi.strip(),
            bitis_tarihi=bitis_tarihi.strip(),
            fiyat_katsayisi=float(fiyat_katsayisi),
        )
        self._sezon_repo.ekle(sezon)
        return sezon

    def sezon_guncelle(
        self,
        sezon_id: int,
        ad: str,
        baslangic_tarihi: str,
        bitis_tarihi: str,
        fiyat_katsayisi: float,
    ) -> SezonAyari:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        sezon = self._sezon_repo.getir(sezon_id)
        if sezon is None:
            raise IsKuraliHatasi("Sezon ayarı bulunamadı.")
        if not ad.strip():
            raise IsKuraliHatasi("Sezon adı boş bırakılamaz.")
        if float(fiyat_katsayisi) <= 0:
            raise IsKuraliHatasi("Fiyat katsayısı sıfırdan büyük olmalıdır.")
        sezon.ad = ad.strip()
        sezon.baslangic_tarihi = baslangic_tarihi.strip()
        sezon.bitis_tarihi = bitis_tarihi.strip()
        sezon.fiyat_katsayisi = float(fiyat_katsayisi)
        self._sezon_repo.guncelle(sezon)
        return sezon

    def sezon_sil(self, sezon_id: int) -> None:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if self._sezon_repo.getir(sezon_id) is None:
            raise IsKuraliHatasi("Sezon ayarı bulunamadı.")
        self._sezon_repo.sil(sezon_id)
