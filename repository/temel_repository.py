from abc import ABC, abstractmethod
from typing import Any
from veritabani.veritabani_yoneticisi import VeritabaniYoneticisi


class TemelRepository(ABC):
    def __init__(self, veritabani: VeritabaniYoneticisi):
        self._vt = veritabani

    @abstractmethod
    def ekle(self, nesne: Any) -> int:
        pass

    @abstractmethod
    def getir(self, kayit_id: int) -> Any:
        pass

    @abstractmethod
    def tumunu_getir(self) -> list[Any]:
        pass

    @abstractmethod
    def guncelle(self, nesne: Any) -> None:
        pass

    @abstractmethod
    def sil(self, kayit_id: int) -> None:
        pass

    @abstractmethod
    def filtrele(self, **kriterler: Any) -> list[Any]:
        pass
