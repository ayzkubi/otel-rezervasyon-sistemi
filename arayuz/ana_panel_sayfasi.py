from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon
from PyQt6.QtWidgets import (
    QDialog,
    QHeaderView,
    QListWidgetItem,
    QMessageBox,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from arayuz.ikonlar import nokta_pixmap, simge_olustur
from arayuz.rezervasyon_dialogu import RezervasyonDialogu
from arayuz.ui_yukleyici import (
    durum_renkleri,
    para_bicimle,
    rozet_hucresi,
    tarih_bicimle,
    ui_yukle,
)
from modeller.oda import Oda
from modeller.rezervasyon import Rezervasyon
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.musteri_servisi import MusteriServisi
from servisler.oda_servisi import OdaServisi
from servisler.rapor_servisi import RaporServisi
from servisler.rezervasyon_servisi import RezervasyonServisi


class AnaPanelSayfasi(QWidget):
    raporlara_git_istegi = pyqtSignal()
    rezervasyonlara_git_istegi = pyqtSignal()
    veri_degisti = pyqtSignal()

    _AY_ADLARI = (
        "",
        "Ocak",
        "Şubat",
        "Mart",
        "Nisan",
        "Mayıs",
        "Haziran",
        "Temmuz",
        "Ağustos",
        "Eylül",
        "Ekim",
        "Kasım",
        "Aralık",
    )

    def __init__(
        self,
        rapor_servisi: RaporServisi,
        kimlik_servisi: KimlikServisi,
        rezervasyon_servisi: RezervasyonServisi,
        oda_servisi: OdaServisi,
        musteri_servisi: MusteriServisi,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("ana_panel_sayfasi.ui", self)
        self._rapor_servisi = rapor_servisi
        self._kimlik_servisi = kimlik_servisi
        self._rezervasyon_servisi = rezervasyon_servisi
        self._oda_servisi = oda_servisi
        self._musteri_servisi = musteri_servisi
        self._bugun_girisler: list[Rezervasyon] = []

        self._ikonlari_ayarla()
        self._tablo_hazirla()
        self._grafikleri_hazirla()

        self.btn_yenile.clicked.connect(self.verileri_yenile)
        self.btn_yeni_rezervasyon.clicked.connect(self._yeni_rezervasyon_ac)
        self.bugun_giris_tablo.itemSelectionChanged.connect(self._tablo_secildi)
        self.hc_rezervasyon_combo.currentIndexChanged.connect(self._hizli_checkin_secim_guncelle)
        self.btn_hc_checkin.clicked.connect(self._hizli_checkin_yap)
        self.btn_hc_detay.clicked.connect(self._hizli_checkin_detay)

        self.kart_gelir.mousePressEvent = self._rapor_kartina_tiklandi
        self.kart_doluluk.mousePressEvent = self._rapor_kartina_tiklandi
        self.kart_giris.mousePressEvent = lambda _e: self.rezervasyonlara_git_istegi.emit()
        self.kart_cikis.mousePressEvent = lambda _e: self.rezervasyonlara_git_istegi.emit()

    def _ikonlari_ayarla(self) -> None:
        self.btn_yenile.setIconSize(QSize(16, 16))
        self.btn_yenile.setIcon(simge_olustur("yenile", "#24332C"))
        self.btn_yeni_rezervasyon.setIconSize(QSize(16, 16))
        self.btn_yeni_rezervasyon.setIcon(simge_olustur("ekle", "#FFFFFF"))

        self.ikon_doluluk.setPixmap(simge_olustur("rapor", "#7C8F85").pixmap(18, 18))
        self.ikon_giris.setPixmap(simge_olustur("giris_ok", "#7C8F85").pixmap(18, 18))
        self.ikon_cikis.setPixmap(simge_olustur("cikis", "#7C8F85").pixmap(18, 18))
        self.ikon_gelir.setPixmap(simge_olustur("trend", "#7C8F85").pixmap(18, 18))

    def _rapor_kartina_tiklandi(self, _event) -> None:
        if self._kimlik_servisi.aktif_kullanici and self._kimlik_servisi.aktif_kullanici.yonetici_mi:
            self.raporlara_git_istegi.emit()

    def _tablo_hazirla(self) -> None:
        self.bugun_giris_tablo.setColumnCount(6)
        self.bugun_giris_tablo.setHorizontalHeaderLabels(
            ["Rez. No", "Misafir", "Oda", "Giriş", "Çıkış", "Durum"]
        )
        self.bugun_giris_tablo.verticalHeader().setVisible(False)
        self.bugun_giris_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.bugun_giris_tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.uyarilar_listesi.setWordWrap(True)
        self.uyarilar_listesi.setIconSize(QSize(10, 10))
        self.uyarilar_listesi.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def _grafikleri_hazirla(self) -> None:
        self._sutun_fig = Figure(figsize=(4.6, 2.3), dpi=96)
        self._sutun_fig.patch.set_facecolor("#FFFFFF")
        self._sutun_canvas = FigureCanvas(self._sutun_fig)
        sutun_duzen = QVBoxLayout(self.yedi_gun_grafik_alani)
        sutun_duzen.setContentsMargins(0, 0, 0, 0)
        sutun_duzen.addWidget(self._sutun_canvas)

    def verileri_yenile(self) -> None:
        veri = self._rapor_servisi.ana_panel_verileri()
        aktif = self._kimlik_servisi.aktif_kullanici
        ad = aktif.ad_soyad if aktif else ""
        tarih_obj = veri["tarih"]
        tarih_metin = f"{tarih_obj.day} {self._AY_ADLARI[tarih_obj.month]} {tarih_obj.year}"
        self.lbl_hosgeldiniz.setText(f"Hoş geldiniz, {ad} — {tarih_metin}")

        self.lbl_doluluk_deger.setText(f"%{veri['doluluk_orani']:.1f}".replace(".", ","))
        self.pb_doluluk.setValue(int(round(veri["doluluk_orani"])))
        self.lbl_doluluk_alt.setText(f"{veri['dolu_oda']} / {veri['toplam_oda']} oda dolu")

        toplam_giris = veri["bugun_giris_sayisi"]
        tamam_giris = veri["tamamlanan_giris"]
        self.lbl_giris_deger.setText(str(toplam_giris))
        self.pb_giris.setValue(int(round((tamam_giris / toplam_giris) * 100)) if toplam_giris > 0 else 0)
        self.lbl_giris_alt.setText(f"{tamam_giris} tanesi tamamlandı")

        toplam_cikis = veri["bugun_cikis_sayisi"]
        tamam_cikis = veri["tamamlanan_cikis"]
        self.lbl_cikis_deger.setText(str(toplam_cikis))
        self.pb_cikis.setValue(int(round((tamam_cikis / toplam_cikis) * 100)) if toplam_cikis > 0 else 0)
        self.lbl_cikis_alt.setText(f"{tamam_cikis} tanesi tamamlandı")

        self.lbl_gelir_baslik.setText(f"{veri['ay_adi']} Ayı Geliri")
        self.lbl_gelir_deger.setText(para_bicimle(veri["aylik_gelir"]))
        self.lbl_gelir_alt.setText("İptal edilmeyen rezervasyonlar")

        self._oda_durumu_doldur(veri["oda_durum_ozeti"])
        self._yedi_gun_grafik_ciz(veri["son_7_gun_doluluk"])
        self._bugun_girisler = veri["bugun_girisler"]
        self._bugun_girisler_doldur(self._bugun_girisler)
        self._hizli_checkin_doldur(self._bugun_girisler)
        self._uyarilari_doldur(veri["uyarilar"])

    def _oda_durumu_doldur(self, ozet: dict[str, int]) -> None:
        toplam = max(1, ozet.get("Toplam", 0))
        self.lbl_toplam_oda_rozet.setText(f"{ozet.get('Toplam', 0)} Toplam Oda")

        eslemeler = [
            (Oda.DURUM_DOLU, self.lbl_od_dolu_sayi, self.pb_od_dolu),
            (Oda.DURUM_BOS, self.lbl_od_bos_sayi, self.pb_od_bos),
            (Oda.DURUM_TEMIZLIKTE, self.lbl_od_temizlik_sayi, self.pb_od_temizlik),
            (Oda.DURUM_BAKIMDA, self.lbl_od_bakim_sayi, self.pb_od_bakim),
        ]
        for durum, etiket, cubuk in eslemeler:
            sayi = ozet.get(durum, 0)
            yuzde = round((sayi / toplam) * 100.0, 1) if ozet.get("Toplam", 0) > 0 else 0.0
            etiket.setText(f"{sayi} oda (%{yuzde:.1f})".replace(".", ","))
            cubuk.setValue(int(round(yuzde)))

    def _yedi_gun_grafik_ciz(self, veriler: list[tuple[str, float]]) -> None:
        self._sutun_fig.clear()
        ax = self._sutun_fig.add_subplot(111)
        etiketler = [t for t, _ in veriler]
        degerler = [v for _, v in veriler]

        cubuklar = ax.bar(etiketler, degerler, color="#23533F", width=0.56, zorder=3)
        ax.set_ylim(0, 112)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=7.5, color="#697B72")
        ax.yaxis.grid(True, linestyle="--", alpha=0.45, color="#CBD6CE", zorder=0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_color("#DCE3DE")
        ax.tick_params(axis="x", labelsize=8, colors="#4B5D54", length=0)
        ax.tick_params(axis="y", length=0)

        for cubuk, deger in zip(cubuklar, degerler):
            ax.text(
                cubuk.get_x() + cubuk.get_width() / 2.0,
                deger + 3.5,
                f"{deger:.0f}",
                ha="center",
                va="bottom",
                fontsize=8,
                color="#182921",
                fontweight="bold",
            )
        self._sutun_fig.tight_layout(pad=0.8)
        self._sutun_canvas.draw()

    def _bugun_girisler_doldur(self, girisler: list[Rezervasyon]) -> None:
        self.bugun_giris_tablo.setRowCount(len(girisler))
        for satir, r in enumerate(girisler):
            no_oge = QTableWidgetItem(r.rezervasyon_no)
            no_oge.setData(Qt.ItemDataRole.UserRole, r.id)
            self.bugun_giris_tablo.setItem(satir, 0, no_oge)
            self.bugun_giris_tablo.setItem(satir, 1, QTableWidgetItem(r.musteri_ad_soyad))
            self.bugun_giris_tablo.setItem(satir, 2, QTableWidgetItem(r.oda_no))
            self.bugun_giris_tablo.setItem(satir, 3, QTableWidgetItem(tarih_bicimle(r.giris_tarihi)))
            self.bugun_giris_tablo.setItem(satir, 4, QTableWidgetItem(tarih_bicimle(r.cikis_tarihi)))
            if r.durum == Rezervasyon.DURUM_ONAYLANDI:
                etiket = "Giriş bekliyor"
                arka, yazi = ("#E3F0E8", "#1F4D3A")
            elif r.durum == Rezervasyon.DURUM_BEKLEMEDE:
                etiket = "Onay bekliyor"
                arka, yazi = durum_renkleri(etiket)
            else:
                etiket = r.durum
                arka, yazi = durum_renkleri(etiket)
            self.bugun_giris_tablo.setItem(satir, 5, rozet_hucresi(etiket, arka, yazi))

    def _hizli_checkin_doldur(self, girisler: list[Rezervasyon]) -> None:
        secili_id = self.hc_rezervasyon_combo.currentData()
        self.hc_rezervasyon_combo.blockSignals(True)
        self.hc_rezervasyon_combo.clear()
        for r in girisler:
            self.hc_rezervasyon_combo.addItem(
                f"{r.rezervasyon_no} · {r.musteri_ad_soyad} (Oda {r.oda_no})",
                r.id,
            )
        idx = self.hc_rezervasyon_combo.findData(secili_id)
        if idx >= 0:
            self.hc_rezervasyon_combo.setCurrentIndex(idx)
        self.hc_rezervasyon_combo.blockSignals(False)
        self._hizli_checkin_secim_guncelle()

    def _tablo_secildi(self) -> None:
        satir = self.bugun_giris_tablo.currentRow()
        if satir < 0 or satir >= len(self._bugun_girisler):
            return
        rez_id = self._bugun_girisler[satir].id
        idx = self.hc_rezervasyon_combo.findData(rez_id)
        if idx >= 0:
            self.hc_rezervasyon_combo.setCurrentIndex(idx)

    def _secili_hizli_rezervasyon(self) -> Rezervasyon | None:
        rez_id = self.hc_rezervasyon_combo.currentData()
        for r in self._bugun_girisler:
            if r.id == rez_id:
                return r
        return None

    def _hizli_checkin_secim_guncelle(self) -> None:
        r = self._secili_hizli_rezervasyon()
        if r is None:
            self.hc_giris_input.setText("-")
            self.hc_cikis_input.setText("-")
            self.lbl_hc_bilgi.setText("Bugün için giriş yapacak rezervasyon bulunmuyor.")
            self.btn_hc_checkin.setEnabled(False)
            self.btn_hc_detay.setEnabled(False)
            return
        self.hc_giris_input.setText(tarih_bicimle(r.giris_tarihi))
        self.hc_cikis_input.setText(tarih_bicimle(r.cikis_tarihi))
        self.lbl_hc_bilgi.setText(
            f"Oda {r.oda_no} ({r.oda_tipi_adi}) · Durum: {r.durum} · Ödeme: {r.odeme_durumu}"
        )
        self.btn_hc_checkin.setEnabled(r.durum == Rezervasyon.DURUM_ONAYLANDI)
        self.btn_hc_detay.setEnabled(True)

    def _hizli_checkin_yap(self) -> None:
        r = self._secili_hizli_rezervasyon()
        if r is None:
            return
        try:
            self._rezervasyon_servisi.check_in_yap(r.id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Check-in Engellendi", str(hata))
            return
        QMessageBox.information(
            self,
            "Check-in Tamamlandı",
            f"{r.rezervasyon_no} ({r.musteri_ad_soyad}) için check-in yapıldı. Oda {r.oda_no} 'Dolu' durumuna geçti.",
        )
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _hizli_checkin_detay(self) -> None:
        r = self._secili_hizli_rezervasyon()
        if r is None:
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

    def _yeni_rezervasyon_ac(self) -> None:
        dialog = RezervasyonDialogu(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.verileri_yenile()
            self.veri_degisti.emit()

    def _uyarilari_doldur(self, uyarilar: list[dict[str, str]]) -> None:
        self.uyarilar_listesi.clear()
        nokta_renk = {
            "kritik": "#C43E3E",
            "uyari": "#C28B2E",
            "bilgi": "#23533F",
        }
        for u in uyarilar:
            oge = QListWidgetItem(u["mesaj"])
            oge.setIcon(QIcon(nokta_pixmap(nokta_renk.get(u["tur"], "#54665D"), 10)))
            oge.setForeground(QColor("#24332C"))
            self.uyarilar_listesi.addItem(oge)
