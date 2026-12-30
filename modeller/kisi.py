from abc import ABC, abstractmethod
from datetime import date


class Kisi(ABC):
    def __init__(
        self,
        ad: str,
        soyad: str,
        telefon: str = "",
        eposta: str = "",
        id: int | None = None,
    ):
        self._id = id
        self._ad = ad.strip()
        self._soyad = soyad.strip()
        self._telefon = telefon.strip()
        self._eposta = eposta.strip()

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
    def soyad(self) -> str:
        return self._soyad

    @soyad.setter
    def soyad(self, deger: str) -> None:
        self._soyad = deger.strip()

    @property
    def ad_soyad(self) -> str:
        return f"{self._ad} {self._soyad}".strip()

    @property
    def telefon(self) -> str:
        return self._telefon

    @telefon.setter
    def telefon(self, deger: str) -> None:
        self._telefon = deger.strip()

    @property
    def eposta(self) -> str:
        return self._eposta

    @eposta.setter
    def eposta(self, deger: str) -> None:
        self._eposta = deger.strip()

    @abstractmethod
    def kimlik_ozeti(self) -> str:
        pass


class Musteri(Kisi):
    def __init__(
        self,
        ad: str,
        soyad: str,
        tc_pasaport_no: str,
        telefon: str,
        eposta: str = "",
        uyruk: str = "T.C.",
        dogum_tarihi: str = "",
        kayit_tarihi: str | None = None,
        aktif: bool = True,
        id: int | None = None,
    ):
        super().__init__(ad=ad, soyad=soyad, telefon=telefon, eposta=eposta, id=id)
        self._tc_pasaport_no = tc_pasaport_no.strip()
        self._uyruk = uyruk.strip() or "T.C."
        self._dogum_tarihi = dogum_tarihi.strip()
        self._kayit_tarihi = kayit_tarihi or date.today().isoformat()
        self._aktif = bool(aktif)

    @property
    def tc_pasaport_no(self) -> str:
        return self._tc_pasaport_no

    @tc_pasaport_no.setter
    def tc_pasaport_no(self, deger: str) -> None:
        self._tc_pasaport_no = deger.strip()

    @property
    def uyruk(self) -> str:
        return self._uyruk

    @uyruk.setter
    def uyruk(self, deger: str) -> None:
        self._uyruk = deger.strip() or "T.C."

    @property
    def dogum_tarihi(self) -> str:
        return self._dogum_tarihi

    @dogum_tarihi.setter
    def dogum_tarihi(self, deger: str) -> None:
        self._dogum_tarihi = deger.strip()

    @property
    def kayit_tarihi(self) -> str:
        return self._kayit_tarihi

    @kayit_tarihi.setter
    def kayit_tarihi(self, deger: str) -> None:
        self._kayit_tarihi = deger.strip()

    @property
    def aktif(self) -> bool:
        return self._aktif

    def pasif_yap(self) -> None:
        self._aktif = False

    def aktif_yap(self) -> None:
        self._aktif = True

    @property
    def musteri_kodu(self) -> str:
        if self._id is None:
            return "M-0000"
        return f"M-{self._id:04d}"

    def kimlik_ozeti(self) -> str:
        return f"{self.ad_soyad} ({self._tc_pasaport_no})"


class Personel(Kisi):
    DEPARTMAN_ROLLERI = (
        "muhasebe",
        "teknik_departman",
        "bellboy",
        "sef",
        "komi",
        "garson",
        "asci",
        "house_keeper",
    )
    GECERLI_ROLLER = ("yonetici", "resepsiyon", *DEPARTMAN_ROLLERI)
    GECERLI_VARDIYALAR = ("Gündüz", "Akşam", "Gece")
    ROL_ETIKETLERI = {
        "yonetici": "Otel Yöneticisi",
        "resepsiyon": "Resepsiyon Görevlisi",
        "muhasebe": "Muhasebe",
        "teknik_departman": "Teknik Departman",
        "bellboy": "Bellboy",
        "sef": "Şef",
        "komi": "Komi",
        "garson": "Garson",
        "asci": "Aşçı",
        "house_keeper": "House Keeper (HK)",
    }

    def __init__(
        self,
        ad_soyad: str,
        kullanici_adi: str,
        sifre_ozeti: str,
        rol: str,
        aktif: bool = True,
        telefon: str = "",
        eposta: str = "",
        vardiya: str = "Gündüz",
        id: int | None = None,
    ):
        parcalar = ad_soyad.strip().split(" ", 1)
        ad = parcalar[0] if parcalar else ""
        soyad = parcalar[1] if len(parcalar) > 1 else ""
        super().__init__(ad=ad, soyad=soyad, telefon=telefon, eposta=eposta, id=id)
        if rol not in self.GECERLI_ROLLER:
            raise ValueError("Geçersiz kullanıcı rolü.")
        self._kullanici_adi = kullanici_adi.strip()
        self._sifre_ozeti = sifre_ozeti
        self._rol = rol
        self._aktif = bool(aktif)
        self._vardiya = vardiya.strip() if vardiya and vardiya.strip() in self.GECERLI_VARDIYALAR else "Gündüz"

    @property
    def kullanici_adi(self) -> str:
        return self._kullanici_adi

    @kullanici_adi.setter
    def kullanici_adi(self, deger: str) -> None:
        self._kullanici_adi = deger.strip()

    @property
    def sifre_ozeti(self) -> str:
        return self._sifre_ozeti

    def sifre_ozeti_guncelle(self, yeni_ozet: str) -> None:
        self._sifre_ozeti = yeni_ozet

    @property
    def rol(self) -> str:
        return self._rol

    @rol.setter
    def rol(self, deger: str) -> None:
        if deger not in self.GECERLI_ROLLER:
            raise ValueError("Geçersiz kullanıcı rolü.")
        self._rol = deger

    @property
    def vardiya(self) -> str:
        return self._vardiya

    @vardiya.setter
    def vardiya(self, deger: str) -> None:
        if deger not in self.GECERLI_VARDIYALAR:
            raise ValueError("Geçersiz vardiya seçimi.")
        self._vardiya = deger

    @property
    def rol_etiketi(self) -> str:
        return self.ROL_ETIKETLERI.get(self._rol, self._rol)

    @property
    def yonetici_mi(self) -> bool:
        return self._rol == "yonetici"

    @property
    def on_buro_mu(self) -> bool:
        return self._rol in ("yonetici", "resepsiyon")

    @property
    def departman_personeli_mi(self) -> bool:
        return self._rol in self.DEPARTMAN_ROLLERI

    @property
    def aktif(self) -> bool:
        return self._aktif

    def pasif_yap(self) -> None:
        self._aktif = False

    def aktif_yap(self) -> None:
        self._aktif = True

    def kimlik_ozeti(self) -> str:
        return f"{self.ad_soyad} - {self.rol_etiketi} ({self._kullanici_adi})"
