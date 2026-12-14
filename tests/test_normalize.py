from core import normalize
from core.normalize import kanonik, turkish_lower, birim_normalize, topla, bol_kalemler
from core.schema import Kalem


def _k(koy, malz, mik, birim=None, gk=1.0):
    return Kalem(koy=koy, malzeme_adi=malz, miktar=mik, olcu_birimi=birim,
                 guven_koy=gk, guven_malzeme=1.0, guven_miktar=1.0)


def test_turkish_lower():
    assert turkish_lower("İSTANBUL") == "istanbul"
    assert turkish_lower("IŞIK") == "ışık"


def test_kanonik_varyantlar_birlesir():
    assert kanonik("Gaziköy") == kanonik("gaziköy") == kanonik("GAZİKÖY")
    assert kanonik("  Gazi köy ") == kanonik("gazi  köy")


def test_birim_normalize_varsayilan():
    assert birim_normalize(None) == "Ad"
    assert birim_normalize("") == "Ad"
    assert birim_normalize("  Kg ") == "Kg"


def test_topla_ayni_koy_tek_sayfa():
    kalemler = [_k("Gaziköy", "Pompa", 1), _k("GAZİKÖY", "Vana", 2)]
    sayfalar = topla(kalemler)
    assert len(sayfalar) == 1
    assert len(sayfalar[0].kalemler) == 2


def test_topla_ayni_malzeme_toplanir():
    kalemler = [_k("Köy A", "Pompa", 1, "Ad"), _k("Köy A", "Pompa", 3, "Ad")]
    sayfalar = topla(kalemler, miktar_topla=True)
    assert len(sayfalar) == 1
    assert len(sayfalar[0].kalemler) == 1
    assert sayfalar[0].kalemler[0].miktar == 4


def test_topla_miktar_toplama_kapali():
    kalemler = [_k("Köy A", "Pompa", 1, "Ad"), _k("Köy A", "Pompa", 3, "Ad")]
    sayfalar = topla(kalemler, miktar_topla=False)
    assert len(sayfalar[0].kalemler) == 2


def test_bol_kalemler_ayri_satir():
    # lumped materials with quantity on the last (measured) item
    k = Kalem(koy="Merkez Acıpınar",
              malzeme_adi="Akü - ORP - Şarj Kiti - Emiş çekvalfi - Sıvı Klor",
              miktar=25, olcu_birimi="kg",
              guven_koy=1.0, guven_malzeme=1.0, guven_miktar=1.0)
    out = bol_kalemler([k])
    assert [x.malzeme_adi for x in out] == ["Akü", "ORP", "Şarj Kiti", "Emiş çekvalfi", "Sıvı Klor"]
    # only the last piece keeps 25/kg; others default to 1 / boş
    assert [(x.miktar, x.olcu_birimi) for x in out] == [
        (1, None), (1, None), (1, None), (1, None), (25, "kg")]
    assert all(x.koy == "Merkez Acıpınar" for x in out)


def test_bol_kalemler_tek_malzeme_dokunma():
    k = Kalem(koy="A", malzeme_adi="Dalgıç Pompa", miktar=2, olcu_birimi="Ad",
              guven_koy=1.0, guven_malzeme=1.0, guven_miktar=1.0)
    out = bol_kalemler([k])
    assert len(out) == 1 and out[0].malzeme_adi == "Dalgıç Pompa"


def test_bol_kalemler_bilesik_kelime_bolunmez():
    # "On-Off" (tiresiz boşluk yok) bölünmemeli
    k = Kalem(koy="A", malzeme_adi="On-Off Vana", miktar=1,
              guven_koy=1.0, guven_malzeme=1.0, guven_miktar=1.0)
    out = bol_kalemler([k])
    assert len(out) == 1 and out[0].malzeme_adi == "On-Off Vana"


def test_bol_kalemler_ondalik_virgul_bolunmez():
    # Gerçek belgeden: "4 Kw 5,5 Hp" iki kaleme bölünüyordu
    k = Kalem(koy="Asfalt Plent", malzeme_adi="4 Kw 5,5 Hp Dalgıç pompa Motoru", miktar=1,
              guven_koy=1.0, guven_malzeme=1.0, guven_miktar=1.0)
    out = bol_kalemler([k])
    assert [x.malzeme_adi for x in out] == ["4 Kw 5,5 Hp Dalgıç pompa Motoru"]


def test_bol_kalemler_virgul_ayirac_hala_boler():
    k = Kalem(koy="A", malzeme_adi="Pompa, 2,5 kg Klor,ORP;Akü", miktar=1,
              guven_koy=1.0, guven_malzeme=1.0, guven_miktar=1.0)
    out = bol_kalemler([k])
    assert [x.malzeme_adi for x in out] == ["Pompa", "2,5 kg Klor", "ORP", "Akü"]


def test_koy_snap_bilinen():
    # 'gaziköy' kaynak dosyada sekme adı olarak var -> tam eşleşme
    es = normalize.koy_snap("Gaziköy")
    assert es.skor == 100.0
    assert not es.kullanici_onayi_gerek
    assert kanonik(es.onerilen) == kanonik("gaziköy")
