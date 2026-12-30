from datetime import date
from pathlib import Path
from PyQt6 import uic
from PyQt6.QtCore import QDate, QLocale, Qt
from PyQt6.QtGui import QColor, QFont, QTextCharFormat
from PyQt6.QtWidgets import (
    QCalendarWidget,
    QDateEdit,
    QMenu,
    QSpinBox,
    QTableWidgetItem,
    QToolButton,
    QWidget,
)


PROJE_KOK = Path(__file__).resolve().parent.parent
TASARIM_KLASORU = PROJE_KOK / "tasarim"


class YilMenuluTakvim(QCalendarWidget):
    def __init__(
        self,
        parent: QWidget | None = None,
        yil_baslangic: int | None = None,
        yil_bitis: int | None = None,
    ):
        super().__init__(parent)
        self._yil_baslangic = yil_baslangic
        self._yil_bitis = yil_bitis
        self.setLocale(QLocale(QLocale.Language.Turkish, QLocale.Country.Turkey))
        self.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.ShortDayNames)
        self.setGridVisible(False)
        self.setMinimumSize(328, 266)

        hafta_sonu = QTextCharFormat()
        hafta_sonu.setForeground(QColor("#23533F"))
        self.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, hafta_sonu)
        self.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, hafta_sonu)

        yil_spin = self.findChild(QSpinBox, "qt_calendar_yearedit")
        if yil_spin is not None:
            yil_spin.hide()
            yil_spin.setEnabled(False)

        yil_butonu = self.findChild(QToolButton, "qt_calendar_yearbutton")
        self._yil_menusu = QMenu(yil_butonu if yil_butonu is not None else self)
        self._yil_menusu.setObjectName("takvim_yil_menusu")
        self._yil_menusu.aboutToShow.connect(self._yil_menusunu_doldur)
        if yil_butonu is not None:
            try:
                yil_butonu.clicked.disconnect()
            except TypeError:
                pass
            yil_butonu.setMenu(self._yil_menusu)
            yil_butonu.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        ay_butonu = self.findChild(QToolButton, "qt_calendar_monthbutton")
        if ay_butonu is not None:
            ay_butonu.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

    def _yil_menusunu_doldur(self) -> None:
        self._yil_menusu.clear()
        secili_yil = self.yearShown()
        min_sinir = self.minimumDate().year()
        max_sinir = self.maximumDate().year()
        if self._yil_baslangic is not None and self._yil_bitis is not None:
            baslangic = max(min_sinir, self._yil_baslangic)
            bitis = min(max_sinir, self._yil_bitis)
            if secili_yil < baslangic:
                baslangic = max(min_sinir, secili_yil)
            if secili_yil > bitis:
                bitis = min(max_sinir, secili_yil)
        else:
            baslangic = max(min_sinir, secili_yil - 6)
            bitis = min(max_sinir, secili_yil + 6)

        for yil in range(baslangic, bitis + 1):
            aksiyon = self._yil_menusu.addAction(str(yil))
            aksiyon.setCheckable(True)
            aksiyon.setChecked(yil == secili_yil)
            aksiyon.triggered.connect(lambda _c=False, y=yil: self._yil_sec(y))

    def _yil_sec(self, yil: int) -> None:
        self.setCurrentPage(yil, self.monthShown())


def tarih_secici_hazirla(
    tarih_edit: QDateEdit,
    yil_baslangic: int | None = None,
    yil_bitis: int | None = None,
) -> None:
    tarih_edit.setCalendarPopup(True)
    tarih_edit.setMinimumWidth(max(tarih_edit.minimumWidth(), 126))
    takvim = YilMenuluTakvim(
        tarih_edit,
        yil_baslangic=yil_baslangic,
        yil_bitis=yil_bitis,
    )
    tarih_edit.setCalendarWidget(takvim)


def ui_yukle(dosya_adi: str, hedef_widget: QWidget) -> None:
    uic.loadUi(str(TASARIM_KLASORU / dosya_adi), hedef_widget)
    for tarih_edit in hedef_widget.findChildren(QDateEdit):
        if tarih_edit.calendarPopup():
            if "dogum" in tarih_edit.objectName().lower():
                tarih_secici_hazirla(tarih_edit, 1940, date.today().year)
            else:
                tarih_secici_hazirla(tarih_edit)


def qss_yukle() -> str:
    return (TASARIM_KLASORU / "stil.qss").read_text(encoding="utf-8")


def para_bicimle(tutar: float) -> str:
    metin = f"{float(tutar):,.2f}"
    metin = metin.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"₺{metin}"


def tarih_bicimle(deger: date | str) -> str:
    if isinstance(deger, str):
        if not deger:
            return "-"
        try:
            deger = date.fromisoformat(deger[:10])
        except ValueError:
            return deger
    return deger.strftime("%d.%m.%Y")


def qdate_to_date(qdate: QDate) -> date:
    return date(qdate.year(), qdate.month(), qdate.day())


def date_to_qdate(d: date) -> QDate:
    return QDate(d.year, d.month, d.day)


def rozet_hucresi(metin: str, arka_renk: str, yazi_renk: str) -> QTableWidgetItem:
    oge = QTableWidgetItem(metin)
    oge.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    oge.setBackground(QColor(arka_renk))
    oge.setForeground(QColor(yazi_renk))
    font = QFont()
    font.setBold(True)
    oge.setFont(font)
    return oge


def durum_renkleri(durum: str) -> tuple[str, str]:
    harita = {
        "Boş": ("#DCFCE7", "#166534"),
        "Dolu": ("#DBEAFE", "#1D4ED8"),
        "Temizlikte": ("#FEF3C7", "#B45309"),
        "Bakımda": ("#FEE2E2", "#B91C1C"),
        "Beklemede": ("#FEF08A", "#854D0E"),
        "Onaylandı": ("#DBEAFE", "#1D4ED8"),
        "Konaklıyor": ("#DCFCE7", "#166534"),
        "Tamamlandı": ("#E2E8F0", "#334155"),
        "İptal": ("#FEE2E2", "#B91C1C"),
        "Ödendi": ("#DCFCE7", "#166534"),
        "Kısmi": ("#FEE2E2", "#B91C1C"),
        "Bekliyor": ("#FEE2E2", "#B91C1C"),
        "Giriş bekliyor": ("#DBEAFE", "#1D4ED8"),
        "Onay bekliyor": ("#FEF08A", "#854D0E"),
    }
    return harita.get(durum, ("#F1F5F9", "#334155"))
