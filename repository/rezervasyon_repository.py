from datetime import date
import sqlite3
from typing import Any
from modeller.rezervasyon import Rezervasyon, RezervasyonHizmet
from repository.temel_repository import TemelRepository


class RezervasyonRepository(TemelRepository):
    _TEMEL_SORGU = """
        SELECT r.*,
               (m.ad || ' ' || m.soyad) AS musteri_ad_soyad,
               o.oda_no AS oda_no,
               t.ad AS oda_tipi_adi,
               COALESCE(od_ozet.odenen, 0.0) AS odenen_tutar
        FROM rezervasyonlar r
        JOIN musteriler m ON m.id = r.musteri_id
        JOIN odalar o ON o.id = r.oda_id
        JOIN oda_tipleri t ON t.id = o.oda_tipi_id
        LEFT JOIN (
            SELECT rezervasyon_id, SUM(tutar) AS odenen
            FROM odemeler
            GROUP BY rezervasyon_id
        ) od_ozet ON od_ozet.rezervasyon_id = r.id
    """

    def _satirdan_nesne(self, satir: sqlite3.Row) -> Rezervasyon:
        return Rezervasyon(
            id=satir["id"],
            rezervasyon_no=satir["rezervasyon_no"],
            musteri_id=satir["musteri_id"],
            oda_id=satir["oda_id"],
            kullanici_id=satir["kullanici_id"],
            giris_tarihi=satir["giris_tarihi"],
            cikis_tarihi=satir["cikis_tarihi"],
            yetiskin_sayisi=satir["yetiskin_sayisi"],
            cocuk_sayisi=satir["cocuk_sayisi"],
            durum=satir["durum"],
            toplam_tutar=satir["toplam_tutar"],
            indirim=satir["indirim"],
            notlar=satir["notlar"],
            olusturma_zamani=satir["olusturma_zamani"],
            musteri_ad_soyad=satir["musteri_ad_soyad"],
            oda_no=satir["oda_no"],
            oda_tipi_adi=satir["oda_tipi_adi"],
            odenen_tutar=satir["odenen_tutar"],
        )

    def yeni_rezervasyon_no_uret(self) -> str:
        satir = self._vt.baglan().execute(
            """
            SELECT MAX(CAST(SUBSTR(rezervasyon_no, 3) AS INTEGER)) AS en_buyuk
            FROM rezervasyonlar
            WHERE rezervasyon_no LIKE 'R-%'
            """
        ).fetchone()
        en_buyuk = max(1000, int(satir["en_buyuk"] or 1000)) if satir else 1000
        return f"R-{en_buyuk + 1}"

    def ekle(self, nesne: Rezervasyon) -> int:
        with self._vt.islem() as baglanti:
            imlec = baglanti.execute(
                """
                INSERT INTO rezervasyonlar (
                    rezervasyon_no, musteri_id, oda_id, kullanici_id,
                    giris_tarihi, cikis_tarihi, yetiskin_sayisi, cocuk_sayisi,
                    durum, toplam_tutar, indirim, notlar, olusturma_zamani
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nesne.rezervasyon_no,
                    nesne.musteri_id,
                    nesne.oda_id,
                    nesne.kullanici_id,
                    nesne.giris_tarihi.isoformat(),
                    nesne.cikis_tarihi.isoformat(),
                    nesne.yetiskin_sayisi,
                    nesne.cocuk_sayisi,
                    nesne.durum,
                    nesne.toplam_tutar,
                    nesne.indirim,
                    nesne.notlar,
                    nesne.olusturma_zamani,
                ),
            )
            nesne.id = imlec.lastrowid
            return int(imlec.lastrowid)

    def getir(self, kayit_id: int) -> Rezervasyon | None:
        satir = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} WHERE r.id = ?",
            (kayit_id,),
        ).fetchone()
        return self._satirdan_nesne(satir) if satir else None

    def tumunu_getir(self) -> list[Rezervasyon]:
        satirlar = self._vt.baglan().execute(
            f"{self._TEMEL_SORGU} ORDER BY r.giris_tarihi DESC, r.id DESC"
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def guncelle(self, nesne: Rezervasyon) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                """
                UPDATE rezervasyonlar
                SET musteri_id = ?, oda_id = ?, giris_tarihi = ?, cikis_tarihi = ?,
                    yetiskin_sayisi = ?, cocuk_sayisi = ?, durum = ?,
                    toplam_tutar = ?, indirim = ?, notlar = ?
                WHERE id = ?
                """,
                (
                    nesne.musteri_id,
                    nesne.oda_id,
                    nesne.giris_tarihi.isoformat(),
                    nesne.cikis_tarihi.isoformat(),
                    nesne.yetiskin_sayisi,
                    nesne.cocuk_sayisi,
                    nesne.durum,
                    nesne.toplam_tutar,
                    nesne.indirim,
                    nesne.notlar,
                    nesne.id,
                ),
            )

    def sil(self, kayit_id: int) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute("DELETE FROM rezervasyonlar WHERE id = ?", (kayit_id,))

    def filtrele(self, **kriterler: Any) -> list[Rezervasyon]:
        kosullar: list[str] = []
        parametreler: list[Any] = []
        arama = str(kriterler.get("arama", "")).strip()
        if arama:
            desen = f"%{arama}%"
            kosullar.append(
                "(r.rezervasyon_no LIKE ? OR (m.ad || ' ' || m.soyad) LIKE ? OR o.oda_no LIKE ?)"
            )
            parametreler.extend([desen, desen, desen])
        durum = str(kriterler.get("durum", "")).strip()
        if durum and durum != "Tümü":
            kosullar.append("r.durum = ?")
            parametreler.append(durum)
        if kriterler.get("oda_tipi_id"):
            kosullar.append("o.oda_tipi_id = ?")
            parametreler.append(int(kriterler["oda_tipi_id"]))
        if kriterler.get("musteri_id"):
            kosullar.append("r.musteri_id = ?")
            parametreler.append(int(kriterler["musteri_id"]))
        baslangic = kriterler.get("baslangic_tarihi")
        if baslangic:
            bas_str = baslangic.isoformat() if isinstance(baslangic, date) else str(baslangic)
            kosullar.append("r.giris_tarihi >= ?")
            parametreler.append(bas_str)
        bitis = kriterler.get("bitis_tarihi")
        if bitis:
            bit_str = bitis.isoformat() if isinstance(bitis, date) else str(bitis)
            kosullar.append("r.giris_tarihi <= ?")
            parametreler.append(bit_str)
        sorgu = self._TEMEL_SORGU
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY r.giris_tarihi DESC, r.id DESC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def cakisan_oda_haritasi_getir(
        self,
        giris_tarihi: date,
        cikis_tarihi: date,
        haric_rezervasyon_id: int | None = None,
    ) -> dict[int, str]:
        parametreler: list[Any] = [cikis_tarihi.isoformat(), giris_tarihi.isoformat()]
        sorgu = """
            SELECT oda_id, rezervasyon_no
            FROM rezervasyonlar
            WHERE durum != 'İptal'
              AND giris_tarihi < ?
              AND cikis_tarihi > ?
        """
        if haric_rezervasyon_id is not None:
            sorgu += " AND id != ?"
            parametreler.append(int(haric_rezervasyon_id))
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return {int(s["oda_id"]): str(s["rezervasyon_no"]) for s in satirlar}

    def cakisan_rezervasyonlari_getir(
        self,
        oda_id: int,
        giris_tarihi: date,
        cikis_tarihi: date,
        haric_rezervasyon_id: int | None = None,
    ) -> list[Rezervasyon]:
        parametreler: list[Any] = [
            int(oda_id),
            cikis_tarihi.isoformat(),
            giris_tarihi.isoformat(),
        ]
        sorgu = f"""
            {self._TEMEL_SORGU}
            WHERE r.oda_id = ?
              AND r.durum != 'İptal'
              AND r.giris_tarihi < ?
              AND r.cikis_tarihi > ?
        """
        if haric_rezervasyon_id is not None:
            sorgu += " AND r.id != ?"
            parametreler.append(int(haric_rezervasyon_id))
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def hizmetleri_kaydet(
        self, rezervasyon_id: int, hizmetler: list[RezervasyonHizmet]
    ) -> None:
        with self._vt.islem() as baglanti:
            baglanti.execute(
                "DELETE FROM rezervasyon_hizmetler WHERE rezervasyon_id = ?",
                (rezervasyon_id,),
            )
            for kalem in hizmetler:
                baglanti.execute(
                    """
                    INSERT INTO rezervasyon_hizmetler (
                        rezervasyon_id, ek_hizmet_id, adet, uygulanan_birim_fiyat
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (
                        rezervasyon_id,
                        kalem.ek_hizmet_id,
                        kalem.adet,
                        kalem.uygulanan_birim_fiyat,
                    ),
                )

    def hizmetleri_getir(self, rezervasyon_id: int) -> list[RezervasyonHizmet]:
        satirlar = self._vt.baglan().execute(
            """
            SELECT rh.id, rh.rezervasyon_id, rh.ek_hizmet_id, rh.adet,
                   rh.uygulanan_birim_fiyat, eh.ad AS hizmet_adi,
                   eh.fiyatlama_turu AS fiyatlama_turu
            FROM rezervasyon_hizmetler rh
            JOIN ek_hizmetler eh ON eh.id = rh.ek_hizmet_id
            WHERE rh.rezervasyon_id = ?
            ORDER BY rh.id ASC
            """,
            (rezervasyon_id,),
        ).fetchall()
        return [
            RezervasyonHizmet(
                id=s["id"],
                rezervasyon_id=s["rezervasyon_id"],
                ek_hizmet_id=s["ek_hizmet_id"],
                adet=s["adet"],
                uygulanan_birim_fiyat=s["uygulanan_birim_fiyat"],
                hizmet_adi=s["hizmet_adi"],
                fiyatlama_turu=s["fiyatlama_turu"],
            )
            for s in satirlar
        ]

    def tarih_araligindaki_rezervasyonlar(
        self,
        baslangic: date,
        bitis: date,
        oda_tipi_id: int | None = None,
        kat: int | None = None,
        iptalleri_dahil_et: bool = False,
    ) -> list[Rezervasyon]:
        kosullar = ["r.giris_tarihi <= ?", "r.cikis_tarihi >= ?"]
        parametreler: list[Any] = [bitis.isoformat(), baslangic.isoformat()]
        if not iptalleri_dahil_et:
            kosullar.append("r.durum != 'İptal'")
        if oda_tipi_id:
            kosullar.append("o.oda_tipi_id = ?")
            parametreler.append(int(oda_tipi_id))
        if kat is not None:
            kosullar.append("o.kat = ?")
            parametreler.append(int(kat))
        sorgu = f"{self._TEMEL_SORGU} WHERE {' AND '.join(kosullar)} ORDER BY r.giris_tarihi ASC"
        satirlar = self._vt.baglan().execute(sorgu, parametreler).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def gunun_girisleri(self, hedef_tarih: date) -> list[Rezervasyon]:
        satirlar = self._vt.baglan().execute(
            f"""
            {self._TEMEL_SORGU}
            WHERE r.giris_tarihi = ? AND r.durum != 'İptal'
            ORDER BY r.id ASC
            """,
            (hedef_tarih.isoformat(),),
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def gunun_cikislari(self, hedef_tarih: date) -> list[Rezervasyon]:
        satirlar = self._vt.baglan().execute(
            f"""
            {self._TEMEL_SORGU}
            WHERE r.cikis_tarihi = ? AND r.durum != 'İptal'
            ORDER BY r.id ASC
            """,
            (hedef_tarih.isoformat(),),
        ).fetchall()
        return [self._satirdan_nesne(s) for s in satirlar]

    def musteri_gecmisi(self, musteri_id: int) -> list[Rezervasyon]:
        return self.filtrele(musteri_id=musteri_id)
