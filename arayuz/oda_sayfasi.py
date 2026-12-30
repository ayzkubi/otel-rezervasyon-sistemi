from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from arayuz.ui_yukleyici import durum_renkleri, para_bicimle, rozet_hucresi, ui_yukle
from modeller.oda import Oda, OdaTipi
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.oda_servisi import OdaServisi


class OdaTipiDialogu(QDialog):
    def __init__(self, oda_servisi: OdaServisi, parent=None):
        super().__init__(parent)
        self._oda_servisi = oda_servisi
        self._secili_id: int | None = None
        self._tipler: list[OdaTipi] = []

        self.setWindowTitle("Oda Tipleri Yönetimi")
        self.resize(680, 440)

        duzen = QVBoxLayout(self)
        self.tablo = QTableWidget()
        self.tablo.setColumnCount(4)
        self.tablo.setHorizontalHeaderLabels(["Oda Tipi", "Kapasite", "Gecelik Taban Fiyat", "Açıklama"])
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tablo.itemSelectionChanged.connect(self._secildi)
        duzen.addWidget(self.tablo)

        satir = QHBoxLayout()
        self.ad_input = QLineEdit()
        self.ad_input.setPlaceholderText("Oda tipi adı *")
        self.kapasite_spin = QSpinBox()
        self.kapasite_spin.setRange(1, 12)
        self.kapasite_spin.setValue(2)
        self.fiyat_spin = QDoubleSpinBox()
        self.fiyat_spin.setRange(100.0, 500000.0)
        self.fiyat_spin.setDecimals(2)
        self.fiyat_spin.setPrefix("₺")
        self.fiyat_spin.setValue(2000.0)
        self.aciklama_input = QLineEdit()
        self.aciklama_input.setPlaceholderText("Açıklama")

        satir.addWidget(self.ad_input, 2)
        satir.addWidget(self.kapasite_spin)
        satir.addWidget(self.fiyat_spin)
        satir.addWidget(self.aciklama_input, 3)
        duzen.addLayout(satir)

        butonlar = QHBoxLayout()
        btn_ekle = QPushButton("Ekle")
        btn_ekle.setProperty("birincil", True)
        btn_guncelle = QPushButton("Güncelle")
        btn_sil = QPushButton("Sil")
        btn_sil.setProperty("tehlike", True)
        btn_temizle = QPushButton("Temizle")
        btn_kapat = QPushButton("Kapat")

        btn_ekle.clicked.connect(self._ekle)
        btn_guncelle.clicked.connect(self._guncelle)
        btn_sil.clicked.connect(self._sil)
        btn_temizle.clicked.connect(self._temizle)
        btn_kapat.clicked.connect(self.accept)

        butonlar.addWidget(btn_ekle)
        butonlar.addWidget(btn_guncelle)
        butonlar.addWidget(btn_sil)
        butonlar.addWidget(btn_temizle)
        butonlar.addStretch()
        butonlar.addWidget(btn_kapat)
        duzen.addLayout(butonlar)

        self._yukle()

    def _yukle(self) -> None:
        self._tipler = self._oda_servisi.oda_tiplerini_listele()
        self.tablo.setRowCount(len(self._tipler))
        for satir, tip in enumerate(self._tipler):
            ilk = QTableWidgetItem(tip.ad)
            ilk.setData(Qt.ItemDataRole.UserRole, tip.id)
            self.tablo.setItem(satir, 0, ilk)
            kap = QTableWidgetItem(f"{tip.kapasite} kişi")
            kap.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tablo.setItem(satir, 1, kap)
            self.tablo.setItem(satir, 2, QTableWidgetItem(para_bicimle(tip.gecelik_taban_fiyat)))
            self.tablo.setItem(satir, 3, QTableWidgetItem(tip.aciklama))

    def _secildi(self) -> None:
        satir = self.tablo.currentRow()
        if satir < 0 or satir >= len(self._tipler):
            return
        tip = self._tipler[satir]
        self._secili_id = tip.id
        self.ad_input.setText(tip.ad)
        self.kapasite_spin.setValue(tip.kapasite)
        self.fiyat_spin.setValue(tip.gecelik_taban_fiyat)
        self.aciklama_input.setText(tip.aciklama)

    def _temizle(self) -> None:
        self._secili_id = None
        self.ad_input.clear()
        self.kapasite_spin.setValue(2)
        self.fiyat_spin.setValue(2000.0)
        self.aciklama_input.clear()
        self.tablo.clearSelection()

    def _ekle(self) -> None:
        try:
            self._oda_servisi.oda_tipi_ekle(
                self.ad_input.text(),
                self.kapasite_spin.value(),
                self.fiyat_spin.value(),
                self.aciklama_input.text(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._yukle()
        self._temizle()

    def _guncelle(self) -> None:
        if self._secili_id is None:
            QMessageBox.information(self, "Bilgi", "Güncellemek için bir oda tipi seçin.")
            return
        try:
            self._oda_servisi.oda_tipi_guncelle(
                self._secili_id,
                self.ad_input.text(),
                self.kapasite_spin.value(),
                self.fiyat_spin.value(),
                self.aciklama_input.text(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._yukle()
        self._temizle()

    def _sil(self) -> None:
        if self._secili_id is None:
            QMessageBox.information(self, "Bilgi", "Silmek için bir oda tipi seçin.")
            return
        try:
            self._oda_servisi.oda_tipi_sil(self._secili_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._yukle()
        self._temizle()


class OdaSayfasi(QWidget):
    veri_degisti = pyqtSignal()

    def __init__(
        self,
        oda_servisi: OdaServisi,
        kimlik_servisi: KimlikServisi,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("oda_sayfasi.ui", self)
        self._oda_servisi = oda_servisi
        self._kimlik_servisi = kimlik_servisi
        self._secili_oda_id: int | None = None
        self._odalar: list[Oda] = []
        self._oda_tipleri: list[OdaTipi] = []

        self._tablo_hazirla()
        self.durum_filtre.addItems(["Tümü", *Oda.GECERLI_DURUMLAR])
        self.durum_combo.addItems(list(Oda.GECERLI_DURUMLAR))
        self.ozellik_filtre.addItems(
            ["Tüm Özellikler", "Deniz manzarası", "Balkon", "Klima", "Minibar", "Jakuzi"]
        )
        self.aktiflik_filtre.addItems(["Tümü", "Aktif", "Pasif"])
        self.oda_hata_etiket.setVisible(False)

        self.btn_oda_tipleri.clicked.connect(self.oda_tipleri_dialogu_ac)
        self.btn_filtrele.clicked.connect(self.verileri_yenile)
        self.arama_input.returnPressed.connect(self.verileri_yenile)
        self.oda_tipi_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.durum_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.kat_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.ozellik_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.aktiflik_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.btn_temizle.clicked.connect(self._filtreleri_temizle)
        self.oda_tablo.itemSelectionChanged.connect(self._oda_secildi)
        self.oda_tipi_combo.currentIndexChanged.connect(self._tip_bilgisi_guncelle)

        self.btn_ekle.clicked.connect(self._oda_ekle)
        self.btn_guncelle.clicked.connect(self._oda_guncelle)
        self.btn_sil.clicked.connect(self._oda_sil)
        self.btn_form_temizle.clicked.connect(self._formu_temizle)

    def _tablo_hazirla(self) -> None:
        self.oda_tablo.setColumnCount(8)
        self.oda_tablo.setHorizontalHeaderLabels(
            ["Oda", "Kat", "Oda Tipi", "Kap.", "Gecelik", "Durum", "Özellikler", "Aktif"]
        )
        self.oda_tablo.verticalHeader().setVisible(False)
        baslik = self.oda_tablo.horizontalHeader()
        baslik.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        baslik.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.oda_tablo.setColumnWidth(0, 52)
        self.oda_tablo.setColumnWidth(1, 46)
        self.oda_tablo.setColumnWidth(2, 96)
        self.oda_tablo.setColumnWidth(3, 52)
        self.oda_tablo.setColumnWidth(4, 88)
        self.oda_tablo.setColumnWidth(5, 88)
        self.oda_tablo.setColumnWidth(7, 58)

    def yetkileri_uygula(self) -> None:
        yonetici_mi = bool(
            self._kimlik_servisi.aktif_kullanici
            and self._kimlik_servisi.aktif_kullanici.yonetici_mi
        )
        self.btn_oda_tipleri.setVisible(yonetici_mi)
        self.oda_no_input.setEnabled(yonetici_mi)
        self.kat_spin.setEnabled(yonetici_mi)
        self.oda_tipi_combo.setEnabled(yonetici_mi)
        self.durum_combo.setEnabled(yonetici_mi)
        for chk in (
            self.chk_deniz,
            self.chk_balkon,
            self.chk_klima,
            self.chk_minibar,
            self.chk_jakuzi,
            self.chk_aktif,
        ):
            chk.setEnabled(yonetici_mi)
        self.btn_ekle.setEnabled(yonetici_mi)
        self.btn_guncelle.setEnabled(yonetici_mi)
        self.btn_sil.setEnabled(yonetici_mi)
        if yonetici_mi:
            self.lbl_k7_not.setText(
                "Aktif veya gelecek tarihli rezervasyonu olan oda silinemez; pasif yapılabilir."
            )
        else:
            self.lbl_k7_not.setText(
                "Oda bilgilerini ve oda fiyatlarını yalnızca otel yöneticisi değiştirebilir."
            )

    def oda_tipleri_dialogu_ac(self) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        if not (aktif and aktif.yonetici_mi):
            QMessageBox.warning(
                self,
                "Yetkisiz İşlem",
                "Oda tiplerini ve oda fiyatlarını yalnızca otel yöneticisi değiştirebilir.",
            )
            return
        dialog = OdaTipiDialogu(self._oda_servisi, self)
        dialog.exec()
        self.verileri_yenile()
        self.veri_degisti.emit()

    def verileri_yenile(self) -> None:
        self.yetkileri_uygula()
        ozet = self._oda_servisi.durum_ozeti_getir()
        self.lbl_toplam_d.setText(str(ozet["Toplam"]))
        self.lbl_bos_d.setText(str(ozet[Oda.DURUM_BOS]))
        self.lbl_dolu_d.setText(str(ozet[Oda.DURUM_DOLU]))
        self.lbl_temizlik_d.setText(str(ozet[Oda.DURUM_TEMIZLIKTE]))
        self.lbl_bakim_d.setText(str(ozet[Oda.DURUM_BAKIMDA]))

        self._oda_tipleri = self._oda_servisi.oda_tiplerini_listele()
        secili_filtre_tip = self.oda_tipi_filtre.currentData()
        secili_form_tip = self.oda_tipi_combo.currentData()

        self.oda_tipi_filtre.blockSignals(True)
        self.oda_tipi_filtre.clear()
        self.oda_tipi_filtre.addItem("Tüm Oda Tipleri", None)
        for tip in self._oda_tipleri:
            self.oda_tipi_filtre.addItem(tip.ad, tip.id)
        idx = self.oda_tipi_filtre.findData(secili_filtre_tip)
        self.oda_tipi_filtre.setCurrentIndex(idx if idx >= 0 else 0)
        self.oda_tipi_filtre.blockSignals(False)

        self.oda_tipi_combo.blockSignals(True)
        self.oda_tipi_combo.clear()
        for tip in self._oda_tipleri:
            self.oda_tipi_combo.addItem(tip.ad, tip.id)
        f_idx = self.oda_tipi_combo.findData(secili_form_tip)
        self.oda_tipi_combo.setCurrentIndex(f_idx if f_idx >= 0 else 0)
        self.oda_tipi_combo.blockSignals(False)
        self._tip_bilgisi_guncelle()

        secili_kat = self.kat_filtre.currentData()
        katlar = self._oda_servisi.katlari_getir()
        self.kat_filtre.blockSignals(True)
        self.kat_filtre.clear()
        self.kat_filtre.addItem("Tüm Katlar", None)
        for kat in katlar:
            self.kat_filtre.addItem(f"{kat}. Kat", kat)
        k_idx = self.kat_filtre.findData(secili_kat)
        self.kat_filtre.setCurrentIndex(k_idx if k_idx >= 0 else 0)
        self.kat_filtre.blockSignals(False)

        secili_ozellik = self.ozellik_filtre.currentText()
        if secili_ozellik == "Tüm Özellikler":
            secili_ozellik = ""
        self._odalar = self._oda_servisi.odalari_listele(
            arama=self.arama_input.text().strip(),
            oda_tipi_id=self.oda_tipi_filtre.currentData(),
            durum=self.durum_filtre.currentText(),
            kat=self.kat_filtre.currentData(),
            ozellik=secili_ozellik,
            aktiflik=self.aktiflik_filtre.currentText(),
        )
        self.lbl_sonuc_sayisi.setText(f"{len(self._odalar)} / {ozet['Toplam']} oda")
        self.oda_tablo.setRowCount(len(self._odalar))
        for satir, oda in enumerate(self._odalar):
            no_item = QTableWidgetItem(oda.oda_no)
            no_item.setData(Qt.ItemDataRole.UserRole, oda.id)
            self.oda_tablo.setItem(satir, 0, no_item)
            kat_item = QTableWidgetItem(str(oda.kat))
            kat_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.oda_tablo.setItem(satir, 1, kat_item)
            self.oda_tablo.setItem(satir, 2, QTableWidgetItem(oda.oda_tipi_adi))
            kap_item = QTableWidgetItem(str(oda.kapasite))
            kap_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.oda_tablo.setItem(satir, 3, kap_item)
            self.oda_tablo.setItem(satir, 4, QTableWidgetItem(para_bicimle(oda.gecelik_fiyat)))
            arka, yazi = durum_renkleri(oda.durum)
            self.oda_tablo.setItem(satir, 5, rozet_hucresi(oda.durum, arka, yazi))
            self.oda_tablo.setItem(satir, 6, QTableWidgetItem(oda.ozellikler))
            aktif_metin = "Aktif" if oda.aktif else "Pasif"
            a_arka, a_yazi = ("#DCFCE7", "#166534") if oda.aktif else ("#E2E8F0", "#475569")
            self.oda_tablo.setItem(satir, 7, rozet_hucresi(aktif_metin, a_arka, a_yazi))

    def _filtreleri_temizle(self) -> None:
        self.arama_input.clear()
        self.oda_tipi_filtre.blockSignals(True)
        self.durum_filtre.blockSignals(True)
        self.kat_filtre.blockSignals(True)
        self.ozellik_filtre.blockSignals(True)
        self.aktiflik_filtre.blockSignals(True)
        self.oda_tipi_filtre.setCurrentIndex(0)
        self.durum_filtre.setCurrentIndex(0)
        self.kat_filtre.setCurrentIndex(0)
        self.ozellik_filtre.setCurrentIndex(0)
        self.aktiflik_filtre.setCurrentIndex(0)
        self.oda_tipi_filtre.blockSignals(False)
        self.durum_filtre.blockSignals(False)
        self.kat_filtre.blockSignals(False)
        self.ozellik_filtre.blockSignals(False)
        self.aktiflik_filtre.blockSignals(False)
        self.verileri_yenile()

    def _tip_bilgisi_guncelle(self) -> None:
        tip_id = self.oda_tipi_combo.currentData()
        for tip in self._oda_tipleri:
            if tip.id == tip_id:
                self.kapasite_input.setText(str(tip.kapasite))
                self.gecelik_input.setText(para_bicimle(tip.gecelik_taban_fiyat))
                return
        self.kapasite_input.clear()
        self.gecelik_input.clear()

    def _secili_ozellikleri_oku(self) -> str:
        secilenler: list[str] = []
        harita = [
            (self.chk_deniz, "Deniz manzarası"),
            (self.chk_balkon, "Balkon"),
            (self.chk_klima, "Klima"),
            (self.chk_minibar, "Minibar"),
            (self.chk_jakuzi, "Jakuzi"),
        ]
        for chk, etiket in harita:
            if chk.isChecked():
                secilenler.append(etiket)
        return ", ".join(secilenler)

    def _ozellikleri_isaretle(self, ozellik_metni: str) -> None:
        parcalar = {p.strip().lower() for p in ozellik_metni.split(",") if p.strip()}
        self.chk_deniz.setChecked("deniz manzarası" in parcalar)
        self.chk_balkon.setChecked("balkon" in parcalar)
        self.chk_klima.setChecked("klima" in parcalar)
        self.chk_minibar.setChecked("minibar" in parcalar)
        self.chk_jakuzi.setChecked("jakuzi" in parcalar)

    def _oda_secildi(self) -> None:
        self.oda_hata_etiket.setVisible(False)
        satir = self.oda_tablo.currentRow()
        if satir < 0 or satir >= len(self._odalar):
            return
        oda = self._odalar[satir]
        self._secili_oda_id = oda.id
        self.oda_no_input.setText(oda.oda_no)
        self.kat_spin.setValue(oda.kat)
        tip_idx = self.oda_tipi_combo.findData(oda.oda_tipi_id)
        if tip_idx >= 0:
            self.oda_tipi_combo.setCurrentIndex(tip_idx)
        self.durum_combo.setCurrentText(oda.durum)
        self._ozellikleri_isaretle(oda.ozellikler)
        self.chk_aktif.setChecked(oda.aktif)
        self._tip_bilgisi_guncelle()

    def _formu_temizle(self) -> None:
        self.oda_hata_etiket.setVisible(False)
        self._secili_oda_id = None
        self.oda_no_input.clear()
        self.kat_spin.setValue(1)
        if self.oda_tipi_combo.count() > 0:
            self.oda_tipi_combo.setCurrentIndex(0)
        self.durum_combo.setCurrentText(Oda.DURUM_BOS)
        self._ozellikleri_isaretle("")
        self.chk_aktif.setChecked(True)
        self.oda_tablo.clearSelection()

    def _oda_ekle(self) -> None:
        self.oda_hata_etiket.setVisible(False)
        tip_id = self.oda_tipi_combo.currentData()
        if tip_id is None:
            self.oda_hata_etiket.setText("Önce bir oda tipi tanımlamalısınız.")
            self.oda_hata_etiket.setVisible(True)
            return
        try:
            self._oda_servisi.oda_ekle(
                oda_no=self.oda_no_input.text(),
                oda_tipi_id=int(tip_id),
                kat=self.kat_spin.value(),
                durum=self.durum_combo.currentText(),
                ozellikler=self._secili_ozellikleri_oku(),
                aktif=self.chk_aktif.isChecked(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.oda_hata_etiket.setText(str(hata))
            self.oda_hata_etiket.setVisible(True)
            return
        self._formu_temizle()
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _oda_guncelle(self) -> None:
        self.oda_hata_etiket.setVisible(False)
        if self._secili_oda_id is None:
            self.oda_hata_etiket.setText("Güncellemek için tablodan bir oda seçin.")
            self.oda_hata_etiket.setVisible(True)
            return
        tip_id = self.oda_tipi_combo.currentData()
        try:
            self._oda_servisi.oda_guncelle(
                oda_id=self._secili_oda_id,
                oda_no=self.oda_no_input.text(),
                oda_tipi_id=int(tip_id),
                kat=self.kat_spin.value(),
                durum=self.durum_combo.currentText(),
                ozellikler=self._secili_ozellikleri_oku(),
                aktif=self.chk_aktif.isChecked(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.oda_hata_etiket.setText(str(hata))
            self.oda_hata_etiket.setVisible(True)
            return
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _oda_sil(self) -> None:
        self.oda_hata_etiket.setVisible(False)
        if self._secili_oda_id is None:
            self.oda_hata_etiket.setText("Silmek için tablodan bir oda seçin.")
            self.oda_hata_etiket.setVisible(True)
            return
        onay = QMessageBox.question(
            self,
            "Oda Sil",
            "Seçili odayı silmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        try:
            self._oda_servisi.oda_sil(self._secili_oda_id)
        except IsKuraliHatasi as hata:
            if "pasif" in str(hata).lower():
                cevap = QMessageBox.question(
                    self,
                    "Silme Engellendi",
                    f"{hata}\n\nOdayı pasif duruma almak ister misiniz?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if cevap == QMessageBox.StandardButton.Yes:
                    self._oda_servisi.oda_pasif_yap(self._secili_oda_id)
                    self.verileri_yenile()
                    self.veri_degisti.emit()
                return
            self.oda_hata_etiket.setText(str(hata))
            self.oda_hata_etiket.setVisible(True)
            return
        except YetkiHatasi as hata:
            self.oda_hata_etiket.setText(str(hata))
            self.oda_hata_etiket.setVisible(True)
            return
        self._formu_temizle()
        self.verileri_yenile()
        self.veri_degisti.emit()
