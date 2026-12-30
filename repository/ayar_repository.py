import sqlite3
from typing import Any
from modeller.rezervasyon import EkHizmet, SezonAyari
from repository.temel_repository import TemelRepository


class EkHizmetRepository(TemelRepository):
    def _satirdan_nesne(self, satir: sqlite3.Row) -> EkHizmet:
        return EkHizmet(
            id=satir["id"],
            ad=satir["ad"],
            birim_fiyat=satir["birim_fiyat"],
            fiyatlama_turu=satir["fiyatlama_turu"],
        )

    def ekle(self, nesne: EkHizmet) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO ek_hizmetler (ad, birim_fiyat, fiyatlama_turu)
                VALUES (?, ?, ?)
                """,
                (nesne.ad, nesne.birim_fiyat, nesne.fiyatlama_turu),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> EkHizmet | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM ek_hizmetler WHERE id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def ada_gore_getir(self, ad: str) -> EkHizmet | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM ek_hizmetler WHERE LOWER(ad) = LOWER(?)",
            (ad.strip(),),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[EkHizmet]:
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM ek_hizmetler ORDER BY id ASC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: EkHizmet) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE ek_hizmetler
                SET ad = ?, birim_fiyat = ?, fiyatlama_turu = ?
                WHERE id = ?
                """,
                (nesne.ad, nesne.birim_fiyat, nesne.fiyatlama_turu, nesne.id),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM ek_hizmetler WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[EkHizmet]:
        arama = str(kriterler.get("arama", "")).strip()
        if not arama:
            return self.tumunu_getir()
        desen = f"%{arama}%"
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM ek_hizmetler WHERE ad LIKE ? ORDER BY id ASC",
            (desen,),
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def kullaniliyor_mu(self, ek_hizmet_id: int) -> bool:
        sayi = self._vt.baglan().execute(
            "SELECT COUNT(*) FROM rezervasyon_hizmetler WHERE ek_hizmet_id = ?",
            (ek_hizmet_id,),
        ).fetchone()[0]
        return sayi > 0


class SezonRepository(TemelRepository):
    def _satirdan_nesne(self, satir: sqlite3.Row) -> SezonAyari:
        return SezonAyari(
            id=satir["id"],
            ad=satir["ad"],
            baslangic_tarihi=satir["baslangic_tarihi"],
            bitis_tarihi=satir["bitis_tarihi"],
            fiyat_katsayisi=satir["fiyat_katsayisi"],
        )

    def ekle(self, nesne: SezonAyari) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO sezon_ayarlari (ad, baslangic_tarihi, bitis_tarihi, fiyat_katsayisi)
                VALUES (?, ?, ?, ?)
                """,
                (
                    nesne.ad,
                    nesne.baslangic_tarihi,
                    nesne.bitis_tarihi,
                    nesne.fiyat_katsayisi,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> SezonAyari | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM sezon_ayarlari WHERE id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[SezonAyari]:
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM sezon_ayarlari ORDER BY id ASC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: SezonAyari) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE sezon_ayarlari
                SET ad = ?, baslangic_tarihi = ?, bitis_tarihi = ?, fiyat_katsayisi = ?
                WHERE id = ?
                """,
                (
                    nesne.ad,
                    nesne.baslangic_tarihi,
                    nesne.bitis_tarihi,
                    nesne.fiyat_katsayisi,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM sezon_ayarlari WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[SezonAyari]:
        arama = str(kriterler.get("arama", "")).strip()
        if not arama:
            return self.tumunu_getir()
        desen = f"%{arama}%"
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM sezon_ayarlari WHERE ad LIKE ? ORDER BY id ASC",
            (desen,),
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]
