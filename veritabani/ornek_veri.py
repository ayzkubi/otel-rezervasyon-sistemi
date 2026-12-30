from datetime import date, timedelta
import random
from modeller.calisan import DepartmanGorevi
from modeller.kisi import Personel
from modeller.oda import Oda, OdaTipi
from modeller.rezervasyon import EkHizmet, Odeme, Rezervasyon, SezonAyari
from repository.ayar_repository import EkHizmetRepository, SezonRepository
from repository.calisan_repository import DepartmanGorevRepository
from repository.kullanici_repository import KullaniciRepository
from repository.oda_repository import OdaRepository, OdaTipiRepository
from servisler.kimlik_servisi import KimlikServisi
from veritabani.veritabani_yoneticisi import VeritabaniYoneticisi


_SIFRE_ONBELLEK: dict[str, str] = {}

_ADLAR = (
    "Ahmet", "Elif", "Zeynep", "Kerem", "Mehmet", "Ayşe", "Burak", "Selin",
    "Emre", "Deniz", "Can", "Merve", "Oğuz", "Buse", "Hakan", "Gamze",
    "Onur", "Ece", "Tolga", "Ceren", "Mark", "Hans", "Sophie", "Lucas",
)
_SOYADLAR = (
    "Yılmaz", "Demir", "Kaya", "Aydın", "Çelik", "Şahin", "Arslan", "Öztürk",
    "Koç", "Yıldız", "Doğan", "Karaca", "Yalçın", "Aksoy", "Erdoğan", "Polat",
    "Kılıç", "Aslan", "Güneş", "Kurt", "Johnson", "Müller", "Laurent", "Weber",
)
_UYRUKLAR = (
    "T.C.", "T.C.", "T.C.", "T.C.", "T.C.", "T.C.", "T.C.",
    "Almanya", "Birleşik Krallık", "Fransa", "Hollanda",
)
_OZELLIK_HAVUZU = {
    "Standart Tek": ("Klima", "Klima, Balkon"),
    "Çift": ("Klima, Balkon", "Klima, Balkon, Minibar", "Deniz manzarası, Klima"),
    "Deluxe": (
        "Deniz manzarası, Balkon, Klima",
        "Deniz manzarası, Balkon, Minibar",
        "Klima, Balkon, Minibar",
    ),
    "Aile": (
        "Klima, Balkon, Minibar",
        "Deniz manzarası, Klima, Balkon",
        "Deniz manzarası, Balkon, Klima, Minibar",
    ),
    "Suit": (
        "Deniz manzarası, Balkon, Jakuzi, Minibar",
        "Deniz manzarası, Jakuzi, Minibar, Klima",
    ),
}


def _ozet_al(sifre: str) -> str:
    if sifre not in _SIFRE_ONBELLEK:
        _SIFRE_ONBELLEK[sifre] = KimlikServisi.sifre_ozetle(sifre)
    return _SIFRE_ONBELLEK[sifre]


def _sezon_katsayisi_hizli(tarih: date) -> float:
    ay = tarih.month
    gun = tarih.day
    if (ay == 12 and gun >= 29) or (ay == 1 and gun <= 3):
        return 1.30
    if ay in (6, 7, 8):
        return 1.30
    if ay in (4, 5, 9, 10):
        return 1.00
    return 0.85


def _oda_tipi_belirle(kat: int, sira: int) -> str:
    oda_no = str(kat * 100 + sira)
    if oda_no in ("204", "306", "120"):
        return "Deluxe"
    if oda_no == "105":
        return "Standart Tek"
    if sira <= 8:
        return "Standart Tek"
    if sira <= 22:
        return "Çift"
    if sira <= 31:
        return "Deluxe"
    if sira <= 37:
        return "Aile"
    return "Suit"


def ornek_verileri_yukle(vt: VeritabaniYoneticisi) -> None:
    kullanici_repo = KullaniciRepository(vt)
    if kullanici_repo.tumunu_getir():
        return

    kullanici_repo.ekle(
        Personel(
            ad_soyad="Kubilay Ayaz",
            kullanici_adi="yonetici@otel.com",
            sifre_ozeti=_ozet_al("yonetici123"),
            rol="yonetici",
            aktif=True,
            telefon="05321000001",
            eposta="yonetici@otel.com",
            vardiya="Gündüz",
        )
    )
    kullanici_repo.ekle(
        Personel(
            ad_soyad="Selin Arslan",
            kullanici_adi="resepsiyon@otel.com",
            sifre_ozeti=_ozet_al("resepsiyon123"),
            rol="resepsiyon",
            aktif=True,
            telefon="05321000002",
            eposta="resepsiyon@otel.com",
            vardiya="Gündüz",
        )
    )

    tip_repo = OdaTipiRepository(vt)
    tip_repo.ekle(OdaTipi("Standart Tek", 1, 2200.0, "Tek kişilik konforlu standart oda"))
    tip_repo.ekle(OdaTipi("Çift", 2, 3200.0, "Çift kişilik standart oda"))
    tip_repo.ekle(OdaTipi("Deluxe", 3, 4500.0, "Balkonlu veya deniz manzaralı geniş deluxe oda"))
    tip_repo.ekle(OdaTipi("Aile", 4, 5800.0, "Aileler için iki bölümlü geniş oda"))
    tip_repo.ekle(OdaTipi("Suit", 4, 8500.0, "Jakuzili ve panoramik manzaralı suit oda"))

    hizmet_repo = EkHizmetRepository(vt)
    hizmet_repo.ekle(EkHizmet("Kahvaltı", 350.0, EkHizmet.TUR_KISI_GUN))
    hizmet_repo.ekle(EkHizmet("Transfer", 1200.0, EkHizmet.TUR_ADET))
    hizmet_repo.ekle(EkHizmet("Otopark", 250.0, EkHizmet.TUR_ADET))

    sezon_repo = SezonRepository(vt)
    sezonlar = [
        SezonAyari("Yüksek Sezon (Yılbaşı)", "2026-12-29", "2027-01-03", 1.30),
        SezonAyari("Düşük Sezon", "2026-11-01", "2027-03-31", 0.85),
        SezonAyari("Normal Sezon (İlkbahar)", "2026-04-01", "2026-05-31", 1.00),
        SezonAyari("Yüksek Sezon (Yaz)", "2026-06-01", "2026-08-31", 1.30),
        SezonAyari("Normal Sezon (Sonbahar)", "2026-09-01", "2026-10-31", 1.00),
    ]
    for sezon in sezonlar:
        sezon_repo.ekle(sezon)


def dort_yuz_oda_verisini_tamamla(vt: VeritabaniYoneticisi) -> None:
    baglanti = vt.baglan()
    mevcut_oda_sayisi = int(baglanti.execute("SELECT COUNT(*) FROM odalar").fetchone()[0])
    if mevcut_oda_sayisi >= 400:
        return

    rng = random.Random(2026)
    bugun = date.today()

    gercekci_fiyatlar = {
        "Standart Tek": (1, 2200.0),
        "Çift": (2, 3200.0),
        "Deluxe": (3, 4500.0),
        "Aile": (4, 5800.0),
        "Suit": (4, 8500.0),
    }

    with vt.islem() as islem_bag:
        for tip_ad, (kap, fiyat) in gercekci_fiyatlar.items():
            islem_bag.execute(
                "UPDATE oda_tipleri SET kapasite = ?, gecelik_taban_fiyat = ? WHERE ad = ?",
                (kap, fiyat, tip_ad),
            )
        islem_bag.execute("UPDATE ek_hizmetler SET birim_fiyat = 350.0 WHERE ad = 'Kahvaltı'")
        islem_bag.execute("UPDATE ek_hizmetler SET birim_fiyat = 1200.0 WHERE ad = 'Transfer'")
        islem_bag.execute("UPDATE ek_hizmetler SET birim_fiyat = 250.0 WHERE ad = 'Otopark'")

        tip_satirlari = islem_bag.execute("SELECT id, ad, kapasite, gecelik_taban_fiyat FROM oda_tipleri").fetchall()
        tip_harita = {s["ad"]: (int(s["id"]), int(s["kapasite"]), float(s["gecelik_taban_fiyat"])) for s in tip_satirlari}

        hizmet_satirlari = islem_bag.execute("SELECT id, ad, birim_fiyat, fiyatlama_turu FROM ek_hizmetler").fetchall()
        hizmet_harita = {
            s["ad"]: (int(s["id"]), float(s["birim_fiyat"]), str(s["fiyatlama_turu"]))
            for s in hizmet_satirlari
        }

        yonetici_satir = islem_bag.execute(
            "SELECT id FROM kullanicilar WHERE rol = 'yonetici' ORDER BY id ASC LIMIT 1"
        ).fetchone()
        resepsiyon_satir = islem_bag.execute(
            "SELECT id FROM kullanicilar WHERE rol = 'resepsiyon' ORDER BY id ASC LIMIT 1"
        ).fetchone()
        yonetici_id = int(yonetici_satir["id"]) if yonetici_satir else 1
        resepsiyon_id = int(resepsiyon_satir["id"]) if resepsiyon_satir else yonetici_id

        mevcut_musteri_sayisi = int(islem_bag.execute("SELECT COUNT(*) FROM musteriler").fetchone()[0])
        if mevcut_musteri_sayisi < 60:
            ilk_musteriler = [
                ("Ahmet", "Yılmaz", "12345678901", "05321112233", "ahmet.yilmaz@ornek.com", "T.C.", "1990-05-14"),
                ("Elif", "Demir", "23456789012", "05412223344", "elif.demir@ornek.com", "T.C.", "1993-08-22"),
                ("Mark", "Johnson", "P-X1234567", "05309001234", "mark.johnson@ornek.com", "Birleşik Krallık", "1986-03-11"),
                ("Zeynep", "Kaya", "34567890123", "05553334455", "zeynep.kaya@ornek.com", "T.C.", "1995-11-02"),
                ("Kerem", "Aydın", "45678901234", "05324445541", "kerem.aydin@ornek.com", "T.C.", "1988-01-19"),
                ("Hans", "Müller", "P-C9876543", "05318004567", "hans.muller@ornek.com", "Almanya", "1982-09-30"),
                ("Mehmet", "Çelik", "56789012345", "05425556677", "mehmet.celik@ornek.com", "T.C.", "1984-07-08"),
                ("Ayşe", "Şahin", "67890123456", "05336667788", "ayse.sahin@ornek.com", "T.C.", "1991-12-17"),
                ("Burak", "Arslan", "78901234567", "05447778899", "burak.arslan@ornek.com", "T.C.", "1989-04-25"),
                ("Selin", "Öztürk", "89012345678", "05538889900", "selin.ozturk@ornek.com", "T.C.", "1996-06-12"),
            ]
            mevcut_tcler = {
                s["tc_pasaport_no"]
                for s in islem_bag.execute("SELECT tc_pasaport_no FROM musteriler").fetchall()
            }
            eklenecek_musteriler = []
            for ad, soyad, tc, tel, ep, uyruk, dogum in ilk_musteriler:
                if tc not in mevcut_tcler:
                    eklenecek_musteriler.append(
                        (ad, soyad, tc, tel, ep, uyruk, dogum, (bugun - timedelta(days=150)).isoformat(), 1)
                    )
                    mevcut_tcler.add(tc)
            sayac = 1
            while mevcut_musteri_sayisi + len(eklenecek_musteriler) < 60:
                ad = _ADLAR[sayac % len(_ADLAR)]
                soyad = _SOYADLAR[(sayac * 3 + 5) % len(_SOYADLAR)]
                uyruk = _UYRUKLAR[sayac % len(_UYRUKLAR)]
                if uyruk == "T.C.":
                    kimlik = f"{10000000000 + sayac * 7319}"[:11]
                else:
                    kimlik = f"P-{1000000 + sayac * 137}"
                if kimlik in mevcut_tcler:
                    sayac += 1
                    continue
                tel = f"053{2 + (sayac % 6)}{1000000 + sayac * 913}"[:11]
                ep = f"{ad.lower().replace('ş', 's').replace('ı', 'i').replace('ğ', 'g').replace('ü', 'u').replace('ö', 'o').replace('ç', 'c')}.{sayac}@ornek.com"
                dogum_yil = 1972 + (sayac % 28)
                dogum_ay = 1 + (sayac % 12)
                dogum_gun = 1 + (sayac % 27)
                eklenecek_musteriler.append(
                    (
                        ad,
                        soyad,
                        kimlik,
                        tel,
                        ep,
                        uyruk,
                        f"{dogum_yil}-{dogum_ay:02d}-{dogum_gun:02d}",
                        (bugun - timedelta(days=120 - (sayac % 90))).isoformat(),
                        1,
                    )
                )
                mevcut_tcler.add(kimlik)
                sayac += 1

            islem_bag.executemany(
                """
                INSERT INTO musteriler (
                    ad, soyad, tc_pasaport_no, telefon, eposta,
                    uyruk, dogum_tarihi, kayit_tarihi, aktif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                eklenecek_musteriler,
            )

        musteri_idler = [
            int(s["id"])
            for s in islem_bag.execute("SELECT id FROM musteriler WHERE aktif = 1 ORDER BY id ASC").fetchall()
        ]

        mevcut_oda_nolar = {
            str(s["oda_no"])
            for s in islem_bag.execute("SELECT oda_no FROM odalar").fetchall()
        }
        islem_bag.execute(
            "UPDATE odalar SET oda_tipi_id = ? WHERE oda_no IN ('204', '306', '120')",
            (tip_harita["Deluxe"][0],),
        )
        islem_bag.execute(
            "UPDATE odalar SET oda_tipi_id = ? WHERE oda_no = '105'",
            (tip_harita["Standart Tek"][0],),
        )

        yeni_odalar = []
        for kat in range(1, 11):
            for sira in range(1, 41):
                oda_no = str(kat * 100 + sira)
                if oda_no in mevcut_oda_nolar:
                    continue
                tip_ad = _oda_tipi_belirle(kat, sira)
                tip_id = tip_harita[tip_ad][0]
                ozellik_secenek = _OZELLIK_HAVUZU[tip_ad]
                ozellik = ozellik_secenek[(kat + sira) % len(ozellik_secenek)]
                yeni_odalar.append((oda_no, tip_id, kat, Oda.DURUM_BOS, ozellik, 1))

        if yeni_odalar:
            islem_bag.executemany(
                """
                INSERT INTO odalar (oda_no, oda_tipi_id, kat, durum, ozellikler, aktif)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                yeni_odalar,
            )

        islem_bag.execute("DELETE FROM odemeler")
        islem_bag.execute("DELETE FROM rezervasyon_hizmetler")
        islem_bag.execute("DELETE FROM rezervasyonlar")
        islem_bag.execute("UPDATE odalar SET durum = 'Boş'")

        tum_odalar = islem_bag.execute(
            """
            SELECT o.id, o.oda_no, o.kat, t.ad AS tip_ad, t.kapasite, t.gecelik_taban_fiyat
            FROM odalar o
            JOIN oda_tipleri t ON t.id = o.oda_tipi_id
            WHERE o.aktif = 1
            ORDER BY o.kat ASC, CAST(o.oda_no AS INTEGER) ASC
            """
        ).fetchall()

        bakim_nolar = {"101", "201", "301", "401", "501", "601", "701", "801", "901", "1001"}
        temizlik_nolar = {
            "120", "130", "220", "230", "320", "330", "420", "430", "520", "530",
            "620", "630", "720", "730", "820", "830", "920", "930", "1020", "1030",
        }
        korunan_bos_nolar = {"105", "204", "306"}

        rez_no_sayac = 1001
        rez_kayitlari: list[tuple] = []
        hizmet_eklenecek: list[tuple] = []
        odeme_eklenecek: list[tuple] = []
        oda_durum_guncelle: list[tuple[str, int]] = []

        kahvalti_bilgi = hizmet_harita.get("Kahvaltı")
        transfer_bilgi = hizmet_harita.get("Transfer")
        otopark_bilgi = hizmet_harita.get("Otopark")
        odeme_turleri = (Odeme.TUR_KART, Odeme.TUR_KART, Odeme.TUR_HAVALE, Odeme.TUR_NAKIT)

        def rez_hesapla_ve_ekle(
            oda_id: int,
            kapasite: int,
            taban_fiyat: float,
            musteri_id: int,
            giris: date,
            cikis: date,
            durum: str,
            odeme_orani: float,
            not_metni: str = "",
        ) -> None:
            nonlocal rez_no_sayac
            gece = (cikis - giris).days
            yetiskin = min(kapasite, max(1, rng.randint(1, min(3, kapasite))))
            cocuk = rng.randint(0, max(0, kapasite - yetiskin)) if kapasite >= 3 and rng.random() < 0.35 else 0
            kisi = yetiskin + cocuk

            konaklama = 0.0
            for g_i in range(gece):
                konaklama += round(taban_fiyat * _sezon_katsayisi_hizli(giris + timedelta(days=g_i)), 2)
            konaklama = round(konaklama, 2)

            secilen_hizmetler: list[tuple[int, int, float]] = []
            ek_toplam = 0.0
            if kahvalti_bilgi and rng.random() < 0.62:
                adet = kisi * gece
                ek_toplam += round(adet * kahvalti_bilgi[1], 2)
                secilen_hizmetler.append((kahvalti_bilgi[0], adet, kahvalti_bilgi[1]))
            if transfer_bilgi and rng.random() < 0.18:
                ek_toplam += transfer_bilgi[1]
                secilen_hizmetler.append((transfer_bilgi[0], 1, transfer_bilgi[1]))
            if otopark_bilgi and rng.random() < 0.25:
                ek_toplam += otopark_bilgi[1]
                secilen_hizmetler.append((otopark_bilgi[0], 1, otopark_bilgi[1]))

            indirim_orani = 5.0 if gece >= 4 and rng.random() < 0.35 else 0.0
            ara_toplam = round(konaklama + ek_toplam, 2)
            indirim = round(ara_toplam * (indirim_orani / 100.0), 2)
            toplam = round(ara_toplam - indirim, 2)

            rez_no = f"R-{rez_no_sayac}"
            rez_no_sayac += 1
            olusturan = yonetici_id if rng.random() < 0.35 else resepsiyon_id
            olusturma_zamani = (giris - timedelta(days=rng.randint(2, 14))).isoformat() + " 11:30"

            rez_indeks = len(rez_kayitlari)
            rez_kayitlari.append(
                (
                    rez_no,
                    musteri_id,
                    oda_id,
                    olusturan,
                    giris.isoformat(),
                    cikis.isoformat(),
                    yetiskin,
                    cocuk,
                    durum,
                    toplam,
                    indirim,
                    not_metni,
                    olusturma_zamani,
                )
            )
            for hid, adet, bf in secilen_hizmetler:
                hizmet_eklenecek.append((rez_indeks, hid, adet, bf))

            if durum != Rezervasyon.DURUM_IPTAL and odeme_orani > 0:
                odenen = round(toplam * odeme_orani, 2)
                if odenen > 0:
                    odeme_eklenecek.append(
                        (
                            rez_indeks,
                            olusturan,
                            odenen,
                            rng.choice(odeme_turleri),
                            giris.isoformat() + " 14:15",
                            "Tam ödeme" if odeme_orani >= 0.99 else "Peşinat ödemesi",
                        )
                    )

        for idx, oda in enumerate(tum_odalar):
            oda_id = int(oda["id"])
            oda_no = str(oda["oda_no"])
            kapasite = int(oda["kapasite"])
            fiyat = float(oda["gecelik_taban_fiyat"])

            gecmis_imlec = bugun - timedelta(days=152)
            gecmis_son = bugun - timedelta(days=9)
            while gecmis_imlec < gecmis_son:
                ay = gecmis_imlec.month
                if ay in (6, 7, 8):
                    bosluk_ust = 3
                elif ay in (4, 5, 9, 10):
                    bosluk_ust = 6
                else:
                    bosluk_ust = 8
                gecmis_imlec += timedelta(days=rng.randint(1, bosluk_ust))
                sure = rng.randint(4, 7)
                cikis = gecmis_imlec + timedelta(days=sure)
                if cikis > gecmis_son:
                    break
                musteri_id = musteri_idler[(idx + gecmis_imlec.toordinal()) % len(musteri_idler)]
                if rng.random() < 0.065:
                    rez_hesapla_ve_ekle(
                        oda_id, kapasite, fiyat, musteri_id, gecmis_imlec, cikis,
                        Rezervasyon.DURUM_IPTAL, 0.0, "Misafir talebiyle iptal",
                    )
                else:
                    rez_hesapla_ve_ekle(
                        oda_id, kapasite, fiyat, musteri_id, gecmis_imlec, cikis,
                        Rezervasyon.DURUM_TAMAMLANDI, 1.0,
                    )
                gecmis_imlec = cikis + timedelta(days=rng.randint(1, 5))

            if oda_no in bakim_nolar:
                oda_durum_guncelle.append((Oda.DURUM_BAKIMDA, oda_id))
                continue

            if oda_no in temizlik_nolar:
                oda_durum_guncelle.append((Oda.DURUM_TEMIZLIKTE, oda_id))
                rez_hesapla_ve_ekle(
                    oda_id,
                    kapasite,
                    fiyat,
                    musteri_idler[idx % len(musteri_idler)],
                    bugun - timedelta(days=4),
                    bugun,
                    Rezervasyon.DURUM_TAMAMLANDI,
                    1.0,
                    "Sabah check-out yapıldı",
                )
                continue

            if oda_no == "204":
                oda_durum_guncelle.append((Oda.DURUM_BOS, oda_id))
                rez_hesapla_ve_ekle(
                    oda_id,
                    kapasite,
                    fiyat,
                    musteri_idler[0],
                    bugun,
                    bugun + timedelta(days=3),
                    Rezervasyon.DURUM_ONAYLANDI,
                    0.4,
                    "Yüksek kat tercihi",
                )
                continue

            if oda_no in ("105", "306"):
                oda_durum_guncelle.append((Oda.DURUM_BOS, oda_id))
                if oda_no == "105":
                    rez_hesapla_ve_ekle(
                        oda_id,
                        kapasite,
                        fiyat,
                        musteri_idler[3],
                        bugun,
                        bugun + timedelta(days=2),
                        Rezervasyon.DURUM_ONAYLANDI,
                        1.0,
                    )
                continue

            mod = idx % 100
            if mod < 66:
                oda_durum_guncelle.append((Oda.DURUM_DOLU, oda_id))
                gecen = rng.randint(1, 5)
                kalan = rng.randint(0, 4)
                giris = bugun - timedelta(days=gecen)
                cikis = bugun + timedelta(days=max(1, kalan))
                if mod < 5:
                    cikis = bugun
                    giris = bugun - timedelta(days=rng.randint(2, 4))
                odeme_orani = 1.0 if rng.random() < 0.72 else 0.5
                rez_hesapla_ve_ekle(
                    oda_id,
                    kapasite,
                    fiyat,
                    musteri_idler[(idx * 7) % len(musteri_idler)],
                    giris,
                    cikis,
                    Rezervasyon.DURUM_KONAKLIYOR,
                    odeme_orani,
                )
                if rng.random() < 0.45:
                    ileri_giris = cikis + timedelta(days=rng.randint(1, 4))
                    ileri_cikis = ileri_giris + timedelta(days=rng.randint(2, 5))
                    rez_hesapla_ve_ekle(
                        oda_id,
                        kapasite,
                        fiyat,
                        musteri_idler[(idx * 11 + 3) % len(musteri_idler)],
                        ileri_giris,
                        ileri_cikis,
                        Rezervasyon.DURUM_ONAYLANDI,
                        0.5 if rng.random() < 0.6 else 1.0,
                    )
            elif mod < 74:
                oda_durum_guncelle.append((Oda.DURUM_BOS, oda_id))
                giris = bugun
                cikis = bugun + timedelta(days=rng.randint(2, 5))
                if mod < 71:
                    durum = Rezervasyon.DURUM_ONAYLANDI
                    odeme_orani = 0.4 if rng.random() < 0.5 else 1.0
                else:
                    durum = Rezervasyon.DURUM_BEKLEMEDE
                    odeme_orani = 1.0 if mod == 71 else 0.0
                rez_hesapla_ve_ekle(
                    oda_id,
                    kapasite,
                    fiyat,
                    musteri_idler[(idx * 5 + 2) % len(musteri_idler)],
                    giris,
                    cikis,
                    durum,
                    odeme_orani,
                    "Bugün giriş yapacak",
                )
            elif mod < 88:
                oda_durum_guncelle.append((Oda.DURUM_BOS, oda_id))
                giris = bugun + timedelta(days=rng.randint(1, 6))
                cikis = giris + timedelta(days=rng.randint(2, 5))
                durum = Rezervasyon.DURUM_ONAYLANDI if rng.random() < 0.72 else Rezervasyon.DURUM_BEKLEMEDE
                if durum == Rezervasyon.DURUM_ONAYLANDI:
                    odeme_orani = 0.5 if rng.random() < 0.45 else 1.0
                else:
                    odeme_orani = 1.0 if rng.random() < 0.55 else 0.0
                rez_hesapla_ve_ekle(
                    oda_id,
                    kapasite,
                    fiyat,
                    musteri_idler[(idx * 3 + 1) % len(musteri_idler)],
                    giris,
                    cikis,
                    durum,
                    odeme_orani,
                )
            else:
                oda_durum_guncelle.append((Oda.DURUM_BOS, oda_id))

        islem_bag.executemany(
            "UPDATE odalar SET durum = ? WHERE id = ?",
            oda_durum_guncelle,
        )

        islem_bag.executemany(
            """
            INSERT INTO rezervasyonlar (
                rezervasyon_no, musteri_id, oda_id, kullanici_id,
                giris_tarihi, cikis_tarihi, yetiskin_sayisi, cocuk_sayisi,
                durum, toplam_tutar, indirim, notlar, olusturma_zamani
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rez_kayitlari,
        )

        eklenen_rez_satirlari = islem_bag.execute(
            "SELECT id, rezervasyon_no FROM rezervasyonlar ORDER BY id ASC"
        ).fetchall()
        rez_no_id_harita = {str(s["rezervasyon_no"]): int(s["id"]) for s in eklenen_rez_satirlari}

        hizmet_satirlar = [
            (rez_no_id_harita[rez_kayitlari[ri][0]], hid, adet, bf)
            for ri, hid, adet, bf in hizmet_eklenecek
        ]
        if hizmet_satirlar:
            islem_bag.executemany(
                """
                INSERT INTO rezervasyon_hizmetler (
                    rezervasyon_id, ek_hizmet_id, adet, uygulanan_birim_fiyat
                ) VALUES (?, ?, ?, ?)
                """,
                hizmet_satirlar,
            )

        odeme_satirlar = [
            (rez_no_id_harita[rez_kayitlari[ri][0]], kid, tutar, tur, tarih, aciklama)
            for ri, kid, tutar, tur, tarih, aciklama in odeme_eklenecek
        ]
        if odeme_satirlar:
            islem_bag.executemany(
                """
                INSERT INTO odemeler (
                    rezervasyon_id, kullanici_id, tutar, odeme_turu, tarih, aciklama
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                odeme_satirlar,
            )


def tarihsel_gecmis_verisini_tamamla(vt: VeritabaniYoneticisi) -> None:
    baglanti = vt.baglan()
    min_satir = baglanti.execute(
        "SELECT MIN(giris_tarihi) AS en_erken FROM rezervasyonlar"
    ).fetchone()
    hedef_baslangic = date(2024, 1, 1)
    if min_satir and min_satir["en_erken"]:
        mevcut_en_erken = date.fromisoformat(str(min_satir["en_erken"])[:10])
        if mevcut_en_erken <= date(2024, 1, 20):
            return
        gecmis_bitis = mevcut_en_erken - timedelta(days=2)
    else:
        gecmis_bitis = date.today() - timedelta(days=10)

    if gecmis_bitis <= hedef_baslangic + timedelta(days=14):
        return

    rng = random.Random(20240101)

    with vt.islem() as islem_bag:
        yonetici_satir = islem_bag.execute(
            "SELECT id FROM kullanicilar WHERE rol = 'yonetici' ORDER BY id ASC LIMIT 1"
        ).fetchone()
        resepsiyon_satir = islem_bag.execute(
            "SELECT id FROM kullanicilar WHERE rol = 'resepsiyon' ORDER BY id ASC LIMIT 1"
        ).fetchone()
        yonetici_id = int(yonetici_satir["id"]) if yonetici_satir else 1
        resepsiyon_id = int(resepsiyon_satir["id"]) if resepsiyon_satir else yonetici_id

        musteri_idler = [
            int(s["id"])
            for s in islem_bag.execute(
                "SELECT id FROM musteriler WHERE aktif = 1 ORDER BY id ASC"
            ).fetchall()
        ]
        if not musteri_idler:
            return

        tum_odalar = islem_bag.execute(
            """
            SELECT o.id, o.oda_no, t.kapasite, t.gecelik_taban_fiyat
            FROM odalar o
            JOIN oda_tipleri t ON t.id = o.oda_tipi_id
            WHERE o.aktif = 1
            ORDER BY o.kat ASC, CAST(o.oda_no AS INTEGER) ASC
            """
        ).fetchall()
        if not tum_odalar:
            return

        max_satir = islem_bag.execute(
            """
            SELECT MAX(CAST(SUBSTR(rezervasyon_no, 3) AS INTEGER)) AS en_buyuk
            FROM rezervasyonlar
            WHERE rezervasyon_no LIKE 'R-%'
            """
        ).fetchone()
        rez_no_sayac = max(1001, int(max_satir["en_buyuk"] or 1000) + 1)

        odeme_turleri = (Odeme.TUR_KART, Odeme.TUR_KART, Odeme.TUR_HAVALE, Odeme.TUR_NAKIT)
        yil_carpanlari = {2024: 0.78, 2025: 0.90, 2026: 1.00}
        rez_kayitlari: list[tuple] = []
        odeme_adaylari: list[tuple] = []

        for idx, oda in enumerate(tum_odalar):
            oda_id = int(oda["id"])
            kapasite = int(oda["kapasite"])
            taban_fiyat = float(oda["gecelik_taban_fiyat"])
            imlec = hedef_baslangic + timedelta(days=rng.randint(0, 7))

            while imlec < gecmis_bitis:
                ay = imlec.month
                if ay in (6, 7, 8):
                    sure = rng.randint(7, 11)
                    bosluk = rng.randint(2, 5)
                elif ay in (4, 5, 9, 10):
                    sure = rng.randint(6, 10)
                    bosluk = rng.randint(5, 9)
                else:
                    sure = rng.randint(5, 9)
                    bosluk = rng.randint(8, 13)

                cikis = imlec + timedelta(days=sure)
                if cikis > gecmis_bitis:
                    break

                yil_carpani = yil_carpanlari.get(imlec.year, 1.0)
                sezon_carpani = _sezon_katsayisi_hizli(imlec)
                yetiskin = min(kapasite, max(1, rng.randint(1, min(3, kapasite))))
                cocuk = (
                    rng.randint(0, max(0, kapasite - yetiskin))
                    if kapasite >= 3 and rng.random() < 0.30
                    else 0
                )
                konaklama = round(sure * taban_fiyat * sezon_carpani * yil_carpani, 2)
                ek_tutar = round(
                    konaklama * (0.12 if rng.random() < 0.55 else 0.04), 2
                )
                indirim = (
                    round((konaklama + ek_tutar) * 0.05, 2)
                    if sure >= 8 and rng.random() < 0.30
                    else 0.0
                )
                toplam = round(konaklama + ek_tutar - indirim, 2)

                rez_no = f"R-{rez_no_sayac}"
                rez_no_sayac += 1
                musteri_id = musteri_idler[(idx + imlec.toordinal()) % len(musteri_idler)]
                olusturan = yonetici_id if rng.random() < 0.35 else resepsiyon_id
                olusturma_zamani = (
                    (imlec - timedelta(days=rng.randint(3, 15))).isoformat() + " 11:00"
                )
                iptal_mi = rng.random() < 0.06
                durum = Rezervasyon.DURUM_IPTAL if iptal_mi else Rezervasyon.DURUM_TAMAMLANDI
                not_metni = "Misafir talebiyle iptal" if iptal_mi else ""

                rez_kayitlari.append(
                    (
                        rez_no,
                        musteri_id,
                        oda_id,
                        olusturan,
                        imlec.isoformat(),
                        cikis.isoformat(),
                        yetiskin,
                        cocuk,
                        durum,
                        toplam,
                        indirim,
                        not_metni,
                        olusturma_zamani,
                    )
                )
                if not iptal_mi:
                    odeme_adaylari.append(
                        (
                            rez_no,
                            olusturan,
                            toplam,
                            rng.choice(odeme_turleri),
                            imlec.isoformat() + " 14:15",
                            "Tam ödeme",
                        )
                    )
                imlec = cikis + timedelta(days=bosluk)

        if not rez_kayitlari:
            return

        islem_bag.executemany(
            """
            INSERT INTO rezervasyonlar (
                rezervasyon_no, musteri_id, oda_id, kullanici_id,
                giris_tarihi, cikis_tarihi, yetiskin_sayisi, cocuk_sayisi,
                durum, toplam_tutar, indirim, notlar, olusturma_zamani
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rez_kayitlari,
        )

        eklenenler = islem_bag.execute(
            "SELECT id, rezervasyon_no FROM rezervasyonlar WHERE giris_tarihi <= ?",
            (gecmis_bitis.isoformat(),),
        ).fetchall()
        no_id_harita = {str(s["rezervasyon_no"]): int(s["id"]) for s in eklenenler}

        odeme_satirlari = [
            (no_id_harita[rez_no], kid, tutar, tur, tarih, aciklama)
            for rez_no, kid, tutar, tur, tarih, aciklama in odeme_adaylari
            if rez_no in no_id_harita
        ]
        if odeme_satirlari:
            islem_bag.executemany(
                """
                INSERT INTO odemeler (
                    rezervasyon_id, kullanici_id, tutar, odeme_turu, tarih, aciklama
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                odeme_satirlari,
            )


def departman_ornek_verilerini_tamamla(vt: VeritabaniYoneticisi) -> None:
    kullanici_repo = KullaniciRepository(vt)
    gorev_repo = DepartmanGorevRepository(vt)
    yoneticiler = kullanici_repo.filtrele(rol="yonetici")
    olusturan_id = yoneticiler[0].id if yoneticiler else 1
    bugun = date.today().isoformat()

    temel_calisanlar = [
        ("Emre Karaca", "muhasebe@otel.com", "05321000003", "muhasebe123", "muhasebe", "Gündüz"),
        ("Murat Yalçın", "teknik@otel.com", "05321000004", "teknik123", "teknik_departman", "Gündüz"),
        ("Kerim Doğan", "bellboy@otel.com", "05321000005", "bellboy123", "bellboy", "Gündüz"),
        ("Serkan Usta", "sef@otel.com", "05321000006", "sef123", "sef", "Gündüz"),
        ("Umut Şen", "komi@otel.com", "05321000007", "komi123", "komi", "Akşam"),
        ("Ece Yıldırım", "garson@otel.com", "05321000008", "garson123", "garson", "Akşam"),
        ("Hakan Demirtaş", "asci@otel.com", "05321000009", "asci123", "asci", "Gündüz"),
        ("Fatma Koç", "hk@otel.com", "05321000010", "hk1234", "house_keeper", "Gündüz"),
    ]

    personel_id_harita: dict[str, int] = {}
    for ad_soyad, eposta, tel, sifre, rol, vardiya in temel_calisanlar:
        mevcutlar = kullanici_repo.filtrele(rol=rol)
        if mevcutlar:
            personel_id_harita[rol] = mevcutlar[0].id
            continue
        yeni_id = kullanici_repo.ekle(
            Personel(
                ad_soyad=ad_soyad,
                kullanici_adi=eposta,
                sifre_ozeti=_ozet_al(sifre),
                rol=rol,
                aktif=True,
                telefon=tel,
                eposta=eposta,
                vardiya=vardiya,
            )
        )
        personel_id_harita[rol] = yeni_id

    resepsiyonlar = kullanici_repo.filtrele(rol="resepsiyon")
    if resepsiyonlar:
        personel_id_harita["resepsiyon"] = resepsiyonlar[0].id

    hedef_kadro = [
        ("resepsiyon", 8, "resepsiyon", "resepsiyon123", ("Gündüz", "Akşam", "Gece")),
        ("muhasebe", 6, "muhasebe", "muhasebe123", ("Gündüz", "Gündüz", "Akşam")),
        ("teknik_departman", 10, "teknik", "teknik123", ("Gündüz", "Akşam", "Gece")),
        ("bellboy", 8, "bellboy", "bellboy123", ("Gündüz", "Akşam", "Gece")),
        ("sef", 6, "sef", "sef123", ("Gündüz", "Akşam")),
        ("komi", 16, "komi", "komi123", ("Gündüz", "Akşam")),
        ("garson", 22, "garson", "garson123", ("Gündüz", "Akşam", "Gece")),
        ("asci", 14, "asci", "asci123", ("Gündüz", "Akşam", "Gece")),
        ("house_keeper", 32, "hk", "hk1234", ("Gündüz", "Gündüz", "Akşam", "Gece")),
    ]

    personel_adlari = (
        "Ali", "Ayşe", "Burak", "Ceren", "Deniz", "Ebru", "Furkan", "Gizem",
        "Halil", "İrem", "Kaan", "Leyla", "Mert", "Nisa", "Okan", "Pınar",
        "Recep", "Seda", "Tarik", "Yağmur", "Yusuf", "Zehra", "Barış", "Derya",
        "Erdem", "Funda", "Gökhan", "Hande", "İsmail", "Melis", "Necati", "Özge",
    )
    personel_soyadlari = (
        "Akın", "Başar", "Candan", "Demirel", "Eren", "Güler", "Işık", "Kalkan",
        "Mert", "Oral", "Özkan", "Sarı", "Taş", "Uysal", "Vural", "Yücel",
        "Alkan", "Bozkurt", "Coşkun", "Durmaz", "Ersoy", "Gür", "Keskin", "Mutlu",
    )

    with vt.islem() as islem_bag:
        mevcut_epostalar = {
            str(s["kullanici_adi"]).lower()
            for s in islem_bag.execute("SELECT kullanici_adi FROM kullanicilar").fetchall()
        }
        mevcut_teller = {
            str(s["telefon"])
            for s in islem_bag.execute("SELECT telefon FROM kullanicilar").fetchall()
        }

        toplu_personel: list[tuple] = []
        tel_sayac = 100
        for rol_kodu, hedef_sayi, onek, varsayilan_sifre, vardiyalar in hedef_kadro:
            mevcut_sayi = int(
                islem_bag.execute(
                    "SELECT COUNT(*) FROM kullanicilar WHERE rol = ?",
                    (rol_kodu,),
                ).fetchone()[0]
            )
            eksik = max(0, hedef_sayi - mevcut_sayi)
            ozet = _ozet_al(varsayilan_sifre)
            sira = mevcut_sayi + 1
            for i in range(eksik):
                while True:
                    eposta = f"{onek}{sira}@otel.com"
                    if eposta not in mevcut_epostalar:
                        break
                    sira += 1
                while True:
                    tel = f"0535{tel_sayac:07d}"
                    tel_sayac += 1
                    if tel not in mevcut_teller:
                        break
                ad = personel_adlari[(tel_sayac + i) % len(personel_adlari)]
                soyad = personel_soyadlari[(tel_sayac * 2 + sira) % len(personel_soyadlari)]
                vardiya = vardiyalar[(mevcut_sayi + i) % len(vardiyalar)]
                toplu_personel.append(
                    (f"{ad} {soyad}", eposta, ozet, rol_kodu, tel, eposta, vardiya, 1)
                )
                mevcut_epostalar.add(eposta)
                mevcut_teller.add(tel)
                sira += 1

        if toplu_personel:
            islem_bag.executemany(
                """
                INSERT INTO kullanicilar (
                    ad_soyad, kullanici_adi, sifre_ozeti, rol, telefon, eposta, vardiya, aktif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                toplu_personel,
            )

        odenen_beklemede = int(
            islem_bag.execute(
                """
                SELECT COUNT(*) FROM rezervasyonlar r
                WHERE r.durum = 'Beklemede'
                  AND COALESCE((SELECT SUM(o.tutar) FROM odemeler o WHERE o.rezervasyon_id = r.id), 0) >= r.toplam_tutar - 0.01
                """
            ).fetchone()[0]
        )
        if odenen_beklemede == 0:
            bekleyenler = islem_bag.execute(
                """
                SELECT id, toplam_tutar, giris_tarihi FROM rezervasyonlar
                WHERE durum = 'Beklemede'
                ORDER BY giris_tarihi ASC
                LIMIT 8
                """
            ).fetchall()
            yeni_odemeler = [
                (
                    int(b["id"]),
                    olusturan_id,
                    float(b["toplam_tutar"]),
                    Odeme.TUR_HAVALE,
                    f"{b['giris_tarihi']} 10:00",
                    "Ön havale ödemesi (onay bekleniyor)",
                )
                for b in bekleyenler
            ]
            if yeni_odemeler:
                islem_bag.executemany(
                    """
                    INSERT INTO odemeler (
                        rezervasyon_id, kullanici_id, tutar, odeme_turu, tarih, aciklama
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    yeni_odemeler,
                )

    mevcut_gorevler = gorev_repo.tumunu_getir()
    mevcut_dep_gorevleri = {g.departman for g in mevcut_gorevler}
    ornek_gorevler = [
        ("resepsiyon", "Bugünkü check-in karşılamaları", "Giriş yapacak misafirlerin oda anahtar ve evrak hazırlığı", "", DepartmanGorevi.DURUM_DEVAM),
        ("resepsiyon", "Gece vardiyası devir raporu", "Ödeme ve doluluk devir tesliminin tamamlanması", "", DepartmanGorevi.DURUM_BEKLIYOR),
        ("muhasebe", "Günlük kasa ve POS mutabakatı", "400 odalık günlük tahsilat ve pos raporlarının kontrolü", "", DepartmanGorevi.DURUM_DEVAM),
        ("muhasebe", "Aylık bütçe ve gelir-gider raporu", "Dönem sonu konaklama faturaları ve nakit akışı kontrolü", "", DepartmanGorevi.DURUM_BEKLIYOR),
        ("teknik_departman", "Oda 101 klima bakım onarımı", "İç ünite filtre ve gaz kontrolü", "101", DepartmanGorevi.DURUM_DEVAM),
        ("teknik_departman", "Kat koridor aydınlatma kontrolü", "Sensörlü armatür değişimi", "", DepartmanGorevi.DURUM_BEKLIYOR),
        ("bellboy", "Oda 204 misafir bagaj karşılama", "Bugün giriş yapacak misafir eşyalarının taşınması", "204", DepartmanGorevi.DURUM_BEKLIYOR),
        ("sef", "Akşam servis menü planlaması", "Mutfak ve salon ekibi vardiya koordinasyonu", "", DepartmanGorevi.DURUM_DEVAM),
        ("komi", "Kahvaltı salonu masa hazırlığı", "Servis takımları ve masa düzeninin tamamlanması", "", DepartmanGorevi.DURUM_TAMAMLANDI),
        ("garson", "Oda 304 akşam servisi", "Misafir talebine uygun servis sunumu", "304", DepartmanGorevi.DURUM_BEKLIYOR),
        ("asci", "Sabah açık büfe kahvaltı hazırlığı", "Sıcak ve soğuk kahvaltılıkların hazırlanması", "", DepartmanGorevi.DURUM_DEVAM),
        ("house_keeper", "Oda 120 çıkış sonrası genel temizlik", "Çarşaf değişimi, banyo ve minibar kontrolü", "120", DepartmanGorevi.DURUM_BEKLIYOR),
        ("house_keeper", "Oda 204 giriş öncesi oda kontrolü", "Havlu ve buklet malzemelerinin eksiksiz yerleşimi", "204", DepartmanGorevi.DURUM_TAMAMLANDI),
    ]
    for dep, baslik, aciklama, oda_no, durum in ornek_gorevler:
        if dep in mevcut_dep_gorevleri:
            continue
        gorev_repo.ekle(
            DepartmanGorevi(
                departman=dep,
                baslik=baslik,
                aciklama=aciklama,
                sorumlu_id=personel_id_harita.get(dep),
                oda_no=oda_no,
                durum=durum,
                tarih=bugun,
                olusturan_id=olusturan_id,
            )
        )
