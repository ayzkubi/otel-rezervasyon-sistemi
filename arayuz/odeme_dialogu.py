from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from arayuz.ui_yukleyici import para_bicimle
from modeller.rezervasyon import Odeme
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.rezervasyon_servisi import RezervasyonServisi


class OdemeDialogu(QDialog):
    def __init__(
        self,
        rezervasyon_id: int,
        rezervasyon_servisi: RezervasyonServisi,
        kimlik_servisi: KimlikServisi,
        parent=None,
    ):
        super().__init__(parent)
        self._rezervasyon_id = rezervasyon_id
        self._rezervasyon_servisi = rezervasyon_servisi
        self._kimlik_servisi = kimlik_servisi
        self.setWindowTitle("Ödeme Kaydı ve Geçmişi")
        self.resize(620, 480)
        self._arayuzu_olustur()
        self._verileri_yukle()

    def _arayuzu_olustur(self) -> None:
        duzen = QVBoxLayout(self)
        duzen.setSpacing(12)

        self.lbl_baslik = QLabel("Ödeme İşlemleri")
        self.lbl_baslik.setProperty("sayfaBaslik", True)
        duzen.addWidget(self.lbl_baslik)

        ozet_kart = QFrame()
        ozet_kart.setProperty("kart", True)
        ozet_duzen = QHBoxLayout(ozet_kart)
        self.lbl_toplam = QLabel("Toplam: ₺0,00")
        self.lbl_odenen = QLabel("Ödenen: ₺0,00")
        self.lbl_kalan = QLabel("Kalan: ₺0,00")
        self.lbl_durum = QLabel("Durum: Bekliyor")
        for lbl in (self.lbl_toplam, self.lbl_odenen, self.lbl_kalan, self.lbl_durum):
            lbl.setProperty("bolumBaslik", True)
            ozet_duzen.addWidget(lbl)
        duzen.addWidget(ozet_kart)

        self.tablo = QTableWidget()
        self.tablo.setColumnCount(5)
        self.tablo.setHorizontalHeaderLabels(["Tarih", "Tutar", "Ödeme Türü", "Kaydeden", "Açıklama"])
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        duzen.addWidget(self.tablo)

        form_kart = QFrame()
        form_kart.setProperty("kart", True)
        form_duzen = QVBoxLayout(form_kart)

        satir1 = QHBoxLayout()
        self.tutar_spin = QDoubleSpinBox()
        self.tutar_spin.setRange(0.01, 10000000.0)
        self.tutar_spin.setDecimals(2)
        self.tutar_spin.setPrefix("₺")

        self.tur_combo = QComboBox()
        self.tur_combo.addItems(list(Odeme.GECERLI_TURLER))

        self.aciklama_input = QLineEdit()
        self.aciklama_input.setPlaceholderText("Açıklama (peşinat, kalan ödeme vb.)")

        satir1.addWidget(QLabel("Tutar:"))
        satir1.addWidget(self.tutar_spin)
        satir1.addWidget(QLabel("Tür:"))
        satir1.addWidget(self.tur_combo)
        satir1.addWidget(self.aciklama_input, 1)
        form_duzen.addLayout(satir1)

        self.hata_etiket = QLabel("")
        self.hata_etiket.setProperty("hataKutusu", True)
        self.hata_etiket.setWordWrap(True)
        self.hata_etiket.setVisible(False)
        form_duzen.addWidget(self.hata_etiket)

        buton_satir = QHBoxLayout()
        self.btn_odeme_ekle = QPushButton("Ödeme Kaydet")
        self.btn_odeme_ekle.setProperty("basari", True)
        self.btn_odeme_sil = QPushButton("Seçili Ödemeyi Sil")
        self.btn_odeme_sil.setProperty("tehlike", True)
        self.btn_kapat = QPushButton("Kapat")

        yonetici_mi = bool(
            self._kimlik_servisi.aktif_kullanici
            and self._kimlik_servisi.aktif_kullanici.yonetici_mi
        )
        self.btn_odeme_sil.setVisible(yonetici_mi)

        buton_satir.addWidget(self.btn_odeme_ekle)
        buton_satir.addWidget(self.btn_odeme_sil)
        buton_satir.addStretch()
        buton_satir.addWidget(self.btn_kapat)
        form_duzen.addLayout(buton_satir)

        duzen.addWidget(form_kart)

        self.btn_odeme_ekle.clicked.connect(self._odeme_ekle)
        self.btn_odeme_sil.clicked.connect(self._odeme_sil)
        self.btn_kapat.clicked.connect(self.accept)

    def _verileri_yukle(self) -> None:
        self.hata_etiket.setVisible(False)
        rez = self._rezervasyon_servisi.rezervasyon_getir(self._rezervasyon_id)
        if rez is None:
            return
        self.lbl_baslik.setText(f"Ödeme İşlemleri — {rez.rezervasyon_no} ({rez.musteri_ad_soyad})")
        self.lbl_toplam.setText(f"Toplam: {para_bicimle(rez.toplam_tutar)}")
        self.lbl_odenen.setText(f"Ödenen: {para_bicimle(rez.odenen_tutar)}")
        self.lbl_kalan.setText(f"Kalan: {para_bicimle(rez.kalan_tutar)}")
        self.lbl_durum.setText(f"Durum: {rez.odeme_durumu}")

        if rez.kalan_tutar > 0:
            self.tutar_spin.setValue(rez.kalan_tutar)
            self.btn_odeme_ekle.setEnabled(True)
        else:
            self.tutar_spin.setValue(0.01)
            self.btn_odeme_ekle.setEnabled(False)

        odemeler = self._rezervasyon_servisi.rezervasyon_odemeleri_getir(self._rezervasyon_id)
        self.tablo.setRowCount(len(odemeler))
        for satir, o in enumerate(odemeler):
            ilk = QTableWidgetItem(o.tarih)
            ilk.setData(Qt.ItemDataRole.UserRole, o.id)
            self.tablo.setItem(satir, 0, ilk)
            self.tablo.setItem(satir, 1, QTableWidgetItem(para_bicimle(o.tutar)))
            self.tablo.setItem(satir, 2, QTableWidgetItem(o.odeme_turu))
            self.tablo.setItem(satir, 3, QTableWidgetItem(o.kullanici_adi))
            self.tablo.setItem(satir, 4, QTableWidgetItem(o.aciklama))

    def _odeme_ekle(self) -> None:
        self.hata_etiket.setVisible(False)
        try:
            self._rezervasyon_servisi.odeme_kaydet(
                rezervasyon_id=self._rezervasyon_id,
                tutar=self.tutar_spin.value(),
                odeme_turu=self.tur_combo.currentText(),
                aciklama=self.aciklama_input.text().strip(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.hata_etiket.setText(str(hata))
            self.hata_etiket.setVisible(True)
            return
        self.aciklama_input.clear()
        self._verileri_yukle()

    def _odeme_sil(self) -> None:
        satir = self.tablo.currentRow()
        if satir < 0:
            QMessageBox.information(self, "Bilgi", "Silmek için bir ödeme kaydı seçin.")
            return
        odeme_id = self.tablo.item(satir, 0).data(Qt.ItemDataRole.UserRole)
        onay = QMessageBox.question(
            self,
            "Ödeme Sil",
            "Seçili ödeme kaydını silmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        try:
            self._rezervasyon_servisi.odeme_sil(int(odeme_id))
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._verileri_yukle()
