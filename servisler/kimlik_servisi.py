import hashlib
import hmac
import re
import secrets
from modeller.kisi import Personel
from repository.kullanici_repository import KullaniciRepository
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi


class KimlikServisi:
    _ITERASYON = 120000
    _EPOSTA_DESENI = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __init__(self, kullanici_repo: KullaniciRepository):
        self._kullanici_repo = kullanici_repo
        self._aktif_kullanici: Personel | None = None

    @property
    def aktif_kullanici(self) -> Personel | None:
        return self._aktif_kullanici

    @classmethod
    def sifre_ozetle(cls, sifre: str) -> str:
        tuz = secrets.token_hex(16)
        ozet = hashlib.pbkdf2_hmac(
            "sha256",
            sifre.encode("utf-8"),
            tuz.encode("utf-8"),
            cls._ITERASYON,
        ).hex()
        return f"pbkdf2_sha256${cls._ITERASYON}${tuz}${ozet}"

    @classmethod
    def sifre_dogrula(cls, sifre: str, sifre_ozeti: str) -> bool:
        parcalar = sifre_ozeti.split("$")
        if len(parcalar) != 4 or parcalar[0] != "pbkdf2_sha256":
            return False
        iterasyon = int(parcalar[1])
        tuz = parcalar[2]
        beklenen = parcalar[3]
        hesaplanan = hashlib.pbkdf2_hmac(
            "sha256",
            sifre.encode("utf-8"),
            tuz.encode("utf-8"),
            iterasyon,
        ).hex()
        return hmac.compare_digest(hesaplanan, beklenen)

    @staticmethod
    def _telefon_temizle(telefon: str) -> str:
        return re.sub(r"[\s\-()]", "", telefon.strip())

    def giris_yap(self, giris_bilgisi: str, sifre: str) -> Personel:
        temiz_giris = giris_bilgisi.strip()
        if not temiz_giris or not sifre:
            raise IsKuraliHatasi("E-posta/telefon numarası ve şifre boş bırakılamaz.")
        temiz_tel = self._telefon_temizle(temiz_giris)
        tel_param = temiz_tel if temiz_tel.isdigit() else ""
        personel = self._kullanici_repo.giris_kimligine_gore_getir(temiz_giris, tel_param)
        if personel is None or not self.sifre_dogrula(sifre, personel.sifre_ozeti):
            raise IsKuraliHatasi("E-posta/telefon numarası veya şifre hatalı. Lütfen tekrar deneyin.")
        if not personel.aktif:
            raise IsKuraliHatasi("Bu kullanıcı hesabı pasif durumdadır.")
        self._aktif_kullanici = personel
        return personel

    def kayit_ol(
        self,
        ad_soyad: str,
        eposta: str,
        telefon: str,
        sifre: str,
        sifre_tekrar: str,
        rol: str = "resepsiyon",
    ) -> Personel:
        if not ad_soyad.strip():
            raise IsKuraliHatasi("Ad soyad alanı boş bırakılamaz.")
        temiz_eposta = eposta.strip().lower()
        if not temiz_eposta:
            raise IsKuraliHatasi("E-posta adresi boş bırakılamaz.")
        if not self._EPOSTA_DESENI.match(temiz_eposta):
            raise IsKuraliHatasi("Geçerli bir e-posta adresi giriniz.")
        temiz_tel = self._telefon_temizle(telefon)
        if not temiz_tel:
            raise IsKuraliHatasi("Telefon numarası boş bırakılamaz.")
        if not (temiz_tel.isdigit() and len(temiz_tel) == 11):
            raise IsKuraliHatasi("Telefon numarası 11 haneli olmalıdır.")
        if not sifre or not sifre_tekrar:
            raise IsKuraliHatasi("Şifre alanları boş bırakılamaz.")
        if len(sifre) < 6:
            raise IsKuraliHatasi("Şifre en az 6 karakter olmalıdır.")
        if sifre != sifre_tekrar:
            raise IsKuraliHatasi("Şifreler birbiriyle eşleşmiyor.")
        if rol not in Personel.GECERLI_ROLLER:
            raise IsKuraliHatasi("Geçersiz kullanıcı rolü seçildi.")
        if (
            self._kullanici_repo.epostaya_gore_getir(temiz_eposta) is not None
            or self._kullanici_repo.kullanici_adina_gore_getir(temiz_eposta) is not None
        ):
            raise IsKuraliHatasi("Bu e-posta adresi ile kayıtlı bir hesap zaten mevcut.")
        if self._kullanici_repo.telefona_gore_getir(temiz_tel) is not None:
            raise IsKuraliHatasi("Bu telefon numarası ile kayıtlı bir hesap zaten mevcut.")

        personel = Personel(
            ad_soyad=ad_soyad.strip(),
            kullanici_adi=temiz_eposta,
            sifre_ozeti=self.sifre_ozetle(sifre),
            rol=rol,
            aktif=True,
            telefon=temiz_tel,
            eposta=temiz_eposta,
        )
        self._kullanici_repo.ekle(personel)
        return personel

    def cikis_yap(self) -> None:
        self._aktif_kullanici = None

    def yetki_kontrol(
        self, sadece_yonetici: bool = False, on_buro_gerekli: bool = False
    ) -> Personel:
        if self._aktif_kullanici is None:
            raise YetkiHatasi("Bu işlem için oturum açmanız gerekir.")
        if sadece_yonetici and not self._aktif_kullanici.yonetici_mi:
            raise YetkiHatasi("Bu işlem için otel yöneticisi yetkisi gereklidir.")
        if on_buro_gerekli and not self._aktif_kullanici.on_buro_mu:
            raise YetkiHatasi("Bu modüle yalnızca ön büro ve otel yöneticisi erişebilir.")
        return self._aktif_kullanici

    def departman_yetki_kontrol(self, departman: str) -> Personel:
        aktif = self.yetki_kontrol(sadece_yonetici=False)
        gecerli = ("resepsiyon", *Personel.DEPARTMAN_ROLLERI)
        if departman not in gecerli:
            raise IsKuraliHatasi("Geçersiz departman seçildi.")
        if aktif.yonetici_mi:
            return aktif
        if aktif.departman_personeli_mi and aktif.rol == departman:
            return aktif
        etiket = Personel.ROL_ETIKETLERI.get(departman, departman)
        raise YetkiHatasi(f"'{etiket}' departmanına erişim yetkiniz bulunmamaktadır.")

    def sifre_degistir(
        self, mevcut_sifre: str, yeni_sifre: str, yeni_sifre_tekrar: str
    ) -> None:
        aktif = self.yetki_kontrol(sadece_yonetici=False)
        if not mevcut_sifre or not yeni_sifre or not yeni_sifre_tekrar:
            raise IsKuraliHatasi("Tüm şifre alanları doldurulmalıdır.")
        if not self.sifre_dogrula(mevcut_sifre, aktif.sifre_ozeti):
            raise IsKuraliHatasi("Mevcut şifre hatalı.")
        if len(yeni_sifre) < 6:
            raise IsKuraliHatasi("Yeni şifre en az 6 karakter olmalıdır.")
        if yeni_sifre != yeni_sifre_tekrar:
            raise IsKuraliHatasi("Yeni şifreler birbiriyle eşleşmiyor.")
        yeni_ozet = self.sifre_ozetle(yeni_sifre)
        aktif.sifre_ozeti_guncelle(yeni_ozet)
        self._kullanici_repo.guncelle(aktif)

    def personelleri_listele(self) -> list[Personel]:
        self.yetki_kontrol(sadece_yonetici=True)
        return self._kullanici_repo.tumunu_getir()

    def personel_ekle(
        self,
        ad_soyad: str,
        kullanici_adi: str,
        sifre: str,
        rol: str,
        telefon: str = "",
        eposta: str = "",
        vardiya: str = "Gündüz",
    ) -> Personel:
        self.yetki_kontrol(sadece_yonetici=True)
        if not ad_soyad.strip() or not kullanici_adi.strip() or not sifre:
            raise IsKuraliHatasi("Ad soyad, kullanıcı adı ve şifre zorunludur.")
        if len(sifre) < 6:
            raise IsKuraliHatasi("Şifre en az 6 karakter olmalıdır.")
        if rol not in Personel.GECERLI_ROLLER:
            raise IsKuraliHatasi("Geçersiz kullanıcı rolü seçildi.")
        if vardiya not in Personel.GECERLI_VARDIYALAR:
            raise IsKuraliHatasi("Geçersiz vardiya seçildi.")
        if self._kullanici_repo.kullanici_adina_gore_getir(kullanici_adi.strip()):
            raise IsKuraliHatasi("Bu kullanıcı adı zaten kullanılıyor.")
        self._iletisim_dogrula(telefon, eposta)
        temiz_tel = self._telefon_temizle(telefon) if telefon.strip() else ""
        temiz_eposta = eposta.strip().lower()
        if temiz_eposta and self._kullanici_repo.epostaya_gore_getir(temiz_eposta):
            raise IsKuraliHatasi("Bu e-posta adresi zaten kullanılıyor.")
        if temiz_tel and self._kullanici_repo.telefona_gore_getir(temiz_tel):
            raise IsKuraliHatasi("Bu telefon numarası zaten kullanılıyor.")
        personel = Personel(
            ad_soyad=ad_soyad.strip(),
            kullanici_adi=kullanici_adi.strip(),
            sifre_ozeti=self.sifre_ozetle(sifre),
            rol=rol,
            aktif=True,
            telefon=temiz_tel,
            eposta=temiz_eposta,
            vardiya=vardiya,
        )
        self._kullanici_repo.ekle(personel)
        return personel

    def personel_guncelle(
        self,
        personel_id: int,
        ad_soyad: str,
        kullanici_adi: str,
        rol: str,
        aktif: bool,
        telefon: str = "",
        eposta: str = "",
        yeni_sifre: str = "",
        vardiya: str = "Gündüz",
    ) -> Personel:
        aktif_yonetici = self.yetki_kontrol(sadece_yonetici=True)
        personel = self._kullanici_repo.getir(personel_id)
        if personel is None:
            raise IsKuraliHatasi("Personel kaydı bulunamadı.")
        if not ad_soyad.strip() or not kullanici_adi.strip():
            raise IsKuraliHatasi("Ad soyad ve kullanıcı adı zorunludur.")
        if rol not in Personel.GECERLI_ROLLER:
            raise IsKuraliHatasi("Geçersiz kullanıcı rolü seçildi.")
        if vardiya not in Personel.GECERLI_VARDIYALAR:
            raise IsKuraliHatasi("Geçersiz vardiya seçildi.")
        mevcut = self._kullanici_repo.kullanici_adina_gore_getir(kullanici_adi.strip())
        if mevcut is not None and mevcut.id != personel_id:
            raise IsKuraliHatasi("Bu kullanıcı adı başka bir personel tarafından kullanılıyor.")
        if personel_id == aktif_yonetici.id and (not aktif or rol != "yonetici"):
            raise IsKuraliHatasi("Kendi yönetici hesabınızı pasif yapamaz veya yetkisini düşüremezsiniz.")
        self._iletisim_dogrula(telefon, eposta)
        temiz_tel = self._telefon_temizle(telefon) if telefon.strip() else ""
        temiz_eposta = eposta.strip().lower()
        if temiz_eposta:
            ep_kayit = self._kullanici_repo.epostaya_gore_getir(temiz_eposta)
            if ep_kayit is not None and ep_kayit.id != personel_id:
                raise IsKuraliHatasi("Bu e-posta adresi başka bir personel tarafından kullanılıyor.")
        if temiz_tel:
            tel_kayit = self._kullanici_repo.telefona_gore_getir(temiz_tel)
            if tel_kayit is not None and tel_kayit.id != personel_id:
                raise IsKuraliHatasi("Bu telefon numarası başka bir personel tarafından kullanılıyor.")

        parcalar = ad_soyad.strip().split(" ", 1)
        personel.ad = parcalar[0]
        personel.soyad = parcalar[1] if len(parcalar) > 1 else ""
        personel.kullanici_adi = kullanici_adi.strip()
        personel.rol = rol
        personel.telefon = temiz_tel
        personel.eposta = temiz_eposta
        personel.vardiya = vardiya
        if aktif:
            personel.aktif_yap()
        else:
            personel.pasif_yap()
        if yeni_sifre:
            if len(yeni_sifre) < 6:
                raise IsKuraliHatasi("Yeni şifre en az 6 karakter olmalıdır.")
            personel.sifre_ozeti_guncelle(self.sifre_ozetle(yeni_sifre))
        self._kullanici_repo.guncelle(personel)
        if personel_id == aktif_yonetici.id:
            self._aktif_kullanici = personel
        return personel

    def personel_sil(self, personel_id: int) -> None:
        aktif_yonetici = self.yetki_kontrol(sadece_yonetici=True)
        if personel_id == aktif_yonetici.id:
            raise IsKuraliHatasi("Oturumu açık olan kendi hesabınızı silemezsiniz.")
        personel = self._kullanici_repo.getir(personel_id)
        if personel is None:
            raise IsKuraliHatasi("Personel kaydı bulunamadı.")
        if self._kullanici_repo.iliskili_kayit_var_mi(personel_id):
            raise IsKuraliHatasi(
                "Rezervasyon veya ödeme kaydı bulunan personel silinemez; bunun yerine pasif yapabilirsiniz."
            )
        self._kullanici_repo.sil(personel_id)

    def _iletisim_dogrula(self, telefon: str, eposta: str) -> None:
        if telefon.strip():
            rakamlar = re.sub(r"[\s\-()]", "", telefon.strip())
            if not (rakamlar.isdigit() and len(rakamlar) == 11):
                raise IsKuraliHatasi("Telefon numarası 11 haneli olmalıdır.")
        if eposta.strip() and not self._EPOSTA_DESENI.match(eposta.strip()):
            raise IsKuraliHatasi("Geçerli bir e-posta adresi giriniz.")
