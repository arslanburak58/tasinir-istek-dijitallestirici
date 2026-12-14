"""vision.cikar with a fake Anthropic client: no network, no API cost."""
import json
from types import SimpleNamespace

import pytest

import config
from core import vision

KALEM = {"koy": "Akkoç", "malzeme_adi": "Akü", "miktar": 1, "olcu_birimi": None,
         "kodu": None, "guven_koy": 0.9, "guven_malzeme": 0.9, "guven_miktar": 0.9}


def _yanit(stop_reason="end_turn", metin=None, dusunce=True):
    bloklar = []
    if dusunce:  # 5.5 models may open with an (empty) thinking block
        bloklar.append(SimpleNamespace(type="thinking", thinking=""))
    if metin is not None:
        bloklar.append(SimpleNamespace(type="text", text=metin))
    return SimpleNamespace(stop_reason=stop_reason, content=bloklar)


class SahteIstemci:
    """Returns queued responses and records every request."""

    def __init__(self, *yanitlar):
        self.yanitlar = list(yanitlar)
        self.istekler = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        self.istekler.append(kw)
        return self.yanitlar.pop(0)


@pytest.fixture
def istemci(monkeypatch):
    monkeypatch.setattr(config, "VISION_MODEL", "claude-sonnet-5-5")
    monkeypatch.setattr(config, "VISION_MODEL_FALLBACK", "claude-opus-5-5")
    monkeypatch.setattr(config, "VISION_EFFORT", "medium")
    monkeypatch.setattr(config, "VISION_EFFORT_FALLBACK", "high")

    def kur(*yanitlar):
        s = SahteIstemci(*yanitlar)
        monkeypatch.setattr(vision, "_client", lambda: s)
        return s
    return kur


def test_istek_bicimi_zorunlu_arac_yok(istemci):
    s = istemci(_yanit(metin=json.dumps({"kalemler": [KALEM]})))
    t = vision.cikar(b"img", media_type="image/jpeg")
    assert len(t.kalemler) == 1 and t.kalemler[0].koy == "Akkoç"
    istek = s.istekler[0]
    assert istek["model"] == "claude-sonnet-5-5"
    assert "tool_choice" not in istek and "tools" not in istek  # 400 on 5.5 models
    assert "thinking" not in istek  # disabled/budget thinking 400s on 5.5 models
    assert istek["output_config"]["effort"] == "medium"
    assert istek["output_config"]["format"]["type"] == "json_schema"
    assert istek["max_tokens"] == config.VISION_MAX_TOKENS


def test_red_yedek_modele_gecer(istemci):
    s = istemci(_yanit(stop_reason="refusal", metin=None),
                _yanit(metin=json.dumps({"kalemler": [KALEM]})))
    t = vision.cikar(b"img", media_type="image/jpeg")
    assert len(t.kalemler) == 1
    assert [i["model"] for i in s.istekler] == ["claude-sonnet-5-5", "claude-opus-5-5"]
    assert s.istekler[1]["output_config"]["effort"] == "high"


def test_kesik_yanit_bos_sayilir(istemci):
    s = istemci(_yanit(stop_reason="max_tokens", metin='{"kalemler": [{"koy": "Ak'),
                _yanit(stop_reason="max_tokens", metin='{"kalemler": ['))
    t = vision.cikar(b"img", media_type="image/jpeg")
    assert t.kalemler == [] and len(s.istekler) == 2


def test_bozuk_json_bos_sayilir(istemci):
    istemci(_yanit(metin="bu json değil"), _yanit(metin='{"kalemler": "yanlis"}'))
    assert vision.cikar(b"img", media_type="image/jpeg").kalemler == []


def test_yedek_kapaliyken_tek_istek(istemci):
    s = istemci(_yanit(stop_reason="refusal"))
    assert vision.cikar(b"img", media_type="image/jpeg", fallback=False).kalemler == []
    assert len(s.istekler) == 1


def test_sema_api_uyumlu():
    sema = vision.CIKTI_FORMATI["schema"]
    assert sema["type"] == "object" and "kalemler" in sema["properties"]
    assert sema.get("additionalProperties") is False
