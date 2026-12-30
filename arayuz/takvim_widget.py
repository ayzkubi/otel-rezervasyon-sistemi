from datetime import date, timedelta
from PyQt6.QtCore import QPoint, QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPen
from PyQt6.QtWidgets import QDialog, QWidget
from arayuz.odeme_dialogu import OdemeDialogu
from arayuz.rezervasyon_dialogu import RezervasyonDialogu
from arayuz.ui_yukleyici import para_bicimle, tarih_bicimle, ui_yukle
from modeller.oda import Oda
from modeller.rezervasyon import Rezervasyon
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.kimlik_servisi import KimlikServisi
from servisler.musteri_servisi import MusteriServisi
from servisler.oda_servisi import OdaServisi
from servisler.rezervasyon_servisi import RezervasyonServisi


class TakvimWidget(QWidget):
    bos_hucre_cift_tiklandi = pyqtSignal(int, object)
    rezervasyon_cift_tiklandi = pyqtSignal(int)
    rezervasyon_tiklandi = pyqtSignal(int)
    hucre_tiklandi = pyqtSignal(int, object)

    _GUN_ADLARI = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
    _SOL_GENISLIK = 160
    _BASLIK_YUKSEKLIK = 46
    _SATIR_YUKSEKLIK = 36
    _GUN_SAYISI = 14

    def __init__(self, parent=None):
        super().__init__(parent)
        self._baslangic_tarihi = date.today() - timedelta(days=2)
        self._odalar: list[Oda] = []
        self._rezervasyonlar: list[Rezervasyon] = []
        self._oda_rezervasyon_haritasi: dict[int, list[Rezervasyon]] = {}
        self._secili_rezervasyon_id: int | None = None
        self._secili_oda_id: int | None = None
        self.setMinimumHeight(320)

    def verileri_ayarla(
        self,
        baslangic_tarihi: date,
        odalar: list[Oda],
        rezervasyonlar: list[Rezervasyon],
    ) -> None:
        self._baslangic_tarihi = baslangic_tarihi
        self._odalar = odalar
        self._rezervasyonlar = rezervasyonlar
        harita: dict[int, list[Rezervasyon]] = {}
        for rez in rezervasyonlar:
            harita.setdefault(rez.oda_id, []).append(rez)
        self._oda_rezervasyon_haritasi = harita
        toplam_yukseklik = max(
            320,
            self._BASLIK_YUKSEKLIK + len(odalar) * self._SATIR_YUKSEKLIK + 12,
        )
        self.setMinimumHeight(toplam_yukseklik)
        self.setMinimumWidth(self._SOL_GENISLIK + self._GUN_SAYISI * 62)
        self.update()

    def _gun_genisligi(self) -> float:
        return max(58.0, (self.width() - self._SOL_GENISLIK) / self._GUN_SAYISI)

    def _rezervasyon_renkleri(self, rez: Rezervasyon) -> tuple[QColor, QColor]:
        if rez.odeme_durumu in (Rezervasyon.ODEME_BEKLIYOR, Rezervasyon.ODEME_KISMI):
            return QColor("#DC2626"), QColor("#FFFFFF")
        if rez.durum == Rezervasyon.DURUM_BEKLEMEDE:
            return QColor("#FACC15"), QColor("#1B2A4A")
        if rez.durum == Rezervasyon.DURUM_KONAKLIYOR:
            return QColor("#2E9E5B"), QColor("#FFFFFF")
        if rez.durum == Rezervasyon.DURUM_ONAYLANDI:
            return QColor("#2B7DE9"), QColor("#FFFFFF")
        return QColor("#64748B"), QColor("#FFFFFF")

    def _cubuk_dikdortgeni(self, satir_idx: int, rez: Rezervasyon, gun_w: float) -> QRect | None:
        bitis_tarihi = self._baslangic_tarihi + timedelta(days=self._GUN_SAYISI - 1)
        gorunen_son_gece = rez.cikis_tarihi - timedelta(days=1)
        if gorunen_son_gece < self._baslangic_tarihi or rez.giris_tarihi > bitis_tarihi:
            return None
        bas_idx = max(0, (rez.giris_tarihi - self._baslangic_tarihi).days)
        bit_idx = min(self._GUN_SAYISI - 1, (gorunen_son_gece - self._baslangic_tarihi).days)
        if bit_idx < bas_idx:
            return None
        y = self._BASLIK_YUKSEKLIK + satir_idx * self._SATIR_YUKSEKLIK
        x = int(self._SOL_GENISLIK + bas_idx * gun_w) + 3
        w = int((bit_idx - bas_idx + 1) * gun_w) - 6
        return QRect(x, y + 5, max(24, w), self._SATIR_YUKSEKLIK - 10)

    def paintEvent(self, event) -> None:
        ressam = QPainter(self)
        ressam.setRenderHint(QPainter.RenderHint.Antialiasing)
        klip = event.rect()
        ressam.fillRect(klip, QColor("#FFFFFF"))

        gun_w = self._gun_genisligi()
        bugun = date.today()
        toplam_satir_h = self._BASLIK_YUKSEKLIK + len(self._odalar) * self._SATIR_YUKSEKLIK

        ilk_satir = max(0, (klip.top() - self._BASLIK_YUKSEKLIK) // self._SATIR_YUKSEKLIK)
        son_satir = min(
            len(self._odalar),
            max(0, (klip.bottom() - self._BASLIK_YUKSEKLIK) // self._SATIR_YUKSEKLIK + 1),
        )

        baslik_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        normal_font = QFont("Segoe UI", 9)
        kucuk_font = QFont("Segoe UI", 8)
        cizgi_kalem = QPen(QColor("#E2E8F0"), 1)

        bugun_idx = (bugun - self._baslangic_tarihi).days
        if 0 <= bugun_idx < self._GUN_SAYISI:
            bx = int(self._SOL_GENISLIK + bugun_idx * gun_w)
            ressam.fillRect(bx, klip.top(), int(gun_w), klip.height(), QColor("#EDF4EF"))

        if klip.top() < self._BASLIK_YUKSEKLIK:
            ressam.fillRect(0, 0, self.width(), self._BASLIK_YUKSEKLIK, QColor("#F3F6F4"))
            if 0 <= bugun_idx < self._GUN_SAYISI:
                bx = int(self._SOL_GENISLIK + bugun_idx * gun_w)
                ressam.fillRect(bx, 0, int(gun_w), self._BASLIK_YUKSEKLIK, QColor("#DCE8E0"))
            ressam.setPen(QColor("#182921"))
            ressam.setFont(baslik_font)
            ressam.drawText(
                QRect(10, 0, self._SOL_GENISLIK - 14, self._BASLIK_YUKSEKLIK),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                "Oda",
            )
            for gun_idx in range(self._GUN_SAYISI):
                gun = self._baslangic_tarihi + timedelta(days=gun_idx)
                x = int(self._SOL_GENISLIK + gun_idx * gun_w)
                w = int(gun_w)
                ressam.setPen(QColor("#1F4D3A") if gun == bugun else QColor("#54665D"))
                ressam.setFont(kucuk_font)
                ressam.drawText(
                    QRect(x, 4, w, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    self._GUN_ADLARI[gun.weekday()],
                )
                ressam.setFont(baslik_font)
                ressam.drawText(
                    QRect(x, 22, w, 20),
                    Qt.AlignmentFlag.AlignCenter,
                    gun.strftime("%d"),
                )
            ressam.setPen(cizgi_kalem)
            ressam.drawLine(0, self._BASLIK_YUKSEKLIK, self.width(), self._BASLIK_YUKSEKLIK)

        ressam.setPen(cizgi_kalem)
        cizgi_ust = max(0, klip.top())
        cizgi_alt = min(toplam_satir_h, klip.bottom() + 1)
        ressam.drawLine(self._SOL_GENISLIK, cizgi_ust, self._SOL_GENISLIK, cizgi_alt)
        for gun_idx in range(self._GUN_SAYISI + 1):
            x = int(self._SOL_GENISLIK + gun_idx * gun_w)
            ressam.drawLine(x, cizgi_ust, x, cizgi_alt)

        for satir_idx in range(ilk_satir, son_satir):
            oda = self._odalar[satir_idx]
            y = self._BASLIK_YUKSEKLIK + satir_idx * self._SATIR_YUKSEKLIK
            if oda.id == self._secili_oda_id and self._secili_rezervasyon_id is None:
                ressam.fillRect(0, y, self._SOL_GENISLIK, self._SATIR_YUKSEKLIK, QColor("#E1ECE5"))

            ressam.setPen(cizgi_kalem)
            ressam.drawLine(0, y + self._SATIR_YUKSEKLIK, self.width(), y + self._SATIR_YUKSEKLIK)

            ressam.setFont(normal_font)
            ressam.setPen(QColor("#1F2937"))
            etiket = f"{oda.oda_no} - {oda.oda_tipi_adi}"
            ressam.drawText(
                QRect(10, y, self._SOL_GENISLIK - 14, self._SATIR_YUKSEKLIK),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                etiket,
            )

            if oda.durum == Oda.DURUM_BAKIMDA:
                bas_idx = max(0, bugun_idx) if bugun_idx < self._GUN_SAYISI else 0
                bit_idx = min(self._GUN_SAYISI, bas_idx + 3)
                if bit_idx > bas_idx:
                    bx = int(self._SOL_GENISLIK + bas_idx * gun_w) + 3
                    bw = int((bit_idx - bas_idx) * gun_w) - 6
                    dikdortgen = QRect(bx, y + 5, max(40, bw), self._SATIR_YUKSEKLIK - 10)
                    ressam.setBrush(QColor("#94A3B8"))
                    ressam.setPen(Qt.PenStyle.NoPen)
                    ressam.drawRoundedRect(dikdortgen, 5, 5)
                    ressam.setPen(QColor("#FFFFFF"))
                    ressam.setFont(baslik_font)
                    ressam.drawText(
                        dikdortgen.adjusted(6, 0, -6, 0),
                        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                        "BAKIM",
                    )

            for rez in self._oda_rezervasyon_haritasi.get(oda.id, ()):
                alan = self._cubuk_dikdortgeni(satir_idx, rez, gun_w)
                if alan is None:
                    continue
                arka_renk, yazi_renk = self._rezervasyon_renkleri(rez)
                ressam.setBrush(arka_renk)
                if rez.id == self._secili_rezervasyon_id:
                    ressam.setPen(QPen(QColor("#1B2A4A"), 2))
                else:
                    ressam.setPen(Qt.PenStyle.NoPen)
                ressam.drawRoundedRect(alan, 5, 5)
                ressam.setPen(yazi_renk)
                ressam.setFont(baslik_font)
                ressam.drawText(
                    alan.adjusted(8, 0, -6, 0),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    rez.musteri_ad_soyad,
                )

        ressam.end()

    def _hucre_bul(self, nokta: QPoint) -> tuple[int, Oda, date] | None:
        if nokta.x() < self._SOL_GENISLIK or nokta.y() < self._BASLIK_YUKSEKLIK:
            return None
        satir_idx = (nokta.y() - self._BASLIK_YUKSEKLIK) // self._SATIR_YUKSEKLIK
        if satir_idx < 0 or satir_idx >= len(self._odalar):
            return None
        gun_idx = int((nokta.x() - self._SOL_GENISLIK) // self._gun_genisligi())
        if gun_idx < 0 or gun_idx >= self._GUN_SAYISI:
            return None
        return satir_idx, self._odalar[satir_idx], self._baslangic_tarihi + timedelta(days=gun_idx)

    def _rezervasyon_bul(self, nokta: QPoint) -> Rezervasyon | None:
        if nokta.x() < self._SOL_GENISLIK or nokta.y() < self._BASLIK_YUKSEKLIK:
            return None
        satir_idx = (nokta.y() - self._BASLIK_YUKSEKLIK) // self._SATIR_YUKSEKLIK
        if satir_idx < 0 or satir_idx >= len(self._odalar):
            return None
        oda = self._odalar[satir_idx]
        gun_w = self._gun_genisligi()
        for rez in self._oda_rezervasyon_haritasi.get(oda.id, ()):
            alan = self._cubuk_dikdortgeni(satir_idx, rez, gun_w)
            if alan is not None and alan.contains(nokta):
                return rez
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        nokta = event.position().toPoint()
        rez = self._rezervasyon_bul(nokta)
        if rez is not None:
            self._secili_rezervasyon_id = rez.id
            self._secili_oda_id = rez.oda_id
            self.update()
            self.rezervasyon_tiklandi.emit(rez.id)
            return
        hucre = self._hucre_bul(nokta)
        if hucre is not None:
            _, oda, gun = hucre
            self._secili_rezervasyon_id = None
            self._secili_oda_id = oda.id
            self.update()
            self.hucre_tiklandi.emit(oda.id, gun)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        nokta = event.position().toPoint()
        rez = self._rezervasyon_bul(nokta)
        if rez is not None:
            self.rezervasyon_cift_tiklandi.emit(rez.id)
            return
        hucre = self._hucre_bul(nokta)
        if hucre is not None:
            _, oda, gun = hucre
            if oda.durum != Oda.DURUM_BAKIMDA:
                self.bos_hucre_cift_tiklandi.emit(oda.id, gun)


class DolulukTakvimiSayfasi(QWidget):
    veri_degisti = pyqtSignal()

    def __init__(
        self,
        rezervasyon_servisi: RezervasyonServisi,
        oda_servisi: OdaServisi,
        musteri_servisi: MusteriServisi,
        kimlik_servisi: KimlikServisi,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("doluluk_takvimi_sayfasi.ui", self)
        self._rezervasyon_servisi = rezervasyon_servisi
        self._oda_servisi = oda_servisi
        self._musteri_servisi = musteri_servisi
        self._kimlik_servisi = kimlik_servisi
        self._baslangic_tarihi = date.today() - timedelta(days=2)
        self._secili_rezervasyon_id: int | None = None

        self.takvim_widget = TakvimWidget()
        self.takvim_duzen.addWidget(self.takvim_widget)

        self.durum_filtre.addItems(
            [
                "Tüm Odalar",
                "Rezerveli / Dolu",
                "Ödeme Eksik / Kısmi",
                "Müsait / Boş",
                "Temizlikte",
                "Bakımda",
            ]
        )
        self.btn_detay_duzenle.setVisible(False)
        self.btn_detay_odeme.setVisible(False)

        self.btn_onceki.clicked.connect(self._onceki_aralik)
        self.btn_sonraki.clicked.connect(self._sonraki_aralik)
        self.btn_bugun.clicked.connect(self._bugune_git)
        self.btn_yeni_rezervasyon.clicked.connect(self._yeni_rezervasyon)
        self.oda_arama_input.textChanged.connect(self.verileri_yenile)
        self.oda_tipi_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.kat_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.durum_filtre.currentIndexChanged.connect(self.verileri_yenile)
        self.btn_filtre_temizle.clicked.connect(self._filtreleri_temizle)

        self.btn_detay_duzenle.clicked.connect(self._secili_rezervasyonu_duzenle)
        self.btn_detay_odeme.clicked.connect(self._secili_rezervasyon_odeme)

        self.takvim_widget.bos_hucre_cift_tiklandi.connect(self._bos_hucreden_rezervasyon)
        self.takvim_widget.rezervasyon_cift_tiklandi.connect(self._rezervasyon_duzenle)
        self.takvim_widget.rezervasyon_tiklandi.connect(self._rezervasyon_detayini_goster)
        self.takvim_widget.hucre_tiklandi.connect(self._oda_detayini_goster)

    def _onceki_aralik(self) -> None:
        self._baslangic_tarihi -= timedelta(days=7)
        self.verileri_yenile()

    def _sonraki_aralik(self) -> None:
        self._baslangic_tarihi += timedelta(days=7)
        self.verileri_yenile()

    def _bugune_git(self) -> None:
        self._baslangic_tarihi = date.today() - timedelta(days=2)
        self.verileri_yenile()

    def _filtreleri_temizle(self) -> None:
        self.oda_arama_input.blockSignals(True)
        self.oda_tipi_filtre.blockSignals(True)
        self.kat_filtre.blockSignals(True)
        self.durum_filtre.blockSignals(True)
        self.oda_arama_input.clear()
        self.oda_tipi_filtre.setCurrentIndex(0)
        self.kat_filtre.setCurrentIndex(0)
        self.durum_filtre.setCurrentIndex(0)
        self.oda_arama_input.blockSignals(False)
        self.oda_tipi_filtre.blockSignals(False)
        self.kat_filtre.blockSignals(False)
        self.durum_filtre.blockSignals(False)
        self.verileri_yenile()

    def verileri_yenile(self) -> None:
        secili_tip = self.oda_tipi_filtre.currentData()
        tipler = self._oda_servisi.oda_tiplerini_listele()
        self.oda_tipi_filtre.blockSignals(True)
        self.oda_tipi_filtre.clear()
        self.oda_tipi_filtre.addItem("Tüm Tipler", None)
        for tip in tipler:
            self.oda_tipi_filtre.addItem(tip.ad, tip.id)
        idx = self.oda_tipi_filtre.findData(secili_tip)
        self.oda_tipi_filtre.setCurrentIndex(idx if idx >= 0 else 0)
        self.oda_tipi_filtre.blockSignals(False)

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

        bitis = self._baslangic_tarihi + timedelta(days=TakvimWidget._GUN_SAYISI - 1)
        self.lbl_tarih_araligi.setText(
            f"{self._baslangic_tarihi.strftime('%d.%m')} – {bitis.strftime('%d.%m.%Y')}"
        )

        oda_tipi_id = self.oda_tipi_filtre.currentData()
        kat = self.kat_filtre.currentData()
        arama = self.oda_arama_input.text().strip()
        durum_secim = self.durum_filtre.currentText()

        odalar = self._oda_servisi.odalari_listele(
            arama=arama,
            oda_tipi_id=oda_tipi_id,
            kat=kat,
            sadece_aktif=True,
        )
        rezervasyonlar = self._rezervasyon_servisi.takvim_rezervasyonlari_getir(
            baslangic=self._baslangic_tarihi,
            bitis=bitis,
            oda_tipi_id=oda_tipi_id,
            kat=kat,
        )

        rezerveli_oda_idler = {r.oda_id for r in rezervasyonlar}
        eksik_odeme_oda_idler = {
            r.oda_id
            for r in rezervasyonlar
            if r.odeme_durumu in (Rezervasyon.ODEME_BEKLIYOR, Rezervasyon.ODEME_KISMI)
        }
        if durum_secim == "Rezerveli / Dolu":
            odalar = [o for o in odalar if o.id in rezerveli_oda_idler or o.durum == Oda.DURUM_DOLU]
        elif durum_secim == "Ödeme Eksik / Kısmi":
            odalar = [o for o in odalar if o.id in eksik_odeme_oda_idler]
        elif durum_secim == "Müsait / Boş":
            odalar = [
                o for o in odalar
                if o.id not in rezerveli_oda_idler and o.durum == Oda.DURUM_BOS
            ]
        elif durum_secim == "Temizlikte":
            odalar = [o for o in odalar if o.durum == Oda.DURUM_TEMIZLIKTE]
        elif durum_secim == "Bakımda":
            odalar = [o for o in odalar if o.durum == Oda.DURUM_BAKIMDA]

        self.lbl_oda_sayisi.setText(f"{len(odalar)} oda")
        self.takvim_widget.verileri_ayarla(self._baslangic_tarihi, odalar, rezervasyonlar)

        if self._secili_rezervasyon_id is not None:
            self._rezervasyon_detayini_goster(self._secili_rezervasyon_id)

    def _rezervasyon_detayini_goster(self, rezervasyon_id: int) -> None:
        try:
            detay = self._rezervasyon_servisi.rezervasyon_detay_getir(rezervasyon_id)
        except (IsKuraliHatasi, YetkiHatasi):
            return
        self._secili_rezervasyon_id = rezervasyon_id
        rez = detay["rezervasyon"]
        musteri = detay["musteri"]
        oda = detay["oda"]
        hizmetler = detay["hizmetler"]

        self.lbl_detay_baslik.setText(
            f"{rez.rezervasyon_no} · {musteri.ad_soyad if musteri else rez.musteri_ad_soyad}"
        )
        self.lbl_detay_sure.setText(detay["konaklama_ozeti"])

        hizmet_metin = ", ".join(h.hizmet_adi for h in hizmetler) if hizmetler else "Yok"
        self.lbl_detay_sol.setText(
            f"Misafir: {musteri.ad_soyad if musteri else rez.musteri_ad_soyad} ({musteri.uyruk if musteri else '-'})\n"
            f"Telefon: {musteri.telefon if musteri else '-'} · Kimlik: {musteri.tc_pasaport_no if musteri else '-'}\n"
            f"Oda: {oda.oda_no} ({oda.oda_tipi_adi}, {oda.kat}. Kat · {oda.durum})"
        )
        self.lbl_detay_orta.setText(
            f"Tarih: {tarih_bicimle(rez.giris_tarihi)} – {tarih_bicimle(rez.cikis_tarihi)} ({rez.gece_sayisi} gece)\n"
            f"Kişi: {rez.yetiskin_sayisi} yetişkin, {rez.cocuk_sayisi} çocuk · Durum: {rez.durum}\n"
            f"Ek Hizmetler: {hizmet_metin}"
        )
        self.lbl_detay_sag.setText(
            f"Toplam Tutar: {para_bicimle(rez.toplam_tutar)}\n"
            f"Ödenen: {para_bicimle(rez.odenen_tutar)} · Kalan: {para_bicimle(rez.kalan_tutar)} ({rez.odeme_durumu})\n"
            f"Not: {rez.notlar or '-'}"
        )

        duzenlenebilir = rez.durum not in (Rezervasyon.DURUM_TAMAMLANDI, Rezervasyon.DURUM_IPTAL)
        self.btn_detay_duzenle.setVisible(duzenlenebilir)
        self.btn_detay_odeme.setVisible(rez.durum != Rezervasyon.DURUM_IPTAL)

    def _oda_detayini_goster(self, oda_id: int, tarih: date) -> None:
        self._secili_rezervasyon_id = None
        oda = self._oda_servisi.oda_getir(oda_id)
        if oda is None:
            return
        self.lbl_detay_baslik.setText(f"Oda {oda.oda_no} — {oda.oda_tipi_adi}")
        self.lbl_detay_sure.setText(f"Seçili tarih: {tarih_bicimle(tarih)} · Durum: {oda.durum}")
        self.lbl_detay_sol.setText(
            f"Kat: {oda.kat}. Kat · Kapasite: {oda.kapasite} kişi\n"
            f"Gecelik Taban Fiyat: {para_bicimle(oda.gecelik_fiyat)}"
        )
        self.lbl_detay_orta.setText(
            f"Özellikler: {oda.ozellikler or '-'}\n"
            f"Durum: {oda.durum}"
        )
        self.lbl_detay_sag.setText(
            "Bu tarih için yeni rezervasyon oluşturmak üzere boş hücreye çift tıklayabilirsiniz."
            if oda.durum != Oda.DURUM_BAKIMDA
            else "Oda şu anda bakımda olduğu için rezervasyon oluşturulamaz."
        )
        self.btn_detay_duzenle.setVisible(False)
        self.btn_detay_odeme.setVisible(False)

    def _secili_rezervasyonu_duzenle(self) -> None:
        if self._secili_rezervasyon_id is not None:
            self._rezervasyon_duzenle(self._secili_rezervasyon_id)

    def _secili_rezervasyon_odeme(self) -> None:
        if self._secili_rezervasyon_id is None:
            return
        dialog = OdemeDialogu(
            rezervasyon_id=self._secili_rezervasyon_id,
            rezervasyon_servisi=self._rezervasyon_servisi,
            kimlik_servisi=self._kimlik_servisi,
            parent=self,
        )
        dialog.exec()
        self.verileri_yenile()
        self.veri_degisti.emit()

    def _yeni_rezervasyon(self) -> None:
        dialog = RezervasyonDialogu(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.verileri_yenile()
            self.veri_degisti.emit()

    def _bos_hucreden_rezervasyon(self, oda_id: int, giris_tarihi: date) -> None:
        dialog = RezervasyonDialogu(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            varsayilan_oda_id=oda_id,
            varsayilan_giris=giris_tarihi,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.verileri_yenile()
            self.veri_degisti.emit()

    def _rezervasyon_duzenle(self, rezervasyon_id: int) -> None:
        rez = self._rezervasyon_servisi.rezervasyon_getir(rezervasyon_id)
        if rez is None or rez.durum in (Rezervasyon.DURUM_TAMAMLANDI, Rezervasyon.DURUM_IPTAL):
            return
        dialog = RezervasyonDialogu(
            rezervasyon_servisi=self._rezervasyon_servisi,
            oda_servisi=self._oda_servisi,
            musteri_servisi=self._musteri_servisi,
            rezervasyon_id=rezervasyon_id,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.verileri_yenile()
            self.veri_degisti.emit()
