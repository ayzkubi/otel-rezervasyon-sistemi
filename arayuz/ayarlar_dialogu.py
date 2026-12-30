from datetime import date
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from arayuz.ui_yukleyici import date_to_qdate, para_bicimle, qdate_to_date, tarih_secici_hazirla
from modeller.kisi import Personel
from modeller.rezervasyon import EkHizmet
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.rezervasyon_servisi import RezervasyonServisi


class AyarlarDialogu(QDialog):
    def __init__(
        self,
        kimlik_servisi: KimlikServisi,
        rezervasyon_servisi: RezervasyonServisi,
        baslangic_sekme: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self._kimlik_servisi = kimlik_servisi
        self._rezervasyon_servisi = rezervasyon_servisi
        self._yonetici_mi = bool(
            kimlik_servisi.aktif_kullanici and kimlik_servisi.aktif_kullanici.yonetici_mi
        )
        self._secili_sezon_id: int | None = None
        self._secili_hizmet_id: int | None = None
        self._secili_personel_id: int | None = None

        self.setWindowTitle("Sistem Ayarları")
        self.resize(780, 520)

        ana_duzen = QVBoxLayout(self)
        self.sekmeler = QTabWidget()
        ana_duzen.addWidget(self.sekmeler)

        self.sekmeler.addTab(self._sifre_sekmesi_olustur(), "Şifre Değiştir")
        if self._yonetici_mi:
            self.sekmeler.addTab(self._sezon_sekmesi_olustur(), "Sezon Ayarları")
            self.sekmeler.addTab(self._hizmet_sekmesi_olustur(), "Ek Hizmetler")
            self.sekmeler.addTab(self._personel_sekmesi_olustur(), "Personel Yönetimi")
            self._sezonlari_yukle()
            self._hizmetleri_yukle()
            self._personelleri_yukle()

        if 0 <= baslangic_sekme < self.sekmeler.count():
            self.sekmeler.setCurrentIndex(baslangic_sekme)

        kapat_satir = QHBoxLayout()
        kapat_satir.addStretch()
        btn_kapat = QPushButton("Kapat")
        btn_kapat.clicked.connect(self.accept)
        kapat_satir.addWidget(btn_kapat)
        ana_duzen.addLayout(kapat_satir)

    def _sifre_sekmesi_olustur(self) -> QWidget:
        widget = QWidget()
        duzen = QVBoxLayout(widget)
        duzen.setContentsMargins(20, 20, 20, 20)

        form = QFormLayout()
        self.mevcut_sifre_input = QLineEdit()
        self.mevcut_sifre_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.yeni_sifre_input = QLineEdit()
        self.yeni_sifre_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.yeni_sifre_tekrar_input = QLineEdit()
        self.yeni_sifre_tekrar_input.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Mevcut şifre:", self.mevcut_sifre_input)
        form.addRow("Yeni şifre:", self.yeni_sifre_input)
        form.addRow("Yeni şifre (tekrar):", self.yeni_sifre_tekrar_input)
        duzen.addLayout(form)

        self.sifre_mesaj = QLabel("")
        self.sifre_mesaj.setWordWrap(True)
        self.sifre_mesaj.setVisible(False)
        duzen.addWidget(self.sifre_mesaj)

        btn_kaydet = QPushButton("Şifreyi Güncelle")
        btn_kaydet.setProperty("birincil", True)
        btn_kaydet.clicked.connect(self._sifre_degistir)
        duzen.addWidget(btn_kaydet, alignment=Qt.AlignmentFlag.AlignLeft)
        duzen.addStretch()
        return widget

    def _sifre_degistir(self) -> None:
        self.sifre_mesaj.setVisible(False)
        try:
            self._kimlik_servisi.sifre_degistir(
                self.mevcut_sifre_input.text(),
                self.yeni_sifre_input.text(),
                self.yeni_sifre_tekrar_input.text(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.sifre_mesaj.setProperty("hataKutusu", True)
            self.sifre_mesaj.style().unpolish(self.sifre_mesaj)
            self.sifre_mesaj.style().polish(self.sifre_mesaj)
            self.sifre_mesaj.setText(str(hata))
            self.sifre_mesaj.setVisible(True)
            return

        self.mevcut_sifre_input.clear()
        self.yeni_sifre_input.clear()
        self.yeni_sifre_tekrar_input.clear()
        QMessageBox.information(self, "Başarılı", "Şifreniz başarıyla güncellendi.")

    def _sezon_sekmesi_olustur(self) -> QWidget:
        widget = QWidget()
        duzen = QVBoxLayout(widget)

        self.sezon_tablo = QTableWidget()
        self.sezon_tablo.setColumnCount(4)
        self.sezon_tablo.setHorizontalHeaderLabels(["Sezon Adı", "Başlangıç", "Bitiş", "Katsayı"])
        self.sezon_tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.sezon_tablo.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.sezon_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.sezon_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sezon_tablo.itemSelectionChanged.connect(self._sezon_secildi)
        duzen.addWidget(self.sezon_tablo)

        satir = QHBoxLayout()
        self.sezon_ad_input = QLineEdit()
        self.sezon_ad_input.setPlaceholderText("Sezon adı")
        self.sezon_bas_date = QDateEdit()
        self.sezon_bas_date.setDisplayFormat("dd.MM.yyyy")
        self.sezon_bas_date.setDate(date_to_qdate(date.today()))
        tarih_secici_hazirla(self.sezon_bas_date)
        self.sezon_bit_date = QDateEdit()
        self.sezon_bit_date.setDisplayFormat("dd.MM.yyyy")
        self.sezon_bit_date.setDate(date_to_qdate(date.today()))
        tarih_secici_hazirla(self.sezon_bit_date)
        self.sezon_katsayi_spin = QDoubleSpinBox()
        self.sezon_katsayi_spin.setRange(0.10, 5.00)
        self.sezon_katsayi_spin.setSingleStep(0.05)
        self.sezon_katsayi_spin.setDecimals(2)
        self.sezon_katsayi_spin.setValue(1.00)

        satir.addWidget(self.sezon_ad_input, 2)
        satir.addWidget(self.sezon_bas_date)
        satir.addWidget(self.sezon_bit_date)
        satir.addWidget(self.sezon_katsayi_spin)
        duzen.addLayout(satir)

        butonlar = QHBoxLayout()
        btn_ekle = QPushButton("Ekle")
        btn_ekle.setProperty("birincil", True)
        btn_guncelle = QPushButton("Güncelle")
        btn_sil = QPushButton("Sil")
        btn_sil.setProperty("tehlike", True)
        btn_temizle = QPushButton("Temizle")

        btn_ekle.clicked.connect(self._sezon_ekle)
        btn_guncelle.clicked.connect(self._sezon_guncelle)
        btn_sil.clicked.connect(self._sezon_sil)
        btn_temizle.clicked.connect(self._sezon_form_temizle)

        butonlar.addWidget(btn_ekle)
        butonlar.addWidget(btn_guncelle)
        butonlar.addWidget(btn_sil)
        butonlar.addWidget(btn_temizle)
        butonlar.addStretch()
        duzen.addLayout(butonlar)
        return widget

    def _sezonlari_yukle(self) -> None:
        sezonlar = self._rezervasyon_servisi.sezonlari_listele()
        self.sezon_tablo.setRowCount(len(sezonlar))
        for satir, s in enumerate(sezonlar):
            ilk = QTableWidgetItem(s.ad)
            ilk.setData(Qt.ItemDataRole.UserRole, s.id)
            self.sezon_tablo.setItem(satir, 0, ilk)
            self.sezon_tablo.setItem(satir, 1, QTableWidgetItem(s.baslangic_tarihi))
            self.sezon_tablo.setItem(satir, 2, QTableWidgetItem(s.bitis_tarihi))
            self.sezon_tablo.setItem(satir, 3, QTableWidgetItem(f"{s.fiyat_katsayisi:.2f}"))

    def _sezon_secildi(self) -> None:
        satir = self.sezon_tablo.currentRow()
        if satir < 0:
            return
        self._secili_sezon_id = int(self.sezon_tablo.item(satir, 0).data(Qt.ItemDataRole.UserRole))
        self.sezon_ad_input.setText(self.sezon_tablo.item(satir, 0).text())
        try:
            bas = date.fromisoformat(self.sezon_tablo.item(satir, 1).text())
            bit = date.fromisoformat(self.sezon_tablo.item(satir, 2).text())
            self.sezon_bas_date.setDate(date_to_qdate(bas))
            self.sezon_bit_date.setDate(date_to_qdate(bit))
        except ValueError:
            pass
        self.sezon_katsayi_spin.setValue(float(self.sezon_tablo.item(satir, 3).text()))

    def _sezon_form_temizle(self) -> None:
        self._secili_sezon_id = None
        self.sezon_ad_input.clear()
        self.sezon_katsayi_spin.setValue(1.00)
        self.sezon_tablo.clearSelection()

    def _sezon_ekle(self) -> None:
        try:
            self._rezervasyon_servisi.sezon_ekle(
                self.sezon_ad_input.text(),
                qdate_to_date(self.sezon_bas_date.date()).isoformat(),
                qdate_to_date(self.sezon_bit_date.date()).isoformat(),
                self.sezon_katsayi_spin.value(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._sezonlari_yukle()
        self._sezon_form_temizle()

    def _sezon_guncelle(self) -> None:
        if self._secili_sezon_id is None:
            QMessageBox.information(self, "Bilgi", "Güncellemek için bir sezon seçin.")
            return
        try:
            self._rezervasyon_servisi.sezon_guncelle(
                self._secili_sezon_id,
                self.sezon_ad_input.text(),
                qdate_to_date(self.sezon_bas_date.date()).isoformat(),
                qdate_to_date(self.sezon_bit_date.date()).isoformat(),
                self.sezon_katsayi_spin.value(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._sezonlari_yukle()
        self._sezon_form_temizle()

    def _sezon_sil(self) -> None:
        if self._secili_sezon_id is None:
            QMessageBox.information(self, "Bilgi", "Silmek için bir sezon seçin.")
            return
        try:
            self._rezervasyon_servisi.sezon_sil(self._secili_sezon_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._sezonlari_yukle()
        self._sezon_form_temizle()

    def _hizmet_sekmesi_olustur(self) -> QWidget:
        widget = QWidget()
        duzen = QVBoxLayout(widget)

        self.hizmet_tablo = QTableWidget()
        self.hizmet_tablo.setColumnCount(3)
        self.hizmet_tablo.setHorizontalHeaderLabels(["Hizmet Adı", "Birim Fiyat", "Fiyatlama Türü"])
        self.hizmet_tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.hizmet_tablo.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.hizmet_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.hizmet_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.hizmet_tablo.itemSelectionChanged.connect(self._hizmet_secildi)
        duzen.addWidget(self.hizmet_tablo)

        satir = QHBoxLayout()
        self.hizmet_ad_input = QLineEdit()
        self.hizmet_ad_input.setPlaceholderText("Hizmet adı (Kahvaltı, Transfer, Otopark vb.)")
        self.hizmet_fiyat_spin = QDoubleSpinBox()
        self.hizmet_fiyat_spin.setRange(0.0, 100000.0)
        self.hizmet_fiyat_spin.setDecimals(2)
        self.hizmet_fiyat_spin.setPrefix("₺")
        self.hizmet_tur_combo = QComboBox()
        self.hizmet_tur_combo.addItems(list(EkHizmet.GECERLI_TURLER))

        satir.addWidget(self.hizmet_ad_input, 2)
        satir.addWidget(self.hizmet_fiyat_spin)
        satir.addWidget(self.hizmet_tur_combo)
        duzen.addLayout(satir)

        butonlar = QHBoxLayout()
        btn_ekle = QPushButton("Ekle")
        btn_ekle.setProperty("birincil", True)
        btn_guncelle = QPushButton("Güncelle")
        btn_sil = QPushButton("Sil")
        btn_sil.setProperty("tehlike", True)
        btn_temizle = QPushButton("Temizle")

        btn_ekle.clicked.connect(self._hizmet_ekle)
        btn_guncelle.clicked.connect(self._hizmet_guncelle)
        btn_sil.clicked.connect(self._hizmet_sil)
        btn_temizle.clicked.connect(self._hizmet_form_temizle)

        butonlar.addWidget(btn_ekle)
        butonlar.addWidget(btn_guncelle)
        butonlar.addWidget(btn_sil)
        butonlar.addWidget(btn_temizle)
        butonlar.addStretch()
        duzen.addLayout(butonlar)
        return widget

    def _hizmetleri_yukle(self) -> None:
        hizmetler = self._rezervasyon_servisi.ek_hizmetleri_listele()
        self.hizmet_tablo.setRowCount(len(hizmetler))
        for satir, h in enumerate(hizmetler):
            ilk = QTableWidgetItem(h.ad)
            ilk.setData(Qt.ItemDataRole.UserRole, h.id)
            ilk.setData(Qt.ItemDataRole.UserRole + 1, h.birim_fiyat)
            self.hizmet_tablo.setItem(satir, 0, ilk)
            self.hizmet_tablo.setItem(satir, 1, QTableWidgetItem(para_bicimle(h.birim_fiyat)))
            self.hizmet_tablo.setItem(satir, 2, QTableWidgetItem(h.fiyatlama_turu))

    def _hizmet_secildi(self) -> None:
        satir = self.hizmet_tablo.currentRow()
        if satir < 0:
            return
        ilk = self.hizmet_tablo.item(satir, 0)
        self._secili_hizmet_id = int(ilk.data(Qt.ItemDataRole.UserRole))
        self.hizmet_ad_input.setText(ilk.text())
        self.hizmet_fiyat_spin.setValue(float(ilk.data(Qt.ItemDataRole.UserRole + 1)))
        self.hizmet_tur_combo.setCurrentText(self.hizmet_tablo.item(satir, 2).text())

    def _hizmet_form_temizle(self) -> None:
        self._secili_hizmet_id = None
        self.hizmet_ad_input.clear()
        self.hizmet_fiyat_spin.setValue(0.0)
        self.hizmet_tablo.clearSelection()

    def _hizmet_ekle(self) -> None:
        try:
            self._rezervasyon_servisi.ek_hizmet_ekle(
                self.hizmet_ad_input.text(),
                self.hizmet_fiyat_spin.value(),
                self.hizmet_tur_combo.currentText(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._hizmetleri_yukle()
        self._hizmet_form_temizle()

    def _hizmet_guncelle(self) -> None:
        if self._secili_hizmet_id is None:
            QMessageBox.information(self, "Bilgi", "Güncellemek için bir ek hizmet seçin.")
            return
        try:
            self._rezervasyon_servisi.ek_hizmet_guncelle(
                self._secili_hizmet_id,
                self.hizmet_ad_input.text(),
                self.hizmet_fiyat_spin.value(),
                self.hizmet_tur_combo.currentText(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._hizmetleri_yukle()
        self._hizmet_form_temizle()

    def _hizmet_sil(self) -> None:
        if self._secili_hizmet_id is None:
            QMessageBox.information(self, "Bilgi", "Silmek için bir ek hizmet seçin.")
            return
        try:
            self._rezervasyon_servisi.ek_hizmet_sil(self._secili_hizmet_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._hizmetleri_yukle()
        self._hizmet_form_temizle()

    def _personel_sekmesi_olustur(self) -> QWidget:
        widget = QWidget()
        duzen = QVBoxLayout(widget)

        self.personel_tablo = QTableWidget()
        self.personel_tablo.setColumnCount(5)
        self.personel_tablo.setHorizontalHeaderLabels(
            ["Ad Soyad", "Kullanıcı Adı", "Rol", "Telefon", "Durum"]
        )
        self.personel_tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.personel_tablo.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.personel_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.personel_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.personel_tablo.itemSelectionChanged.connect(self._personel_secildi)
        duzen.addWidget(self.personel_tablo)

        satir1 = QHBoxLayout()
        self.p_ad_input = QLineEdit()
        self.p_ad_input.setPlaceholderText("Ad Soyad *")
        self.p_kadi_input = QLineEdit()
        self.p_kadi_input.setPlaceholderText("Kullanıcı adı *")
        self.p_sifre_input = QLineEdit()
        self.p_sifre_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.p_sifre_input.setPlaceholderText("Şifre (güncellemede isteğe bağlı)")
        satir1.addWidget(self.p_ad_input)
        satir1.addWidget(self.p_kadi_input)
        satir1.addWidget(self.p_sifre_input)
        duzen.addLayout(satir1)

        satir2 = QHBoxLayout()
        self.p_rol_combo = QComboBox()
        for rol in Personel.GECERLI_ROLLER:
            self.p_rol_combo.addItem(Personel.ROL_ETIKETLERI[rol], rol)
        self.p_tel_input = QLineEdit()
        self.p_tel_input.setPlaceholderText("Telefon (11 hane)")
        self.p_eposta_input = QLineEdit()
        self.p_eposta_input.setPlaceholderText("E-posta")
        self.p_aktif_chk = QCheckBox("Aktif")
        self.p_aktif_chk.setChecked(True)
        satir2.addWidget(self.p_rol_combo)
        satir2.addWidget(self.p_tel_input)
        satir2.addWidget(self.p_eposta_input)
        satir2.addWidget(self.p_aktif_chk)
        duzen.addLayout(satir2)

        butonlar = QHBoxLayout()
        btn_ekle = QPushButton("Ekle")
        btn_ekle.setProperty("birincil", True)
        btn_guncelle = QPushButton("Güncelle")
        btn_sil = QPushButton("Sil")
        btn_sil.setProperty("tehlike", True)
        btn_temizle = QPushButton("Temizle")

        btn_ekle.clicked.connect(self._personel_ekle)
        btn_guncelle.clicked.connect(self._personel_guncelle)
        btn_sil.clicked.connect(self._personel_sil)
        btn_temizle.clicked.connect(self._personel_form_temizle)

        butonlar.addWidget(btn_ekle)
        butonlar.addWidget(btn_guncelle)
        butonlar.addWidget(btn_sil)
        butonlar.addWidget(btn_temizle)
        butonlar.addStretch()
        duzen.addLayout(butonlar)
        return widget

    def _personelleri_yukle(self) -> None:
        personeller = self._kimlik_servisi.personelleri_listele()
        self._personel_listesi = personeller
        self.personel_tablo.setRowCount(len(personeller))
        for satir, p in enumerate(personeller):
            ilk = QTableWidgetItem(p.ad_soyad)
            ilk.setData(Qt.ItemDataRole.UserRole, p.id)
            self.personel_tablo.setItem(satir, 0, ilk)
            self.personel_tablo.setItem(satir, 1, QTableWidgetItem(p.kullanici_adi))
            self.personel_tablo.setItem(satir, 2, QTableWidgetItem(p.rol_etiketi))
            self.personel_tablo.setItem(satir, 3, QTableWidgetItem(p.telefon))
            self.personel_tablo.setItem(satir, 4, QTableWidgetItem("Aktif" if p.aktif else "Pasif"))

    def _personel_secildi(self) -> None:
        satir = self.personel_tablo.currentRow()
        if satir < 0 or satir >= len(self._personel_listesi):
            return
        p = self._personel_listesi[satir]
        self._secili_personel_id = p.id
        self.p_ad_input.setText(p.ad_soyad)
        self.p_kadi_input.setText(p.kullanici_adi)
        self.p_sifre_input.clear()
        indeks = self.p_rol_combo.findData(p.rol)
        if indeks >= 0:
            self.p_rol_combo.setCurrentIndex(indeks)
        self.p_tel_input.setText(p.telefon)
        self.p_eposta_input.setText(p.eposta)
        self.p_aktif_chk.setChecked(p.aktif)

    def _personel_form_temizle(self) -> None:
        self._secili_personel_id = None
        self.p_ad_input.clear()
        self.p_kadi_input.clear()
        self.p_sifre_input.clear()
        self.p_tel_input.clear()
        self.p_eposta_input.clear()
        self.p_aktif_chk.setChecked(True)
        self.personel_tablo.clearSelection()

    def _personel_ekle(self) -> None:
        try:
            self._kimlik_servisi.personel_ekle(
                ad_soyad=self.p_ad_input.text(),
                kullanici_adi=self.p_kadi_input.text(),
                sifre=self.p_sifre_input.text(),
                rol=self.p_rol_combo.currentData(),
                telefon=self.p_tel_input.text(),
                eposta=self.p_eposta_input.text(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._personelleri_yukle()
        self._personel_form_temizle()

    def _personel_guncelle(self) -> None:
        if self._secili_personel_id is None:
            QMessageBox.information(self, "Bilgi", "Güncellemek için bir personel seçin.")
            return
        try:
            self._kimlik_servisi.personel_guncelle(
                personel_id=self._secili_personel_id,
                ad_soyad=self.p_ad_input.text(),
                kullanici_adi=self.p_kadi_input.text(),
                rol=self.p_rol_combo.currentData(),
                aktif=self.p_aktif_chk.isChecked(),
                telefon=self.p_tel_input.text(),
                eposta=self.p_eposta_input.text(),
                yeni_sifre=self.p_sifre_input.text(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._personelleri_yukle()
        self._personel_form_temizle()

    def _personel_sil(self) -> None:
        if self._secili_personel_id is None:
            QMessageBox.information(self, "Bilgi", "Silmek için bir personel seçin.")
            return
        try:
            self._kimlik_servisi.personel_sil(self._secili_personel_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return
        self._personelleri_yukle()
        self._personel_form_temizle()
