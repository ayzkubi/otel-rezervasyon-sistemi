from contextlib import contextmanager
from pathlib import Path
import sqlite3


class VeritabaniYoneticisi:
    _KULLANICI_TABLO_SQL = """
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad_soyad TEXT NOT NULL,
            kullanici_adi TEXT NOT NULL UNIQUE,
            sifre_ozeti TEXT NOT NULL,
            rol TEXT NOT NULL CHECK (rol IN (
                'yonetici',
                'resepsiyon',
                'muhasebe',
                'teknik_departman',
                'bellboy',
                'sef',
                'komi',
                'garson',
                'asci',
                'house_keeper'
            )),
            telefon TEXT NOT NULL DEFAULT '',
            eposta TEXT NOT NULL DEFAULT '',
            vardiya TEXT NOT NULL DEFAULT 'Gündüz',
            aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
        );
    """

    def __init__(self, dosya_yolu: str | Path = "otel.db"):
        self._dosya_yolu = str(dosya_yolu)
        self._baglanti: sqlite3.Connection | None = None

    @property
    def dosya_yolu(self) -> str:
        return self._dosya_yolu

    def baglan(self) -> sqlite3.Connection:
        if self._baglanti is None:
            baglanti = sqlite3.connect(self._dosya_yolu)
            baglanti.row_factory = sqlite3.Row
            baglanti.execute("PRAGMA foreign_keys = ON")
            self._baglanti = baglanti
        return self._baglanti

    def kapat(self) -> None:
        if self._baglanti is not None:
            self._baglanti.close()
            self._baglanti = None

    @contextmanager
    def islem(self):
        baglanti = self.baglan()
        try:
            yield baglanti
            baglanti.commit()
        except Exception:
            baglanti.rollback()
            raise

    def _kullanicilar_tablosunu_guncelle(self, baglanti: sqlite3.Connection) -> None:
        satir = baglanti.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'kullanicilar'"
        ).fetchone()
        if satir is None:
            return
        tanim = str(satir["sql"] or "")
        if "house_keeper" in tanim and "vardiya" in tanim:
            return

        mevcut_sutunlar = {
            s["name"]
            for s in baglanti.execute("PRAGMA table_info(kullanicilar)").fetchall()
        }
        vardiya_ifade = "vardiya" if "vardiya" in mevcut_sutunlar else "'Gündüz'"

        baglanti.execute("PRAGMA foreign_keys = OFF")
        baglanti.execute("PRAGMA legacy_alter_table = ON")
        baglanti.execute("ALTER TABLE kullanicilar RENAME TO kullanicilar_eski")
        baglanti.execute(self._KULLANICI_TABLO_SQL)
        baglanti.execute(
            f"""
            INSERT INTO kullanicilar (
                id, ad_soyad, kullanici_adi, sifre_ozeti, rol, telefon, eposta, vardiya, aktif
            )
            SELECT id, ad_soyad, kullanici_adi, sifre_ozeti, rol, telefon, eposta, {vardiya_ifade}, aktif
            FROM kullanicilar_eski
            """
        )
        baglanti.execute("DROP TABLE kullanicilar_eski")
        baglanti.execute("PRAGMA legacy_alter_table = OFF")
        baglanti.execute("PRAGMA foreign_keys = ON")

    def _bozuk_fk_onar(self, baglanti: sqlite3.Connection) -> None:
        bozuklar = baglanti.execute(
            """
            SELECT name, sql FROM sqlite_master
            WHERE type = 'table' AND sql LIKE '%kullanicilar_eski%'
            """
        ).fetchall()
        if not bozuklar:
            return
        baglanti.execute("PRAGMA foreign_keys = OFF")
        baglanti.execute("PRAGMA legacy_alter_table = ON")
        for satir in bozuklar:
            tablo = str(satir["name"])
            yeni_sql = str(satir["sql"]).replace('"kullanicilar_eski"', "kullanicilar").replace("kullanicilar_eski", "kullanicilar")
            yedek = f"{tablo}_yedek"
            sutunlar = [
                str(s["name"])
                for s in baglanti.execute(f"PRAGMA table_info({tablo})").fetchall()
            ]
            sutun_listesi = ", ".join(sutunlar)
            baglanti.execute(f"ALTER TABLE {tablo} RENAME TO {yedek}")
            baglanti.execute(yeni_sql)
            baglanti.execute(
                f"INSERT INTO {tablo} ({sutun_listesi}) SELECT {sutun_listesi} FROM {yedek}"
            )
            baglanti.execute(f"DROP TABLE {yedek}")
        baglanti.execute("PRAGMA legacy_alter_table = OFF")
        baglanti.execute("PRAGMA foreign_keys = ON")

    _GOREV_TABLO_SQL = """
        CREATE TABLE IF NOT EXISTS departman_gorevleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            departman TEXT NOT NULL CHECK (departman IN (
                'resepsiyon',
                'muhasebe',
                'teknik_departman',
                'bellboy',
                'sef',
                'komi',
                'garson',
                'asci',
                'house_keeper'
            )),
            baslik TEXT NOT NULL,
            aciklama TEXT NOT NULL DEFAULT '',
            sorumlu_id INTEGER REFERENCES kullanicilar(id) ON DELETE SET NULL,
            oda_no TEXT NOT NULL DEFAULT '',
            durum TEXT NOT NULL DEFAULT 'Bekliyor' CHECK (durum IN ('Bekliyor', 'Devam Ediyor', 'Tamamlandı')),
            tarih TEXT NOT NULL,
            olusturan_id INTEGER NOT NULL REFERENCES kullanicilar(id)
        );
    """

    def _gorevler_tablosunu_guncelle(self, baglanti: sqlite3.Connection) -> None:
        satir = baglanti.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'departman_gorevleri'"
        ).fetchone()
        if satir is None:
            return
        tanim = str(satir["sql"] or "")
        if "'resepsiyon'" in tanim:
            return
        baglanti.execute("PRAGMA foreign_keys = OFF")
        baglanti.execute("PRAGMA legacy_alter_table = ON")
        baglanti.execute("ALTER TABLE departman_gorevleri RENAME TO departman_gorevleri_eski")
        baglanti.execute(self._GOREV_TABLO_SQL)
        baglanti.execute(
            """
            INSERT INTO departman_gorevleri (
                id, departman, baslik, aciklama, sorumlu_id, oda_no, durum, tarih, olusturan_id
            )
            SELECT id, departman, baslik, aciklama, sorumlu_id, oda_no, durum, tarih, olusturan_id
            FROM departman_gorevleri_eski
            """
        )
        baglanti.execute("DROP TABLE departman_gorevleri_eski")
        baglanti.execute("PRAGMA legacy_alter_table = OFF")
        baglanti.execute("PRAGMA foreign_keys = ON")

    def tablolari_olustur(self) -> None:
        baglanti = self.baglan()
        with self.islem():
            self._kullanicilar_tablosunu_guncelle(baglanti)
            self._bozuk_fk_onar(baglanti)
            self._gorevler_tablosunu_guncelle(baglanti)
            baglanti.executescript(
                f"""
                {self._KULLANICI_TABLO_SQL}

                CREATE TABLE IF NOT EXISTS musteriler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL,
                    soyad TEXT NOT NULL,
                    tc_pasaport_no TEXT NOT NULL,
                    telefon TEXT NOT NULL,
                    eposta TEXT NOT NULL DEFAULT '',
                    uyruk TEXT NOT NULL DEFAULT 'T.C.',
                    dogum_tarihi TEXT NOT NULL DEFAULT '',
                    kayit_tarihi TEXT NOT NULL,
                    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS oda_tipleri (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL UNIQUE,
                    kapasite INTEGER NOT NULL CHECK (kapasite > 0),
                    gecelik_taban_fiyat REAL NOT NULL CHECK (gecelik_taban_fiyat > 0),
                    aciklama TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS odalar (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    oda_no TEXT NOT NULL UNIQUE,
                    oda_tipi_id INTEGER NOT NULL REFERENCES oda_tipleri(id),
                    kat INTEGER NOT NULL,
                    durum TEXT NOT NULL DEFAULT 'Boş' CHECK (durum IN ('Boş', 'Dolu', 'Temizlikte', 'Bakımda')),
                    ozellikler TEXT NOT NULL DEFAULT '',
                    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS rezervasyonlar (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rezervasyon_no TEXT NOT NULL UNIQUE,
                    musteri_id INTEGER NOT NULL REFERENCES musteriler(id),
                    oda_id INTEGER NOT NULL REFERENCES odalar(id),
                    kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                    giris_tarihi TEXT NOT NULL,
                    cikis_tarihi TEXT NOT NULL,
                    yetiskin_sayisi INTEGER NOT NULL CHECK (yetiskin_sayisi >= 1),
                    cocuk_sayisi INTEGER NOT NULL DEFAULT 0 CHECK (cocuk_sayisi >= 0),
                    durum TEXT NOT NULL DEFAULT 'Beklemede' CHECK (durum IN ('Beklemede', 'Onaylandı', 'Konaklıyor', 'Tamamlandı', 'İptal')),
                    toplam_tutar REAL NOT NULL CHECK (toplam_tutar >= 0),
                    indirim REAL NOT NULL DEFAULT 0 CHECK (indirim >= 0),
                    notlar TEXT NOT NULL DEFAULT '',
                    olusturma_zamani TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS odemeler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rezervasyon_id INTEGER NOT NULL REFERENCES rezervasyonlar(id) ON DELETE CASCADE,
                    kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                    tutar REAL NOT NULL CHECK (tutar > 0),
                    odeme_turu TEXT NOT NULL CHECK (odeme_turu IN ('Nakit', 'Kart', 'Havale')),
                    tarih TEXT NOT NULL,
                    aciklama TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS ek_hizmetler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL UNIQUE,
                    birim_fiyat REAL NOT NULL CHECK (birim_fiyat >= 0),
                    fiyatlama_turu TEXT NOT NULL CHECK (fiyatlama_turu IN ('kişi/gün', 'adet'))
                );

                CREATE TABLE IF NOT EXISTS rezervasyon_hizmetler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rezervasyon_id INTEGER NOT NULL REFERENCES rezervasyonlar(id) ON DELETE CASCADE,
                    ek_hizmet_id INTEGER NOT NULL REFERENCES ek_hizmetler(id),
                    adet INTEGER NOT NULL CHECK (adet > 0),
                    uygulanan_birim_fiyat REAL NOT NULL CHECK (uygulanan_birim_fiyat >= 0)
                );

                CREATE TABLE IF NOT EXISTS sezon_ayarlari (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL,
                    baslangic_tarihi TEXT NOT NULL,
                    bitis_tarihi TEXT NOT NULL,
                    fiyat_katsayisi REAL NOT NULL CHECK (fiyat_katsayisi > 0)
                );

                {self._GOREV_TABLO_SQL}

                CREATE INDEX IF NOT EXISTS idx_rez_oda_tarih
                    ON rezervasyonlar (oda_id, giris_tarihi, cikis_tarihi);
                CREATE INDEX IF NOT EXISTS idx_rez_giris
                    ON rezervasyonlar (giris_tarihi);
                CREATE INDEX IF NOT EXISTS idx_rez_durum
                    ON rezervasyonlar (durum);
                CREATE INDEX IF NOT EXISTS idx_odeme_rez
                    ON odemeler (rezervasyon_id);
                CREATE INDEX IF NOT EXISTS idx_oda_filtre
                    ON odalar (kat, durum, oda_tipi_id);
                """
            )
