from datetime import date
from typing import Any
from modeller.calisan import DepartmanGorevi
from modeller.kisi import Personel
from modeller.oda import Oda
from modeller.rezervasyon import Rezervasyon
from repository.calisan_repository import DepartmanGorevRepository
from repository.kullanici_repository import KullaniciRepository
from repository.oda_repository import OdaRepository
from repository.odeme_repository import OdemeRepository
from repository.rezervasyon_repository import RezervasyonRepository
from servisler.hatalar import IsKuraliHatasi
from servisler.kimlik_servisi import KimlikServisi


class CalisanServisi:
    def __init__(
        self,
        kullanici_repo: KullaniciRepository,
        gorev_repo: DepartmanGorevRepository,
        oda_repo: OdaRepository,
        odeme_repo: OdemeRepository,
        rezervasyon_repo: RezervasyonRepository,
        kimlik_servisi: KimlikServisi,
    ):
        self._kullanici_repo = kullanici_repo
        self._gorev_repo = gorev_repo
        self._oda_repo = oda_repo
        self._odeme_repo = odeme_repo
        self._rezervasyon_repo = rezervasyon_repo
        self._kimlik = kimlik_servisi

    def erisilebilir_departmanlar(self) -> list[str]:
        aktif = self._kimlik.yetki_kontrol(sadece_yonetici=False)
        if aktif.yonetici_mi:
            return ["resepsiyon", *Personel.DEPARTMAN_ROLLERI]
        if aktif.departman_personeli_mi:
            return [aktif.rol]
        return []

    def toplam_calisan_sayisi(self) -> int:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        return len(self._kullanici_repo.tumunu_getir())

    def departman_personellerini_listele(
        self, departman: str, arama: str = ""
    ) -> list[Personel]:
        self._kimlik.departman_yetki_kontrol(departman)
        return self._kullanici_repo.filtrele(rol=departman, arama=arama)

    def calisan_ekle(
        self,
        ad_soyad: str,
        eposta: str,
        telefon: str,
        sifre: str,
        departman: str,
        vardiya: str = "Gündüz",
    ) -> Personel:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if departman not in DepartmanGorevi.GECERLI_DEPARTMANLAR:
            raise IsKuraliHatasi("Geçerli bir çalışan departmanı seçilmelidir.")
        if not eposta.strip():
            raise IsKuraliHatasi("E-posta adresi zorunludur.")
        if not telefon.strip():
            raise IsKuraliHatasi("Telefon numarası zorunludur.")
        return self._kimlik.personel_ekle(
            ad_soyad=ad_soyad,
            kullanici_adi=eposta.strip().lower(),
            sifre=sifre,
            rol=departman,
            telefon=telefon,
            eposta=eposta,
            vardiya=vardiya,
        )

    def calisan_guncelle(
        self,
        personel_id: int,
        ad_soyad: str,
        eposta: str,
        telefon: str,
        departman: str,
        vardiya: str,
        aktif: bool,
        yeni_sifre: str = "",
    ) -> Personel:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if departman not in DepartmanGorevi.GECERLI_DEPARTMANLAR:
            raise IsKuraliHatasi("Geçerli bir çalışan departmanı seçilmelidir.")
        if not eposta.strip():
            raise IsKuraliHatasi("E-posta adresi zorunludur.")
        if not telefon.strip():
            raise IsKuraliHatasi("Telefon numarası zorunludur.")
        return self._kimlik.personel_guncelle(
            personel_id=personel_id,
            ad_soyad=ad_soyad,
            kullanici_adi=eposta.strip().lower(),
            rol=departman,
            aktif=aktif,
            telefon=telefon,
            eposta=eposta,
            yeni_sifre=yeni_sifre,
            vardiya=vardiya,
        )

    def calisan_sil(self, personel_id: int) -> None:
        self._kimlik.personel_sil(personel_id)

    def gorevleri_listele(
        self, departman: str, durum: str = "", arama: str = ""
    ) -> list[DepartmanGorevi]:
        self._kimlik.departman_yetki_kontrol(departman)
        return self._gorev_repo.filtrele(departman=departman, durum=durum, arama=arama)

    def gorev_ekle(
        self,
        departman: str,
        baslik: str,
        aciklama: str = "",
        sorumlu_id: int | None = None,
        oda_no: str = "",
        durum: str = DepartmanGorevi.DURUM_BEKLIYOR,
        tarih: str | None = None,
    ) -> DepartmanGorevi:
        aktif = self._kimlik.departman_yetki_kontrol(departman)
        if not baslik.strip():
            raise IsKuraliHatasi("Görev başlığı boş bırakılamaz.")
        if durum not in DepartmanGorevi.GECERLI_DURUMLAR:
            raise IsKuraliHatasi("Geçersiz görev durumu.")
        if sorumlu_id is not None:
            sorumlu = self._kullanici_repo.getir(int(sorumlu_id))
            if sorumlu is None or sorumlu.rol != departman:
                raise IsKuraliHatasi("Seçilen sorumlu bu departmana ait olmalıdır.")
        gorev = DepartmanGorevi(
            departman=departman,
            baslik=baslik.strip(),
            aciklama=aciklama.strip(),
            sorumlu_id=int(sorumlu_id) if sorumlu_id is not None else None,
            oda_no=oda_no.strip(),
            durum=durum,
            tarih=tarih or date.today().isoformat(),
            olusturan_id=aktif.id,
        )
        gorev_id = self._gorev_repo.ekle(gorev)
        return self._gorev_repo.getir(gorev_id)

    def gorev_guncelle(
        self,
        gorev_id: int,
        baslik: str,
        aciklama: str = "",
        sorumlu_id: int | None = None,
        oda_no: str = "",
        durum: str = DepartmanGorevi.DURUM_BEKLIYOR,
        tarih: str | None = None,
    ) -> DepartmanGorevi:
        mevcut = self._gorev_repo.getir(gorev_id)
        if mevcut is None:
            raise IsKuraliHatasi("Görev kaydı bulunamadı.")
        self._kimlik.departman_yetki_kontrol(mevcut.departman)
        if not baslik.strip():
            raise IsKuraliHatasi("Görev başlığı boş bırakılamaz.")
        if durum not in DepartmanGorevi.GECERLI_DURUMLAR:
            raise IsKuraliHatasi("Geçersiz görev durumu.")
        if sorumlu_id is not None:
            sorumlu = self._kullanici_repo.getir(int(sorumlu_id))
            if sorumlu is None or sorumlu.rol != mevcut.departman:
                raise IsKuraliHatasi("Seçilen sorumlu bu departmana ait olmalıdır.")
        mevcut.baslik = baslik.strip()
        mevcut.aciklama = aciklama.strip()
        mevcut.sorumlu_id = int(sorumlu_id) if sorumlu_id is not None else None
        mevcut.oda_no = oda_no.strip()
        mevcut.durum_degistir(durum)
        if tarih:
            mevcut.tarih = tarih.strip()
        self._gorev_repo.guncelle(mevcut)
        return self._gorev_repo.getir(gorev_id)

    def gorev_sil(self, gorev_id: int) -> None:
        mevcut = self._gorev_repo.getir(gorev_id)
        if mevcut is None:
            raise IsKuraliHatasi("Görev kaydı bulunamadı.")
        self._kimlik.departman_yetki_kontrol(mevcut.departman)
        self._gorev_repo.sil(gorev_id)

    def departman_ozet_bilgisi(self, departman: str) -> dict[str, Any]:
        self._kimlik.departman_yetki_kontrol(departman)
        personeller = self._kullanici_repo.filtrele(rol=departman)
        gorevler = self._gorev_repo.filtrele(departman=departman)

        ozet: dict[str, Any] = {
            "departman": departman,
            "departman_adi": Personel.ROL_ETIKETLERI.get(departman, departman),
            "personel_sayisi": len(personeller),
            "aktif_personel_sayisi": sum(1 for p in personeller if p.aktif),
            "bekleyen_gorev": sum(
                1 for g in gorevler if g.durum == DepartmanGorevi.DURUM_BEKLIYOR
            ),
            "devam_gorev": sum(
                1 for g in gorevler if g.durum == DepartmanGorevi.DURUM_DEVAM
            ),
            "tamamlanan_gorev": sum(
                1 for g in gorevler if g.durum == DepartmanGorevi.DURUM_TAMAMLANDI
            ),
            "ek_bilgi": "",
        }

        if departman == "muhasebe":
            odemeler = self._odeme_repo.tumunu_getir()
            rezervasyonlar = [
                r
                for r in self._rezervasyon_repo.tumunu_getir()
                if r.durum != Rezervasyon.DURUM_IPTAL
            ]
            toplam_tahsilat = round(sum(o.tutar for o in odemeler), 2)
            toplam_tutar = round(sum(r.toplam_tutar for r in rezervasyonlar), 2)
            kalan_alacak = round(max(0.0, toplam_tutar - toplam_tahsilat), 2)
            ozet["toplam_tahsilat"] = toplam_tahsilat
            ozet["kalan_alacak"] = kalan_alacak
            ozet["odeme_sayisi"] = len(odemeler)
            t1 = f"{toplam_tahsilat:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
            t2 = f"{kalan_alacak:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
            ozet["ek_bilgi"] = (
                f"Muhasebe Özeti — Toplam Tahsilat: ₺{t1} · Kalan Alacak: ₺{t2} ({len(odemeler)} ödeme kaydı)"
            )
        elif departman == "house_keeper":
            temizlik_odalar = self._oda_repo.filtrele(durum=Oda.DURUM_TEMIZLIKTE, sadece_aktif=True)
            if temizlik_odalar:
                ornek = ", ".join(o.oda_no for o in temizlik_odalar[:10])
                ek = " ..." if len(temizlik_odalar) > 10 else ""
                odalar_metin = f"{ornek}{ek}"
            else:
                odalar_metin = "Yok"
            ozet["ek_bilgi"] = f"Temizlik Bekleyen Odalar ({len(temizlik_odalar)}): {odalar_metin}"
        elif departman == "teknik_departman":
            bakim_odalar = self._oda_repo.filtrele(durum=Oda.DURUM_BAKIMDA, sadece_aktif=True)
            if bakim_odalar:
                ornek = ", ".join(o.oda_no for o in bakim_odalar[:10])
                ek = " ..." if len(bakim_odalar) > 10 else ""
                odalar_metin = f"{ornek}{ek}"
            else:
                odalar_metin = "Yok"
            ozet["ek_bilgi"] = f"Bakımdaki Odalar ({len(bakim_odalar)}): {odalar_metin}"

        return ozet
