from datetime import date
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QWidget,
)
from arayuz.ui_yukleyici import (
    date_to_qdate,
    qdate_to_date,
    rozet_hucresi,
    tarih_bicimle,
    ui_yukle,
)
from modeller.calisan import DepartmanGorevi
from modeller.kisi import Personel
from servisler.calisan_servisi import CalisanServisi
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi


class CalisanSayfasi(QWidget):
    veri_degisti = pyqtSignal()

    def __init__(
        self,
        calisan_servisi: CalisanServisi,
        kimlik_servisi: KimlikServisi,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("calisan_sayfasi.ui", self)
        self._calisan_servisi = calisan_servisi
        self._kimlik_servisi = kimlik_servisi
        self._aktif_departman: str = ""
        self._departman_butonlari: dict[str, QPushButton] = {}
        self._personeller: list[Personel] = []
        self._gorevler: list[DepartmanGorevi] = []
        self._secili_personel_id: int | None = None
        self._secili_gorev_id: int | None = None

        self._tablolari_hazirla()
        self._secenekleri_hazirla()
        self.gorev_hata_etiket.setVisible(False)
        self.personel_hata_etiket.setVisible(False)
        self.lbl_departman_ek_bilgi.setVisible(False)
        self.gorev_tarih.setDate(date_to_qdate(date.today()))

        self.btn_yenile.clicked.connect(self.verileri_yenile)
        self.btn_gorev_filtrele.clicked.connect(self._gorevleri_yenile)
        self.gorev_arama_input.returnPressed.connect(self._gorevleri_yenile)
        self.gorev_durum_filtre.currentIndexChanged.connect(self._gorevleri_yenile)
        self.gorev_tablo.itemSelectionChanged.connect(self._gorev_secildi)

        self.btn_gorev_ekle.clicked.connect(self._gorev_ekle)
        self.btn_gorev_guncelle.clicked.connect(self._gorev_guncelle)
        self.btn_gorev_sil.clicked.connect(self._gorev_sil)
        self.btn_gorev_temizle.clicked.connect(self._gorev_formu_temizle)

        self.btn_personel_ara.clicked.connect(self._personelleri_yenile)
        self.personel_arama_input.returnPressed.connect(self._personelleri_yenile)
        self.personel_tablo.itemSelectionChanged.connect(self._personel_secildi)

        self.btn_p_ekle.clicked.connect(self._personel_ekle)
        self.btn_p_guncelle.clicked.connect(self._personel_guncelle)
        self.btn_p_sil.clicked.connect(self._personel_sil)
        self.btn_p_temizle.clicked.connect(self._personel_formu_temizle)

    def _tablolari_hazirla(self) -> None:
        self.gorev_tablo.setColumnCount(6)
        self.gorev_tablo.setHorizontalHeaderLabels(
            ["Başlık", "Oda", "Sorumlu", "Tarih", "Durum", "Açıklama"]
        )
        self.gorev_tablo.verticalHeader().setVisible(False)
        g_baslik = self.gorev_tablo.horizontalHeader()
        g_baslik.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        g_baslik.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.gorev_tablo.setColumnWidth(0, 145)
        self.gorev_tablo.setColumnWidth(1, 46)
        self.gorev_tablo.setColumnWidth(2, 105)
        self.gorev_tablo.setColumnWidth(3, 82)
        self.gorev_tablo.setColumnWidth(4, 114)

        self.personel_tablo.setColumnCount(5)
        self.personel_tablo.setHorizontalHeaderLabels(
            ["Ad Soyad", "E-posta", "Telefon", "Vardiya", "Durum"]
        )
        self.personel_tablo.verticalHeader().setVisible(False)
        p_baslik = self.personel_tablo.horizontalHeader()
        p_baslik.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        p_baslik.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.personel_tablo.setColumnWidth(0, 145)
        self.personel_tablo.setColumnWidth(2, 106)
        self.personel_tablo.setColumnWidth(3, 76)
        self.personel_tablo.setColumnWidth(4, 66)

    def _secenekleri_hazirla(self) -> None:
        self.gorev_durum_filtre.addItems(["Tümü", *DepartmanGorevi.GECERLI_DURUMLAR])
        self.gorev_durum_combo.addItems(list(DepartmanGorevi.GECERLI_DURUMLAR))
        self.p_vardiya_combo.addItems(list(Personel.GECERLI_VARDIYALAR))
        for dep in DepartmanGorevi.GECERLI_DEPARTMANLAR:
            self.p_departman_combo.addItem(Personel.ROL_ETIKETLERI[dep], dep)

    def _departman_butonlarini_olustur(self, departmanlar: list[str]) -> None:
        while self.departman_buton_duzen.count():
            oge = self.departman_buton_duzen.takeAt(0)
            if oge.widget():
                oge.widget().deleteLater()
        self._departman_butonlari.clear()

        kisa_adlar = {
            "resepsiyon": "Resepsiyon",
            "muhasebe": "Muhasebe",
            "teknik_departman": "Teknik Dep.",
            "bellboy": "Bellboy",
            "sef": "Şef",
            "komi": "Komi",
            "garson": "Garson",
            "asci": "Aşçı",
            "house_keeper": "HK",
        }
        for dep in departmanlar:
            btn = QPushButton(kisa_adlar.get(dep, Personel.ROL_ETIKETLERI[dep]))
            btn.setStyleSheet("padding: 6px 10px;")
            btn.clicked.connect(lambda _c=False, d=dep: self._departman_sec(d))
            self.departman_buton_duzen.addWidget(btn)
            self._departman_butonlari[dep] = btn
        self.departman_buton_duzen.addStretch()

    def _departman_sec(self, departman: str) -> None:
        self._aktif_departman = departman
        for dep, btn in self._departman_butonlari.items():
            btn.setProperty("birincil", dep == departman)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._gorev_formu_temizle()
        self._personel_formu_temizle()
        dep_idx = self.p_departman_combo.findData(departman)
        if dep_idx >= 0:
            self.p_departman_combo.setCurrentIndex(dep_idx)
        self._aktif_departman_verilerini_yukle()

    def _yetkileri_uygula(self) -> None:
        aktif = self._kimlik_servisi.aktif_kullanici
        yonetici_mi = bool(aktif and aktif.yonetici_mi)

        for alan in (
            self.p_ad_input,
            self.p_eposta_input,
            self.p_tel_input,
            self.p_departman_combo,
            self.p_vardiya_combo,
            self.p_sifre_input,
            self.p_aktif_chk,
            self.btn_p_ekle,
            self.btn_p_guncelle,
            self.btn_p_sil,
        ):
            alan.setEnabled(yonetici_mi)
        self.lbl_personel_yetki_not.setVisible(not yonetici_mi)

        if yonetici_mi:
            toplam = self._calisan_servisi.toplam_calisan_sayisi()
            self.lbl_baslik.setText("Çalışanlar")
            self.lbl_alt.setText(f"Tüm departmanların personel ve görev yönetimi · Toplam {toplam} çalışan")
        elif aktif and aktif.departman_personeli_mi:
            dep_adi = aktif.rol_etiketi
            self.lbl_baslik.setText(f"Çalışanlar — {dep_adi}")
            self.lbl_alt.setText(f"Yalnızca {dep_adi} bölümüne erişim yetkiniz bulunmaktadır")

    def verileri_yenile(self) -> None:
        self._yetkileri_uygula()
        departmanlar = self._calisan_servisi.erisilebilir_departmanlar()
        if not departmanlar:
            return
        if list(self._departman_butonlari.keys()) != departmanlar:
            self._departman_butonlarini_olustur(departmanlar)
        if self._aktif_departman not in departmanlar:
            self._aktif_departman = departmanlar[0]
        self._departman_sec(self._aktif_departman)

    def _aktif_departman_verilerini_yukle(self) -> None:
        if not self._aktif_departman:
            return
        try:
            ozet = self._calisan_servisi.departman_ozet_bilgisi(self._aktif_departman)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Yetki Hatası", str(hata))
            return

        self.lbl_per_d.setText(f"{ozet['aktif_personel_sayisi']} / {ozet['personel_sayisi']}")
        self.lbl_bek_d.setText(str(ozet["bekleyen_gorev"]))
        self.lbl_dev_d.setText(str(ozet["devam_gorev"]))
        self.lbl_tam_d.setText(str(ozet["tamamlanan_gorev"]))

        ek_bilgi = ozet.get("ek_bilgi", "")
        self.lbl_departman_ek_bilgi.setText(ek_bilgi)
        self.lbl_departman_ek_bilgi.setVisible(bool(ek_bilgi))

        self._personelleri_yenile()
        self._gorevleri_yenile()

    def _personelleri_yenile(self) -> None:
        if not self._aktif_departman:
            return
        self._personeller = self._calisan_servisi.departman_personellerini_listele(
            departman=self._aktif_departman,
            arama=self.personel_arama_input.text().strip(),
        )
        self.personel_tablo.setRowCount(len(self._personeller))
        for satir, p in enumerate(self._personeller):
            ilk = QTableWidgetItem(p.ad_soyad)
            ilk.setData(Qt.ItemDataRole.UserRole, p.id)
            self.personel_tablo.setItem(satir, 0, ilk)
            self.personel_tablo.setItem(satir, 1, QTableWidgetItem(p.eposta))
            self.personel_tablo.setItem(satir, 2, QTableWidgetItem(p.telefon))
            self.personel_tablo.setItem(satir, 3, QTableWidgetItem(p.vardiya))
            durum_metin = "Aktif" if p.aktif else "Pasif"
            arka, yazi = ("#DCFCE7", "#166534") if p.aktif else ("#E2E8F0", "#475569")
            self.personel_tablo.setItem(satir, 4, rozet_hucresi(durum_metin, arka, yazi))

        secili_sorumlu = self.gorev_sorumlu_combo.currentData()
        tum_dep_personel = self._calisan_servisi.departman_personellerini_listele(
            departman=self._aktif_departman
        )
        self.gorev_sorumlu_combo.clear()
        self.gorev_sorumlu_combo.addItem("Atanmadı", None)
        for p in tum_dep_personel:
            if p.aktif:
                self.gorev_sorumlu_combo.addItem(p.ad_soyad, p.id)
        idx = self.gorev_sorumlu_combo.findData(secili_sorumlu)
        if idx >= 0:
            self.gorev_sorumlu_combo.setCurrentIndex(idx)

    def _gorevleri_yenile(self) -> None:
        if not self._aktif_departman:
            return
        self._gorevler = self._calisan_servisi.gorevleri_listele(
            departman=self._aktif_departman,
            durum=self.gorev_durum_filtre.currentText(),
            arama=self.gorev_arama_input.text().strip(),
        )
        renk_harita = {
            DepartmanGorevi.DURUM_BEKLIYOR: ("#FEF3C7", "#B45309"),
            DepartmanGorevi.DURUM_DEVAM: ("#DBEAFE", "#1D4ED8"),
            DepartmanGorevi.DURUM_TAMAMLANDI: ("#DCFCE7", "#166534"),
        }
        self.gorev_tablo.setRowCount(len(self._gorevler))
        for satir, g in enumerate(self._gorevler):
            ilk = QTableWidgetItem(g.baslik)
            ilk.setData(Qt.ItemDataRole.UserRole, g.id)
            self.gorev_tablo.setItem(satir, 0, ilk)
            oda_item = QTableWidgetItem(g.oda_no or "-")
            oda_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.gorev_tablo.setItem(satir, 1, oda_item)
            self.gorev_tablo.setItem(satir, 2, QTableWidgetItem(g.sorumlu_adi))
            self.gorev_tablo.setItem(satir, 3, QTableWidgetItem(tarih_bicimle(g.tarih)))
            arka, yazi = renk_harita.get(g.durum, ("#F1F5F9", "#334155"))
            self.gorev_tablo.setItem(satir, 4, rozet_hucresi(g.durum, arka, yazi))
            self.gorev_tablo.setItem(satir, 5, QTableWidgetItem(g.aciklama))

    def _gorev_secildi(self) -> None:
        self.gorev_hata_etiket.setVisible(False)
        satir = self.gorev_tablo.currentRow()
        if satir < 0 or satir >= len(self._gorevler):
            return
        g = self._gorevler[satir]
        self._secili_gorev_id = g.id
        self.gorev_baslik_input.setText(g.baslik)
        self.gorev_oda_input.setText(g.oda_no)
        self.gorev_aciklama_input.setText(g.aciklama)
        try:
            self.gorev_tarih.setDate(date_to_qdate(date.fromisoformat(g.tarih[:10])))
        except ValueError:
            pass
        self.gorev_durum_combo.setCurrentText(g.durum)
        s_idx = self.gorev_sorumlu_combo.findData(g.sorumlu_id)
        self.gorev_sorumlu_combo.setCurrentIndex(s_idx if s_idx >= 0 else 0)

    def _gorev_formu_temizle(self) -> None:
        self.gorev_hata_etiket.setVisible(False)
        self._secili_gorev_id = None
        self.gorev_baslik_input.clear()
        self.gorev_oda_input.clear()
        self.gorev_aciklama_input.clear()
        self.gorev_tarih.setDate(date_to_qdate(date.today()))
        self.gorev_durum_combo.setCurrentIndex(0)
        if self.gorev_sorumlu_combo.count() > 0:
            self.gorev_sorumlu_combo.setCurrentIndex(0)
        self.gorev_tablo.clearSelection()

    def _gorev_ekle(self) -> None:
        self.gorev_hata_etiket.setVisible(False)
        try:
            self._calisan_servisi.gorev_ekle(
                departman=self._aktif_departman,
                baslik=self.gorev_baslik_input.text(),
                aciklama=self.gorev_aciklama_input.text(),
                sorumlu_id=self.gorev_sorumlu_combo.currentData(),
                oda_no=self.gorev_oda_input.text(),
                durum=self.gorev_durum_combo.currentText(),
                tarih=qdate_to_date(self.gorev_tarih.date()).isoformat(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.gorev_hata_etiket.setText(str(hata))
            self.gorev_hata_etiket.setVisible(True)
            return
        self._gorev_formu_temizle()
        self._aktif_departman_verilerini_yukle()
        self.veri_degisti.emit()

    def _gorev_guncelle(self) -> None:
        self.gorev_hata_etiket.setVisible(False)
        if self._secili_gorev_id is None:
            self.gorev_hata_etiket.setText("Güncellemek için tablodan bir görev seçin.")
            self.gorev_hata_etiket.setVisible(True)
            return
        try:
            self._calisan_servisi.gorev_guncelle(
                gorev_id=self._secili_gorev_id,
                baslik=self.gorev_baslik_input.text(),
                aciklama=self.gorev_aciklama_input.text(),
                sorumlu_id=self.gorev_sorumlu_combo.currentData(),
                oda_no=self.gorev_oda_input.text(),
                durum=self.gorev_durum_combo.currentText(),
                tarih=qdate_to_date(self.gorev_tarih.date()).isoformat(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.gorev_hata_etiket.setText(str(hata))
            self.gorev_hata_etiket.setVisible(True)
            return
        self._aktif_departman_verilerini_yukle()
        self.veri_degisti.emit()

    def _gorev_sil(self) -> None:
        self.gorev_hata_etiket.setVisible(False)
        if self._secili_gorev_id is None:
            self.gorev_hata_etiket.setText("Silmek için tablodan bir görev seçin.")
            self.gorev_hata_etiket.setVisible(True)
            return
        onay = QMessageBox.question(
            self,
            "Görev Sil",
            "Seçili görev kaydını silmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        try:
            self._calisan_servisi.gorev_sil(self._secili_gorev_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.gorev_hata_etiket.setText(str(hata))
            self.gorev_hata_etiket.setVisible(True)
            return
        self._gorev_formu_temizle()
        self._aktif_departman_verilerini_yukle()
        self.veri_degisti.emit()

    def _personel_secildi(self) -> None:
        self.personel_hata_etiket.setVisible(False)
        satir = self.personel_tablo.currentRow()
        if satir < 0 or satir >= len(self._personeller):
            return
        p = self._personeller[satir]
        self._secili_personel_id = p.id
        self.p_ad_input.setText(p.ad_soyad)
        self.p_eposta_input.setText(p.eposta)
        self.p_tel_input.setText(p.telefon)
        dep_idx = self.p_departman_combo.findData(p.rol)
        if dep_idx >= 0:
            self.p_departman_combo.setCurrentIndex(dep_idx)
        self.p_vardiya_combo.setCurrentText(p.vardiya)
        self.p_sifre_input.clear()
        self.p_aktif_chk.setChecked(p.aktif)

    def _personel_formu_temizle(self) -> None:
        self.personel_hata_etiket.setVisible(False)
        self._secili_personel_id = None
        self.p_ad_input.clear()
        self.p_eposta_input.clear()
        self.p_tel_input.clear()
        self.p_sifre_input.clear()
        dep_idx = self.p_departman_combo.findData(self._aktif_departman)
        if dep_idx >= 0:
            self.p_departman_combo.setCurrentIndex(dep_idx)
        self.p_vardiya_combo.setCurrentIndex(0)
        self.p_aktif_chk.setChecked(True)
        self.personel_tablo.clearSelection()

    def _personel_ekle(self) -> None:
        self.personel_hata_etiket.setVisible(False)
        try:
            self._calisan_servisi.calisan_ekle(
                ad_soyad=self.p_ad_input.text(),
                eposta=self.p_eposta_input.text(),
                telefon=self.p_tel_input.text(),
                sifre=self.p_sifre_input.text(),
                departman=self.p_departman_combo.currentData(),
                vardiya=self.p_vardiya_combo.currentText(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.personel_hata_etiket.setText(str(hata))
            self.personel_hata_etiket.setVisible(True)
            return
        self._personel_formu_temizle()
        self._aktif_departman_verilerini_yukle()
        self.veri_degisti.emit()

    def _personel_guncelle(self) -> None:
        self.personel_hata_etiket.setVisible(False)
        if self._secili_personel_id is None:
            self.personel_hata_etiket.setText("Güncellemek için tablodan bir çalışan seçin.")
            self.personel_hata_etiket.setVisible(True)
            return
        try:
            self._calisan_servisi.calisan_guncelle(
                personel_id=self._secili_personel_id,
                ad_soyad=self.p_ad_input.text(),
                eposta=self.p_eposta_input.text(),
                telefon=self.p_tel_input.text(),
                departman=self.p_departman_combo.currentData(),
                vardiya=self.p_vardiya_combo.currentText(),
                aktif=self.p_aktif_chk.isChecked(),
                yeni_sifre=self.p_sifre_input.text(),
            )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.personel_hata_etiket.setText(str(hata))
            self.personel_hata_etiket.setVisible(True)
            return
        self._aktif_departman_verilerini_yukle()
        self.veri_degisti.emit()

    def _personel_sil(self) -> None:
        self.personel_hata_etiket.setVisible(False)
        if self._secili_personel_id is None:
            self.personel_hata_etiket.setText("Silmek için tablodan bir çalışan seçin.")
            self.personel_hata_etiket.setVisible(True)
            return
        onay = QMessageBox.question(
            self,
            "Çalışan Sil",
            "Seçili çalışanı silmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if onay != QMessageBox.StandardButton.Yes:
            return
        try:
            self._calisan_servisi.calisan_sil(self._secili_personel_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.personel_hata_etiket.setText(str(hata))
            self.personel_hata_etiket.setVisible(True)
            return
        self._personel_formu_temizle()
        self._aktif_departman_verilerini_yukle()
        self.veri_degisti.emit()
