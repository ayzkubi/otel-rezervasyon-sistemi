from datetime import date
import sqlite3
from typing import Any
from modeller.kisi import Musteri
from repository.temel_repository import TemelRepository


class MusteriRepository(TemelRepository):
    def _satirdan_nesne(self, satir: sqlite3.Row) -> Musteri:
        return Musteri(
            id=satir["id"],
            ad=satir["ad"],
            soyad=satir["soyad"],
            tc_pasaport_no=satir["tc_pasaport_no"],
            telefon=satir["telefon"],
            eposta=satir["eposta"],
            uyruk=satir["uyruk"],
            dogum_tarihi=satir["dogum_tarihi"],
            kayit_tarihi=satir["kayit_tarihi"],
            aktif=bool(satir["aktif"]),
        )

    def ekle(self, nesne: Musteri) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO musteriler (
                    ad, soyad, tc_pasaport_no, telefon, eposta,
                    uyruk, dogum_tarihi, kayit_tarihi, aktif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nesne.ad,
                    nesne.soyad,
                    nesne.tc_pasaport_no,
                    nesne.telefon,
                    nesne.eposta,
                    nesne.uyruk,
                    nesne.dogum_tarihi,
                    nesne.kayit_tarihi,
                    1 if nesne.aktif else 0,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> Musteri | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM musteriler WHERE id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[Musteri]:
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM musteriler ORDER BY id ASC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: Musteri) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE musteriler
                SET ad = ?, soyad = ?, tc_pasaport_no = ?, telefon = ?,
                    eposta = ?, uyruk = ?, dogum_tarihi = ?, aktif = ?
                WHERE id = ?
                """,
                (
                    nesne.ad,
                    nesne.soyad,
                    nesne.tc_pasaport_no,
                    nesne.telefon,
                    nesne.eposta,
                    nesne.uyruk,
                    nesne.dogum_tarihi,
                    1 if nesne.aktif else 0,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM musteriler WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[Musteri]:
        kosullar: list[str] = []
        parametreler: list[Any] = []
        arama = str(kriterler.get("arama", "")).strip()
        if arama:
            desen = f"%{arama}%"
            kosullar.append(
                "(ad || ' ' || soyad LIKE ? OR telefon LIKE ? OR tc_pasaport_no LIKE ?)"
            )
            parametreler.extend([desen, desen, desen])
        uyruk = str(kriterler.get("uyruk", "")).strip()
        if uyruk and uyruk != "Tümü":
            kosullar.append("uyruk = ?")
            parametreler.append(uyruk)
        if kriterler.get("sadece_aktif"):
            kosullar.append("aktif = 1")
        sorgu = "SELECT * FROM musteriler"
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY id ASC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def uyruklari_getir(self) -> list[str]:
        satirlar = self._vt.baglan().execute(
            "SELECT DISTINCT uyruk FROM musteriler WHERE uyruk != '' ORDER BY uyruk ASC"
        ).fetchall()
        return [s["uyruk"] for s in satirlar]

    def konaklama_sayilarini_getir(self) -> dict[int, int]:
        satirlar = self._vt.baglan().execute(
            """
            SELECT musteri_id, COUNT(*) AS sayi
            FROM rezervasyonlar
            WHERE durum != 'İptal'
            GROUP BY musteri_id
            """
        ).fetchall()
        return {int(s["musteri_id"]): int(s["sayi"]) for s in satirlar}

    def aktif_veya_gelecek_rezervasyon_var_mi(
        self, musteri_id: int, referans_tarih: date | None = None
    ) -> bool:
        bugun = (referans_tarih or date.today()).isoformat()
        sayi = self._vt.baglan().execute(
            """
            SELECT COUNT(*) FROM rezervasyonlar
            WHERE musteri_id = ?
              AND durum NOT IN ('İptal', 'Tamamlandı')
              AND (durum IN ('Beklemede', 'Onaylandı', 'Konaklıyor') OR cikis_tarihi >= ?)
            """,
            (musteri_id, bugun),
        ).fetchone()[0]
        return sayi > 0

    def herhangi_rezervasyon_var_mi(self, musteri_id: int) -> bool:
        sayi = self._vt.baglan().execute(
            "SELECT COUNT(*) FROM rezervasyonlar WHERE musteri_id = ?",
            (musteri_id,),
        ).fetchone()[0]
        return sayi > 0
