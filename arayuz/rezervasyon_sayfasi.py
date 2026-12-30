from datetime import date, timedelta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QTableWidgetItem,
    QWidget,
)
from arayuz.odeme_dialogu import OdemeDialogu
from arayuz.rezervasyon_dialogu import RezervasyonDialogu
from arayuz.ui_yukleyici import (
    date_to_qdate,
    durum_renkleri,
    para_bicimle,
    qdate_to_date,
    rozet_hucresi,
    tarih_bicimle,
    ui_yukle,
)
from modeller.rezervasyon import Rezervasyon
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.musteri_servisi import MusteriServisi
from servisler.oda_servisi import OdaServisi
from servisler.pdf_cikti_olusturucu import PdfCiktiOlusturucu
from servisler.rezervasyon_servisi import RezervasyonServisi


class RezervasyonSayfasi(QWidget):
    veri_degisti = pyqtSignal()

    def __init__(
        self,
        rezervasyon_servisi: RezervasyonServisi,
        oda_servisi: OdaServisi,
        musteri_servisi: MusteriServisi,
        kimlik_servisi: KimlikServisi,
        pdf_olusturucu: PdfCiktiOlusturucu,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("rezervasyon_sayfasi.ui", self)
        self._rezervasyon_servisi = rezervasyon_servisi
        self._oda_servisi = oda_servisi
        self._musteri_servisi = musteri_servisi
        self._kimlik_servisi = kimlik_servisi
        self._pdf_olusturucu = pdf_olusturucu
        self._rezervasyonlar: list[Rezervasyon] = []

        self._tablo_hazirla()
        self.durum_filtre.addItems(["Tümü", *Rezervasyon.GECERLI_DURUMLAR])
        bugun = date.today()
        self.baslangic_tarih.setDate(date_to_qdate(bugun - timedelta(days=14)))
        self.bitis_tarih.setDate(date_to_qdate(bugun + timedelta(days=14)))
        self.tarih_filtre_aktif.setChecked(True)
        self.baslangic_tarih.setEnabled(True)
        self.bitis_tarih.setEnabled(True)

        self.tarih_filtre_aktif.toggled.connect(self.baslangic_tarih.setEnabled)
        self.tarih_filtre_aktif.toggled.connect(self.bitis_tarih.setEnabled)

        self.btn_yeni_rezervasyon.clicked.connect(self.yeni_rezervasyon_ac)
        self.btn_filtrele.clicked.connect(self.verileri_yenile)
        self.arama_input.returnPressed.connect(self.verileri_yenile)
        self.btn_temizle.clicked.connect(self._filtreleri_temizle)
        self.rezervasyon_tablo.itemSelectionChanged.connect(self._secim_degisti)
        self.rezervasyon_tablo.cellDoubleClicked.connect(lambda _r, _c: self._duzenle())

        self.btn_duzenle.clicked.connect(self._duzenle)
        self.btn_onayla.clicked.connect(self._onayla)
        self.btn_check_in.clicked.connect(self._check_in)
        self.btn_check_out.clicked.connect(self._check_out)
        self.btn_odeme.clicked.connect(self._odeme_kaydet)
        self.btn_iptal.clicked.connect(self._iptal_et)
        self.btn_pdf.clicked.connect(self._pdf_olustur)

    def _tablo_hazirla(self) -> None:
        self.rezervasyon_tablo.setColumnCount(10)
        self.rezervasyon_tablo.setHorizontalHeaderLabels(
            [
                "Rez. No",
                "Misafir",
                "Oda",
                "Giriş",
                "Çıkış",
                "Gece",
                "Kişi",
                "Toplam",
                "Ödeme",
                "Durum",
            ]
        )
        self.rezervasyon_tablo.verticalHeader().setVisible(False)
        self.rezervasyon_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for sutun in (0, 3, 4, 5, 6, 7, 8, 9):
            self.rezervasyon_tablo.horizontalHeader().setSectionResizeMode(
                sutun, QHeaderView.ResizeMode.ResizeToContents
            )

    def verileri_yenile(self) -> None:
        secili_tip = self.oda_tipi_filtre.currentData()
        tipler = self._oda_servisi.oda_tiplerini_listele()
        self.oda_tipi_filtre.blockSignals(True)
        self.oda_tipi_filtre.clear()
        self.oda_tipi_filtre.addItem("Tüm Oda Tipleri", None)
        for tip in tipler:
            self.oda_tipi_filtre.addItem(tip.ad, tip.id)
        idx = self.oda_tipi_filtre.findData(secili_tip)
        self.oda_tipi_filtre.setCurrentIndex(idx if idx >= 0 else 0)
        self.oda_tipi_filtre.blockSignals(False)

        bas = qdate_to_date(self.baslangic_tarih.date()) if self.tarih_filtre_aktif.isChecked() else None
        bit = qdate_to_date(self.bitis_tarih.date()) if self.tarih_filtre_aktif.isChecked() else None

        self._rezervasyonlar = self._rezervasyon_servisi.rezervasyonlari_listele(
            arama=self.arama_input.text().strip(),
            durum=self.durum_filtre.currentText(),
            oda_tipi_id=self.oda_tipi_filtre.currentData(),
            baslangic_tarihi=bas,
            bitis_tarihi=bit,
        )

        self.rezervasyon_tablo.setRowCount(len(self._rezervasyonlar))
        for satir, r in enumerate(self._rezervasyonlar):
            no_item = QTableWidgetItem(r.rezervasyon_no)
            no_item.setData(Qt.ItemDataRole.UserRole, r.id)
            self.rezervasyon_tablo.setItem(satir, 0, no_item)
            self.rezervasyon_tablo.setItem(satir, 1, QTableWidgetItem(r.musteri_ad_soyad))
            self.rezervasyon_tablo.setItem(satir, 2, QTableWidgetItem(f"{r.oda_no} ({r.oda_tipi_adi})"))
            self.rezervasyon_tablo.setItem(satir, 3, QTableWidgetItem(tarih_bicimle(r.giris_tarihi)))
            self.rezervasyon_tablo.setItem(satir, 4, QTableWidgetItem(tarih_bicimle(r.cikis_tarihi)))

            gece_item = QTableWidgetItem(str(r.gece_sayisi))
            gece_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.rezervasyon_tablo.setItem(satir, 5, gece_item)

            kisi_item = QTableWidgetItem(str(r.toplam_kisi))
            kisi_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.rezervasyon_tablo.setItem(satir, 6, kisi_item)

            tutar_item = QTableWidgetItem(para_bicimle(r.toplam_tutar))
            tutar_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.rezervasyon_tablo.setItem(satir, 7, tutar_item)

            if r.durum == Rezervasyon.DURUM_IPTAL:
                odeme_item = QTableWidgetItem("—")
                odeme_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.rezervasyon_tablo.setItem(satir, 8, odeme_item)
            else:
                o_arka, o_yazi = durum_renkleri(r.odeme_durumu)
                self.rezervasyon_tablo.setItem(satir, 8, rozet_hucresi(r.odeme_durumu, o_arka, o_yazi))

            d_arka, d_yazi = durum_renkleri(r.durum)
            self.rezervasyon_tablo.setItem(satir, 9, rozet_hucresi(r.durum, d_arka, d_yazi))

        self._secim_degisti()

    def _filtreleri_temizle(self) -> None:
        self.arama_input.clear()
        self.durum_filtre.setCurrentIndex(0)
        self.oda_tipi_filtre.setCurrentIndex(0)
        self.tarih_filtre_aktif.setChecked(False)
        self.verileri_yenile()

    def _secili_rezervasyon(self) -> Rezervasyon | None:
        satir = self.rezervasyon_tablo.currentRow()
        if satir < 0 or satir >= len(self._rezervasyonlar):
            return None
        return self._rezervasyonlar[satir]

    def _secim_degisti(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            self.secili_bilgi_etiket.setText(
                "Durum akışı: Beklemede → Onaylandı → Konaklıyor → Tamamlandı (veya İptal). Çakışan tarihli rezervasyonlar kaydedilemez."
            )
            return
        self.secili_bilgi_etiket.setText(
            f"Seçili satır: {r.rezervasyon_no} · {r.musteri_ad_soyad} · Oda {r.oda_no} · "
            f"Ödenen: {para_bicimle(r.odenen_tutar)} · Kalan: {para_bicimle(r.kalan_tutar)}"
        )

    def yeni_rezervasyon_ac(
        self, varsayilan_oda_id: int | None = None, varsayilan_giris: date | None = None
    ) -> None:
        dialog = RezervasyonDialogu(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            varsayilan_oda_id=varsayilan_oda_id,
            varsayilan_giris=varsayilan_giris,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.verileri_yenile()
            self.veri_degisti.emit()

    def _duzenle(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "Lütfen düzenlemek için bir rezervasyon seçin.")
            return
        if r.durum in (Rezervasyon.DURUM_TAMAMLANDI, Rezervasyon.DURUM_IPTAL):
            QMessageBox.warning(self, "Uyarı", "Tamamlanmış veya iptal edilmiş rezervasyon düzenlenemez.")
            return
        dialog = RezervasyonDialogu(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            rezervasyon_id=r.id,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.verileri_yenile()
            self.veri_degisti.emit()

    def _onayla(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "Lütfen onaylamak için bir rezervasyon seçin.")
            return
        try:
            self._rezervasyon_servisi.rezervasyon_onayla(r.id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _check_in(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "Check-in için bir rezervasyon seçin.")
            return
        try:
            self._rezervasyon_servisi.check_in_yap(r.id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Check-in Engellendi", str(hata))
            return
        QMessageBox.information(
            self,
            "Check-in Tamamlandı",
            f"{r.rezervasyon_no} numaralı rezervasyon için check-in yapıldı. Oda {r.oda_no} 'Dolu' durumuna geçti.",
        )
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _check_out(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "Check-out için bir rezervasyon seçin.")
            return
        if r.kalan_tutar > 0:
            cevap = QMessageBox.question(
                self,
                "Eksik Ödeme Uyarısı",
                f"Bu rezervasyonun {para_bicimle(r.kalan_tutar)} kalan ödemesi bulunmaktadır.\n"
                "Yine de check-out işlemini tamamlamak istiyor musunuz?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if cevap != QMessageBox.StandardButton.Yes:
                return
        try:
            self._rezervasyon_servisi.check_out_yap(r.id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Check-out Engellendi", str(hata))
            return
        QMessageBox.information(
            self,
            "Check-out Tamamlandı",
            f"{r.rezervasyon_no} için check-out yapıldı. Oda {r.oda_no} otomatik olarak 'Temizlikte' durumuna geçti.",
        )
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _odeme_kaydet(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "Ödeme kaydı için bir rezervasyon seçin.")
            return
        if r.durum == Rezervasyon.DURUM_IPTAL:
            QMessageBox.warning(self, "Uyarı", "İptal edilmiş rezervasyona ödeme eklenemez.")
            return
        dialog = OdemeDialogu(
            rezervasyon_id=r.id,
            rezervasyon_servisi=self._rezervasyon_servisi,
            kimlik_servisi=self._kimlik_servisi,
            parent=self,
        )
        dialog.exec()
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _iptal_et(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "İptal etmek için bir rezervasyon seçin.")
            return
        onay = QMessageBox.question(
            self,
            "Rezervasyon İptali",
            f"{r.rezervasyon_no} numaralı rezervasyonu iptal etmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        try:
            self._rezervasyon_servisi.rezervasyon_iptal_et(r.id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _pdf_olustur(self) -> None:
        r = self._secili_rezervasyon()
        if r is None:
            QMessageBox.information(self, "Bilgi", "PDF belgesi oluşturmak için bir rezervasyon seçin.")
            return
        dosya_yolu, _ = QFileDialog.getSaveFileName(
            self,
            "Rezervasyon Belgesi Kaydet",
            f"Rezervasyon_{r.rezervasyon_no}.pdf",
            "PDF Dosyaları (*.pdf)",
        )
        if not dosya_yolu:
            return
        try:
            musteri = self._musteri_servisi.musteri_getir(r.musteri_id)
            oda = self._oda_servisi.oda_getir(r.oda_id)
            hizmetler = self._rezervasyon_servisi.rezervasyon_hizmetleri_getir(r.id)
            odemeler = self._rezervasyon_servisi.rezervasyon_odemeleri_getir(r.id)
            self._pdf_olusturucu.rezervasyon_belgesi_olustur(
                dosya_yolu=dosya_yolu,
                rezervasyon=r,
                musteri=musteri,
                oda=oda,
                hizmetler=hizmetler,
                odemeler=odemeler,
            )
        except Exception as hata:
            QMessageBox.warning(self, "PDF Hatası", f"PDF oluşturulurken hata oluştu: {hata}")
            return
        QMessageBox.information(
            self,
            "PDF Oluşturuldu",
            f"Rezervasyon belgesi başarıyla kaydedildi:\n{dosya_yolu}",
        )
