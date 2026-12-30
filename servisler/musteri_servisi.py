from datetime import date
import re
from modeller.kisi import Musteri
from modeller.rezervasyon import Rezervasyon
from repository.musteri_repository import MusteriRepository
from repository.rezervasyon_repository import RezervasyonRepository
from servisler.hatalar import IsKuraliHatasi
from servisler.kimlik_servisi import KimlikServisi


class MusteriServisi:
    _EPOSTA_DESENI = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __init__(
        self,
        musteri_repo: MusteriRepository,
        rezervasyon_repo: RezervasyonRepository,
        kimlik_servisi: KimlikServisi,
    ):
        self._musteri_repo = musteri_repo
        self._rezervasyon_repo = rezervasyon_repo
        self._kimlik = kimlik_servisi

    def _dogrula(
        self,
        ad: str,
        soyad: str,
        tc_pasaport_no: str,
        telefon: str,
        eposta: str,
        uyruk: str,
    ) -> tuple[str, str]:
        if not ad.strip():
            raise IsKuraliHatasi("Ad alanı boş bırakılamaz.")
        if not soyad.strip():
            raise IsKuraliHatasi("Soyad alanı boş bırakılamaz.")
        kimlik_no = tc_pasaport_no.strip()
        if not kimlik_no:
            raise IsKuraliHatasi("TC kimlik veya pasaport numarası boş bırakılamaz.")
        temiz_uyruk = uyruk.strip() or "T.C."
        if temiz_uyruk == "T.C.":
            if not (kimlik_no.isdigit() and len(kimlik_no) == 11):
                raise IsKuraliHatasi("TC kimlik numarası 11 haneli olmalıdır.")
        else:
            if len(kimlik_no) < 5:
                raise IsKuraliHatasi("Pasaport numarası en az 5 karakter olmalıdır.")

        temiz_tel = re.sub(r"[\s\-()]", "", telefon.strip())
        if not temiz_tel:
            raise IsKuraliHatasi("Telefon numarası boş bırakılamaz.")
        if not (temiz_tel.isdigit() and len(temiz_tel) == 11):
            raise IsKuraliHatasi("Telefon numarası 11 haneli olmalıdır.")

        if eposta.strip() and not self._EPOSTA_DESENI.match(eposta.strip()):
            raise IsKuraliHatasi("Geçerli bir e-posta adresi giriniz.")

        return kimlik_no, temiz_tel

    def musteri_ekle(
        self,
        ad: str,
        soyad: str,
        tc_pasaport_no: str,
        telefon: str,
        eposta: str = "",
        uyruk: str = "T.C.",
        dogum_tarihi: str = "",
    ) -> Musteri:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        kimlik_no, temiz_tel = self._dogrula(
            ad=ad,
            soyad=soyad,
            tc_pasaport_no=tc_pasaport_no,
            telefon=telefon,
            eposta=eposta,
            uyruk=uyruk,
        )
        musteri = Musteri(
            ad=ad.strip(),
            soyad=soyad.strip(),
            tc_pasaport_no=kimlik_no,
            telefon=temiz_tel,
            eposta=eposta.strip(),
            uyruk=uyruk.strip() or "T.C.",
            dogum_tarihi=dogum_tarihi.strip(),
            kayit_tarihi=date.today().isoformat(),
            aktif=True,
        )
        self._musteri_repo.ekle(musteri)
        return musteri

    def musteri_guncelle(
        self,
        musteri_id: int,
        ad: str,
        soyad: str,
        tc_pasaport_no: str,
        telefon: str,
        eposta: str = "",
        uyruk: str = "T.C.",
        dogum_tarihi: str = "",
        aktif: bool | None = None,
    ) -> Musteri:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        musteri = self._musteri_repo.getir(musteri_id)
        if musteri is None:
            raise IsKuraliHatasi("Müşteri kaydı bulunamadı.")
        kimlik_no, temiz_tel = self._dogrula(
            ad=ad,
            soyad=soyad,
            tc_pasaport_no=tc_pasaport_no,
            telefon=telefon,
            eposta=eposta,
            uyruk=uyruk,
        )
        musteri.ad = ad.strip()
        musteri.soyad = soyad.strip()
        musteri.tc_pasaport_no = kimlik_no
        musteri.telefon = temiz_tel
        musteri.eposta = eposta.strip()
        musteri.uyruk = uyruk.strip() or "T.C."
        musteri.dogum_tarihi = dogum_tarihi.strip()
        if aktif is not None:
            if aktif:
                musteri.aktif_yap()
            else:
                musteri.pasif_yap()
        self._musteri_repo.guncelle(musteri)
        return musteri

    def musteri_sil(self, musteri_id: int) -> None:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        musteri = self._musteri_repo.getir(musteri_id)
        if musteri is None:
            raise IsKuraliHatasi("Müşteri kaydı bulunamadı.")
        if self._musteri_repo.aktif_veya_gelecek_rezervasyon_var_mi(musteri_id):
            raise IsKuraliHatasi(
                "Aktif veya gelecek tarihli rezervasyonu olan müşteri silinemez. Bunun yerine pasif yapabilirsiniz."
            )
        if self._musteri_repo.herhangi_rezervasyon_var_mi(musteri_id):
            raise IsKuraliHatasi(
                "Geçmiş konaklama kaydı bulunan müşteri silinemez. Bunun yerine pasif yapabilirsiniz."
            )
        self._musteri_repo.sil(musteri_id)

    def musteri_pasif_yap(self, musteri_id: int) -> Musteri:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        musteri = self._musteri_repo.getir(musteri_id)
        if musteri is None:
            raise IsKuraliHatasi("Müşteri kaydı bulunamadı.")
        musteri.pasif_yap()
        self._musteri_repo.guncelle(musteri)
        return musteri

    def musteri_getir(self, musteri_id: int) -> Musteri | None:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._musteri_repo.getir(musteri_id)

    def musterileri_listele(
        self, arama: str = "", uyruk: str = "", sadece_aktif: bool = False
    ) -> list[Musteri]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._musteri_repo.filtrele(
            arama=arama,
            uyruk=uyruk,
            sadece_aktif=sadece_aktif,
        )

    def uyruklari_getir(self) -> list[str]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._musteri_repo.uyruklari_getir()

    def konaklama_sayilarini_getir(self) -> dict[int, int]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._musteri_repo.konaklama_sayilarini_getir()

    def konaklama_gecmisi_getir(self, musteri_id: int) -> list[Rezervasyon]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        return self._rezervasyon_repo.musteri_gecmisi(musteri_id)
