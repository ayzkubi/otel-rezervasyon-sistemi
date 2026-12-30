from datetime import datetime
from PyQt6.QtCore import QSize, QTimer, pyqtSignal
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QPushButton
from arayuz.ana_panel_sayfasi import AnaPanelSayfasi
from arayuz.ayarlar_dialogu import AyarlarDialogu
from arayuz.calisan_sayfasi import CalisanSayfasi
from arayuz.ikonlar import kullanici_avatar_pixmap, marka_logo_pixmap, simge_olustur
from arayuz.musteri_sayfasi import MusteriSayfasi
from arayuz.oda_sayfasi import OdaSayfasi
from arayuz.rapor_sayfasi import RaporSayfasi
from arayuz.rezervasyon_sayfasi import RezervasyonSayfasi
from arayuz.takvim_widget import DolulukTakvimiSayfasi
from arayuz.ui_yukleyici import ui_yukle
from servisler.calisan_servisi import CalisanServisi
from servisler.kimlik_servisi import KimlikServisi
from servisler.musteri_servisi import MusteriServisi
from servisler.oda_servisi import OdaServisi
from servisler.pdf_cikti_olusturucu import PdfCiktiOlusturucu
from servisler.rapor_servisi import RaporServisi
from servisler.rezervasyon_servisi import RezervasyonServisi


class AnaPencere(QMainWindow):
    cikis_istendi = pyqtSignal()

    def __init__(
        self,
        kimlik_servisi: KimlikServisi,
        musteri_servisi: MusteriServisi,
        oda_servisi: OdaServisi,
        rezervasyon_servisi: RezervasyonServisi,
        rapor_servisi: RaporServisi,
        pdf_olusturucu: PdfCiktiOlusturucu,
        calisan_servisi: CalisanServisi,
        veritabani_adi: str = "otel.db",
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("ana_pencere.ui", self)
        self._kimlik_servisi = kimlik_servisi
        self._musteri_servisi = musteri_servisi
        self._oda_servisi = oda_servisi
        self._rezervasyon_servisi = rezervasyon_servisi
        self._rapor_servisi = rapor_servisi
        self._pdf_olusturucu = pdf_olusturucu
        self._calisan_servisi = calisan_servisi
        self._veritabani_adi = veritabani_adi

        self.marka_logo_ikon.setPixmap(marka_logo_pixmap(116, 96))
        self._sayfalari_olustur()
        self._navigasyonu_bagla()
        self._menuleri_bagla()
        self._kullanici_bilgilerini_uygula()

        self._saat_zamanlayici = QTimer(self)
        self._saat_zamanlayici.timeout.connect(self._durum_cubugunu_guncelle)
        self._saat_zamanlayici.start(30000)
        self._durum_cubugunu_guncelle()

        aktif = self._kimlik_servisi.aktif_kullanici
        if aktif and aktif.departman_personeli_mi:
            self._sayfaya_git(5)
        else:
            self._sayfaya_git(0)

    def _sayfalari_olustur(self) -> None:
        self.ana_panel_sayfasi = AnaPanelSayfasi(
            rapor_servisi=self._rapor_servisi,
            kimlik_servisi=self._kimlik_servisi,
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
        )
        self.rezervasyon_sayfasi = RezervasyonSayfasi(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            kimlik_servisi=self._kimlik_servisi,
            pdf_olusturucu=self._pdf_olusturucu,
        )
        self.takvim_sayfasi = DolulukTakvimiSayfasi(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            kimlik_servisi=self._kimlik_servisi,
        )
        self.oda_sayfasi = OdaSayfasi(
            oda_servisi=self._oda_servisi,
            kimlik_servisi=self._kimlik_servisi,
        )
        self.musteri_sayfasi = MusteriSayfasi(
            musteri_servisi=self._musteri_servisi,
            kimlik_servisi=self._kimlik_servisi,
        )
        self.calisan_sayfasi = CalisanSayfasi(
            calisan_servisi=self._calisan_servisi,
            kimlik_servisi=self._kimlik_servisi,
        )
        self.rapor_sayfasi = RaporSayfasi(
            rapor_servisi=self._rapor_servisi,
            oda_servisi=self._oda_servisi,
            pdf_olusturucu=self._pdf_olusturucu,
        )

        for sayfa in (
            self.ana_panel_sayfasi,
            self.rezervasyon_sayfasi,
            self.takvim_sayfasi,
            self.oda_sayfasi,
            self.musteri_sayfasi,
            self.calisan_sayfasi,
            self.rapor_sayfasi,
        ):
            self.sayfa_yigini.addWidget(sayfa)

        self.ana_panel_sayfasi.raporlara_git_istegi.connect(lambda: self._sayfaya_git(6))
        self.ana_panel_sayfasi.rezervasyonlara_git_istegi.connect(lambda: self._sayfaya_git(1))
        self.ana_panel_sayfasi.veri_degisti.connect(self._aktif_sayfayi_yenile)
        self.rezervasyon_sayfasi.veri_degisti.connect(self._aktif_sayfayi_yenile)
        self.takvim_sayfasi.veri_degisti.connect(self._aktif_sayfayi_yenile)
        self.oda_sayfasi.veri_degisti.connect(self._aktif_sayfayi_yenile)
        self.musteri_sayfasi.veri_degisti.connect(self._aktif_sayfayi_yenile)
        self.calisan_sayfasi.veri_degisti.connect(self._aktif_sayfayi_yenile)

    def _navigasyonu_bagla(self) -> None:
        self._nav_butonlari: list[QPushButton] = [
            self.btn_ana_panel,
            self.btn_rezervasyonlar,
            self.btn_takvim,
            self.btn_odalar,
            self.btn_musteriler,
            self.btn_calisanlar,
            self.btn_raporlar,
        ]
        self._nav_ikon_adlari = [
            "ana_panel",
            "rezervasyon",
            "takvim",
            "oda",
            "musteri",
            "calisan",
            "rapor",
        ]
        for indeks, buton in enumerate(self._nav_butonlari):
            buton.setIconSize(QSize(18, 18))
            buton.clicked.connect(lambda _c=False, i=indeks: self._sayfaya_git(i))

        self.btn_ayarlar.setIconSize(QSize(18, 18))
        self.btn_ayarlar.setIcon(simge_olustur("ayarlar", "#2B3B33"))
        self.btn_ayarlar.clicked.connect(lambda: self._ayarlari_ac(0))

        self.btn_cikis_yap.setIconSize(QSize(16, 16))
        self.btn_cikis_yap.setIcon(simge_olustur("cikis", "#24332C"))
        self.btn_cikis_yap.clicked.connect(self._oturumu_kapat)

    def _menuleri_bagla(self) -> None:
        self.aksiyon_sifre_degistir.triggered.connect(lambda: self._ayarlari_ac(0))
        self.aksiyon_cikis_yap.triggered.connect(self._oturumu_kapat)
        self.aksiyon_uygulamadan_cik.triggered.connect(self.close)

        self.aksiyon_oda_tipleri.triggered.connect(self._oda_tiplerini_ac)
        self.aksiyon_sezon_ayarlari.triggered.connect(lambda: self._ayarlari_ac(1))
        self.aksiyon_ek_hizmetler.triggered.connect(lambda: self._ayarlari_ac(2))
        self.aksiyon_personel_yonetimi.triggered.connect(lambda: self._ayarlari_ac(3))

        self.aksiyon_yeni_rezervasyon.triggered.connect(self._hizli_yeni_rezervasyon)
        self.aksiyon_rezervasyon_listesi.triggered.connect(lambda: self._sayfaya_git(1))
        self.aksiyon_doluluk_takvimi.triggered.connect(lambda: self._sayfaya_git(2))

        self.aksiyon_raporlar_ekrani.triggered.connect(lambda: self._sayfaya_git(6))
        self.aksiyon_rapor_pdf.triggered.connect(self._menuden_rapor_pdf)
        self.aksiyon_rapor_csv.triggered.connect(self._menuden_rapor_csv)

        self.aksiyon_hakkinda.triggered.connect(self._hakkinda_goster)

    def _kullanici_bilgilerini_uygula(self) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        yonetici_mi = bool(aktif and aktif.yonetici_mi)
        on_buro_mu = bool(aktif and aktif.on_buro_mu)
        departman_mi = bool(aktif and aktif.departman_personeli_mi)

        if aktif:
            self.kullanici_ad_etiket.setText(aktif.ad_soyad)
            self.kullanici_rol_etiket.setText(aktif.rol_etiketi)
            self.kullanici_avatar_ikon.setPixmap(kullanici_avatar_pixmap(aktif.ad_soyad, 36))

        self.btn_ana_panel.setVisible(on_buro_mu)
        self.btn_rezervasyonlar.setVisible(on_buro_mu)
        self.btn_takvim.setVisible(on_buro_mu)
        self.btn_odalar.setVisible(on_buro_mu)
        self.btn_musteriler.setVisible(on_buro_mu)
        self.btn_calisanlar.setVisible(yonetici_mi or departman_mi)
        self.btn_raporlar.setVisible(yonetici_mi)

        if departman_mi and aktif:
            self.btn_calisanlar.setText(f" {aktif.rol_etiketi}")
        else:
            self.btn_calisanlar.setText(" Çalışanlar")

        self.menu_duzenle.menuAction().setVisible(yonetici_mi)
        self.menu_rezervasyon.menuAction().setVisible(on_buro_mu)
        self.menu_raporlar.menuAction().setVisible(yonetici_mi)
        self.aksiyon_oda_tipleri.setEnabled(yonetici_mi)
        self.aksiyon_sezon_ayarlari.setEnabled(yonetici_mi)
        self.aksiyon_ek_hizmetler.setEnabled(yonetici_mi)
        self.aksiyon_personel_yonetimi.setEnabled(yonetici_mi)

    def _durum_cubugunu_guncelle(self) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        kimlik_metni = (aktif.eposta or aktif.kullanici_adi) if aktif else "-"
        simdi = datetime.now().strftime("%d.%m.%Y")
        self.statusbar.showMessage(
            f"Kullanıcı: {kimlik_metni}   •   {simdi}   •   Veritabanı: {self._veritabani_adi} (SQLite)"
        )

    def _sayfaya_git(self, indeks: int) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        if aktif is None:
            return
        if indeks in (0, 1, 2, 3, 4) and not aktif.on_buro_mu:
            QMessageBox.warning(
                self,
                "Yetkisiz Erişim",
                "Bu bölüme erişim yetkiniz bulunmamaktadır.",
            )
            return
        if indeks == 5 and not (aktif.yonetici_mi or aktif.departman_personeli_mi):
            QMessageBox.warning(
                self,
                "Yetkisiz Erişim",
                "Çalışanlar bölümüne erişim yetkiniz bulunmamaktadır.",
            )
            return
        if indeks == 6 and not aktif.yonetici_mi:
            QMessageBox.warning(
                self,
                "Yetkisiz Erişim",
                "Raporlar ve İstatistikler modülü yalnızca otel yöneticileri içindir.",
            )
            return

        self.sayfa_yigini.setCurrentIndex(indeks)
        basliklar = [
            "Ana Panel",
            "Rezervasyonlar",
            "Doluluk Takvimi",
            "Oda Yönetimi",
            "Müşteri Yönetimi",
            f"Çalışanlar ({aktif.rol_etiketi})" if aktif.departman_personeli_mi else "Çalışanlar",
            "Raporlar ve İstatistikler",
        ]
        self.setWindowTitle(f"Otel Rezervasyon Yönetim Sistemi — {basliklar[indeks]}")

        for i, buton in enumerate(self._nav_butonlari):
            aktif_mi = i == indeks
            buton.setProperty("aktif", aktif_mi)
            buton.setIcon(
                simge_olustur(
                    self._nav_ikon_adlari[i],
                    "#1B4735" if aktif_mi else "#2B3B33",
                )
            )
            buton.style().unpolish(buton)
            buton.style().polish(buton)

        self._aktif_sayfayi_yenile()

    def _aktif_sayfayi_yenile(self) -> None:
        sayfa = self.sayfa_yigini.currentWidget()
        if hasattr(sayfa, "verileri_yenile"):
            sayfa.verileri_yenile()

    def _ayarlari_ac(self, sekme_indeksi: int = 0) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        if sekme_indeksi > 0 and not (aktif and aktif.yonetici_mi):
            QMessageBox.warning(
                self,
                "Yetkisiz Erişim",
                "Bu ayar bölümü yalnızca otel yöneticileri içindir.",
            )
            return
        dialog = AyarlarDialogu(
            kimlik_servisi=self._kimlik_servisi,
            rezervasyon_servisi=self._rezervasyon_servisi,
            baslangic_sekme=sekme_indeksi,
            parent=self,
        )
        dialog.exec()
        self._kullanici_bilgilerini_uygula()
        self._aktif_sayfayi_yenile()

    def _oda_tiplerini_ac(self) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        if not (aktif and aktif.yonetici_mi):
            QMessageBox.warning(
                self,
                "Yetkisiz Erişim",
                "Oda tiplerini ve oda fiyatlarını yalnızca otel yöneticisi değiştirebilir.",
            )
            return
        self._sayfaya_git(3)
        self.oda_sayfasi.oda_tipleri_dialogu_ac()

    def _hizli_yeni_rezervasyon(self) -> None:
        self._sayfaya_git(1)
        self.rezervasyon_sayfasi.yeni_rezervasyon_ac()

    def _menuden_rapor_pdf(self) -> None:
        self._sayfaya_git(6)
        self.rapor_sayfasi.pdf_disa_aktar()

    def _menuden_rapor_csv(self) -> None:
        self._sayfaya_git(6)
        self.rapor_sayfasi.csv_disa_aktar()

    def _oturumu_kapat(self) -> None:
        onay = QMessageBox.question(
            self,
            "Çıkış Yap",
            "Oturumu kapatıp giriş ekranına dönmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        self._kimlik_servisi.cikis_yap()
        self.cikis_istendi.emit()
        self.close()

    def _hakkinda_goster(self) -> None:
        kutu = QMessageBox(self)
        kutu.setWindowTitle("Hakkında")
        kutu.setIconPixmap(marka_logo_pixmap(96, 80))
        kutu.setText(
            "Otel Rezervasyon Yönetim Sistemi\n"
            "Sürüm 1.0\n\n"
            "Kurumsal Ön Büro, Rezervasyon, Departman ve Raporlama Yönetimi\n"
            "© 2026"
        )
        kutu.exec()
