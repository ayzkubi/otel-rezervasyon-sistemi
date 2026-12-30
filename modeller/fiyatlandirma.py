from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, timedelta
from modeller.rezervasyon import EkHizmet, SezonAyari


class FiyatStratejisi(ABC):
    def __init__(self, katsayi: float, ad: str):
        self._katsayi = float(katsayi)
        self._ad = ad

    @property
    def ad(self) -> str:
        return self._ad

    @abstractmethod
    def katsayi_getir(self) -> float:
        pass

    @abstractmethod
    def gecelik_ucret_hesapla(self, taban_fiyat: float) -> float:
        pass


class DusukSezonFiyat(FiyatStratejisi):
    def __init__(self, katsayi: float = 0.85, ad: str = "Düşük Sezon"):
        super().__init__(katsayi=katsayi, ad=ad)

    def katsayi_getir(self) -> float:
        return self._katsayi

    def gecelik_ucret_hesapla(self, taban_fiyat: float) -> float:
        return round(float(taban_fiyat) * self._katsayi, 2)


class NormalSezonFiyat(FiyatStratejisi):
    def __init__(self, katsayi: float = 1.00, ad: str = "Normal Sezon"):
        super().__init__(katsayi=katsayi, ad=ad)

    def katsayi_getir(self) -> float:
        return self._katsayi

    def gecelik_ucret_hesapla(self, taban_fiyat: float) -> float:
        return round(float(taban_fiyat) * self._katsayi, 2)


class YuksekSezonFiyat(FiyatStratejisi):
    def __init__(self, katsayi: float = 1.30, ad: str = "Yüksek Sezon"):
        super().__init__(katsayi=katsayi, ad=ad)

    def katsayi_getir(self) -> float:
        return self._katsayi

    def gecelik_ucret_hesapla(self, taban_fiyat: float) -> float:
        return round(float(taban_fiyat) * self._katsayi, 2)


@dataclass
class HizmetKalemi:
    ek_hizmet_id: int
    hizmet_adi: str
    fiyatlama_turu: str
    adet: int
    birim_fiyat: float
    toplam: float


@dataclass
class FiyatDokumu:
    gece_sayisi: int
    taban_fiyat: float
    ortalama_katsayi: float
    sezon_etiketi: str
    konaklama_tutari: float
    hizmet_kalemleri: list[HizmetKalemi] = field(default_factory=list)
    ek_hizmet_toplami: float = 0.0
    indirim_orani: float = 0.0
    indirim_tutari: float = 0.0
    toplam_tutar: float = 0.0


class FiyatHesaplayici:
    def __init__(self, sezon_ayarlari: list[SezonAyari] | None = None):
        self._sezon_ayarlari = sezon_ayarlari or []

    def strateji_sec(self, hedef_tarih: date) -> FiyatStratejisi:
        eslesenler = [s for s in self._sezon_ayarlari if s.tarih_kapsiyor_mu(hedef_tarih)]
        if eslesenler:
            secilen = min(eslesenler, key=lambda s: s.gun_genisligi())
            katsayi = secilen.fiyat_katsayisi
            if katsayi < 1.0:
                return DusukSezonFiyat(katsayi=katsayi, ad=secilen.ad)
            if katsayi > 1.0:
                return YuksekSezonFiyat(katsayi=katsayi, ad=secilen.ad)
            return NormalSezonFiyat(katsayi=katsayi, ad=secilen.ad)

        ay = hedef_tarih.month
        gun = hedef_tarih.day
        if (ay == 12 and gun >= 29) or (ay == 1 and gun <= 3):
            return YuksekSezonFiyat(katsayi=1.30, ad="Yüksek Sezon (Yılbaşı)")
        if ay in (6, 7, 8):
            return YuksekSezonFiyat(katsayi=1.30, ad="Yüksek Sezon")
        if ay in (4, 5, 9, 10):
            return NormalSezonFiyat(katsayi=1.00, ad="Normal Sezon")
        return DusukSezonFiyat(katsayi=0.85, ad="Düşük Sezon")

    def hesapla(
        self,
        giris_tarihi: date,
        cikis_tarihi: date,
        taban_fiyat: float,
        kisi_sayisi: int,
        secilen_hizmetler: list[tuple[EkHizmet, int]] | None = None,
        indirim_orani: float = 0.0,
        indirim_tutari_sabit: float | None = None,
        strateji: FiyatStratejisi | None = None,
    ) -> FiyatDokumu:
        gece_sayisi = (cikis_tarihi - giris_tarihi).days
        if gece_sayisi <= 0:
            raise ValueError("Çıkış tarihi giriş tarihinden sonra olmalıdır.")
        if taban_fiyat <= 0:
            raise ValueError("Gecelik fiyat sıfırdan büyük olmalıdır.")

        konaklama_tutari = 0.0
        katsayi_toplami = 0.0
        sezon_adlari: list[str] = []

        for gun_indeksi in range(gece_sayisi):
            gun_tarihi = giris_tarihi + timedelta(days=gun_indeksi)
            aktif_strateji = strateji if strateji is not None else self.strateji_sec(gun_tarihi)
            konaklama_tutari += aktif_strateji.gecelik_ucret_hesapla(taban_fiyat)
            katsayi_toplami += aktif_strateji.katsayi_getir()
            if aktif_strateji.ad not in sezon_adlari:
                sezon_adlari.append(aktif_strateji.ad)

        konaklama_tutari = round(konaklama_tutari, 2)
        ortalama_katsayi = round(katsayi_toplami / gece_sayisi, 4)
        sezon_etiketi = ", ".join(sezon_adlari)

        hizmet_kalemleri: list[HizmetKalemi] = []
        ek_hizmet_toplami = 0.0
        for hizmet, adet in (secilen_hizmetler or []):
            hesaplanan_adet, tutar = hizmet.tutar_hesapla(
                kisi_sayisi=kisi_sayisi,
                gece_sayisi=gece_sayisi,
                adet=adet,
            )
            hizmet_kalemleri.append(
                HizmetKalemi(
                    ek_hizmet_id=hizmet.id or 0,
                    hizmet_adi=hizmet.ad,
                    fiyatlama_turu=hizmet.fiyatlama_turu,
                    adet=hesaplanan_adet,
                    birim_fiyat=hizmet.birim_fiyat,
                    toplam=tutar,
                )
            )
            ek_hizmet_toplami += tutar
        ek_hizmet_toplami = round(ek_hizmet_toplami, 2)

        ara_toplam = round(konaklama_tutari + ek_hizmet_toplami, 2)

        if indirim_tutari_sabit is not None:
            indirim_tutari = round(max(0.0, min(float(indirim_tutari_sabit), ara_toplam)), 2)
            oran = round((indirim_tutari / ara_toplam) * 100.0, 2) if ara_toplam > 0 else 0.0
        else:
            oran = max(0.0, min(100.0, float(indirim_orani)))
            indirim_tutari = round(ara_toplam * (oran / 100.0), 2)

        toplam_tutar = round(max(0.0, ara_toplam - indirim_tutari), 2)

        return FiyatDokumu(
            gece_sayisi=gece_sayisi,
            taban_fiyat=round(float(taban_fiyat), 2),
            ortalama_katsayi=ortalama_katsayi,
            sezon_etiketi=sezon_etiketi,
            konaklama_tutari=konaklama_tutari,
            hizmet_kalemleri=hizmet_kalemleri,
            ek_hizmet_toplami=ek_hizmet_toplami,
            indirim_orani=oran,
            indirim_tutari=indirim_tutari,
            toplam_tutar=toplam_tutar,
        )
