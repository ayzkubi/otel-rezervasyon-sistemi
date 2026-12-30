from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QDialog, QMessageBox
from arayuz.ikonlar import marka_logo_pixmap
from arayuz.ui_yukleyici import ui_yukle
from modeller.kisi import Personel
from servisler.hatalar import IsKuraliHatasi
from servisler.kimlik_servisi import KimlikServisi


class KayitDialogu(QDialog):
    def __init__(self, kimlik_servisi: KimlikServisi, parent=None):
        super().__init__(parent)
        ui_yukle("kayit_dialogu.ui", self)
        self._kimlik_servisi = kimlik_servisi
        self._olusturulan: Personel | None = None

        self.rol_combo.addItem("Resepsiyon Görevlisi", "resepsiyon")
        self.rol_combo.addItem("Otel Yöneticisi", "yonetici")
        for rol in Personel.DEPARTMAN_ROLLERI:
            self.rol_combo.addItem(Personel.ROL_ETIKETLERI[rol], rol)
        self.hata_etiketi.setVisible(False)

        self.btn_kayit_ol.clicked.connect(self._kayit_ol)
        self.btn_iptal.clicked.connect(self.reject)
        self.sifre_tekrar_input.returnPressed.connect(self._kayit_ol)

    @property
    def olusturulan_personel(self) -> Personel | None:
        return self._olusturulan

    def _kayit_ol(self) -> None:
        self.hata_etiketi.setVisible(False)
        try:
            personel = self._kimlik_servisi.kayit_ol(
                ad_soyad=self.ad_soyad_input.text(),
                eposta=self.eposta_input.text(),
                telefon=self.telefon_input.text(),
                sifre=self.sifre_input.text(),
                sifre_tekrar=self.sifre_tekrar_input.text(),
                rol=self.rol_combo.currentData(),
            )
        except IsKuraliHatasi as hata:
            self.hata_etiketi.setText(str(hata))
            self.hata_etiketi.setVisible(True)
            return

        self._olusturulan = personel
        self.accept()


class GirisPenceresi(QDialog):
    def __init__(self, kimlik_servisi: KimlikServisi, parent=None):
        super().__init__(parent)
        ui_yukle("giris_penceresi.ui", self)
        self._kimlik_servisi = kimlik_servisi
        self._giris_yapan: Personel | None = None
        self._ayarlar = QSettings("OTELRYS", "OtelRezervasyonSistemi")

        self.giris_logo_etiket.setPixmap(marka_logo_pixmap(162, 134))
        self.hata_etiketi.setVisible(False)
        self._hatirlanan_kullaniciyi_yukle()

        self.giris_buton.clicked.connect(self._giris_yap)
        self.kayit_ol_buton.clicked.connect(self._kayit_ac)
        self.sifre_input.returnPressed.connect(self._giris_yap)
        self.kullanici_adi_input.returnPressed.connect(self.sifre_input.setFocus)

    @property
    def giris_yapan(self) -> Personel | None:
        return self._giris_yapan

    def _hatirlanan_kullaniciyi_yukle(self) -> None:
        hatirla = self._ayarlar.value("giris/beni_hatirla", False, type=bool)
        giris_bilgisi = self._ayarlar.value("giris/kullanici_adi", "", type=str)
        if hatirla and giris_bilgisi:
            self.kullanici_adi_input.setText(giris_bilgisi)
            self.beni_hatirla_check.setChecked(True)
            self.sifre_input.setFocus()
        else:
            self.kullanici_adi_input.setFocus()

    def _kayit_ac(self) -> None:
        self.hata_etiketi.setVisible(False)
        dialog = KayitDialogu(self._kimlik_servisi, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.olusturulan_personel:
            yeni = dialog.olusturulan_personel
            QMessageBox.information(
                self,
                "Hesap Oluşturuldu",
                f"Hesabınız başarıyla oluşturuldu.\n"
                f"E-posta ({yeni.eposta}) veya telefon numaranız ({yeni.telefon}) ile giriş yapabilirsiniz.",
            )
            self.kullanici_adi_input.setText(yeni.eposta)
            self.sifre_input.clear()
            self.sifre_input.setFocus()

    def _giris_yap(self) -> None:
        giris_bilgisi = self.kullanici_adi_input.text().strip()
        sifre = self.sifre_input.text()
        self.hata_etiketi.setVisible(False)

        try:
            personel = self._kimlik_servisi.giris_yap(giris_bilgisi, sifre)
        except IsKuraliHatasi as hata:
            self.hata_etiketi.setText(str(hata))
            self.hata_etiketi.setVisible(True)
            self.sifre_input.clear()
            self.sifre_input.setFocus()
            return

        if self.beni_hatirla_check.isChecked():
            self._ayarlar.setValue("giris/beni_hatirla", True)
            self._ayarlar.setValue("giris/kullanici_adi", giris_bilgisi)
        else:
            self._ayarlar.setValue("giris/beni_hatirla", False)
            self._ayarlar.remove("giris/kullanici_adi")

        self._giris_yapan = personel
        self.accept()
