import sqlite3
from typing import Any
from modeller.rezervasyon import Odeme
from repository.temel_repository import TemelRepository


class OdemeRepository(TemelRepository):
    _TEMEL_SORGU = """
        SELECT od.*, k.ad_soyad AS kullanici_adi
        FROM odemeler od
        JOIN kullanicilar k ON k.id = od.kullanici_id
    """

    def _satirdan_nesne(self, satir: sqlite3.Row) -> Odeme:
        return Odeme(
            id=satir["id"],
            rezervasyon_id=satir["rezervasyon_id"],
            kullanici_id=satir["kullanici_id"],
            tutar=satir["tutar"],
            odeme_turu=satir["odeme_turu"],
            tarih=satir["tarih"],
            aciklama=satir["aciklama"],
            kullanici_adi=satir["kullanici_adi"],
        )

    def ekle(self, nesne: Odeme) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO odemeler (
                    rezervasyon_id, kullanici_id, tutar, odeme_turu, tarih, aciklama
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    nesne.rezervasyon_id,
                    nesne.kullanici_id,
                    nesne.tutar,
                    nesne.odeme_turu,
                    nesne.tarih,
                    nesne.aciklama,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> Odeme | None:
        satir = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} WHERE od.id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[Odeme]:
        satirlar = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} ORDER BY od.tarih DESC, od.id DESC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: Odeme) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE odemeler
                SET tutar = ?, odeme_turu = ?, tarih = ?, aciklama = ?
                WHERE id = ?
                """,
                (
                    nesne.tutar,
                    nesne.odeme_turu,
                    nesne.tarih,
                    nesne.aciklama,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM odemeler WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[Odeme]:
        kosullar: list[str] = []
        parametreler: list[Any] = []
        if kriterler.get("rezervasyon_id"):
            kosullar.append("od.rezervasyon_id = ?")
            parametreler.append(int(kriterler["rezervasyon_id"]))
        if kriterler.get("odeme_turu"):
            kosullar.append("od.odeme_turu = ?")
            parametreler.append(kriterler["odeme_turu"])
        sorgu = self._TEMEL_SORGU
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY od.tarih DESC, od.id DESC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def rezervasyona_gore_getir(self, rezervasyon_id: int) -> list[Odeme]:
        return self.filtrele(rezervasyon_id=rezervasyon_id)

    def rezervasyon_odenen_toplam(self, rezervasyon_id: int) -> float:
        sonuc = self._vt.baglan().execute(
            "SELECT COALESCE(SUM(tutar), 0.0) FROM odemeler WHERE rezervasyon_id = ?",
            (rezervasyon_id,),
        ).fetchone()[0]
        return round(float(sonuc), 2)
