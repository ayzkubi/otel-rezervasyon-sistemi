from datetime import date
from modeller.oda import Oda, OdaTipi
from repository.oda_repository import OdaRepository, OdaTipiRepository
from servisler.hatalar import IsKuraliHatasi
from servisler.kimlik_servisi import KimlikServisi


class OdaServisi:
    def __init__(
        self,
        oda_repo: OdaRepository,
        oda_tipi_repo: OdaTipiRepository,
        kimlik_servisi: KimlikServisi,
    ):
        self._oda_repo = oda_repo
        self._oda_tipi_repo = oda_tipi_repo
        self._kimlik = kimlik_servisi

    def oda_tiplerini_listele(self) -> list[OdaTipi]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._oda_tipi_repo.tumunu_getir()

    def oda_tipi_ekle(
        self,
        ad: str,
        kapasite: int,
        gecelik_taban_fiyat: float,
        aciklama: str = "",
    ) -> OdaTipi:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if not ad.strip():
            raise IsKuraliHatasi("Oda tipi adı boş bırakılamaz.")
        if int(kapasite) <= 0:
            raise IsKuraliHatasi("Oda kapasitesi en az 1 olmalıdır.")
        if float(gecelik_taban_fiyat) <= 0:
            raise IsKuraliHatasi("Gecelik taban fiyat sıfırdan büyük olmalıdır.")
        if self._oda_tipi_repo.ada_gore_getir(ad.strip()):
            raise IsKuraliHatasi("Bu isimde bir oda tipi zaten mevcut.")
        oda_tipi = OdaTipi(
            ad=ad.strip(),
            kapasite=int(kapasite),
            gecelik_taban_fiyat=float(gecelik_taban_fiyat),
            aciklama=aciklama.strip(),
        )
        self._oda_tipi_repo.ekle(oda_tipi)
        return oda_tipi

    def oda_tipi_guncelle(
        self,
        oda_tipi_id: int,
        ad: str,
        kapasite: int,
        gecelik_taban_fiyat: float,
        aciklama: str = "",
    ) -> OdaTipi:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        oda_tipi = self._oda_tipi_repo.getir(oda_tipi_id)
        if oda_tipi is None:
            raise IsKuraliHatasi("Oda tipi bulunamadı.")
        if not ad.strip():
            raise IsKuraliHatasi("Oda tipi adı boş bırakılamaz.")
        if int(kapasite) <= 0:
            raise IsKuraliHatasi("Oda kapasitesi en az 1 olmalıdır.")
        if float(gecelik_taban_fiyat) <= 0:
            raise IsKuraliHatasi("Gecelik taban fiyat sıfırdan büyük olmalıdır.")
        mevcut = self._oda_tipi_repo.ada_gore_getir(ad.strip())
        if mevcut is not None and mevcut.id != oda_tipi_id:
            raise IsKuraliHatasi("Bu isimde başka bir oda tipi zaten mevcut.")
        oda_tipi.ad = ad.strip()
        oda_tipi.kapasite = int(kapasite)
        oda_tipi.gecelik_taban_fiyat = float(gecelik_taban_fiyat)
        oda_tipi.aciklama = aciklama.strip()
        self._oda_tipi_repo.guncelle(oda_tipi)
        return oda_tipi

    def oda_tipi_sil(self, oda_tipi_id: int) -> None:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if self._oda_tipi_repo.getir(oda_tipi_id) is None:
            raise IsKuraliHatasi("Oda tipi bulunamadı.")
        if self._oda_tipi_repo.bagli_oda_sayisi(oda_tipi_id) > 0:
            raise IsKuraliHatasi("Bu oda tipine bağlı odalar bulunduğu için silinemez.")
        self._oda_tipi_repo.sil(oda_tipi_id)

    def oda_ekle(
        self,
        oda_no: str,
        oda_tipi_id: int,
        kat: int,
        durum: str = Oda.DURUM_BOS,
        ozellikler: str = "",
        aktif: bool = True,
    ) -> Oda:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        temiz_no = str(oda_no).strip()
        if not temiz_no:
            raise IsKuraliHatasi("Oda numarası boş bırakılamaz.")
        if self._oda_repo.oda_nosuna_gore_getir(temiz_no):
            raise IsKuraliHatasi("Bu oda numarası zaten kayıtlıdır.")
        oda_tipi = self._oda_tipi_repo.getir(oda_tipi_id)
        if oda_tipi is None:
            raise IsKuraliHatasi("Geçerli bir oda tipi seçilmelidir.")
        if durum not in Oda.GECERLI_DURUMLAR:
            raise IsKuraliHatasi("Geçersiz oda durumu.")
        oda = Oda(
            oda_no=temiz_no,
            oda_tipi_id=oda_tipi_id,
            kat=int(kat),
            durum=durum,
            ozellikler=ozellikler.strip(),
            aktif=aktif,
            oda_tipi=oda_tipi,
        )
        self._oda_repo.ekle(oda)
        return oda

    def oda_guncelle(
        self,
        oda_id: int,
        oda_no: str,
        oda_tipi_id: int,
        kat: int,
        durum: str,
        ozellikler: str = "",
        aktif: bool = True,
    ) -> Oda:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        oda = self._oda_repo.getir(oda_id)
        if oda is None:
            raise IsKuraliHatasi("Oda kaydı bulunamadı.")
        temiz_no = str(oda_no).strip()
        if not temiz_no:
            raise IsKuraliHatasi("Oda numarası boş bırakılamaz.")
        mevcut = self._oda_repo.oda_nosuna_gore_getir(temiz_no)
        if mevcut is not None and mevcut.id != oda_id:
            raise IsKuraliHatasi("Bu oda numarası başka bir odada kullanılıyor.")
        oda_tipi = self._oda_tipi_repo.getir(oda_tipi_id)
        if oda_tipi is None:
            raise IsKuraliHatasi("Geçerli bir oda tipi seçilmelidir.")
        if durum not in Oda.GECERLI_DURUMLAR:
            raise IsKuraliHatasi("Geçersiz oda durumu.")

        oda.oda_no = temiz_no
        oda.oda_tipi = oda_tipi
        oda.kat = int(kat)
        oda.ozellikler = ozellikler.strip()
        if durum == Oda.DURUM_BAKIMDA and oda.durum == Oda.DURUM_DOLU:
            raise IsKuraliHatasi("Dolu durumdaki oda bakıma alınamaz.")
        oda.durum_degistir(durum)
        if aktif:
            oda.aktif_yap()
        else:
            oda.pasif_yap()
        self._oda_repo.guncelle(oda)
        return oda

    def oda_durumu_guncelle(self, oda_id: int, yeni_durum: str) -> Oda:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        oda = self._oda_repo.getir(oda_id)
        if oda is None:
            raise IsKuraliHatasi("Oda kaydı bulunamadı.")
        try:
            if yeni_durum == Oda.DURUM_BAKIMDA:
                oda.bakima_al()
            elif yeni_durum == Oda.DURUM_BOS:
                oda.bosa_al()
            elif yeni_durum == Oda.DURUM_TEMIZLIKTE:
                oda.temizlige_al()
            elif yeni_durum == Oda.DURUM_DOLU:
                oda.dolu_yap()
            else:
                raise IsKuraliHatasi("Geçersiz oda durumu.")
        except ValueError as hata:
            raise IsKuraliHatasi(str(hata)) from hata
        self._oda_repo.guncelle(oda)
        return oda

    def oda_sil(self, oda_id: int) -> None:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        oda = self._oda_repo.getir(oda_id)
        if oda is None:
            raise IsKuraliHatasi("Oda kaydı bulunamadı.")
        if self._oda_repo.aktif_veya_gelecek_rezervasyon_var_mi(oda_id):
            raise IsKuraliHatasi(
                "Aktif veya gelecek tarihli rezervasyonu olan oda silinemez. Bunun yerine pasif yapabilirsiniz."
            )
        if self._oda_repo.herhangi_rezervasyon_var_mi(oda_id):
            raise IsKuraliHatasi(
                "Rezervasyon geçmişi bulunan oda silinemez. Bunun yerine pasif yapabilirsiniz."
            )
        self._oda_repo.sil(oda_id)

    def oda_pasif_yap(self, oda_id: int) -> Oda:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        oda = self._oda_repo.getir(oda_id)
        if oda is None:
            raise IsKuraliHatasi("Oda kaydı bulunamadı.")
        oda.pasif_yap()
        self._oda_repo.guncelle(oda)
        return oda

    def oda_getir(self, oda_id: int) -> Oda | None:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._oda_repo.getir(oda_id)

    def odalari_listele(
        self,
        arama: str = "",
        oda_tipi_id: int | None = None,
        durum: str = "",
        kat: int | None = None,
        ozellik: str = "",
        aktiflik: str = "",
        sadece_aktif: bool = False,
    ) -> list[Oda]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._oda_repo.filtrele(
            arama=arama,
            oda_tipi_id=oda_tipi_id,
            durum=durum,
            kat=kat,
            ozellik=ozellik,
            aktiflik=aktiflik,
            sadece_aktif=sadece_aktif,
        )

    def musait_odalari_sorgula(
        self,
        giris_tarihi: date,
        cikis_tarihi: date,
        kisi_sayisi: int = 1,
        oda_tipi_id: int | None = None,
        haric_rezervasyon_id: int | None = None,
    ) -> list[Oda]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        if cikis_tarihi <= giris_tarihi:
            raise IsKuraliHatasi("Çıkış tarihi giriş tarihinden sonra olmalıdır.")
        return self._oda_repo.musait_odalari_getir(
            giris_tarihi=giris_tarihi,
            cikis_tarihi=cikis_tarihi,
            kisi_sayisi=kisi_sayisi,
            oda_tipi_id=oda_tipi_id,
            haric_rezervasyon_id=haric_rezervasyon_id,
        )

    def durum_ozeti_getir(self) -> dict[str, int]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._oda_repo.durum_ozeti_getir()

    def katlari_getir(self) -> list[int]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._oda_repo.katlari_getir()
