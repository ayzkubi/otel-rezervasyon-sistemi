from datetime import date
from modeller.kisi import Personel


class DepartmanGorevi:
    GECERLI_DEPARTMANLAR = ("resepsiyon", *Personel.DEPARTMAN_ROLLERI)
    DURUM_BEKLIYOR = "Bekliyor"
    DURUM_DEVAM = "Devam Ediyor"
    DURUM_TAMAMLANDI = "Tamamlandı"
    GECERLI_DURUMLAR = (DURUM_BEKLIYOR, DURUM_DEVAM, DURUM_TAMAMLANDI)

    def __init__(
        self,
        departman: str,
        baslik: str,
        olusturan_id: int,
        aciklama: str = "",
        sorumlu_id: int | None = None,
        oda_no: str = "",
        durum: str = DURUM_BEKLIYOR,
        tarih: str | None = None,
        id: int | None = None,
        sorumlu_adi: str = "",
    ):
        if departman not in self.GECERLI_DEPARTMANLAR:
            raise ValueError("Geçersiz departman.")
        if durum not in self.GECERLI_DURUMLAR:
            raise ValueError("Geçersiz görev durumu.")
        self._id = id
        self._departman = departman
        self._baslik = baslik.strip()
        self._aciklama = aciklama.strip()
        self._sorumlu_id = sorumlu_id
        self._oda_no = str(oda_no).strip()
        self._durum = durum
        self._tarih = tarih or date.today().isoformat()
        self._olusturan_id = int(olusturan_id)
        self.sorumlu_adi = sorumlu_adi

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, deger: int | None) -> None:
        self._id = deger

    @property
    def departman(self) -> str:
        return self._departman

    @property
    def departman_adi(self) -> str:
        return Personel.ROL_ETIKETLERI.get(self._departman, self._departman)

    @property
    def baslik(self) -> str:
        return self._baslik

    @baslik.setter
    def baslik(self, deger: str) -> None:
        self._baslik = deger.strip()

    @property
    def aciklama(self) -> str:
        return self._aciklama

    @aciklama.setter
    def aciklama(self, deger: str) -> None:
        self._aciklama = deger.strip()

    @property
    def sorumlu_id(self) -> int | None:
        return self._sorumlu_id

    @sorumlu_id.setter
    def sorumlu_id(self, deger: int | None) -> None:
        self._sorumlu_id = deger

    @property
    def oda_no(self) -> str:
        return self._oda_no

    @oda_no.setter
    def oda_no(self, deger: str) -> None:
        self._oda_no = str(deger).strip()

    @property
    def durum(self) -> str:
        return self._durum

    def durum_degistir(self, yeni_durum: str) -> None:
        if yeni_durum not in self.GECERLI_DURUMLAR:
            raise ValueError("Geçersiz görev durumu.")
        self._durum = yeni_durum

    @property
    def tarih(self) -> str:
        return self._tarih

    @tarih.setter
    def tarih(self, deger: str) -> None:
        self._tarih = deger.strip()

    @property
    def olusturan_id(self) -> int:
        return self._olusturan_id
