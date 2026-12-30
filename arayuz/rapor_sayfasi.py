from datetime import date, timedelta
from typing import Any
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QVBoxLayout, QWidget
from arayuz.ui_yukleyici import (
    date_to_qdate,
    para_bicimle,
    qdate_to_date,
    ui_yukle,
)
from servisler.hatalar import IsKuraliHatasi, YetkiHatasi
from servisler.oda_servisi import OdaServisi
from servisler.pdf_cikti_olusturucu import PdfCiktiOlusturucu
from servisler.rapor_servisi import RaporServisi


class RaporSayfasi(QWidget):
    def __init__(
        self,
        rapor_servisi: RaporServisi,
        oda_servisi: OdaServisi,
        pdf_olusturucu: PdfCiktiOlusturucu,
        parent=None,
    ):
        super().__init__(parent)
        ui_yukle("rapor_sayfasi.ui", self)
        self._rapor_servisi = rapor_servisi
        self._oda_servisi = oda_servisi
        self._pdf_olusturucu = pdf_olusturucu
        self._son_rapor: dict[str, Any] | None = None

        bugun = date.today()
        self.baslangic_tarih.setDate(date_to_qdate(date(2024, 1, 1)))
        self.bitis_tarih.setDate(date_to_qdate(bugun))

        self._grafikleri_hazirla()

        self.btn_rapor_olustur.clicked.connect(self.rapor_olustur)
        self.btn_pdf_aktar.clicked.connect(self.pdf_disa_aktar)
        self.btn_csv_aktar.clicked.connect(self.csv_disa_aktar)

    def _grafikleri_hazirla(self) -> None:
        self._aylik_fig = Figure(figsize=(5.5, 4.0), dpi=96)
        self._aylik_fig.patch.set_facecolor("#FFFFFF")
        self._aylik_canvas = FigureCanvas(self._aylik_fig)
        d1 = QVBoxLayout(self.aylik_gelir_grafik_alani)
        d1.setContentsMargins(0, 0, 0, 0)
        d1.addWidget(self._aylik_canvas)

        self._tip_fig = Figure(figsize=(4.4, 2.2), dpi=96)
        self._tip_fig.patch.set_facecolor("#FFFFFF")
        self._tip_canvas = FigureCanvas(self._tip_fig)
        d2 = QVBoxLayout(self.oda_tipi_grafik_alani)
        d2.setContentsMargins(0, 0, 0, 0)
        d2.addWidget(self._tip_canvas)

        self._haftalik_fig = Figure(figsize=(4.4, 2.0), dpi=96)
        self._haftalik_fig.patch.set_facecolor("#FFFFFF")
        self._haftalik_canvas = FigureCanvas(self._haftalik_fig)
        d3 = QVBoxLayout(self.haftalik_doluluk_grafik_alani)
        d3.setContentsMargins(0, 0, 0, 0)
        d3.addWidget(self._haftalik_canvas)

    def verileri_yenile(self) -> None:
        secili_tip = self.oda_tipi_filtre.currentData()
        tipler = self._oda_servisi.oda_tiplerini_listele()
        self.oda_tipi_filtre.blockSignals(True)
        self.oda_tipi_filtre.clear()
        self.oda_tipi_filtre.addItem("Tümü", None)
        for tip in tipler:
            self.oda_tipi_filtre.addItem(tip.ad, tip.id)
        idx = self.oda_tipi_filtre.findData(secili_tip)
        self.oda_tipi_filtre.setCurrentIndex(idx if idx >= 0 else 0)
        self.oda_tipi_filtre.blockSignals(False)
        self.rapor_olustur()

    def rapor_olustur(self) -> None:
        bas = qdate_to_date(self.baslangic_tarih.date())
        bit = qdate_to_date(self.bitis_tarih.date())
        tip_id = self.oda_tipi_filtre.currentData()
        try:
            rapor = self._rapor_servisi.donem_raporu_olustur(bas, bit, tip_id)
        except (IsKuraliHatasi, YetkiHatasi) as hata:
            QMessageBox.warning(self, "Uyarı", str(hata))
            return

        self._son_rapor = rapor
        self.lbl_gelir_d.setText(para_bicimle(rapor["toplam_gelir"]))
        self.lbl_doluluk_d.setText(f"%{rapor['doluluk_orani']:.1f}".replace(".", ","))
        self.lbl_adr_d.setText(para_bicimle(rapor["adr"]))
        self.lbl_geceleme_d.setText(f"{rapor['toplam_geceleme']:,}".replace(",", "."))
        self.lbl_iptal_d.setText(f"%{rapor['iptal_orani']:.1f}".replace(".", ","))

        self._aylik_gelir_ciz(rapor["aylik_gelirler"])
        self._oda_tipi_dagilim_ciz(rapor["oda_tipi_gelirleri"])
        self._haftalik_doluluk_ciz(rapor["haftalik_doluluk"])

    @staticmethod
    def _kisa_tutar(deger: float) -> str:
        if deger >= 1_000_000:
            return f"{deger / 1_000_000:.1f}M".replace(".", ",")
        if deger >= 1_000:
            return f"{deger / 1_000:.0f}B"
        return f"{deger:.0f}"

    def _aylik_gelir_ciz(self, veriler: list[tuple[str, float]]) -> None:
        self._aylik_fig.clear()
        ax = self._aylik_fig.add_subplot(111)
        if veriler:
            n = len(veriler)
            x_konumlar = list(range(n))
            etiketler = [e for e, _ in veriler]
            degerler = [v for _, v in veriler]
            en_yuksek = max(degerler) if max(degerler) > 0 else 1000
            milyon_olcek = en_yuksek >= 1_000_000
            gosterim = [v / 1_000_000 if milyon_olcek else v for v in degerler]

            yillar_sirali: list[str] = []
            for e in etiketler:
                parca = e.split()
                yil_kod = parca[-1] if parca else ""
                if yil_kod not in yillar_sirali:
                    yillar_sirali.append(yil_kod)
            if len(yillar_sirali) > 1:
                palet = ["#7BA08D", "#4A7D65", "#23533F", "#163829"]
                renk_harita = {
                    y: palet[min(i, len(palet) - 1)]
                    for i, y in enumerate(yillar_sirali)
                }
                cubuk_renkleri = [
                    renk_harita.get(e.split()[-1] if e.split() else "", "#23533F")
                    for e in etiketler
                ]
            else:
                cubuk_renkleri = ["#23533F"] * n

            if n <= 10:
                genislik = 0.56
                ust_carpan = 1.20
            elif n <= 18:
                genislik = 0.64
                ust_carpan = 1.32
            else:
                genislik = 0.74
                ust_carpan = 1.24

            ust_sinir = (en_yuksek / 1_000_000 if milyon_olcek else en_yuksek) * ust_carpan
            ax.set_axisbelow(True)
            ax.grid(axis="y", linestyle="--", alpha=0.30, color="#C5D2C9")
            cubuklar = ax.bar(x_konumlar, gosterim, color=cubuk_renkleri, width=genislik)
            ax.set_ylim(0, ust_sinir)
            if milyon_olcek:
                ax.set_ylabel("Milyon ₺", fontsize=8.5, color="#54665D")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color("#DCE3DE")
            ax.spines["bottom"].set_color("#DCE3DE")

            if n <= 8:
                tikler = x_konumlar
                ax.set_xticks(tikler)
                ax.set_xticklabels(etiketler, fontsize=8.5, color="#4B5D54")
            elif n <= 14:
                tikler = x_konumlar
                ax.set_xticks(tikler)
                ax.set_xticklabels(
                    etiketler, fontsize=8, color="#4B5D54", rotation=38, ha="right"
                )
            else:
                adim = max(2, (n + 10) // 11)
                tikler = list(range(0, n, adim))
                if (n - 1) - tikler[-1] >= max(2, adim // 2):
                    tikler.append(n - 1)
                ax.set_xticks(tikler)
                ax.set_xticklabels(
                    [etiketler[i] for i in tikler],
                    fontsize=8,
                    color="#4B5D54",
                    rotation=38,
                    ha="right",
                )

            ax.tick_params(axis="y", labelsize=8, colors="#54665D")

            if n <= 9:
                for cubuk, ham_deger, g_deger in zip(cubuklar, degerler, gosterim):
                    ax.text(
                        cubuk.get_x() + cubuk.get_width() / 2.0,
                        g_deger + ust_sinir * 0.02,
                        self._kisa_tutar(ham_deger),
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        color="#182921",
                        fontweight="bold",
                    )
            elif n <= 18:
                for cubuk, ham_deger, g_deger in zip(cubuklar, degerler, gosterim):
                    if ham_deger <= 0:
                        continue
                    ax.text(
                        cubuk.get_x() + cubuk.get_width() / 2.0,
                        g_deger + ust_sinir * 0.02,
                        self._kisa_tutar(ham_deger),
                        ha="center",
                        va="bottom",
                        fontsize=7.2,
                        color="#182921",
                        fontweight="bold",
                        rotation=90,
                    )
            else:
                yil_zirveleri: dict[str, tuple[int, float]] = {}
                for i, (e, ham_deger) in enumerate(zip(etiketler, degerler)):
                    if ham_deger <= 0:
                        continue
                    yk = e.split()[-1] if e.split() else ""
                    if yk not in yil_zirveleri or ham_deger > yil_zirveleri[yk][1]:
                        yil_zirveleri[yk] = (i, ham_deger)
                isaretli = {indeks for indeks, _ in yil_zirveleri.values()}
                son_dolu = max((i for i, v in enumerate(degerler) if v > 0), default=-1)
                if (
                    son_dolu >= 1
                    and degerler[son_dolu] >= degerler[son_dolu - 1]
                    and all(abs(son_dolu - k) >= 3 for k in isaretli)
                ):
                    isaretli.add(son_dolu)
                for i in sorted(isaretli):
                    cubuk = cubuklar[i]
                    ax.text(
                        cubuk.get_x() + cubuk.get_width() / 2.0,
                        gosterim[i] + ust_sinir * 0.025,
                        self._kisa_tutar(degerler[i]),
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        color="#182921",
                        fontweight="bold",
                    )
        else:
            ax.text(0.5, 0.5, "Veri bulunamadı", ha="center", va="center")
        self._aylik_fig.tight_layout(pad=1.2)
        self._aylik_canvas.draw()

    def _oda_tipi_dagilim_ciz(self, veriler: list[tuple[str, float, float]]) -> None:
        self._tip_fig.clear()
        ax = self._tip_fig.add_subplot(111)
        if veriler and sum(t for _, t, _ in veriler) > 0:
            renkler = ["#23533F", "#5F8D77", "#C28B2E", "#8BA898", "#C43E3E", "#4F6D7A"]
            degerler = [t for _, t, _ in veriler]
            etiketler = [f"{ad} — %{pay:.1f}" for ad, _, pay in veriler]
            ax.pie(
                degerler,
                colors=renkler[: len(degerler)],
                startangle=90,
                wedgeprops={"width": 0.42, "edgecolor": "white"},
            )
            ax.legend(
                etiketler,
                loc="center left",
                bbox_to_anchor=(0.95, 0.5),
                frameon=False,
                fontsize=8,
            )
            ax.set_aspect("equal")
            self._tip_fig.subplots_adjust(left=0.04, right=0.56, top=0.95, bottom=0.05)
        else:
            ax.text(0.5, 0.5, "Gelir verisi yok", ha="center", va="center")
        self._tip_canvas.draw()

    def _haftalik_doluluk_ciz(self, veriler: list[tuple[str, float]]) -> None:
        self._haftalik_fig.clear()
        ax = self._haftalik_fig.add_subplot(111)
        if veriler:
            if len(veriler) > 24:
                grup_boyutu = max(2, len(veriler) // 20)
                gosterilecek: list[tuple[str, float]] = []
                for i in range(0, len(veriler), grup_boyutu):
                    dilim = veriler[i : i + grup_boyutu]
                    ort = round(sum(v for _, v in dilim) / len(dilim), 1)
                    gosterilecek.append((dilim[0][0], ort))
            else:
                gosterilecek = veriler

            n = len(gosterilecek)
            x_degerleri = list(range(n))
            etiketler = [e for e, _ in gosterilecek]
            y_degerleri = [v for _, v in gosterilecek]
            ax.plot(x_degerleri, y_degerleri, marker="o", color="#23533F", linewidth=2, markersize=3.5)
            ax.fill_between(x_degerleri, y_degerleri, color="#DCE8E0", alpha=0.55)
            ax.set_ylim(0, 105)

            adim = max(1, (n + 5) // 6)
            tikler = list(range(0, n, adim))
            if (n - 1) - tikler[-1] >= max(2, adim // 2):
                tikler.append(n - 1)
            ax.set_xticks(tikler)
            ax.set_xticklabels(
                [etiketler[i] for i in tikler],
                fontsize=7.5,
                color="#475569",
            )
            ax.tick_params(axis="y", labelsize=8, colors="#475569")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.grid(axis="y", linestyle="--", alpha=0.35)
        else:
            ax.text(0.5, 0.5, "Doluluk verisi yok", ha="center", va="center")
        self._haftalik_fig.tight_layout(pad=1.0)
        self._haftalik_canvas.draw()

    def pdf_disa_aktar(self) -> None:
        if self._son_rapor is None:
            self.rapor_olustur()
        if self._son_rapor is None:
            return
        dosya_yolu, _ = QFileDialog.getSaveFileName(
            self,
            "Raporu PDF Olarak Kaydet",
            f"Otel_Rapor_{date.today().isoformat()}.pdf",
            "PDF Dosyaları (*.pdf)",
        )
        if not dosya_yolu:
            return
        try:
            self._pdf_olusturucu.rapor_pdf_olustur(dosya_yolu, self._son_rapor)
        except Exception as hata:
            QMessageBox.warning(self, "PDF Hatası", f"PDF dışa aktarılırken hata oluştu: {hata}")
            return
        QMessageBox.information(self, "Başarılı", f"Rapor PDF olarak kaydedildi:\n{dosya_yolu}")

    def csv_disa_aktar(self) -> None:
        if self._son_rapor is None:
            self.rapor_olustur()
        if self._son_rapor is None:
            return
        dosya_yolu, _ = QFileDialog.getSaveFileName(
            self,
            "Raporu CSV Olarak Kaydet",
            f"Otel_Rapor_{date.today().isoformat()}.csv",
            "CSV Dosyaları (*.csv)",
        )
        if not dosya_yolu:
            return
        try:
            self._pdf_olusturucu.rapor_csv_olustur(dosya_yolu, self._son_rapor)
        except Exception as hata:
            QMessageBox.warning(self, "CSV Hatası", f"CSV dışa aktarılırken hata oluştu: {hata}")
            return
        QMessageBox.information(self, "Başarılı", f"Rapor CSV olarak kaydedildi:\n{dosya_yolu}")
