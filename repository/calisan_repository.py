import sqlite3
from typing import Any
from modeller.calisan import DepartmanGorevi
from repository.temel_repository import TemelRepository


class DepartmanGorevRepository(TemelRepository):
    _TEMEL_SORGU = """
        SELECT g.*, COALESCE(k.ad_soyad, '-') AS sorumlu_adi
        FROM departman_gorevleri g
        LEFT JOIN kullanicilar k ON k.id = g.sorumlu_id
    """

    def _satirdan_nesne(self, satir: sqlite3.Row) -> DepartmanGorevi:
        return DepartmanGorevi(
            id=satir["id"],
            departman=satir["departman"],
            baslik=satir["baslik"],
            aciklama=satir["aciklama"],
            sorumlu_id=satir["sorumlu_id"],
            oda_no=satir["oda_no"],
            durum=satir["durum"],
            tarih=satir["tarih"],
            olusturan_id=satir["olusturan_id"],
            sorumlu_adi=satir["sorumlu_adi"],
        )

    def ekle(self, nesne: DepartmanGorevi) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO departman_gorevleri (
                    departman, baslik, aciklama, sorumlu_id, oda_no, durum, tarih, olusturan_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nesne.departman,
                    nesne.baslik,
                    nesne.aciklama,
                    nesne.sorumlu_id,
                    nesne.oda_no,
                    nesne.durum,
                    nesne.tarih,
                    nesne.olusturan_id,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> DepartmanGorevi | None:
        satir = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} WHERE g.id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[DepartmanGorevi]:
        satirlar = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} ORDER BY g.tarih DESC, g.id DESC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: DepartmanGorevi) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE departman_gorevleri
                SET baslik = ?, aciklama = ?, sorumlu_id = ?, oda_no = ?, durum = ?, tarih = ?
                WHERE id = ?
                """,
                (
                    nesne.baslik,
                    nesne.aciklama,
                    nesne.sorumlu_id,
                    nesne.oda_no,
                    nesne.durum,
                    nesne.tarih,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM departman_gorevleri WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[DepartmanGorevi]:
        kosullar: list[str] = []
        parametreler: list[Any] = []
        if kriterler.get("departman"):
            kosullar.append("g.departman = ?")
            parametreler.append(kriterler["departman"])
        durum = str(kriterler.get("durum", "")).strip()
        if durum and durum != "Tümü":
            kosullar.append("g.durum = ?")
            parametreler.append(durum)
        arama = str(kriterler.get("arama", "")).strip()
        if arama:
            desen = f"%{arama}%"
            kosullar.append("(g.baslik LIKE ? OR g.aciklama LIKE ? OR g.oda_no LIKE ?)")
            parametreler.extend([desen, desen, desen])
        sorgu = self._TEMEL_SORGU
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY g.tarih DESC, g.id DESC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]
