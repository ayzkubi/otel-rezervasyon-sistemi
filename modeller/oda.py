class OdaTipi:
    def __init__(
        self,
        ad: str,
        kapasite: int,
        gecelik_taban_fiyat: float,
        aciklama: str = "",
        id: int | None = None,
    ):
        self._id = id
        self._ad = ad.strip()
        self._kapasite = int(kapasite)
        self._gecelik_taban_fiyat = float(gecelik_taban_fiyat)
        self._aciklama = aciklama.strip()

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
    def kapasite(self) -> int:
        return self._kapasite

    @kapasite.setter
    def kapasite(self, deger: int) -> None:
        if int(deger) <= 0:
            raise ValueError("Oda kapasitesi sıfırdan büyük olmalıdır.")
        self._kapasite = int(deger)

    @property
    def gecelik_taban_fiyat(self) -> float:
        return self._gecelik_taban_fiyat

    @gecelik_taban_fiyat.setter
    def gecelik_taban_fiyat(self, deger: float) -> None:
        if float(deger) <= 0:
            raise ValueError("Gecelik fiyat sıfırdan büyük olmalıdır.")
        self._gecelik_taban_fiyat = float(deger)

    @property
    def aciklama(self) -> str:
        return self._aciklama

    @aciklama.setter
    def aciklama(self, deger: str) -> None:
        self._aciklama = deger.strip()


class Oda:
    DURUM_BOS = "Boş"
    DURUM_DOLU = "Dolu"
    DURUM_TEMIZLIKTE = "Temizlikte"
    DURUM_BAKIMDA = "Bakımda"
    GECERLI_DURUMLAR = (DURUM_BOS, DURUM_DOLU, DURUM_TEMIZLIKTE, DURUM_BAKIMDA)

    def __init__(
        self,
        oda_no: str,
        oda_tipi_id: int,
        kat: int,
        durum: str = DURUM_BOS,
        ozellikler: str = "",
        aktif: bool = True,
        id: int | None = None,
        oda_tipi: OdaTipi | None = None,
    ):
        if durum not in self.GECERLI_DURUMLAR:
            raise ValueError("Geçersiz oda durumu.")
        self._id = id
        self._oda_no = str(oda_no).strip()
        self._oda_tipi_id = int(oda_tipi_id)
        self._kat = int(kat)
        self._durum = durum
        self._ozellikler = ozellikler.strip()
        self._aktif = bool(aktif)
        self._oda_tipi = oda_tipi

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, deger: int | None) -> None:
        self._id = deger

    @property
    def oda_no(self) -> str:
        return self._oda_no

    @oda_no.setter
    def oda_no(self, deger: str) -> None:
        self._oda_no = str(deger).strip()

    @property
    def oda_tipi_id(self) -> int:
        return self._oda_tipi_id

    @oda_tipi_id.setter
    def oda_tipi_id(self, deger: int) -> None:
        self._oda_tipi_id = int(deger)

    @property
    def oda_tipi(self) -> OdaTipi | None:
        return self._oda_tipi

    @oda_tipi.setter
    def oda_tipi(self, deger: OdaTipi | None) -> None:
        self._oda_tipi = deger
        if deger is not None and deger.id is not None:
            self._oda_tipi_id = deger.id

    @property
    def kat(self) -> int:
        return self._kat

    @kat.setter
    def kat(self, deger: int) -> None:
        self._kat = int(deger)

    @property
    def durum(self) -> str:
        return self._durum

    @property
    def ozellikler(self) -> str:
        return self._ozellikler

    @ozellikler.setter
    def ozellikler(self, deger: str) -> None:
        self._ozellikler = deger.strip()

    @property
    def aktif(self) -> bool:
        return self._aktif

    @property
    def kapasite(self) -> int:
        return self._oda_tipi.kapasite if self._oda_tipi else 0

    @property
    def gecelik_fiyat(self) -> float:
        return self._oda_tipi.gecelik_taban_fiyat if self._oda_tipi else 0.0

    @property
    def oda_tipi_adi(self) -> str:
        return self._oda_tipi.ad if self._oda_tipi else ""

    def durum_degistir(self, yeni_durum: str) -> None:
        if yeni_durum not in self.GECERLI_DURUMLAR:
            raise ValueError("Geçersiz oda durumu.")
        self._durum = yeni_durum

    def dolu_yap(self) -> None:
        if not self._aktif:
            raise ValueError("Pasif oda dolu durumuna alınamaz.")
        if self._durum != self.DURUM_BOS:
            raise ValueError("Check-in için oda boş durumda olmalıdır.")
        self._durum = self.DURUM_DOLU

    def temizlige_al(self) -> None:
        self._durum = self.DURUM_TEMIZLIKTE

    def bosa_al(self) -> None:
        self._durum = self.DURUM_BOS

    def bakima_al(self) -> None:
        if self._durum == self.DURUM_DOLU:
            raise ValueError("Dolu durumdaki oda bakıma alınamaz.")
        self._durum = self.DURUM_BAKIMDA

    def check_in_icin_hazir_mi(self) -> bool:
        return self._aktif and self._durum == self.DURUM_BOS

    def pasif_yap(self) -> None:
        self._aktif = False

    def aktif_yap(self) -> None:
        self._aktif = True
