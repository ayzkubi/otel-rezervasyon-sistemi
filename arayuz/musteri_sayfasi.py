from datetime import date
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from arayuz.ui_yukleyici import (
    date_to_qdate,
    durum_renkleri,
    para_bicimle,
    qdate_to_date,
    rozet_hucresi,
    tarih_bicimle,
    tarih_secici_hazirla,
    ui_yukle,
)
from modeller.kisi import Musteri
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.musteri_servisi import MusteriServisi


class HizliMusteriDialogu(QDialog):
    def __init__(self, musteri_servisi: MusteriServisi, parent=None):
        super().__init__(parent)
        self._musteri_servisi = musteri_servisi
        self._olusturulan: Musteri | None = None
        self.setWindowTitle("Yeni Müşteri Ekle")
        self.resize(420, 360)

        duzen = QVBoxLayout(self)
        form = QFormLayout()

        self.ad_input = QLineEdit()
        self.soyad_input = QLineEdit()
        self.tc_input = QLineEdit()
        self.telefon_input = QLineEdit()
        self.telefon_input.setPlaceholderText("05321112233")
        self.eposta_input = QLineEdit()
        self.uyruk_combo = QComboBox()
        self.uyruk_combo.setEditable(True)
        self.uyruk_combo.addItems(["T.C.", "Almanya", "Birleşik Krallık", "Fransa", "Hollanda", "Diğer"])
        self.dogum_date = QDateEdit()
        self.dogum_date.setDisplayFormat("dd.MM.yyyy")
        self.dogum_date.setDate(date_to_qdate(date(1990, 1, 1)))
        tarih_secici_hazirla(self.dogum_date, 1940, date.today().year)

        form.addRow("Ad *:", self.ad_input)
        form.addRow("Soyad *:", self.soyad_input)
        form.addRow("TC / Pasaport No *:", self.tc_input)
        form.addRow("Telefon * (11 hane):", self.telefon_input)
        form.addRow("E-posta:", self.eposta_input)
        form.addRow("Uyruk:", self.uyruk_combo)
        form.addRow("Doğum tarihi:", self.dogum_date)
        duzen.addLayout(form)

        self.hata_etiket = QLabel("")
        self.hata_etiket.setProperty("hataKutusu", True)
        self.hata_etiket.setWordWrap(True)
        self.hata_etiket.setVisible(False)
        duzen.addWidget(self.hata_etiket)

        butonlar = QHBoxLayout()
        butonlar.addStretch()
        btn_iptal = QPushButton("İptal")
        btn_kaydet = QPushButton("Kaydet")
        btn_kaydet.setProperty("birincil", True)
        btn_iptal.clicked.connect(self.reject)
        btn_kaydet.clicked.connect(self._kaydet)
        butonlar.addWidget(btn_iptal)
        butonlar.addWidget(btn_kaydet)
        duzen.addLayout(butonlar)

    @property
    def olusturulan_musteri(self) -> Musteri | None:
        return self._olusturulan

    def _kaydet(self) -> None:
        self.hata_etiket.setVisible(False)
        try:
            self._olusturulan = self._musteri_servisi.musteri_ekle(
                ad=self.ad_input.text(),
                soyad=self.soyad_input.text(),
                tc_pasaport_no=self.tc_input.text(),
                telefon=self.telefon_input.text(),
                eposta=self.eposta_input.text(),
                uyruk=self.uyruk_combo.currentText(),
                dogum_tarihi=qdate_to_date(self.dogum_date.date()).isoformat(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.hata_etiket.setText(str(hata))
            self.hata_etiket.setVisible(True)
            return
        self.accept()


class MusteriSayfasi(QWidget):
    veri_degisti = pyqtSignal()

    def __init__(
        self,
        musteri_servisi: MusteriServisi,
        kimlik_servisi: KimlikServisi,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("musteri_sayfasi.ui", self)
        self._musteri_servisi = musteri_servisi
        self._kimlik_servisi = kimlik_servisi
        self._secili_musteri_id: int | None = None
        self._musteriler: list[Musteri] = []

        self._tablolari_hazirla()
        self._uyruk_seceneklerini_hazirla()
        self.musteri_hata_etiket.setVisible(False)
        self.dogum_tarih.setDate(date_to_qdate(date(1990, 1, 1)))
        self.kayit_tarihi_input.setText(tarih_bicimle(date.today()))

        self.btn_ara.clicked.connect(self.verileri_yenile)
        self.arama_input.returnPressed.connect(self.verileri_yenile)
        self.uyruk_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.btn_temizle.clicked.connect(self._filtreleri_temizle)
        self.musteri_tablo.itemSelectionChanged.connect(self._musteri_secildi)

        self.btn_ekle.clicked.connect(self._musteri_ekle)
        self.btn_guncelle.clicked.connect(self._musteri_guncelle)
        self.btn_sil.clicked.connect(self._musteri_sil)
        self.btn_form_temizle.clicked.connect(self._formu_temizle)

    def _tablolari_hazirla(self) -> None:
        self.musteri_tablo.setColumnCount(7)
        self.musteri_tablo.setHorizontalHeaderLabels(
            ["No", "Ad Soyad", "TC / Pasaport", "Telefon", "Uyruk", "Konak.", "Durum"]
        )
        self.musteri_tablo.verticalHeader().setVisible(False)
        baslik = self.musteri_tablo.horizontalHeader()
        baslik.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        baslik.setStretchLastSection(True)
        self.musteri_tablo.setColumnWidth(0, 62)
        self.musteri_tablo.setColumnWidth(1, 130)
        self.musteri_tablo.setColumnWidth(2, 104)
        self.musteri_tablo.setColumnWidth(3, 98)
        self.musteri_tablo.setColumnWidth(4, 92)
        self.musteri_tablo.setColumnWidth(5, 56)
        self.musteri_tablo.setColumnWidth(6, 62)

        self.gecmis_tablo.setColumnCount(6)
        self.gecmis_tablo.setHorizontalHeaderLabels(
            ["Rez. No", "Oda", "Giriş", "Çıkış", "Durum", "Tutar"]
        )
        self.gecmis_tablo.verticalHeader().setVisible(False)
        self.gecmis_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def _uyruk_seceneklerini_hazirla(self) -> None:
        self.uyruk_combo.clear()
        self.uyruk_combo.addItems(["T.C.", "Almanya", "Birleşik Krallık", "Fransa", "Hollanda", "Diğer"])

    def yetkileri_uygula(self) -> None:
        yonetici_mi = bool(
            self._kimlik_servisi.aktif_kullanici
            and self._kimlik_servisi.aktif_kullanici.yonetici_mi
        )
        self.btn_sil.setEnabled(yonetici_mi)
        self.chk_aktif.setEnabled(yonetici_mi)

    def verileri_yenile(self) -> None:
        self.yetkileri_uygula()
        mevcut_uyruk = self.uyruk_filtre.currentText()
        uyruklar = self._musteri_servisi.uyruklari_getir()
        self.uyruk_filtre.blockSignals(True)
        self.uyruk_filtre.clear()
        self.uyruk_filtre.addItem("Tümü")
        for u in uyruklar:
            self.uyruk_filtre.addItem(u)
        indeks = self.uyruk_filtre.findText(mevcut_uyruk)
        self.uyruk_filtre.setCurrentIndex(indeks if indeks >= 0 else 0)
        self.uyruk_filtre.blockSignals(False)

        arama = self.arama_input.text().strip()
        uyruk = self.uyruk_filtre.currentText()
        self._musteriler = self._musteri_servisi.musterileri_listele(arama=arama, uyruk=uyruk)
        konaklama_sayilari = self._musteri_servisi.konaklama_sayilarini_getir()

        self.musteri_tablo.setRowCount(len(self._musteriler))
        for satir, m in enumerate(self._musteriler):
            no_item = QTableWidgetItem(m.musteri_kodu)
            no_item.setData(Qt.ItemDataRole.UserRole, m.id)
            self.musteri_tablo.setItem(satir, 0, no_item)
            self.musteri_tablo.setItem(satir, 1, QTableWidgetItem(m.ad_soyad))
            self.musteri_tablo.setItem(satir, 2, QTableWidgetItem(m.tc_pasaport_no))
            self.musteri_tablo.setItem(satir, 3, QTableWidgetItem(m.telefon))
            self.musteri_tablo.setItem(satir, 4, QTableWidgetItem(m.uyruk))
            konak = QTableWidgetItem(str(konaklama_sayilari.get(m.id, 0)))
            konak.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.musteri_tablo.setItem(satir, 5, konak)
            durum_metin = "Aktif" if m.aktif else "Pasif"
            arka, yazi = ("#DCFCE7", "#166534") if m.aktif else ("#E2E8F0", "#475569")
            self.musteri_tablo.setItem(satir, 6, rozet_hucresi(durum_metin, arka, yazi))

        if self._secili_musteri_id is not None:
            self._gecmisi_yukle(self._secili_musteri_id)

    def _filtreleri_temizle(self) -> None:
        self.arama_input.clear()
        self.uyruk_filtre.setCurrentIndex(0)
        self.verileri_yenile()

    def _hatali_stil_sifirla(self) -> None:
        self.musteri_hata_etiket.setVisible(False)
        for alan in (self.ad_input, self.soyad_input, self.tc_input, self.telefon_input, self.eposta_input):
            alan.setProperty("hatali", False)
            alan.style().unpolish(alan)
            alan.style().polish(alan)

    def _hata_goster(self, mesaj: str) -> None:
        self.musteri_hata_etiket.setText(mesaj)
        self.musteri_hata_etiket.setVisible(True)
        alt = mesaj.lower()
        hedef = None
        if "telefon" in alt:
            hedef = self.telefon_input
        elif "tc" in alt or "pasaport" in alt:
            hedef = self.tc_input
        elif "e-posta" in alt:
            hedef = self.eposta_input
        elif "soyad" in alt:
            hedef = self.soyad_input
        elif "ad " in alt:
            hedef = self.ad_input
        if hedef is not None:
            hedef.setProperty("hatali", True)
            hedef.style().unpolish(hedef)
            hedef.style().polish(hedef)
            hedef.setFocus()

    def _musteri_secildi(self) -> None:
        self._hatali_stil_sifirla()
        satir = self.musteri_tablo.currentRow()
        if satir < 0 or satir >= len(self._musteriler):
            return
        m = self._musteriler[satir]
        self._secili_musteri_id = m.id
        self.ad_input.setText(m.ad)
        self.soyad_input.setText(m.soyad)
        self.tc_input.setText(m.tc_pasaport_no)
        self.telefon_input.setText(m.telefon)
        self.eposta_input.setText(m.eposta)
        self.uyruk_combo.setCurrentText(m.uyruk)
        if m.dogum_tarihi:
            try:
                self.dogum_tarih.setDate(date_to_qdate(date.fromisoformat(m.dogum_tarihi[:10])))
            except ValueError:
                pass
        self.kayit_tarihi_input.setText(tarih_bicimle(m.kayit_tarihi))
        self.chk_aktif.setChecked(m.aktif)
        self.lbl_gecmis_baslik.setText(f"Konaklama Geçmişi — {m.ad_soyad}")
        self._gecmisi_yukle(m.id)

    def _gecmisi_yukle(self, musteri_id: int) -> None:
        gecmis = self._musteri_servisi.konaklama_gecmisi_getir(musteri_id)
        self.gecmis_tablo.setRowCount(len(gecmis))
        for satir, r in enumerate(gecmis):
            self.gecmis_tablo.setItem(satir, 0, QTableWidgetItem(r.rezervasyon_no))
            self.gecmis_tablo.setItem(satir, 1, QTableWidgetItem(f"{r.oda_no} ({r.oda_tipi_adi})"))
            self.gecmis_tablo.setItem(satir, 2, QTableWidgetItem(tarih_bicimle(r.giris_tarihi)))
            self.gecmis_tablo.setItem(satir, 3, QTableWidgetItem(tarih_bicimle(r.cikis_tarihi)))
            arka, yazi = durum_renkleri(r.durum)
            self.gecmis_tablo.setItem(satir, 4, rozet_hucresi(r.durum, arka, yazi))
            tutar_item = QTableWidgetItem(para_bicimle(r.toplam_tutar))
            tutar_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.gecmis_tablo.setItem(satir, 5, tutar_item)

    def _formu_temizle(self) -> None:
        self._hatali_stil_sifirla()
        self._secili_musteri_id = None
        self.ad_input.clear()
        self.soyad_input.clear()
        self.tc_input.clear()
        self.telefon_input.clear()
        self.eposta_input.clear()
        self.uyruk_combo.setCurrentText("T.C.")
        self.dogum_tarih.setDate(date_to_qdate(date(1990, 1, 1)))
        self.kayit_tarihi_input.setText(tarih_bicimle(date.today()))
        self.chk_aktif.setChecked(True)
        self.lbl_gecmis_baslik.setText("Konaklama Geçmişi")
        self.gecmis_tablo.setRowCount(0)
        self.musteri_tablo.clearSelection()

    def _musteri_ekle(self) -> None:
        self._hatali_stil_sifirla()
        try:
            self._musteri_servisi.musteri_ekle(
                ad=self.ad_input.text(),
                soyad=self.soyad_input.text(),
                tc_pasaport_no=self.tc_input.text(),
                telefon=self.telefon_input.text(),
                eposta=self.eposta_input.text(),
                uyruk=self.uyruk_combo.currentText(),
                dogum_tarihi=qdate_to_date(self.dogum_tarih.date()).isoformat(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self._hata_goster(str(hata))
            return
        self.verileri_yenile()
        self._formu_temizle()
        self.veri_degisti.emit()

    def _musteri_guncelle(self) -> None:
        self._hatali_stil_sifirla()
        if self._secili_musteri_id is None:
            self._hata_goster("Güncellemek için tablodan bir müşteri seçin.")
            return
        try:
            yonetici_mi = bool(
                self._kimlik_servisi.aktif_kullanici
                and self._kimlik_servisi.aktif_kullanici.yonetici_mi
            )
            aktif_deger = self.chk_aktif.isChecked() if yonetici_mi else None
            self._musteri_servisi.musteri_guncelle(
                musteri_id=self._secili_musteri_id,
                ad=self.ad_input.text(),
                soyad=self.soyad_input.text(),
                tc_pasaport_no=self.tc_input.text(),
                telefon=self.telefon_input.text(),
                eposta=self.eposta_input.text(),
                uyruk=self.uyruk_combo.currentText(),
                dogum_tarihi=qdate_to_date(self.dogum_tarih.date()).isoformat(),
                aktif=aktif_deger,
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self._hata_goster(str(hata))
            return
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _musteri_sil(self) -> None:
        self._hatali_stil_sifirla()
        if self._secili_musteri_id is None:
            self._hata_goster("Silmek için tablodan bir müşteri seçin.")
            return
        onay = QMessageBox.question(
            self,
            "Müşteri Sil",
            "Seçili müşteriyi silmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        try:
            self._musteri_servisi.musteri_sil(self._secili_musteri_id)
        except IsKuraliHatasi as hata:
            if "pasif" in str(hata).lower():
                cevap = QMessageBox.question(
                    self,
                    "Silme Engellendi",
                    f"{hata}\n\nMüşteriyi pasif duruma almak ister misiniz?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if cevap == QMessageBox.StandardButton.Yes:
                    self._musteri_servisi.musteri_pasif_yap(self._secili_musteri_id)
                    self.verileri_yenile()
                    self.veri_degisti.emit()
                return
            self._hata_goster(str(hata))
            return
        except YetkiHatasi as hata:
            self._hata_goster(str(hata))
            return
        self._formu_temizle()
        self.verileri_yenile()
        self.veri_degisti.emit()
