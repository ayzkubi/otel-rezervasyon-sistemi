from pathlib import Path
import sys
import pytest

PROJE_KOK = Path(__file__).resolve().parent.parent
if str(PROJE_KOK) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK))

from main import servisleri_hazirla


@pytest.fixture
def sistem(tmp_path):
    vt_yolu = tmp_path / "test_otel.db"
    vt, servisler = servisleri_hazirla(vt_yolu)
    servisler["vt"] = vt
    servisler["vt_yolu"] = vt_yolu
    yield servisler
    vt.kapat()
