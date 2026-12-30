from collections import OrderedDict
from datetime import date, timedelta
from typing import Any
from modeller.oda import Oda
from modeller.rezervasyon import Rezervasyon
from repository.oda_repository import OdaRepository
from repository.rezervasyon_repository import RezervasyonRepository
from servisler.hatalar import IsKuraliHatasi
from servisler.kimlik_servisi import KimlikServisi


class RaporServisi:
    _AY_ADLARI = (
        "",
        "Ocak",
        "Şubat",
        "Mart",
        "Nisan",
        "Mayıs",
        "Haziran",
        "Temmuz",
        "Ağustos",
        "Eylül",
        "Ekim",
        "Kasım",
        "Aralık",
    )
    _AY_KISA = (
        "",
        "Oca",
        "Şub",
        "Mar",
        "Nis",
        "May",
        "Haz",
        "Tem",
        "Ağu",
        "Eyl",
        "Eki",
        "Kas",
        "Ara",
    )

    def __init__(
        self,
        rezervasyon_repo: RezervasyonRepository,
        oda_repo: OdaRepository,
        kimlik_servisi: KimlikServisi,
    ):
        self._rezervasyon_repo = rezervasyon_repo
        self._oda_repo = oda_repo
        self._kimlik = kimlik_servisi

    def ana_panel_verileri(self, referans_tarih: date | None = None) -> dict[str, Any]:
        self._kimlik.yetki_kontrol(on_buro_gerekli=True)
        bugun = referans_tarih or date.today()
        oda_ozeti = self._oda_repo.durum_ozeti_getir()
        toplam_oda = oda_ozeti["Toplam"]
        dolu_oda = oda_ozeti[Oda.DURUM_DOLU]
        doluluk_orani = round((dolu_oda / toplam_oda) * 100.0, 1) if toplam_oda > 0 else 0.0

        bugun_girisler = self._rezervasyon_repo.gunun_girisleri(bugun)
        bugun_cikislar = self._rezervasyon_repo.gunun_cikislari(bugun)
        tamamlanan_giris = sum(
            1 for r in bugun_girisler if r.durum in (Rezervasyon.DURUM_KONAKLIYOR, Rezervasyon.DURUM_TAMAMLANDI)
        )
        tamamlanan_cikis = sum(
            1 for r in bugun_cikislar if r.durum == Rezervasyon.DURUM_TAMAMLANDI
        )

        ay_basi = bugun.replace(day=1)
        if bugun.month == 12:
            ay_sonu = date(bugun.year + 1, 1, 1) - timedelta(days=1)
        else:
            ay_sonu = date(bugun.year, bugun.month + 1, 1) - timedelta(days=1)
        ay_rezervasyonlari = self._rezervasyon_repo.filtrele(
            baslangic_tarihi=ay_basi,
            bitis_tarihi=ay_sonu,
        )
        aylik_gelir = round(
            sum(r.toplam_tutar for r in ay_rezervasyonlari if r.durum != Rezervasyon.DURUM_IPTAL),
            2,
        )

        yedi_gun_bas = bugun - timedelta(days=6)
        son_7_rez = self._rezervasyon_repo.tarih_araligindaki_rezervasyonlar(
            baslangic=yedi_gun_bas,
            bitis=bugun,
            iptalleri_dahil_et=False,
        )
        son_7_gun_doluluk: list[tuple[str, float]] = []
        for offset in range(7):
            gun = yedi_gun_bas + timedelta(days=offset)
            dolu_oda_idler = {
                r.oda_id
                for r in son_7_rez
                if r.giris_tarihi <= gun < r.cikis_tarihi
            }
            yuzde = round((len(dolu_oda_idler) / toplam_oda) * 100.0, 1) if toplam_oda > 0 else 0.0
            son_7_gun_doluluk.append((gun.strftime("%d.%m"), yuzde))

        uyarilar: list[dict[str, str]] = []
        onay_bekleyenler = self._rezervasyon_repo.filtrele(durum=Rezervasyon.DURUM_BEKLEMEDE)
        bugun_onaysiz = [r for r in bugun_girisler if r.durum == Rezervasyon.DURUM_BEKLEMEDE]
        if bugun_onaysiz:
            ornek_no = ", ".join(r.rezervasyon_no for r in bugun_onaysiz[:4])
            ek = " ..." if len(bugun_onaysiz) > 4 else ""
            uyarilar.append(
                {
                    "tur": "uyari",
                    "mesaj": f"Bugün giriş yapacak {len(bugun_onaysiz)} rezervasyon onay bekliyor ({ornek_no}{ek}).",
                }
            )
        if onay_bekleyenler and len(onay_bekleyenler) > len(bugun_onaysiz):
            uyarilar.append(
                {
                    "tur": "uyari",
                    "mesaj": f"Toplam {len(onay_bekleyenler)} rezervasyon onay bekliyor.",
                }
            )

        bugun_odeme_eksik = [
            r for r in bugun_girisler if r.odeme_durumu != Rezervasyon.ODEME_ODENDI
        ]
        if bugun_odeme_eksik:
            eksik_toplam = round(sum(r.kalan_tutar for r in bugun_odeme_eksik), 2)
            tutar_str = f"{eksik_toplam:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
            uyarilar.append(
                {
                    "tur": "kritik",
                    "mesaj": (
                        f"Bugün giriş yapacak {len(bugun_odeme_eksik)} rezervasyonun ödemesi eksik "
                        f"(Toplam kalan: ₺{tutar_str})."
                    ),
                }
            )
            for r in bugun_odeme_eksik[:3]:
                tek_str = f"{r.kalan_tutar:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
                uyarilar.append(
                    {
                        "tur": "kritik",
                        "mesaj": f"{r.rezervasyon_no} ({r.musteri_ad_soyad}) ödemesi eksik (₺{tek_str}).",
                    }
                )

        bakimdaki_odalar = self._oda_repo.filtrele(durum=Oda.DURUM_BAKIMDA, sadece_aktif=True)
        if bakimdaki_odalar:
            bakim_ornek = ", ".join(o.oda_no for o in bakimdaki_odalar[:6])
            ek = " ..." if len(bakimdaki_odalar) > 6 else ""
            uyarilar.append(
                {
                    "tur": "bilgi",
                    "mesaj": f"{len(bakimdaki_odalar)} oda bakımda ({bakim_ornek}{ek}).",
                }
            )

        yarin = bugun + timedelta(days=1)
        yarin_giris = len(self._rezervasyon_repo.gunun_girisleri(yarin))
        yarin_cikis = len(self._rezervasyon_repo.gunun_cikislari(yarin))
        uyarilar.append(
            {
                "tur": "bilgi",
                "mesaj": f"Yarın {yarin_cikis} çıkış, {yarin_giris} giriş var.",
            }
        )

        return {
            "tarih": bugun,
            "ay_adi": self._AY_ADLARI[bugun.month],
            "doluluk_orani": doluluk_orani,
            "dolu_oda": dolu_oda,
            "toplam_oda": toplam_oda,
            "bugun_giris_sayisi": len(bugun_girisler),
            "tamamlanan_giris": tamamlanan_giris,
            "bugun_cikis_sayisi": len(bugun_cikislar),
            "tamamlanan_cikis": tamamlanan_cikis,
            "aylik_gelir": aylik_gelir,
            "oda_durum_ozeti": oda_ozeti,
            "son_7_gun_doluluk": son_7_gun_doluluk,
            "bugun_girisler": bugun_girisler,
            "uyarilar": uyarilar,
        }

    def donem_raporu_olustur(
        self,
        baslangic_tarihi: date,
        bitis_tarihi: date,
        oda_tipi_id: int | None = None,
    ) -> dict[str, Any]:
        self._kimlik.yetki_kontrol(sadece_yonetici=True)
        if bitis_tarihi < baslangic_tarihi:
            raise IsKuraliHatasi("Bitiş tarihi başlangıç tarihinden önce olamaz.")

        tum_rezervasyonlar = self._rezervasyon_repo.filtrele(
            oda_tipi_id=oda_tipi_id,
            baslangic_tarihi=baslangic_tarihi,
            bitis_tarihi=bitis_tarihi,
        )
        aktif_rezervasyonlar = [
            r for r in tum_rezervasyonlar if r.durum != Rezervasyon.DURUM_IPTAL
        ]
        iptal_rezervasyonlar = [
            r for r in tum_rezervasyonlar if r.durum == Rezervasyon.DURUM_IPTAL
        ]

        toplam_rezervasyon = len(tum_rezervasyonlar)
        iptal_sayisi = len(iptal_rezervasyonlar)
        iptal_orani = (
            round((iptal_sayisi / toplam_rezervasyon) * 100.0, 1)
            if toplam_rezervasyon > 0
            else 0.0
        )

        toplam_gelir = round(sum(r.toplam_tutar for r in aktif_rezervasyonlar), 2)
        toplam_geceleme = sum(r.gece_sayisi for r in aktif_rezervasyonlar)
        adr = round(toplam_gelir / toplam_geceleme, 2) if toplam_geceleme > 0 else 0.0

        odalar = self._oda_repo.filtrele(oda_tipi_id=oda_tipi_id, sadece_aktif=True)
        oda_sayisi = len(odalar)
        gun_sayisi = (bitis_tarihi - baslangic_tarihi).days + 1
        kapasite_oda_gece = oda_sayisi * gun_sayisi

        kesisen_rez = self._rezervasyon_repo.tarih_araligindaki_rezervasyonlar(
            baslangic=baslangic_tarihi,
            bitis=bitis_tarihi,
            oda_tipi_id=oda_tipi_id,
            iptalleri_dahil_et=False,
        )
        gunluk_fark = [0] * (gun_sayisi + 1)
        bitis_ertesi = bitis_tarihi + timedelta(days=1)
        for r in kesisen_rez:
            bas = max(r.giris_tarihi, baslangic_tarihi)
            bit = min(r.cikis_tarihi, bitis_ertesi)
            if bit > bas:
                gunluk_fark[(bas - baslangic_tarihi).days] += 1
                gunluk_fark[(bit - baslangic_tarihi).days] -= 1

        gunluk_dolu: list[int] = []
        anlik = 0
        for g_i in range(gun_sayisi):
            anlik += gunluk_fark[g_i]
            gunluk_dolu.append(anlik)

        dolu_oda_gece = sum(gunluk_dolu)
        doluluk_orani = (
            round(min(100.0, (dolu_oda_gece / kapasite_oda_gece) * 100.0), 1)
            if kapasite_oda_gece > 0
            else 0.0
        )

        ay_sirasi: OrderedDict[tuple[int, int], float] = OrderedDict()
        imlec = baslangic_tarihi.replace(day=1)
        son_ay = bitis_tarihi.replace(day=1)
        while imlec <= son_ay:
            ay_sirasi[(imlec.year, imlec.month)] = 0.0
            if imlec.month == 12:
                imlec = date(imlec.year + 1, 1, 1)
            else:
                imlec = date(imlec.year, imlec.month + 1, 1)

        for r in aktif_rezervasyonlar:
            anahtar = (r.giris_tarihi.year, r.giris_tarihi.month)
            if anahtar in ay_sirasi:
                ay_sirasi[anahtar] = round(ay_sirasi[anahtar] + r.toplam_tutar, 2)

        aylik_gelirler = [
            (f"{self._AY_KISA[ay]} {str(yil)[2:]}", tutar)
            for (yil, ay), tutar in ay_sirasi.items()
        ]

        tip_toplamlari: dict[str, float] = {}
        for r in aktif_rezervasyonlar:
            tip_toplamlari[r.oda_tipi_adi] = round(
                tip_toplamlari.get(r.oda_tipi_adi, 0.0) + r.toplam_tutar, 2
            )
        oda_tipi_gelirleri: list[tuple[str, float, float]] = []
        for tip_adi, tutar in sorted(tip_toplamlari.items(), key=lambda x: x[1], reverse=True):
            pay = round((tutar / toplam_gelir) * 100.0, 1) if toplam_gelir > 0 else 0.0
            oda_tipi_gelirleri.append((tip_adi, tutar, pay))

        haftalik_doluluk: list[tuple[str, float]] = []
        uzun_donem = gun_sayisi > 180
        for bas_idx in range(0, gun_sayisi, 7):
            bit_idx = min(gun_sayisi, bas_idx + 7)
            hafta_gun = bit_idx - bas_idx
            hafta_kapasite = oda_sayisi * hafta_gun
            hafta_dolu = sum(gunluk_dolu[bas_idx:bit_idx])
            yuzde = (
                round(min(100.0, (hafta_dolu / hafta_kapasite) * 100.0), 1)
                if hafta_kapasite > 0
                else 0.0
            )
            hafta_tarihi = baslangic_tarihi + timedelta(days=bas_idx)
            if uzun_donem:
                etiket = f"{self._AY_KISA[hafta_tarihi.month]} {str(hafta_tarihi.year)[2:]}"
            else:
                etiket = hafta_tarihi.strftime("%d.%m")
            haftalik_doluluk.append((etiket, yuzde))

        return {
            "baslangic_tarihi": baslangic_tarihi,
            "bitis_tarihi": bitis_tarihi,
            "toplam_gelir": toplam_gelir,
            "doluluk_orani": doluluk_orani,
            "adr": adr,
            "toplam_geceleme": toplam_geceleme,
            "toplam_rezervasyon": toplam_rezervasyon,
            "iptal_sayisi": iptal_sayisi,
            "iptal_orani": iptal_orani,
            "aylik_gelirler": aylik_gelirler,
            "oda_tipi_gelirleri": oda_tipi_gelirleri,
            "haftalik_doluluk": haftalik_doluluk,
            "rezervasyonlar": tum_rezervasyonlar,
        }
