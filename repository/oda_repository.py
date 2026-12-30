from datetime import date
import sqlite3
from typing import Any
from modeller.oda import Oda, OdaTipi
from repository.temel_repository import TemelRepository


class OdaTipiRepository(TemelRepository):
    def _satirdan_nesne(self, satir: sqlite3.Row) -> OdaTipi:
        return OdaTipi(
            id=satir["id"],
            ad=satir["ad"],
            kapasite=satir["kapasite"],
            gecelik_taban_fiyat=satir["gecelik_taban_fiyat"],
            aciklama=satir["aciklama"],
        )

    def ekle(self, nesne: OdaTipi) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO oda_tipleri (ad, kapasite, gecelik_taban_fiyat, aciklama)
                VALUES (?, ?, ?, ?)
                """,
                (nesne.ad, nesne.kapasite, nesne.gecelik_taban_fiyat, nesne.aciklama),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> OdaTipi | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM oda_tipleri WHERE id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def ada_gore_getir(self, ad: str) -> OdaTipi | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM oda_tipleri WHERE LOWER(ad) = LOWER(?)",
            (ad.strip(),),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[OdaTipi]:
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM oda_tipleri ORDER BY id ASC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: OdaTipi) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE oda_tipleri
                SET ad = ?, kapasite = ?, gecelik_taban_fiyat = ?, aciklama = ?
                WHERE id = ?
                """,
                (
                    nesne.ad,
                    nesne.kapasite,
                    nesne.gecelik_taban_fiyat,
                    nesne.aciklama,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM oda_tipleri WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[OdaTipi]:
        arama = str(kriterler.get("arama", "")).strip()
        if not arama:
            return self.tumunu_getir()
        desen = f"%{arama}%"
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM oda_tipleri WHERE ad LIKE ? OR aciklama LIKE ? ORDER BY id ASC",
            (desen, desen),
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def bagli_oda_sayisi(self, oda_tipi_id: int) -> int:
        return int(
            self._vt.baglan().execute(
                "SELECT COUNT(*) FROM odalar WHERE oda_tipi_id = ?",
                (oda_tipi_id,),
            ).fetchone()[0]
        )


class OdaRepository(TemelRepository):
    _TEMEL_SORGU = """
        SELECT o.id, o.oda_no, o.oda_tipi_id, o.kat, o.durum, o.ozellikler, o.aktif,
               t.ad AS tip_ad, t.kapasite AS tip_kapasite,
               t.gecelik_taban_fiyat AS tip_fiyat, t.aciklama AS tip_aciklama
        FROM odalar o
        JOIN oda_tipleri t ON t.id = o.oda_tipi_id
    """

    def _satirdan_nesne(self, satir: sqlite3.Row) -> Oda:
        oda_tipi = OdaTipi(
            id=satir["oda_tipi_id"],
            ad=satir["tip_ad"],
            kapasite=satir["tip_kapasite"],
            gecelik_taban_fiyat=satir["tip_fiyat"],
            aciklama=satir["tip_aciklama"],
        )
        return Oda(
            id=satir["id"],
            oda_no=satir["oda_no"],
            oda_tipi_id=satir["oda_tipi_id"],
            kat=satir["kat"],
            durum=satir["durum"],
            ozellikler=satir["ozellikler"],
            aktif=bool(satir["aktif"]),
            oda_tipi=oda_tipi,
        )

    def ekle(self, nesne: Oda) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO odalar (oda_no, oda_tipi_id, kat, durum, ozellikler, aktif)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    nesne.oda_no,
                    nesne.oda_tipi_id,
                    nesne.kat,
                    nesne.durum,
                    nesne.ozellikler,
                    1 if nesne.aktif else 0,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> Oda | None:
        satir = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} WHERE o.id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def oda_nosuna_gore_getir(self, oda_no: str) -> Oda | None:
        satir = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} WHERE LOWER(o.oda_no) = LOWER(?)",
            (oda_no.strip(),),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[Oda]:
        satirlar = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} ORDER BY o.kat ASC, CAST(o.oda_no AS INTEGER) ASC, o.oda_no ASC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: Oda) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE odalar
                SET oda_no = ?, oda_tipi_id = ?, kat = ?, durum = ?,
                    ozellikler = ?, aktif = ?
                WHERE id = ?
                """,
                (
                    nesne.oda_no,
                    nesne.oda_tipi_id,
                    nesne.kat,
                    nesne.durum,
                    nesne.ozellikler,
                    1 if nesne.aktif else 0,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM odalar WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[Oda]:
        kosullar: list[str] = []
        parametreler: list[Any] = []
        arama = str(kriterler.get("arama", "")).strip()
        if arama:
            desen = f"%{arama}%"
            kosullar.append("(o.oda_no LIKE ? OR o.ozellikler LIKE ? OR t.ad LIKE ?)")
            parametreler.extend([desen, desen, desen])
        if kriterler.get("oda_tipi_id"):
            kosullar.append("o.oda_tipi_id = ?")
            parametreler.append(int(kriterler["oda_tipi_id"]))
        durum = str(kriterler.get("durum", "")).strip()
        if durum and durum != "Tümü":
            kosullar.append("o.durum = ?")
            parametreler.append(durum)
        if kriterler.get("kat") is not None and str(kriterler.get("kat")) not in ("", "Tümü"):
            kosullar.append("o.kat = ?")
            parametreler.append(int(kriterler["kat"]))
        ozellik = str(kriterler.get("ozellik", "")).strip()
        if ozellik and ozellik != "Tümü":
            kosullar.append("o.ozellikler LIKE ?")
            parametreler.append(f"%{ozellik}%")
        aktiflik = str(kriterler.get("aktiflik", "")).strip()
        if aktiflik == "Aktif":
            kosullar.append("o.aktif = 1")
        elif aktiflik == "Pasif":
            kosullar.append("o.aktif = 0")
        elif kriterler.get("sadece_aktif"):
            kosullar.append("o.aktif = 1")
        sorgu = self._TEMEL_SORGU
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY o.kat ASC, CAST(o.oda_no AS INTEGER) ASC, o.oda_no ASC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def katlari_getir(self) -> list[int]:
        satirlar = self._vt.baglan().execute(
            "SELECT DISTINCT kat FROM odalar ORDER BY kat ASC"
        ).fetchall()
        return [int(s["kat"]) for s in satirlar]

    def durum_ozeti_getir(self) -> dict[str, int]:
        ozet = {
            "Toplam": 0,
            Oda.DURUM_BOS: 0,
            Oda.DURUM_DOLU: 0,
            Oda.DURUM_TEMIZLIKTE: 0,
            Oda.DURUM_BAKIMDA: 0,
        }
        satirlar = self._vt.baglan().execute(
            """
            SELECT durum, COUNT(*) AS sayi
            FROM odalar
            WHERE aktif = 1
            GROUP BY durum
            """
        ).fetchall()
        for satir in satirlar:
            durum = satir["durum"]
            sayi = int(satir["sayi"])
            if durum in ozet:
                ozet[durum] = sayi
            ozet["Toplam"] += sayi
        return ozet

    def musait_odalari_getir(
        self,
        giris_tarihi: date,
        cikis_tarihi: date,
        kisi_sayisi: int = 1,
        oda_tipi_id: int | None = None,
        haric_rezervasyon_id: int | None = None,
    ) -> list[Oda]:
        parametreler: list[Any] = [int(kisi_sayisi)]
        kosullar = [
            "o.aktif = 1",
            "o.durum != 'Bakımda'",
            "t.kapasite >= ?",
        ]
        if oda_tipi_id:
            kosullar.append("o.oda_tipi_id = ?")
            parametreler.append(int(oda_tipi_id))
        alt_kosul = """
            o.id NOT IN (
                SELECT r.oda_id FROM rezervasyonlar r
                WHERE r.durum != 'İptal'
                  AND r.giris_tarihi < ?
                  AND r.cikis_tarihi > ?
        """
        parametreler.extend([cikis_tarihi.isoformat(), giris_tarihi.isoformat()])
        if haric_rezervasyon_id is not None:
            alt_kosul += " AND r.id != ?"
            parametreler.append(int(haric_rezervasyon_id))
        alt_kosul += ")"
        kosullar.append(alt_kosul)
        sorgu = f"{self._TEMEL_SORGU} WHERE {' AND '.join(kosullar)} ORDER BY o.kat ASC, CAST(o.oda_no AS INTEGER) ASC, o.oda_no ASC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def aktif_veya_gelecek_rezervasyon_var_mi(
        self, oda_id: int, referans_tarih: date | None = None
    ) -> bool:
        bugun = (referans_tarih or date.today()).isoformat()
        sayi = self._vt.baglan().execute(
            """
            SELECT COUNT(*) FROM rezervasyonlar
            WHERE oda_id = ?
              AND durum NOT IN ('İptal', 'Tamamlandı')
              AND (durum IN ('Beklemede', 'Onaylandı', 'Konaklıyor') OR cikis_tarihi >= ?)
            """,
            (oda_id, bugun),
        ).fetchone()[0]
        return sayi > 0

    def herhangi_rezervasyon_var_mi(self, oda_id: int) -> bool:
        sayi = self._vt.baglan().execute(
            "SELECT COUNT(*) FROM rezervasyonlar WHERE oda_id = ?",
            (oda_id,),
        ).fetchone()[0]
        return sayi > 0
