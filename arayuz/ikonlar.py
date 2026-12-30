from pathlib import Path
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap


LOGO_YOLU = Path(__file__).resolve().parent.parent / "tasarim" / "logo.png"


def _bos_tuval(boyut: int = 36) -> tuple[QPixmap, QPainter]:
    tuval = QPixmap(boyut, boyut)
    tuval.fill(Qt.GlobalColor.transparent)
    ressam = QPainter(tuval)
    ressam.setRenderHint(QPainter.RenderHint.Antialiasing)
    return tuval, ressam


def _kalem(renk: str, kalinlik: float = 2.4) -> QPen:
    kalem = QPen(QColor(renk), kalinlik)
    kalem.setCapStyle(Qt.PenCapStyle.RoundCap)
    kalem.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return kalem


def simge_olustur(ad: str, renk: str = "#2C3E35") -> QIcon:
    tuval, p = _bos_tuval(36)
    p.setPen(_kalem(renk, 2.3))
    p.setBrush(Qt.BrushStyle.NoBrush)

    if ad == "ana_panel":
        yol = QPainterPath()
        yol.moveTo(6, 17)
        yol.lineTo(18, 7)
        yol.lineTo(30, 17)
        p.drawPath(yol)
        p.drawRoundedRect(QRectF(9, 16, 18, 13), 2, 2)
        p.drawRect(QRectF(15, 21, 6, 8))
    elif ad == "rezervasyon":
        p.drawRoundedRect(QRectF(6, 9, 24, 21), 3, 3)
        p.drawLine(6, 15, 30, 15)
        p.drawLine(12, 6, 12, 11)
        p.drawLine(24, 6, 24, 11)
        p.drawLine(13, 22, 17, 26)
        p.drawLine(17, 26, 23, 19)
    elif ad == "takvim":
        p.drawRoundedRect(QRectF(6, 9, 24, 21), 3, 3)
        p.drawLine(6, 15, 30, 15)
        p.drawLine(12, 6, 12, 11)
        p.drawLine(24, 6, 24, 11)
        for rx in (11, 17, 23):
            for ry in (19, 24):
                p.drawRect(QRectF(rx, ry, 2.5, 2.5))
    elif ad == "oda":
        p.drawLine(6, 26, 6, 13)
        p.drawLine(6, 22, 30, 22)
        p.drawLine(30, 26, 30, 17)
        p.drawRoundedRect(QRectF(10, 15, 7, 5), 2, 2)
        p.drawRoundedRect(QRectF(18, 15, 11, 7), 2, 2)
    elif ad == "musteri":
        p.drawEllipse(QRectF(10, 8, 8, 8))
        p.drawArc(QRectF(5, 19, 18, 12), 0, 180 * 16)
        p.drawEllipse(QRectF(21, 10, 6, 6))
        p.drawArc(QRectF(19, 20, 12, 9), 0, 180 * 16)
    elif ad == "calisan":
        p.drawRoundedRect(QRectF(5, 8, 26, 20), 3, 3)
        p.drawEllipse(QRectF(9, 13, 6, 6))
        p.drawLine(8, 24, 16, 24)
        p.drawLine(19, 15, 27, 15)
        p.drawLine(19, 20, 25, 20)
    elif ad == "rapor":
        p.drawLine(7, 28, 29, 28)
        p.drawLine(11, 28, 11, 19)
        p.drawLine(18, 28, 18, 11)
        p.drawLine(25, 28, 25, 15)
    elif ad == "ayarlar":
        p.drawEllipse(QRectF(13, 13, 10, 10))
        p.drawEllipse(QRectF(8, 8, 20, 20))
        for x1, y1, x2, y2 in (
            (18, 5, 18, 8),
            (18, 28, 18, 31),
            (5, 18, 8, 18),
            (28, 18, 31, 18),
        ):
            p.drawLine(x1, y1, x2, y2)
    elif ad == "cikis":
        p.drawLine(14, 8, 8, 8)
        p.drawLine(8, 8, 8, 28)
        p.drawLine(8, 28, 14, 28)
        p.drawLine(15, 18, 28, 18)
        p.drawLine(23, 13, 28, 18)
        p.drawLine(23, 23, 28, 18)
    elif ad == "yenile":
        p.drawArc(QRectF(8, 8, 20, 20), 35 * 16, 285 * 16)
        p.drawLine(25, 9, 27, 15)
        p.drawLine(27, 15, 21, 15)
    elif ad == "ekle":
        p.drawLine(18, 9, 18, 27)
        p.drawLine(9, 18, 27, 18)
    elif ad == "giris_ok":
        p.drawLine(22, 8, 28, 8)
        p.drawLine(28, 8, 28, 28)
        p.drawLine(28, 28, 22, 28)
        p.drawLine(8, 18, 22, 18)
        p.drawLine(17, 13, 22, 18)
        p.drawLine(17, 23, 22, 18)
    elif ad == "trend":
        yol = QPainterPath()
        yol.moveTo(6, 25)
        yol.lineTo(14, 17)
        yol.lineTo(19, 21)
        yol.lineTo(29, 11)
        p.drawPath(yol)
        p.drawLine(23, 11, 29, 11)
        p.drawLine(29, 11, 29, 17)

    p.end()
    return QIcon(tuval)


def marka_logo_pixmap(genislik: int = 128, yukseklik: int = 108) -> QPixmap:
    if LOGO_YOLU.exists():
        resim = QPixmap(str(LOGO_YOLU))
        if not resim.isNull():
            return resim.scaled(
                genislik,
                yukseklik,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    tuval, p = _bos_tuval(min(genislik, yukseklik))
    p.end()
    return tuval


def kullanici_avatar_pixmap(ad_soyad: str, boyut: int = 36) -> QPixmap:
    parcalar = [p for p in ad_soyad.strip().split() if p]
    if len(parcalar) >= 2:
        harfler = (parcalar[0][0] + parcalar[-1][0]).upper()
    elif parcalar:
        harfler = parcalar[0][:2].upper()
    else:
        harfler = "HR"
    tuval, p = _bos_tuval(boyut)
    p.setPen(QPen(QColor("#CBD6CE"), 1.5))
    p.setBrush(QColor("#DAE5DD"))
    p.drawEllipse(QRectF(1, 1, boyut - 2, boyut - 2))
    p.setPen(QColor("#1F4A37"))
    font = QFont("Segoe UI", int(boyut * 0.34), QFont.Weight.Bold)
    p.setFont(font)
    p.drawText(QRectF(0, 0, boyut, boyut), Qt.AlignmentFlag.AlignCenter, harfler)
    p.end()
    return tuval


def nokta_pixmap(renk: str, boyut: int = 10) -> QPixmap:
    tuval, p = _bos_tuval(boyut)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(renk))
    p.drawEllipse(QRectF(1, 1, boyut - 2, boyut - 2))
    p.end()
    return tuval
