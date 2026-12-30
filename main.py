from pathlib import Path
import sys
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QDialog
from arayuz.ana_pencere import AnaPencere
from arayuz.giris_penceresi import GirisPenceresi
from arayuz.ui_yukleyici import qss_yukle
from repository.ayar_repository import EkHizmetRepository, SezonRepository
from repository.calisan_repository import DepartmanGorevRepository
from repository.kullanici_repository import KullaniciRepository
from repository.musteri_repository import MusteriRepository
from repository.oda_repository import OdaRepository, OdaTipiRepository
from repository.odeme_repository import OdemeRepository
from repository.rezervasyon_repository import RezervasyonRepository
from servisler.calisan_servisi import CalisanServisi
from servisler.kimlik_servisi import KimlikServisi
from servisler.musteri_servisi import MusteriServisi
from servisler.oda_servisi import OdaServisi
from servisler.pdf_cikti_olusturucu import PdfCiktiOlusturucu
from servisler.rapor_servisi import RaporServisi
from servisler.rezervasyon_servisi import RezervasyonServisi
from veritabani.ornek_veri import (
    departman_ornek_verilerini_tamamla,
    dort_yuz_oda_verisini_tamamla,
    ornek_verileri_yukle,
    tarihsel_gecmis_verisini_tamamla,
)
from veritabani.veritabani_yoneticisi import VeritabaniYoneticisi


def servisleri_hazirla(veritabani_yolu: Path) -> tuple[VeritabaniYoneticisi, dict]:
    vt = VeritabaniYoneticisi(veritabani_yolu)
    vt.tablolari_olustur()
    ornek_verileri_yukle(vt)
    dort_yuz_oda_verisini_tamamla(vt)
    tarihsel_gecmis_verisini_tamamla(vt)
    departman_ornek_verilerini_tamamla(vt)

    kullanici_repo = KullaniciRepository(vt)
    musteri_repo = MusteriRepository(vt)
    oda_tipi_repo = OdaTipiRepository(vt)
    oda_repo = OdaRepository(vt)
    rezervasyon_repo = RezervasyonRepository(vt)
    odeme_repo = OdemeRepository(vt)
    ek_hizmet_repo = EkHizmetRepository(vt)
    sezon_repo = SezonRepository(vt)
    gorev_repo = DepartmanGorevRepository(vt)

    kimlik_servisi = KimlikServisi(kullanici_repo)
    musteri_servisi = MusteriServisi(musteri_repo, rezervasyon_repo, kimlik_servisi)
    oda_servisi = OdaServisi(oda_repo, oda_tipi_repo, kimlik_servisi)
    rezervasyon_servisi = RezervasyonServisi(
        rezervasyon_repo=rezervasyon_repo,
        oda_repo=oda_repo,
        musteri_repo=musteri_repo,
        odeme_repo=odeme_repo,
        ek_hizmet_repo=ek_hizmet_repo,
        sezon_repo=sezon_repo,
        kimlik_servisi=kimlik_servisi,
    )
    rapor_servisi = RaporServisi(rezervasyon_repo, oda_repo, kimlik_servisi)
    calisan_servisi = CalisanServisi(
        kullanici_repo=kullanici_repo,
        gorev_repo=gorev_repo,
        oda_repo=oda_repo,
        odeme_repo=odeme_repo,
        rezervasyon_repo=rezervasyon_repo,
        kimlik_servisi=kimlik_servisi,
    )
    pdf_olusturucu = PdfCiktiOlusturucu()

    servisler = {
        "kimlik": kimlik_servisi,
        "musteri": musteri_servisi,
        "oda": oda_servisi,
        "rezervasyon": rezervasyon_servisi,
        "rapor": rapor_servisi,
        "calisan": calisan_servisi,
        "pdf": pdf_olusturucu,
    }
    return vt, servisler


def main() -> int:
    uygulama = QApplication(sys.argv)
    uygulama.setApplicationName("Otel Rezervasyon Yönetim Sistemi")
    ikon_yolu = Path(__file__).resolve().parent / "tasarim" / "hotel_rys_logo.ico"
    if ikon_yolu.exists():
        uygulama.setWindowIcon(QIcon(str(ikon_yolu)))
    uygulama.setStyleSheet(qss_yukle())

    veritabani_yolu = Path(__file__).resolve().parent / "otel.db"
    vt, servisler = servisleri_hazirla(veritabani_yolu)

    try:
        while True:
            giris_penceresi = GirisPenceresi(servisler["kimlik"])
            if giris_penceresi.exec() != QDialog.DialogCode.Accepted:
                break

            tekrar_giris = {"deger": False}

            def cikis_isleyici() -> None:
                tekrar_giris["deger"] = True

            ana_pencere = AnaPencere(
                kimlik_servisi=servisler["kimlik"],
                musteri_servisi=servisler["musteri"],
                oda_servisi=servisler["oda"],
                rezervasyon_servisi=servisler["rezervasyon"],
                rapor_servisi=servisler["rapor"],
                pdf_olusturucu=servisler["pdf"],
                calisan_servisi=servisler["calisan"],
                veritabani_adi=veritabani_yolu.name,
            )
            ana_pencere.cikis_istendi.connect(cikis_isleyici)
            ana_pencere.show()
            uygulama.exec()

            if not tekrar_giris["deger"]:
                break
    finally:
        vt.kapat()

    return 0


if __name__ == "__main__":
    sys.exit(main())
