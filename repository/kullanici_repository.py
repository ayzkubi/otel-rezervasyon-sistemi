import sqlite3
from typing import Any
from modeller.kisi import Personel
from repository.temel_repository import TemelRepository


class KullaniciRepository(TemelRepository):
    def _satirdan_nesne(self, satir: sqlite3.Row) -> Personel:
        return Personel(
            id=satir["id"],
            ad_soyad=satir["ad_soyad"],
            kullanici_adi=satir["kullanici_adi"],
            sifre_ozeti=satir["sifre_ozeti"],
            rol=satir["rol"],
            aktif=bool(satir["aktif"]),
            telefon=satir["telefon"],
            eposta=satir["eposta"],
            vardiya=satir["vardiya"],
        )

    def ekle(self, nesne: Personel) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO kullanicilar (
                    ad_soyad, kullanici_adi, sifre_ozeti, rol, telefon, eposta, vardiya, aktif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nesne.ad_soyad,
                    nesne.kullanici_adi,
                    nesne.sifre_ozeti,
                    nesne.rol,
                    nesne.telefon,
                    nesne.eposta,
                    nesne.vardiya,
                    1 if nesne.aktif else 0,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> Personel | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM kullanicilar WHERE id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def kullanici_adina_gore_getir(self, kullanici_adi: str) -> Personel | None:
        satir = self._vt.baglan().execute(
            "SELECT * FROM kullanicilar WHERE LOWER(kullanici_adi) = LOWER(?)",
            (kullanici_adi.strip(),),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def epostaya_gore_getir(self, eposta: str) -> Personel | None:
        temiz = eposta.strip()
        if not temiz:
            return None
        satir = self._vt.baglan().execute(
            "SELECT * FROM kullanicilar WHERE LOWER(eposta) = LOWER(?)",
            (temiz,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def telefona_gore_getir(self, telefon: str) -> Personel | None:
        temiz = telefon.strip()
        if not temiz:
            return None
        satir = self._vt.baglan().execute(
            """
            SELECT * FROM kullanicilar
            WHERE REPLACE(REPLACE(REPLACE(REPLACE(telefon, ' ', ''), '-', ''), '(', ''), ')', '') = ?
            """,
            (temiz,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def giris_kimligine_gore_getir(self, giris_bilgisi: str, temiz_telefon: str = "") -> Personel | None:
        temiz = giris_bilgisi.strip()
        if not temiz:
            return None
        satir = self._vt.baglan().execute(
            """
            SELECT * FROM kullanicilar
            WHERE LOWER(eposta) = LOWER(?)
               OR LOWER(kullanici_adi) = LOWER(?)
               OR (
                   ? != '' AND
                   REPLACE(REPLACE(REPLACE(REPLACE(telefon, ' ', ''), '-', ''), '(', ''), ')', '') = ?
               )
            LIMIT 1
            """,
            (temiz, temiz, temiz_telefon, temiz_telefon),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[Personel]:
        satirlar = self._vt.baglan().execute(
            "SELECT * FROM kullanicilar ORDER BY id ASC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: Personel) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE kullanicilar
                SET ad_soyad = ?, kullanici_adi = ?, sifre_ozeti = ?, rol = ?,
                    telefon = ?, eposta = ?, vardiya = ?, aktif = ?
                WHERE id = ?
                """,
                (
                    nesne.ad_soyad,
                    nesne.kullanici_adi,
                    nesne.sifre_ozeti,
                    nesne.rol,
                    nesne.telefon,
                    nesne.eposta,
                    nesne.vardiya,
                    1 if nesne.aktif else 0,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM kullanicilar WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[Personel]:
        kosullar: list[str] = []
        parametreler: list[Any] = []
        if kriterler.get("rol"):
            kosullar.append("rol = ?")
            parametreler.append(kriterler["rol"])
        if kriterler.get("sadece_aktif"):
            kosullar.append("aktif = 1")
        if kriterler.get("arama"):
            desen = f"%{kriterler['arama'].strip()}%"
            kosullar.append("(ad_soyad LIKE ? OR kullanici_adi LIKE ?)")
            parametreler.extend([desen, desen])
        sorgu = "SELECT * FROM kullanicilar"
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY id ASC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def iliskili_kayit_var_mi(self, kullanici_id: int) -> bool:
        baglanti = self._vt.baglan()
        rez_sayisi = baglanti.execute(
            "SELECT COUNT(*) FROM rezervasyonlar WHERE kullanici_id = ?",
            (kullanici_id,),
        ).fetchone()[0]
        odeme_sayisi = baglanti.execute(
            "SELECT COUNT(*) FROM odemeler WHERE kullanici_id = ?",
            (kullanici_id,),
        ).fetchone()[0]
        gorev_sayisi = baglanti.execute(
            "SELECT COUNT(*) FROM departman_gorevleri WHERE olusturan_id = ?",
            (kullanici_id,),
        ).fetchone()[0]
        return (rez_sayisi + odeme_sayisi + gorev_sayisi) > 0
