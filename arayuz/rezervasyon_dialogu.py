from datetime import date, timedelta
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QMessageBox,
    QSpinBox,
    QWidget,
)
from arayuz.musteri_sayfasi import HizliMusteriDialogu
from arayuz.ui_yukleyici import (
    date_to_qdate,
    para_bicimle,
    qdate_to_date,
    ui_yukle,
)
from modeller.oda import Oda
from modeller.rezervasyon import EkHizmet, Odeme, Rezervasyon
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.musteri_servisi import MusteriServisi
from servisler.oda_servisi import OdaServisi
from servisler.rezervasyon_servisi import RezervasyonServisi


class RezervasyonDialogu(QDialog):
    def __init__(
        self,
        rezervasyon_servisi: RezervasyonServisi,
        oda_servisi: OdaServisi,
        musteri_servisi: MusteriServisi,
        rezervasyon_id: int | None = None,
        varsayilan_oda_id: int | None = None,
        varsayilan_giris: date | None = None,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("rezervasyon_dialogu.ui", self)
        self._rezervasyon_servisi = rezervasyon_servisi
        self._oda_servisi = oda_servisi
        self._musteri_servisi = musteri_servisi
        self._rezervasyon_id = rezervasyon_id
        self._mevcut_rezervasyon: Rezervasyon | None = None
        self._hizmet_kontrolleri: list[tuple[EkHizmet, QCheckBox, QSpinBox | None]] = []
        self._yukleniyor = True

        self.pesinat_turu_combo.addItems(list(Odeme.GECERLI_TURLER))
        self.durum_combo.addItems([Rezervasyon.DURUM_ONAYLANDI, Rezervasyon.DURUM_BEKLEMEDE])
        self.uyari_etiketi.setVisible(False)

        self._musterileri_yukle()
        self._oda_tiplerini_yukle()
        self._ek_hizmetleri_olustur()

        bugun = date.today()
        giris = varsayilan_giris or bugun
        self.giris_tarih.setDate(date_to_qdate(giris))
        self.cikis_tarih.setDate(date_to_qdate(giris + timedelta(days=2)))

        if rezervasyon_id is not None:
            self._duzenleme_modunu_yukle(rezervasyon_id)
        elif varsayilan_oda_id is not None:
            self._varsayilan_odayi_sec(varsayilan_oda_id)
        else:
            if self.oda_tipi_combo.count() > 1:
                self.oda_tipi_combo.setCurrentIndex(1)
            self._oda_listesini_yenile()

        self._sinyalleri_bagla()
        self._yukleniyor = False
        self._anlik_hesapla_ve_dogrula()

    def _sinyalleri_bagla(self) -> None:
        self.btn_yeni_musteri.clicked.connect(self._yeni_musteri_ekle)
        self.giris_tarih.dateChanged.connect(self._tarih_degisti)
        self.cikis_tarih.dateChanged.connect(self._tarih_degisti)
        self.yetiskin_spin.valueChanged.connect(self._anlik_hesapla_ve_dogrula)
        self.cocuk_spin.valueChanged.connect(self._anlik_hesapla_ve_dogrula)
        self.oda_tipi_combo.currentIndexChanged.connect(self._oda_tipi_degisti)
        self.oda_combo.currentIndexChanged.connect(self._anlik_hesapla_ve_dogrula)
        self.indirim_spin.valueChanged.connect(self._anlik_hesapla_ve_dogrula)
        self.pesinat_spin.valueChanged.connect(self._anlik_hesapla_ve_dogrula)
        self.btn_iptal.clicked.connect(self.reject)
        self.btn_kaydet.clicked.connect(self._kaydet)

    def _musterileri_yukle(self, secili_id: int | None = None) -> None:
        musteriler = self._musteri_servisi.musterileri_listele(sadece_aktif=True)
        if self._mevcut_rezervasyon is not None:
            mevcut_m = self._musteri_servisi.musteri_getir(self._mevcut_rezervasyon.musteri_id)
            if mevcut_m and all(m.id != mevcut_m.id for m in musteriler):
                musteriler.insert(0, mevcut_m)
        self.musteri_combo.blockSignals(True)
        self.musteri_combo.clear()
        for m in musteriler:
            self.musteri_combo.addItem(f"{m.ad_soyad} - {m.telefon}", m.id)
        if secili_id is not None:
            idx = self.musteri_combo.findData(secili_id)
            if idx >= 0:
                self.musteri_combo.setCurrentIndex(idx)
        self.musteri_combo.blockSignals(False)

    def _oda_tiplerini_yukle(self) -> None:
        tipler = self._oda_servisi.oda_tiplerini_listele()
        self.oda_tipi_combo.blockSignals(True)
        self.oda_tipi_combo.clear()
        for tip in tipler:
            self.oda_tipi_combo.addItem(
                f"{tip.ad} ({tip.kapasite} kişi · {para_bicimle(tip.gecelik_taban_fiyat)})",
                tip.id,
            )
        self.oda_tipi_combo.blockSignals(False)

    def _ek_hizmetleri_olustur(self) -> None:
        hizmetler = self._rezervasyon_servisi.ek_hizmetleri_listele()
        for h in hizmetler:
            kutu = QWidget()
            kutu.setStyleSheet("background-color: transparent;")
            satir = QHBoxLayout(kutu)
            satir.setContentsMargins(0, 0, 8, 0)
            satir.setSpacing(4)
            etiket = f"{h.ad} ({para_bicimle(h.birim_fiyat)}/{h.fiyatlama_turu})"
            chk = QCheckBox(etiket)
            chk.stateChanged.connect(self._anlik_hesapla_ve_dogrula)
            satir.addWidget(chk)
            adet_spin: QSpinBox | None = None
            if h.fiyatlama_turu == EkHizmet.TUR_ADET:
                adet_spin = QSpinBox()
                adet_spin.setRange(1, 20)
                adet_spin.setValue(1)
                adet_spin.setMaximumWidth(58)
                adet_spin.setEnabled(False)
                chk.toggled.connect(adet_spin.setEnabled)
                adet_spin.valueChanged.connect(self._anlik_hesapla_ve_dogrula)
                satir.addWidget(adet_spin)
            self.hizmet_secim_satiri.addWidget(kutu)
            self._hizmet_kontrolleri.append((h, chk, adet_spin))
        self.hizmet_secim_satiri.addStretch()

    def _varsayilan_odayi_sec(self, oda_id: int) -> None:
        oda = self._oda_servisi.oda_getir(oda_id)
        if oda is None:
            self._oda_listesini_yenile()
            return
        tip_idx = self.oda_tipi_combo.findData(oda.oda_tipi_id)
        if tip_idx >= 0:
            self.oda_tipi_combo.setCurrentIndex(tip_idx)
        self._oda_listesini_yenile(tercih_oda_id=oda.id)
        if self.yetiskin_spin.value() > oda.kapasite:
            self.yetiskin_spin.setValue(max(1, oda.kapasite))
            self.cocuk_spin.setValue(0)

    def _duzenleme_modunu_yukle(self, rezervasyon_id: int) -> None:
        rez = self._rezervasyon_servisi.rezervasyon_getir(rezervasyon_id)
        if rez is None:
            return
        self._mevcut_rezervasyon = rez
        self.setWindowTitle(f"Rezervasyon Düzenle — {rez.rezervasyon_no}")
        self.lbl_dialog_baslik.setText(f"Rezervasyon Düzenle ({rez.rezervasyon_no})")

        self._musterileri_yukle(secili_id=rez.musteri_id)
        self.giris_tarih.setDate(date_to_qdate(rez.giris_tarihi))
        self.cikis_tarih.setDate(date_to_qdate(rez.cikis_tarihi))
        self.yetiskin_spin.setValue(rez.yetiskin_sayisi)
        self.cocuk_spin.setValue(rez.cocuk_sayisi)
        self.not_input.setText(rez.notlar)

        oda = self._oda_servisi.oda_getir(rez.oda_id)
        if oda:
            tip_idx = self.oda_tipi_combo.findData(oda.oda_tipi_id)
            if tip_idx >= 0:
                self.oda_tipi_combo.setCurrentIndex(tip_idx)
        self._oda_listesini_yenile(tercih_oda_id=rez.oda_id)

        kayitli_hizmetler = self._rezervasyon_servisi.rezervasyon_hizmetleri_getir(rezervasyon_id)
        hizmet_harita = {h.ek_hizmet_id: h for h in kayitli_hizmetler}
        for hizmet, chk, spin in self._hizmet_kontrolleri:
            if hizmet.id in hizmet_harita:
                chk.setChecked(True)
                if spin is not None:
                    spin.setEnabled(True)
                    spin.setValue(max(1, hizmet_harita[hizmet.id].adet))

        ara_toplam = round(rez.toplam_tutar + rez.indirim, 2)
        if ara_toplam > 0 and rez.indirim > 0:
            self.indirim_spin.setValue(round((rez.indirim / ara_toplam) * 100.0, 2))
        else:
            self.indirim_spin.setValue(0.0)

        self.pesinat_spin.setEnabled(False)
        self.pesinat_turu_combo.setEnabled(False)
        self.durum_combo.setEnabled(False)
        if rez.durum == Rezervasyon.DURUM_KONAKLIYOR:
            self.oda_tipi_combo.setEnabled(False)
            self.oda_combo.setEnabled(False)

    def _tarih_degisti(self) -> None:
        if self._yukleniyor:
            return
        self._oda_listesini_yenile(tercih_oda_id=self.oda_combo.currentData())
        self._anlik_hesapla_ve_dogrula()

    def _oda_tipi_degisti(self) -> None:
        if self._yukleniyor:
            return
        self._oda_listesini_yenile()
        self._anlik_hesapla_ve_dogrula()

    def _oda_listesini_yenile(self, tercih_oda_id: int | None = None) -> None:
        tip_id = self.oda_tipi_combo.currentData()
        odalar = self._oda_servisi.odalari_listele(oda_tipi_id=tip_id, sadece_aktif=True)
        giris = qdate_to_date(self.giris_tarih.date())
        cikis = qdate_to_date(self.cikis_tarih.date())
        cakisan_harita = self._rezervasyon_servisi.cakisan_oda_haritasi_getir(
            giris_tarihi=giris,
            cikis_tarihi=cikis,
            haric_rezervasyon_id=self._rezervasyon_id,
        )

        self.oda_combo.blockSignals(True)
        self.oda_combo.clear()
        ilk_musait_indeks = -1
        for i, oda in enumerate(odalar):
            if oda.durum == Oda.DURUM_BAKIMDA:
                etiket = f"{oda.oda_no} ({oda.kat}. Kat) — Bakımda"
            elif oda.id in cakisan_harita:
                etiket = f"{oda.oda_no} ({oda.kat}. Kat) — Çakışıyor ({cakisan_harita[oda.id]})"
            else:
                etiket = f"{oda.oda_no} ({oda.kat}. Kat) — Müsait"
                if ilk_musait_indeks < 0:
                    ilk_musait_indeks = i
            self.oda_combo.addItem(etiket, oda.id)

        if tercih_oda_id is not None:
            idx = self.oda_combo.findData(tercih_oda_id)
            if idx >= 0:
                self.oda_combo.setCurrentIndex(idx)
            elif ilk_musait_indeks >= 0:
                self.oda_combo.setCurrentIndex(ilk_musait_indeks)
        elif ilk_musait_indeks >= 0:
            self.oda_combo.setCurrentIndex(ilk_musait_indeks)
        self.oda_combo.blockSignals(False)

    def _secilen_hizmetleri_getir(self) -> list[tuple[int, int]]:
        secilenler: list[tuple[int, int]] = []
        for hizmet, chk, spin in self._hizmet_kontrolleri:
            if chk.isChecked():
                adet = spin.value() if spin is not None else 1
                secilenler.append((hizmet.id, adet))
        return secilenler

    def _yeni_musteri_ekle(self) -> None:
        dialog = HizliMusteriDialogu(self._musteri_servisi, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.olusturulan_musteri:
            self._musterileri_yukle(secili_id=dialog.olusturulan_musteri.id)

    def _anlik_hesapla_ve_dogrula(self) -> None:
        giris = qdate_to_date(self.giris_tarih.date())
        cikis = qdate_to_date(self.cikis_tarih.date())
        gece = (cikis - giris).days
        self.gece_input.setText(str(max(0, gece)))

        hatalar: list[str] = []
        if gece <= 0:
            hatalar.append("Çıkış tarihi giriş tarihinden sonra olmalıdır.")
        if self._rezervasyon_id is None and giris < date.today():
            hatalar.append("Yeni rezervasyonun giriş tarihi geçmişte olamaz.")
        elif (
            self._mevcut_rezervasyon is not None
            and giris != self._mevcut_rezervasyon.giris_tarihi
            and giris < date.today()
        ):
            hatalar.append("Giriş tarihi geçmiş bir tarihe değiştirilemez.")

        oda_id = self.oda_combo.currentData()
        oda = self._oda_servisi.oda_getir(int(oda_id)) if oda_id is not None else None
        if oda is None:
            hatalar.append("Lütfen geçerli bir oda seçin.")
        else:
            if oda.durum == Oda.DURUM_BAKIMDA and (
                self._mevcut_rezervasyon is None or oda.id != self._mevcut_rezervasyon.oda_id
            ):
                hatalar.append(f"Oda {oda.oda_no} şu anda bakımda olduğu için seçilemez.")
            toplam_kisi = self.yetiskin_spin.value() + self.cocuk_spin.value()
            if toplam_kisi > oda.kapasite:
                hatalar.append(
                    f"Toplam misafir sayısı ({toplam_kisi}) seçili oda kapasitesini ({oda.kapasite}) aşamaz."
                )
            if gece > 0:
                cakisan = self._rezervasyon_servisi.cakisma_kontrol_et(
                    oda_id=oda.id,
                    giris_tarihi=giris,
                    cikis_tarihi=cikis,
                    haric_rezervasyon_id=self._rezervasyon_id,
                )
                if cakisan is not None:
                    hatalar.append(
                        f"Oda {oda.oda_no}, {cakisan.giris_tarihi.strftime('%d.%m.%Y')}–"
                        f"{cakisan.cikis_tarihi.strftime('%d.%m.%Y')} tarihlerinde "
                        f"{cakisan.rezervasyon_no} numaralı rezervasyonla çakışıyor. "
                        f"Lütfen başka bir oda veya tarih seçin."
                    )

        if oda is not None and gece > 0:
            try:
                dokum = self._rezervasyon_servisi.fiyat_hesapla(
                    oda_id=oda.id,
                    giris_tarihi=giris,
                    cikis_tarihi=cikis,
                    yetiskin_sayisi=self.yetiskin_spin.value(),
                    cocuk_sayisi=self.cocuk_spin.value(),
                    hizmet_secimleri=self._secilen_hizmetleri_getir(),
                    indirim_orani=self.indirim_spin.value(),
                )
                satirlar = [
                    f"Konaklama ({dokum.sezon_etiketi}, katsayı ×{dokum.ortalama_katsayi:.2f}): "
                    f"{dokum.gece_sayisi} gece × {para_bicimle(dokum.taban_fiyat)} = {para_bicimle(dokum.konaklama_tutari)}"
                ]
                for kalem in dokum.hizmet_kalemleri:
                    satirlar.append(
                        f"{kalem.hizmet_adi}: {kalem.adet} × {para_bicimle(kalem.birim_fiyat)} = {para_bicimle(kalem.toplam)}"
                    )
                if dokum.indirim_tutari > 0:
                    satirlar.append(
                        f"İndirim (%{dokum.indirim_orani:.1f}): -{para_bicimle(dokum.indirim_tutari)}"
                    )
                self.lbl_fiyat_dokumu.setText("\n".join(satirlar))
                self.lbl_toplam_tutar.setText(para_bicimle(dokum.toplam_tutar))

                if self._mevcut_rezervasyon is not None:
                    odenen = self._mevcut_rezervasyon.odenen_tutar
                    kalan = max(0.0, round(dokum.toplam_tutar - odenen, 2))
                    self.lbl_pesinat_kalan.setText(
                        f"Ödenen: {para_bicimle(odenen)} · Kalan: {para_bicimle(kalan)}"
                    )
                    if dokum.toplam_tutar + 0.009 < odenen:
                        hatalar.append(
                            f"Yeni toplam tutar ödenen tutardan ({para_bicimle(odenen)}) düşük olamaz."
                        )
                else:
                    pesinat = self.pesinat_spin.value()
                    kalan = max(0.0, round(dokum.toplam_tutar - pesinat, 2))
                    self.lbl_pesinat_kalan.setText(
                        f"Peşinat: {para_bicimle(pesinat)} · Kalan: {para_bicimle(kalan)}"
                    )
                    if pesinat > dokum.toplam_tutar + 0.009:
                        hatalar.append("Peşinat tutarı toplam tutarı aşamaz.")
            except IsKuraliHatasi as hata:
                hatalar.append(str(hata))
        else:
            self.lbl_fiyat_dokumu.setText("Fiyat hesaplaması için geçerli oda ve tarih seçin.")
            self.lbl_toplam_tutar.setText("₺0,00")
            self.lbl_pesinat_kalan.setText("Peşinat: ₺0,00 · Kalan: ₺0,00")

        if hatalar:
            self.uyari_etiketi.setText("\n".join(hatalar))
            self.uyari_etiketi.setVisible(True)
            self.btn_kaydet.setEnabled(False)
        else:
            self.uyari_etiketi.setVisible(False)
            self.btn_kaydet.setEnabled(True)

    def _kaydet(self) -> None:
        musteri_id = self.musteri_combo.currentData()
        oda_id = self.oda_combo.currentData()
        if musteri_id is None or oda_id is None:
            QMessageBox.warning(self, "Uyarı", "Lütfen müşteri ve oda seçin.")
            return
        giris = qdate_to_date(self.giris_tarih.date())
        cikis = qdate_to_date(self.cikis_tarih.date())
        hizmetler = self._secilen_hizmetleri_getir()
        try:
            if self._rezervasyon_id is None:
                self._rezervasyon_servisi.rezervasyon_olustur(
                    musteri_id=int(musteri_id),
                    oda_id=int(oda_id),
                    giris_tarihi=giris,
                    cikis_tarihi=cikis,
                    yetiskin_sayisi=self.yetiskin_spin.value(),
                    cocuk_sayisi=self.cocuk_spin.value(),
                    hizmet_secimleri=hizmetler,
                    indirim_orani=self.indirim_spin.value(),
                    notlar=self.not_input.text().strip(),
                    pesinat_tutari=self.pesinat_spin.value(),
                    pesinat_turu=self.pesinat_turu_combo.currentText(),
                    baslangic_durumu=self.durum_combo.currentText(),
                )
            else:
                self._rezervasyon_servisi.rezervasyon_guncelle(
                    rezervasyon_id=self._rezervasyon_id,
                    musteri_id=int(musteri_id),
                    oda_id=int(oda_id),
                    giris_tarihi=giris,
                    cikis_tarihi=cikis,
                    yetiskin_sayisi=self.yetiskin_spin.value(),
                    cocuk_sayisi=self.cocuk_spin.value(),
                    hizmet_secimleri=hizmetler,
                    indirim_orani=self.indirim_spin.value(),
                    notlar=self.not_input.text().strip(),
                )
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            self.uyari_etiketi.setText(str(hata))
            self.uyari_etiketi.setVisible(True)
            return
        self.accept()
