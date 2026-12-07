"""

    test_bin.py

    Tests for BinPackage module

    Copyright © 2026 Miðeind ehf.
    Original author: Vilhjálmur Þorsteinsson

    This software is licensed under the MIT License:

        Permission is hereby granted, free of charge, to any person
        obtaining a copy of this software and associated documentation
        files (the "Software"), to deal in the Software without restriction,
        including without limitation the rights to use, copy, modify, merge,
        publish, distribute, sublicense, and/or sell copies of the Software,
        and to permit persons to whom the Software is furnished to do so,
        subject to the following conditions:

        The above copyright notice and this permission notice shall be
        included in all copies or substantial portions of the Software.

        THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
        EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
        MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
        IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
        CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
        TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
        SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

"""

from typing import Any, Optional, Callable, List, Tuple

from islenska import Bin, BinEntry, BinFilterFunc, Orð
from islenska.basics import MEANING_MAX, UINT32, mark_to_set
from islenska.bincompress import BinCompressed
from islenska.bindb import GreynirBin


BeygingFunc = Callable[[str], bool]


def test_lookup() -> None:
    """Test querying for different cases of words"""

    b = BinCompressed()

    assert b.lookup("") == []
    assert b.lookup("872364") == []
    assert b.lookup(" ") == []
    assert b.lookup("\u7345") == []
    assert b.lookup("blooper") == []
    assert b.lookup(" vera") == []
    assert b.lookup("vera ") == []
    assert b.lookup(" vera ") == []

    k = b.lookup("lyklaborðinu")
    assert len(k) == 1
    assert k[0][0] == "lyklaborð"
    assert k[0][1] == 428971
    assert k[0][2] == "hk"
    assert k[0][3] == "tölv"
    assert k[0][4] == "lyklaborðinu"
    assert k[0][5] == "ÞGFETgr"

    k = b.lookup("rotinborulegastur")
    assert len(k) == 1
    assert k[0][0] == "rotinborulegur"
    assert k[0][1] == 185515
    assert k[0][2] == "lo"
    assert k[0][3] == "alm"
    assert k[0][4] == "rotinborulegastur"
    assert k[0][5] == "ESB-KK-NFET"

    k = b.lookup_ksnid("rotinborulegastur")
    assert len(k) == 1
    assert k[0].ord == "rotinborulegur"
    assert k[0].bin_id == 185515
    assert k[0].ofl == "lo"
    assert k[0].hluti == "alm"
    assert k[0].bmynd == "rotinborulegastur"
    assert k[0].mark == "ESB-KK-NFET"
    assert k[0].millivisun == 391680

    k = b.lookup_ksnid("aðhjúkanin")
    assert len(k) == 1
    assert k[0].ord == "aðhjúkan"
    assert k[0].bin_id == 139772
    assert k[0].ofl == "kvk"
    assert k[0].hluti == "alm"
    assert k[0].bmynd == "aðhjúkanin"
    assert k[0].mark == "NFETgr"
    assert k[0].malsnid == "URE"

    k = b.lookup_id(495410)
    assert len(k) == 1
    assert k[0].bin_id == 495410
    assert k[0].ofl == "uh"
    assert k[0].ord == "sko"

    k = b.lookup_id(495754)
    assert len(k) == 1
    assert k[0].bin_id == 495754
    assert k[0].ofl == "ao"
    assert k[0].ord == "sko"


def test_bin() -> None:
    """Test querying for different cases of words"""

    b = BinCompressed()

    def f(
        word: str,
        case: str,
        lemma: str,
        cat: str,
        inflection_filter: Optional[BeygingFunc] = None,
    ):
        entries = b.lookup_case(
            word, case, cat=cat, lemma=lemma, inflection_filter=inflection_filter
        )
        return {(m[4], m[5]) for m in entries}

    def declension(
        word: str, lemma: str, cat: str, inflection_filter: Optional[BeygingFunc] = None
    ):
        result: List[str] = []

        def bf(b: str):
            if inflection_filter is not None and not inflection_filter(b):
                return False
            return "2" not in b and "3" not in b

        for case in ("NF", "ÞF", "ÞGF", "EF"):
            wf_list = list(f(word, case, lemma, cat, bf))
            result.append(wf_list[0][0] if wf_list else "N/A")
        return tuple(result)

    lo_filter: BeygingFunc = lambda b: "EVB" in b and "FT" in b

    assert f("fjarðarins", "NF", "fjörður", "kk") == {("fjörðurinn", "NFETgr")}
    assert f("breiðustu", "NF", "breiður", "lo", lo_filter) == {
        ("breiðustu", "EVB-KVK-NFFT"),
        ("breiðustu", "EVB-HK-NFFT"),
        ("breiðustu", "EVB-KK-NFFT"),
    }
    assert b.lookup_case("fjarðarins", "NF", cat="kk", lemma="fjörður") == {
        ("fjörður", 5697, "kk", "alm", "fjörðurinn", "NFETgr")
    }
    assert b.lookup_case("breiðastra", "NF", cat="lo", lemma="breiður") == {
        ("breiður", 388135, "lo", "alm", "breiðastir", "ESB-KK-NFFT"),
        ("breiður", 388135, "lo", "alm", "breiðastar", "ESB-KVK-NFFT"),
        ("breiður", 388135, "lo", "alm", "breiðust", "ESB-HK-NFFT"),
    }
    assert f("fjarðarins", "ÞF", "fjörður", "kk") == {("fjörðinn", "ÞFETgr")}
    assert f("breiðustu", "ÞF", "breiður", "lo", lo_filter) == {
        ("breiðustu", "EVB-KVK-ÞFFT"),
        ("breiðustu", "EVB-HK-ÞFFT"),
        ("breiðustu", "EVB-KK-ÞFFT"),
    }
    assert f("fjarðarins", "ÞGF", "fjörður", "kk") == {("firðinum", "ÞGFETgr")}
    assert f("breiðustu", "ÞGF", "breiður", "lo", lo_filter) == {
        ("breiðustu", "EVB-KVK-ÞGFFT"),
        ("breiðustu", "EVB-HK-ÞGFFT"),
        ("breiðustu", "EVB-KK-ÞGFFT"),
    }
    assert f("fjarðarins", "EF", "fjörður", "kk") == {("fjarðarins", "EFETgr")}
    assert f("breiðustu", "EF", "breiður", "lo", lo_filter) == {
        ("breiðustu", "EVB-KVK-EFFT"),
        ("breiðustu", "EVB-HK-EFFT"),
        ("breiðustu", "EVB-KK-EFFT"),
    }
    assert declension("brjóstsykur", "brjóstsykur", "kk") == (
        "brjóstsykur",
        "brjóstsykur",
        "brjóstsykri",
        "brjóstsykurs",
    )
    assert declension("smáskífa", "smáskífa", "kvk", lambda b: "ET" in b) == (
        "smáskífa",
        "smáskífu",
        "smáskífu",
        "smáskífu",
    )
    assert declension("smáskífa", "smáskífa", "kvk", lambda b: "FT" in b) == (
        "smáskífur",
        "smáskífur",
        "smáskífum",
        "smáskífa",
    )
    assert declension("ungabarn", "ungabarn", "hk") == (
        "ungabarn",
        "ungabarn",
        "ungabarni",
        "ungabarns",
    )
    assert declension("geymir", "geymir", "kk") == (
        "geymir",
        "geymi",
        "geymi",
        "geymis",
    )
    assert declension("sulta", "sulta", "kvk", lambda b: "ET" in b) == (
        "sulta",
        "sultu",
        "sultu",
        "sultu",
    )
    assert declension("vígi", "vígi", "hk", lambda b: "ET" in b) == (
        "vígi",
        "vígi",
        "vígi",
        "vígis",
    )
    assert declension("buxur", "buxur", "kvk") == ("buxur", "buxur", "buxum", "buxna")
    assert declension("ríki", "ríki", "hk", lambda b: "ET" in b) == (
        "ríki",
        "ríki",
        "ríki",
        "ríkis",
    )
    assert declension("ríki", "ríki", "hk", lambda b: "FT" in b) == (
        "ríki",
        "ríki",
        "ríkjum",
        "ríkja",
    )
    assert declension("ríki", "ríkir", "kk") == ("ríkir", "ríki", "ríki", "ríkis")
    assert declension("brjóstsykurinn", "brjóstsykur", "kk") == (
        "brjóstsykurinn",
        "brjóstsykurinn",
        "brjóstsykrinum",
        "brjóstsykursins",
    )
    assert declension("smáskífan", "smáskífa", "kvk") == (
        "smáskífan",
        "smáskífuna",
        "smáskífunni",
        "smáskífunnar",
    )
    assert declension("ungabarnið", "ungabarn", "hk") == (
        "ungabarnið",
        "ungabarnið",
        "ungabarninu",
        "ungabarnsins",
    )
    assert declension("geymirinn", "geymir", "kk") == (
        "geymirinn",
        "geyminn",
        "geyminum",
        "geymisins",
    )
    assert declension("sultan", "sulta", "kvk") == (
        "sultan",
        "sultuna",
        "sultunni",
        "sultunnar",
    )
    assert declension("vígið", "vígi", "hk") == ("vígið", "vígið", "víginu", "vígisins")
    assert declension("ríkið", "ríki", "hk") == ("ríkið", "ríkið", "ríkinu", "ríkisins")
    assert declension("geymarnir", "geymir", "kk") == (
        "geymarnir",
        "geymana",
        "geymunum",
        "geymanna",
    )
    assert declension("sulturnar", "sulta", "kvk") == (
        "sulturnar",
        "sulturnar",
        "sultunum",
        "sultnanna",
    )
    assert declension("vígin", "vígi", "hk") == (
        "vígin",
        "vígin",
        "vígjunum",
        "vígjanna",
    )
    assert declension("buxurnar", "buxur", "kvk") == (
        "buxurnar",
        "buxurnar",
        "buxunum",
        "buxnanna",
    )
    assert declension("ríkin", "ríki", "hk") == (
        "ríkin",
        "ríkin",
        "ríkjunum",
        "ríkjanna",
    )
    assert declension("Vestur-Þýskalands", "Vestur-Þýskaland", "hk") == (
        "Vestur-Þýskaland",
        "Vestur-Þýskaland",
        "Vestur-Þýskalandi",
        "Vestur-Þýskalands",
    )


def test_bindb() -> None:
    db = GreynirBin()
    # Test the lemma lookup functionality
    w, m = db.lookup_lemmas("eignast")
    assert w == "eignast"
    assert len(m) > 0
    assert m[0].ord == "eigna"
    w, m = db.lookup_lemmas("ábyrgjast")
    assert w == "ábyrgjast"
    assert len(m) > 0
    assert m[0].ord == "ábyrgjast"
    w, m = db.lookup_lemmas("ábyrgja")
    assert w == "ábyrgja"
    assert len(m) > 0
    assert m[0].ord == "á-byrgja"
    w, m = db.lookup_lemmas("ábyrgir")
    assert w == "ábyrgir"
    assert len(m) == 0
    w, m = db.lookup_lemmas("stór")
    assert w == "stór"
    assert len(m) > 0
    assert m[0].ord == "stór"
    w, m = db.lookup_lemmas("stórar")
    assert w == "stórar"
    assert len(m) == 0
    w, m = db.lookup_lemmas("sig")
    assert w == "sig"
    assert len(m) > 0
    assert any(mm.ofl == "abfn" for mm in m)
    w, m = db.lookup_lemmas("sér")
    assert w == "sér"
    assert len(m) > 0
    assert not any(mm.ofl == "abfn" for mm in m)
    w, m = db.lookup_lemmas("hann")
    assert w == "hann"
    assert len(m) > 0
    assert any(mm.ofl == "pfn" for mm in m)
    w, m = db.lookup_lemmas("hán")
    assert w == "hán"
    assert len(m) > 0
    assert any(mm.ofl == "pfn" for mm in m)
    w, m = db.lookup_lemmas("háns")
    assert w == "háns"
    assert len(m) == 0
    w, m = db.lookup_lemmas("hinn")
    assert w == "hinn"
    assert len(m) > 0
    assert any(mm.ofl == "gr" for mm in m)
    w, m = db.lookup_lemmas("einn")
    assert w == "einn"
    assert len(m) > 0
    assert any(mm.ofl == "lo" for mm in m)
    assert any(mm.ofl == "fn" for mm in m)
    w, m = db.lookup_lemmas("núll")
    assert w == "núll"
    assert len(m) > 0
    assert any(mm.ofl == "töl" for mm in m)
    assert any(mm.ofl == "hk" for mm in m)


def test_compounds() -> None:
    db = Bin()
    _, m = db.lookup("fjármála- og efnahagsráðherra")
    assert m
    assert m[0].ord == "fjármála- og efnahags-ráðherra"
    assert m[0].bmynd == "fjármála- og efnahags-ráðherra"

    _, m = db.lookup("tösku- og hanskabúðina")
    assert m
    assert m[0].ord == "tösku- og hanskabúð"
    assert m[0].bmynd == "tösku- og hanskabúðina"

    _, m = db.lookup("Félags- og barnamálaráðherra")
    assert m
    assert m[0].ord == "Félags- og barnamála-ráðherra"
    assert m[0].bmynd == "Félags- og barnamála-ráðherra"

    _, m = db.lookup("Félags- og Barnamálaráðherra")  # sic
    assert m
    assert m[0].ord == "Félags- og barnamála-ráðherra"
    assert m[0].bmynd == "Félags- og barnamála-ráðherra"

    cats = db.lookup_cats("færi")
    assert set(cats) == {"hk", "lo", "so"}

    lc = db.lookup_lemmas_and_cats("færi")
    assert set(lc) == {("færi", "hk"), ("fær", "lo"), ("fara", "so"), ("færa", "so")}

    cats = db.lookup_cats("borgarstjórnarminnihlutinn")
    assert set(cats) == {"kk"}

    cats = db.lookup_lemmas_and_cats("borgarstjórnarminnihlutinn")
    assert set(cats) == {("borgarstjórnar-minnihluti", "kk")}

    cats = db.lookup_cats("xyz")
    assert set(cats) == set()

    lc = db.lookup_lemmas_and_cats("xyz")
    assert set(lc) == set()

    cats = db.lookup_cats("Vestur-Þýskalands")
    assert set(cats) == {"hk"}

    lc = db.lookup_lemmas_and_cats("Vestur-Þýskalands")
    assert set(lc) == {("Vestur-Þýskaland", "hk")}

    cats = db.lookup_cats("Fjármála- og efnahagsráðherranna")
    assert set(cats) == {"kk"}

    lc = db.lookup_lemmas_and_cats("Fjármála- og efnahagsráðherranna")
    assert set(lc) == {("Fjármála- og efnahags-ráðherra", "kk")}

    cats = db.lookup_cats("fjármála- og efnahagsráðherranna")
    assert set(cats) == {"kk"}

    lc = db.lookup_lemmas_and_cats("fjármála- og efnahagsráðherranna")
    assert set(lc) == {("fjármála- og efnahags-ráðherra", "kk")}


def test_no_compound_hyphens() -> None:
    """The add_compound_hyphens=False flag suppresses the synthetic hyphens
    that the compounding algorithm inserts at the boundaries it discovers,
    while leaving hyphens that belong to the queried word, or that occur in
    BÍN, untouched."""
    db = Bin()  # Default: add_compound_hyphens=True
    nh = Bin(add_compound_hyphens=False)

    # A plain compound: the synthetic boundary is dropped in the lemma (ord)
    # and in every inflection form (bmynd)
    _, m = db.lookup("síamskattarkjólanna")
    assert m[0].ord == "síamskattar-kjóll" and m[0].bmynd == "síamskattar-kjólanna"
    _, m = nh.lookup("síamskattarkjólanna")
    assert len(m) == 1
    assert m[0].ord == "síamskattarkjóll" and m[0].bmynd == "síamskattarkjólanna"
    assert m[0].bin_id == 0 and m[0].mark == "EFFTgr"

    # Same for the Ksnid variant of lookup
    _, mk = nh.lookup_ksnid("síamskattarkjólanna")
    assert mk[0].ord == "síamskattarkjóll" and mk[0].bmynd == "síamskattarkjólanna"

    # ...and for grammatical variants
    v = nh.lookup_variants("síamskattarkjóll", "kk", "ÞGF")
    assert v and all(
        e.ord == "síamskattarkjóll" and "-" not in e.bmynd for e in v
    )

    # A three-part compound concatenates fully, with no internal hyphens
    _, m = nh.lookup("alþjóðaviðskiptastofnunin")
    assert m[0].ord == "alþjóðaviðskiptastofnun"
    assert m[0].bmynd == "alþjóðaviðskiptastofnunin"

    # lookup_cats / lookup_lemmas_and_cats respect the flag too
    assert nh.lookup_lemmas_and_cats("síamskattarkjólanna") == {
        ("síamskattarkjóll", "kk")
    }
    assert nh.lookup_cats("síamskattarkjólanna") == {"kk"}

    # A hyphen that is part of the queried word is always preserved, even
    # when the word is resolved as a compound (bin_id == 0)
    _, m = nh.lookup("fjármála-ráðherra")
    assert m and all(e.ord == "fjármála-ráðherra" and e.bin_id == 0 for e in m)

    # A hyphen that occurs in BÍN itself is always preserved
    _, m = nh.lookup("Vestur-Þýskaland")
    assert m and all(e.ord == "Vestur-Þýskaland" and e.bin_id != 0 for e in m)

    # In a multi-word compound the user's own separators are kept, while only
    # the synthetic boundary before the head is dropped
    _, m = db.lookup("fjármála- og efnahagsráðherra")
    assert m[0].ord == "fjármála- og efnahags-ráðherra"
    _, m = nh.lookup("fjármála- og efnahagsráðherra")
    assert m[0].ord == "fjármála- og efnahagsráðherra"

    # get_compound always exposes the compound structure with hyphens,
    # regardless of the flag
    _, m = nh.get_compound("síamskattarkjóll")
    assert m[0].ord == "síamskattar-kjóll" and m[0].bmynd == "síamskattar-kjóll"

    # Case casting is unaffected: it never emits the synthetic hyphen in either
    # mode, and always keeps a legitimate one
    assert nh.cast_to_dative("síamskattarkjóll") == "síamskattarkjól"
    assert db.cast_to_dative("síamskattarkjóll") == "síamskattarkjól"
    assert nh.cast_to_genitive("Vestur-Þýskaland") == "Vestur-Þýskalands"


def test_gauksstadamal_uses_deepest_split() -> None:
    """`gauksstaðamál` should parse via the same 3-part split as
    `gauksstaðamálið` so that downstream consumers see the full
    `mál` paradigm regardless of input inflection. The 2-part split
    `gauks-staðamál` has a plurale-tantum head and must lose to the
    3-part split `gauks-staða-mál` whose head has a full paradigm."""
    b = Bin()
    _, bare = b.lookup("gauksstaðamál", auto_uppercase=True)
    _, definite = b.lookup("gauksstaðamálið", auto_uppercase=True)
    bare_ords = {e.ord for e in bare}
    definite_ords = {e.ord for e in definite if e.ofl == "hk"}
    assert "gauks-staða-mál" in bare_ords
    assert "gauks-staða-mál" in definite_ords
    assert "gauks-staðamál" not in bare_ords


def test_key() -> None:
    db = Bin()
    w, m = db.lookup("Rússíbanamiðasala")
    assert w == "rússíbanamiðasala"
    assert all(mm.ord in ("rússíbana-miðasala", "rússíbana-miðasali") for mm in m)
    w, m = db.lookup("rússíbanamiðasala")
    assert w == "rússíbanamiðasala"
    assert all(mm.ord in ("rússíbana-miðasala", "rússíbana-miðasali") for mm in m)
    w, m = db.lookup("lízt")
    assert w == "líst"
    assert all(mm.ord == "líta" for mm in m)
    w, m = db.lookup("Fjármála- og efnahagsráðherrans")
    assert w == "Fjármála- og efnahagsráðherrans"
    assert all(mm.ord == "Fjármála- og efnahags-ráðherra" for mm in m)
    w, m = db.lookup("Ytri-Hnausum")
    assert w == "Ytri-Hnausum"
    assert all(mm.ord == "Ytri-Hnaus" for mm in m)


def test_compatibility() -> None:
    db_bin = Bin()
    db_greynir = GreynirBin()
    _, m = db_bin.lookup("sig")
    assert any(mm.ofl == "afn" for mm in m)
    _, m = db_greynir.lookup("sig")
    assert any(mm.ofl == "abfn" for mm in m)
    _, m = db_bin.lookup("mig")
    assert any(mm.ofl == "hk" for mm in m)
    _, m = db_greynir.lookup("mig")
    assert all(mm.ofl != "hk" for mm in m)
    _, m = db_bin.lookup("versta")
    assert any(mm.ofl == "kvk" for mm in m)
    _, m = db_greynir.lookup("versta")
    assert all(mm.ofl != "kvk" for mm in m)
    _, m = db_bin.lookup("Öryggisráð")
    assert any(mm.bmynd.startswith("Ö") for mm in m)
    _, m = db_greynir.lookup("Öryggisráð")
    assert m and all(mm.bmynd.startswith("ö") for mm in m)
    _, m = db_greynir.lookup("ánægja")
    assert m and all(mm.ofl != "so" for mm in m)
    _, m = db_greynir.lookup("slæmur")
    assert m and all(mm.ofl != "kk" for mm in m)
    _, m = db_greynir.lookup("Ísland")
    assert m and all(mm.hluti == "lönd" for mm in m)
    _, m = db_greynir.lookup("Melasveit")
    assert m and all(mm.ofl == "kvk" and mm.hluti == "örn" for mm in m)
    _, m = db_greynir.lookup("Svartitangi")
    assert m and all(mm.ofl == "kk" and mm.hluti == "örn" for mm in m)
    _, m = db_greynir.lookup("Óðinsvé")
    assert m and all(mm.ofl == "hk" and mm.hluti == "örn" for mm in m)
    _, m = db_greynir.lookup("Jesús")
    assert m and all(mm.ofl == "kk" and mm.hluti == "erm" for mm in m)
    _, m = db_bin.lookup("aftur á bak")
    assert len(m) > 0
    _, m = db_greynir.lookup("aftur á bak")
    assert len(m) > 0
    _, m = db_bin.lookup("aðdáununum")
    assert len(m) == 0
    _, m = db_greynir.lookup("aðdáununum")
    assert len(m) > 0
    _, m = db_bin.lookup("þurrhreinsanirnar")
    assert len(m) == 0
    _, m = db_greynir.lookup("þurrhreinsanirnar")
    assert m and any(mm.ofl == "kvk" for mm in m)
    _, m = db_greynir.lookup("merkikertisyrðunum")
    assert m and all(mm.ofl == "hk" for mm in m)
    _, m = db_bin.lookup("merkikertisyrðunum")
    assert m and all(mm.ofl == "hk" for mm in m)
    _, m = db_greynir.lookup("sexdagsleikanum")
    assert m and all(mm.ofl == "kk" for mm in m)
    _, m = db_bin.lookup("sexdagsleikanum")
    assert m and all(mm.ofl == "kk" for mm in m)
    _, m = db_bin.lookup_ksnid("yrðunum")
    assert len(m) == 0
    _, m = db_greynir.lookup_ksnid("yrðunum")
    assert len(m) == 0
    _, m = db_bin.lookup_ksnid("leikanum")
    assert len(m) == 0
    _, m = db_greynir.lookup_ksnid("leikanum")
    assert len(m) == 0
    _, m = db_bin.lookup("yrðunum")
    assert len(m) == 0
    _, m = db_greynir.lookup("yrðunum")
    assert len(m) == 0
    _, m = db_bin.lookup("leikanum")
    assert len(m) == 0
    _, m = db_greynir.lookup("leikanum")
    assert len(m) == 0
    _, m = db_bin.lookup("kattarkjólsins")
    assert m and all(mm.ofl == "kk" for mm in m)
    db_bin = Bin(add_compounds=False)
    _, m = db_bin.lookup("merkikertisyrðunum")
    assert len(m) == 0
    _, m = db_bin.lookup("kattarkjólsins")
    assert len(m) == 0
    _, m = db_bin.lookup("sexdagsleikanum")
    assert len(m) == 0
    m = db_bin.lookup_variants("aðdáun", "kvk", "FT")
    assert len(m) == 0
    m = db_bin.lookup_variants("aðdáunin", "kvk", "FT")
    assert len(m) == 0
    m = db_greynir.lookup_variants("aðdáun", "kvk", "FT")
    assert m and all("FT" in mm.mark for mm in m)
    m = db_greynir.lookup_variants("aðdáunin", "kvk", "FT")
    assert m and all("FT" in mm.mark for mm in m) and "gr" in m[0].mark
    m = db_bin.lookup_variants("yrðið", "hk", "FT")
    assert len(m) == 0
    m = db_greynir.lookup_variants("yrðið", "hk", "FT")
    assert len(m) == 0
    m = db_bin.lookup_variants("merkikertisyrðið", "hk", "FT")
    assert len(m) == 0
    m = db_greynir.lookup_variants("merkikertisyrðið", "hk", "FT")
    assert m and all("FT" in mm.mark for mm in m) and m[0].bmynd == "merkikertis-yrðin"


def test_legur() -> None:
    db = Bin()
    _, m = db.lookup("forritunarvillulegur")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvilluleg")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegt")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegir")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegar")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegu")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    db = Bin(add_legur=False)
    _, m = db.lookup("forritunarvillulegur")
    assert all(mm.ofl != "lo" for mm in m)
    _, m = db.lookup("forritunarvilluleg")
    assert all(mm.ofl != "lo" for mm in m)
    _, m = db.lookup("forritunarvillulegt")
    assert all(mm.ofl != "lo" for mm in m)
    _, m = db.lookup("forritunarvillulegir")
    assert all(mm.ofl != "lo" for mm in m)
    _, m = db.lookup("forritunarvillulegar")
    assert all(mm.ofl != "lo" for mm in m)
    _, m = db.lookup("forritunarvillulegu")
    assert all(mm.ofl != "lo" for mm in m)
    db = GreynirBin()
    _, m = db.lookup("forritunarvillulegur")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvilluleg")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegt")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegir")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegar")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)
    _, m = db.lookup("forritunarvillulegu")
    assert any(mm.ofl == "lo" and mm.ord.endswith("legur") for mm in m)


def test_casting() -> None:
    """Test functions to cast words in nominative case to other cases"""
    db = Bin()

    assert db.cast_to_accusative("") == ""
    assert db.cast_to_dative("") == ""
    assert db.cast_to_genitive("") == ""

    assert db.cast_to_accusative("xxx") == "xxx"
    assert db.cast_to_dative("xxx") == "xxx"
    assert db.cast_to_genitive("xxx") == "xxx"

    assert db.cast_to_accusative("maðurinn") == "manninn"
    assert db.cast_to_dative("maðurinn") == "manninum"
    assert db.cast_to_genitive("maðurinn") == "mannsins"

    assert db.cast_to_accusative("mennirnir") == "mennina"
    assert db.cast_to_dative("mennirnir") == "mönnunum"
    assert db.cast_to_genitive("mennirnir") == "mannanna"

    assert db.cast_to_accusative("framkvæma") == "framkvæma"
    assert db.cast_to_dative("framkvæma") == "framkvæma"
    assert db.cast_to_genitive("framkvæma") == "framkvæma"

    assert db.cast_to_accusative("stóru") == "stóru"
    assert db.cast_to_dative("stóru") == "stóru"
    assert db.cast_to_genitive("stóru") == "stóru"

    assert db.cast_to_accusative("stóri") == "stóra"
    assert db.cast_to_dative("stóri") == "stóra"
    assert db.cast_to_genitive("stóri") == "stóra"

    assert db.cast_to_accusative("kattarhestur") == "kattarhest"
    assert db.cast_to_dative("kattarhestur") == "kattarhesti"
    assert db.cast_to_genitive("kattarhestur") == "kattarhests"

    assert db.cast_to_accusative("Kattarhestur") == "Kattarhest"
    assert db.cast_to_dative("Kattarhestur") == "Kattarhesti"
    assert db.cast_to_genitive("Kattarhestur") == "Kattarhests"

    f: BinFilterFunc = lambda mm: [m for m in mm if "2" not in m.mark]
    assert db.cast_to_accusative("fjórir", filter_func=f) == "fjóra"
    assert db.cast_to_dative("fjórir", filter_func=f) == "fjórum"
    assert db.cast_to_genitive("fjórir", filter_func=f) == "fjögurra"

    assert db.cast_to_accusative("Suður-Afríka") == "Suður-Afríku"
    assert db.cast_to_dative("Suður-Afríka") == "Suður-Afríku"
    assert db.cast_to_genitive("Suður-Afríka") == "Suður-Afríku"

    assert db.cast_to_accusative("Vestur-Þýskaland") == "Vestur-Þýskaland"
    assert db.cast_to_dative("Vestur-Þýskaland") == "Vestur-Þýskalandi"
    assert db.cast_to_genitive("Vestur-Þýskaland") == "Vestur-Þýskalands"

    # A user-hyphenated compound that is not itself in BÍN is cast by resolving
    # its head via the compounding algorithm, consistent with lookup(). The
    # contrived 'Vestur-hestur' is not a BÍN entry, but its head 'hestur'
    # inflects, so the whole word can now be cast (it was returned unchanged
    # before the case-lookup functions gained compound support).
    assert not db.contains("Vestur-hestur")
    assert db.cast_to_accusative("Vestur-hestur") == "Vestur-hest"
    assert db.cast_to_dative("Vestur-hestur") == "Vestur-hesti"
    assert db.cast_to_genitive("Vestur-hestur") == "Vestur-hests"
    # The user's own hyphen is retained even when synthetic compound hyphens
    # are switched off
    db_nh = Bin(add_compound_hyphens=False)
    assert db_nh.cast_to_accusative("Vestur-hestur") == "Vestur-hest"

    f: BinFilterFunc = lambda mm: sorted(
        mm, key=lambda m: "2" in m.mark or "3" in m.mark
    )
    assert db.cast_to_accusative("Kópavogur", filter_func=f) == "Kópavog"
    assert db.cast_to_dative("Kópavogur", filter_func=f) == "Kópavogi"
    assert db.cast_to_genitive("Kópavogur", filter_func=f) == "Kópavogs"

    assert (
        db.cast_to_genitive("borgarstjórnarofurmeirihlutinn")
        == "borgarstjórnarofurmeirihlutans"
    )

    # A compound that is not in BÍN, whose last part is both a noun and an
    # adjective form, is cast as the noun ('dýr' the animal, not 'dýr' dear)
    assert not db.contains("véldýr")
    assert db.cast_to_accusative("véldýr") == "véldýr"
    assert db.cast_to_dative("véldýr") == "véldýri"
    assert db.cast_to_genitive("véldýr") == "véldýrs"
    assert db.cast_to_dative("vélhljóð") == "vélhljóði"
    # A word that is in BÍN is still cast as an adjective if it can be one
    assert db.cast_to_dative("gul") == "gulri"
    # A compound adjective is cast without the hyphen that the compounder
    # puts at the boundary it finds
    assert not db.contains("vélgerður")
    assert db.cast_to_accusative("vélgerður") == "vélgerðan"
    assert db.cast_to_dative("vélgerður") == "vélgerðum"
    assert db.cast_to_genitive("vélgerður") == "vélgerðs"
    assert db_nh.cast_to_dative("vélgerður") == "vélgerðum"
    assert db.cast_to_dative("vélgerða") == "vélgerðu"
    # The same goes for an adjective in '-legur' that is not in BÍN, which
    # the case lookup resolves as a compound
    assert not db.contains("afburðaleiðinlegt")
    assert db.cast_to_dative("afburðaleiðinlegt") == "afburðaleiðinlegu"
    assert db.cast_to_genitive("afburðaheimskuleg") == "afburðaheimskulegrar"
    # A comparative is cast as a comparative, also where it has the same form
    # as the dative of the positive degree in the feminine ('fallegri konu'),
    # whose accusative and genitive are 'fallega' and 'fallegrar'
    for w in ("fallegri", "gagnsærri", "trúverðugri", "sólbrúnni", "stærri"):
        assert db.cast_to_accusative(w) == w
        assert db.cast_to_dative(w) == w
        assert db.cast_to_genitive(w) == w
    assert db.cast_to_accusative("fallegra") == "fallegra"
    assert db.cast_to_accusative("afburðaleiðinlegri") == "afburðaleiðinlegri"
    assert db.cast_to_genitive("vélgerðari") == "vélgerðari"
    # Where a comparative has two forms, each is cast to itself
    for w in ("snotrari", "snoturri", "bitrari", "biturri"):
        assert db.cast_to_accusative(w) == w
        assert db.cast_to_dative(w) == w
        assert db.cast_to_genitive(w) == w
    # The positive and the superlative are cast as before
    assert db.cast_to_accusative("falleg") == "fallega"
    assert db.cast_to_dative("falleg") == "fallegri"
    assert db.cast_to_genitive("falleg") == "fallegrar"
    assert db.cast_to_accusative("fallegastur") == "fallegastan"
    assert db.cast_to_dative("fallegastur") == "fallegustum"
    assert db.cast_to_dative("stóra") == "stóra"
    f = lambda mm: [m for m in mm if "KVK" in m.mark]
    assert db.cast_to_dative("stóra", filter_func=f) == "stóru"
    # A compound whose last part is a suffix-only entry ('-isti' and '-rænn'
    # in ord.suffixes.csv) is cast like any other compound
    assert db.cast_to_accusative("pönkisti") == "pönkista"
    assert db.cast_to_dative("pönkistar") == "pönkistum"
    assert db.cast_to_genitive("Pönkistinn") == "Pönkistans"
    assert db_nh.cast_to_dative("pönkistar") == "pönkistum"
    assert db.cast_to_dative("pönkrænn") == "pönkrænum"
    # The suffix alone is not a word
    assert db.cast_to_dative("isti") == "isti"


def test_contains_and_hidden_entries() -> None:
    """contains() and the 'in' operator are true for the word forms that
    lookup() finds an entry for. The data file also holds the Greynir
    vocabulary, which plain Bin does not return, and the suffix-only entries;
    neither makes a word 'contained', nor keeps the compounder from it."""
    b = Bin()
    g = GreynirBin()
    assert b.contains("hestur") and "hestur" in b
    assert g.contains("hestur") and "hestur" in g
    assert not b.contains("xyzzy") and "xyzzy" not in g
    # 'instagram' is Greynir vocabulary: hidden from Bin, visible in GreynirBin
    assert not b.lookup("instagram")[1]
    assert not b.contains("instagram") and "instagram" not in b
    assert g.lookup("instagram")[1]
    assert g.contains("instagram") and "instagram" in g
    # A suffix-only entry is not a word in either class
    for db in (b, g):
        assert not db.lookup("isti")[1]
        assert not db.contains("isti") and "isti" not in db
        assert not db.lookup_dative("isti")
        assert not db.lookup_forms("isti", "kk", "þgf")
    # 'raddskipun' is Greynir vocabulary, and plain Bin resolves it as a
    # compound: so do its case lookups, as lookup() does
    assert not b.contains("raddskipun")
    assert {(m.ord, m.bin_id) for m in b.lookup("raddskipun")[1]} == {
        ("radd-skipun", 0)
    }
    assert [m.bmynd for m in b.lookup_genitive("raddskipun")] == ["radd-skipunar"]
    assert {m.bmynd for m in b.lookup_forms("raddskipun", "kvk", "ef")} >= {
        "radd-skipunar",
        "radd-skipana",
    }
    assert b.cast_to_genitive("raddskipun") == "raddskipunar"
    assert g.contains("raddskipun")
    assert {m.ord for m in g.lookup("raddskipun")[1]} == {"raddskipun"}
    assert g.cast_to_genitive("raddskipun") == "raddskipunar"
    # With compounding off, plain Bin does not know the word at all
    nb = Bin(add_compounds=False)
    assert not nb.contains("raddskipun")
    assert not nb.lookup("raddskipun")[1]
    assert not nb.lookup_genitive("raddskipun")
    # A cast keeps the hyphens of the word and adds none
    assert b.cast_to_dative("Vestur-vélhundur") == "Vestur-vélhundi"
    assert b.cast_to_dative("Vestur-hestur") == "Vestur-hesti"


def test_case_lookup_of_suffix_only_compounds() -> None:
    """The case lookups resolve a compound whose last part is a suffix-only
    entry (birting 'S', from ord.suffixes.csv), as lookup() does. Such
    entries have bin_ids in the Greynir-specific range, which plain Bin
    otherwise leaves out."""
    for db in (Bin(), GreynirBin()):
        _, m = db.lookup("pönkisti")
        assert {(mm.ord, mm.ofl, mm.bin_id) for mm in m} == {("pönk-isti", "kk", 0)}
        assert [mm.bmynd for mm in db.lookup_nominative("pönkistanum")] == [
            "pönk-istinn"
        ]
        assert [mm.bmynd for mm in db.lookup_accusative("pönkisti")] == ["pönk-ista"]
        assert [mm.bmynd for mm in db.lookup_dative("pönkistar")] == ["pönk-istum"]
        assert [mm.bmynd for mm in db.lookup_genitive("pönkistinn")] == [
            "pönk-istans"
        ]
        assert {mm.bmynd for mm in db.lookup_forms("pönkisti", "kk", "ef")} == {
            "pönk-ista",
            "pönk-istans",
            "pönk-istanna",
        }
        assert {mm.bmynd for mm in db.lookup_dative("pönkrænn")} == {"pönk-rænum"}
    # The suffix alone is not a word in BÍN
    db = Bin()
    assert not db.lookup("isti")[1]
    assert not db.lookup_dative("isti")
    assert not db.lookup_forms("isti", "kk", "ef")
    assert not db.lookup_dative("pönk-isti")


def test_capitalized_word_in_bin_not_compounded() -> None:
    """A capitalized surface form (e.g. an address or sentence-initial word)
    whose canonical lowercase spelling is a genuine BÍN word must be resolved
    via the whole-word entry, not split by the compounding algorithm. The
    compounder only runs when the word is genuinely absent from BÍN; otherwise
    'Æðarvarp' would be mis-resolved as the compound 'æðar-varp' (bin_id 0)
    instead of the real noun 'æðarvarp' (bin_id != 0)."""
    db = Bin()
    # 'æðarvarp' is in BÍN; 'Æðarvarp' is merely its capitalization
    assert db.contains("æðarvarp")
    assert not db.contains("Æðarvarp")

    # The case-lookup functions must not compound the capitalized form. They
    # return [] (no whole-word match for the exact casing), leaving it to the
    # caller to retry with the lowercase spelling, rather than emitting a
    # spurious 'æðar-varp' split.
    for case_func in (
        db.lookup_nominative,
        db.lookup_accusative,
        db.lookup_dative,
        db.lookup_genitive,
    ):
        assert case_func("Æðarvarp") == []
        lower = case_func("æðarvarp")
        assert lower  # the lowercase form must resolve, or the test is vacuous
        assert all(e.bin_id != 0 and "-" not in e.bmynd for e in lower)

    # lookup_forms() shares the same guard
    assert db.lookup_forms("Æðarvarp", "hk", "EF") == []
    forms = db.lookup_forms("æðarvarp", "hk", "EF")
    assert forms
    assert all(e.bin_id != 0 and "-" not in e.bmynd for e in forms)

    # A genuine compound that is absent from BÍN in any casing is still resolved
    # by the compounder, as before
    assert not db.contains("síamskattarkjóll")
    compound = db.lookup_nominative("Síamskattarkjóll")
    assert compound
    assert all(e.bin_id == 0 for e in compound)


def test_forms():
    db = Bin()
    l: List[BinEntry]
    l = db.lookup_forms("köttur", "kvk", "nf")
    assert len(l) == 0
    l = db.lookup_forms("köttur", "kzk", "nf")
    assert len(l) == 0
    try:
        l = []
        l = db.lookup_forms("köttur", "kk", "zf")
    except AssertionError:
        pass
    assert len(l) == 0
    l = db.lookup_forms("kötur", "kk", "nf")
    assert len(l) == 0
    l = db.lookup_forms("kettirnir", "kk", "nf")
    assert len(l) == 0
    l = db.lookup_forms("köttur", "kk", "nf")
    om = set(m.bmynd for m in l)
    assert "köttur" in om
    assert "kettir" in om
    assert "kötturinn" in om
    assert "kettirnir" in om
    l = db.lookup_forms("köttur", "kk", "þf")
    om = set(m.bmynd for m in l)
    assert "kött" in om
    assert "ketti" in om
    assert "köttinn" in om
    assert "kettina" in om
    l = db.lookup_forms("köttur", "kk", "þgf")
    om = set(m.bmynd for m in l)
    assert "ketti" in om
    assert "köttum" in om
    assert "kettinum" in om
    assert "köttunum" in om
    l = db.lookup_forms("köttur", "kk", "ef")
    om = set(m.bmynd for m in l)
    assert "kattar" in om
    assert "kattarins" in om
    assert "katta" in om
    assert "kattanna" in om


def test_compound_case_lookups() -> None:
    """lookup_nominative/accusative/dative/genitive and lookup_forms resolve
    compound words that are not present in BÍN as a whole, by enumerating the
    forms of the head and re-prefixing them."""
    db = Bin()

    # lookup_<case>() casts a compound surface form. By default the result
    # inherits number/definiteness from the input (síamskattarkjólnum is
    # dative singular definite -> nominative singular definite only).
    m = db.lookup_nominative("síamskattarkjólnum", cat="kk")
    assert [(e.ord, e.bmynd, e.mark) for e in m] == [
        ("síamskattar-kjóll", "síamskattar-kjóllinn", "NFETgr")
    ]
    # all_forms=True returns the whole paradigm in the requested case
    m = db.lookup_nominative("síamskattarkjólnum", cat="kk", all_forms=True)
    assert {e.bmynd for e in m} == {
        "síamskattar-kjóll",
        "síamskattar-kjóllinn",
        "síamskattar-kjólar",
        "síamskattar-kjólarnir",
    }
    assert all(e.ord == "síamskattar-kjóll" and e.bin_id == 0 for e in m)

    m = db.lookup_dative("síamskattarkjóll", cat="kk", all_forms=True)
    assert {e.bmynd for e in m} == {
        "síamskattar-kjól",
        "síamskattar-kjólnum",
        "síamskattar-kjólum",
        "síamskattar-kjólunum",
    }
    m = db.lookup_genitive("borgarstjórnarminnihlutinn", cat="kk")
    assert [(e.ord, e.bmynd) for e in m] == [
        ("borgarstjórnar-minnihluti", "borgarstjórnar-minnihlutans")
    ]

    # lookup_forms() works on a compound lemma, returning every form in the case
    m = db.lookup_forms("síamskattarkjóll", "kk", "ÞGF")
    assert {e.bmynd for e in m} == {
        "síamskattar-kjól",
        "síamskattar-kjólnum",
        "síamskattar-kjólum",
        "síamskattar-kjólunum",
    }

    # The add_compound_hyphens=False flag carries through to these functions
    nh = Bin(add_compound_hyphens=False)
    m = nh.lookup_nominative("síamskattarkjólnum", cat="kk")
    assert [(e.ord, e.bmynd) for e in m] == [
        ("síamskattarkjóll", "síamskattarkjóllinn")
    ]
    m = nh.lookup_forms("síamskattarkjóll", "kk", "ÞGF")
    assert {e.bmynd for e in m} == {
        "síamskattarkjól",
        "síamskattarkjólnum",
        "síamskattarkjólum",
        "síamskattarkjólunum",
    }
    # A hyphen that is part of the queried word is always kept, even with the
    # flag off
    m = nh.lookup_nominative("fjármála-ráðherranum", cat="kk")
    assert [(e.ord, e.bmynd) for e in m] == [
        ("fjármála-ráðherra", "fjármála-ráðherrann")
    ]

    # Non-compound lookups are unaffected
    m = db.lookup_nominative("hestinum", cat="kk")
    assert [(e.ord, e.bmynd) for e in m] == [("hestur", "hesturinn")]
    # A hyphenated word that occurs in BÍN is resolved directly, not compounded
    m = db.lookup_genitive("Vestur-Þýskalandi")
    assert m and all(e.ord == "Vestur-Þýskaland" and e.bin_id != 0 for e in m)

    # The lemma keyword, for a compound, restricts to the whole-word lemma
    # (matched with or without the inserted hyphens)
    assert db.lookup_nominative(
        "síamskattarkjólnum", cat="kk", lemma="síamskattarkjóll"
    )
    assert db.lookup_nominative(
        "síamskattarkjólnum", cat="kk", lemma="síamskattar-kjóll"
    )
    assert not db.lookup_nominative("síamskattarkjólnum", cat="kk", lemma="kjóll")

    # Compounding is not attempted when: a specific bin_id is requested (a
    # constructed compound has none); compounds are disabled; the word is a
    # misspelling that does not slice; or the word is in BÍN but fails the
    # cat/lemma constraints (so the empty result is intentional).
    assert not db.lookup_nominative("síamskattarkjólnum", cat="kk", bin_id=999999)
    assert not Bin(add_compounds=False).lookup_nominative(
        "síamskattarkjólnum", cat="kk"
    )
    assert not db.lookup_forms("kötur", "kk", "nf")
    assert not db.lookup_forms("kettirnir", "kk", "nf")
    assert not db.lookup_forms("köttur", "kvk", "nf")


def test_variants() -> None:
    b = Bin()

    m = b.lookup_variants("borgarstjórnin", "no", "EF")
    assert (
        len(m) == 4
        and all("EF" in mm.mark for mm in m)
        and m[0].bmynd == "borgarstjórnarinnar"
    )
    m = b.lookup_variants("borgarstjórnin", "kvk", "EF")
    assert (
        len(m) == 4
        and all("EF" in mm.mark for mm in m)
        and m[0].bmynd == "borgarstjórnarinnar"
    )
    m = b.lookup_variants("borgarstjórnin", "hk", "EF")
    assert not m
    m = b.lookup_variants("borgarstjórnin", "no", ("EF", "nogr"))
    assert m[0].bmynd == "borgarstjórnar" and all(
        "EF" in mm.mark and "gr" not in mm.mark for mm in m
    )
    m = b.lookup_variants("borgarstjórnin", "kvk", ("EF", "nogr"))
    assert m[0].bmynd == "borgarstjórnar" and all(
        "EF" in mm.mark and "gr" not in mm.mark for mm in m
    )
    m = b.lookup_variants("borgarstjórnin", "hk", ("EF", "nogr"))
    assert not m
    m = b.lookup_variants("borgarstjórnin", "no", ("EF", "FT"))
    assert m[0].bmynd == "borgarstjórnanna" and all(
        "EF" in mm.mark and "FT" in mm.mark for mm in m
    )
    m = b.lookup_variants("borgarstjórnin", "kvk", ("EF", "FT"))
    assert m[0].bmynd == "borgarstjórnanna" and all(
        "EF" in mm.mark and "FT" in mm.mark for mm in m
    )
    m = b.lookup_variants("borgarstjórnin", "kk", ("EF", "FT"))
    assert not m
    m = b.lookup_variants("borgarstjórn", "no", ("EF", "gr"))
    assert m[0].bmynd == "borgarstjórnarinnar" and all(
        "EF" in mm.mark and "gr" in mm.mark for mm in m
    )
    m = b.lookup_variants("borgarstjórn", "kvk", ("EF", "gr"))
    assert m[0].bmynd == "borgarstjórnarinnar" and all(
        "EF" in mm.mark and "gr" in mm.mark for mm in m
    )
    m = b.lookup_variants("borgarstjórn", "kk", ("EF", "gr"))
    assert not m
    m = b.lookup_variants("borgarstjórn", "no", ("EF", "FT", "gr"))
    assert all(mm.bmynd == "borgarstjórnanna" for mm in m)
    m = b.lookup_variants("borgarstjórn", "kvk", ("EF", "FT", "gr"))
    assert all(mm.bmynd == "borgarstjórnanna" for mm in m)
    m = b.lookup_variants("borgarstjórn", "kk", ("EF", "FT", "gr"))
    assert not m
    m = b.lookup_variants("borgarstjórn", "no", ("EF", "FT", "nogr"))
    assert all(mm.bmynd == "borgarstjórna" for mm in m)
    m = b.lookup_variants("borgarstjórn", "kvk", ("EF", "FT", "nogr"))
    assert all(mm.bmynd == "borgarstjórna" for mm in m)
    m = b.lookup_variants("borgarstjórn", "kk", ("EF", "FT", "nogr"))
    assert not m

    m = b.lookup_variants("fór", "so", ("VH", "ÞT"), lemma="fara")
    assert m[0].bmynd == "færi" and all("VH" in mm.mark and "ÞT" in mm.mark for mm in m)
    m = b.lookup_variants("fór", "so", ("VH", "NT"), lemma="fara")
    assert m[0].bmynd == "fari" and all("VH" in mm.mark and "NT" in mm.mark for mm in m)
    m = b.lookup_variants(
        "fór",
        "so",
        ("VH", "FT", "NT", "1P"),
        lemma="fara",
        inflection_filter=lambda b: "OP" not in b,
    )
    assert m[0].bmynd == "förum" and all(
        all(x in mm.mark for x in ("VH", "FT", "NT", "1P")) and "OP" not in mm.mark
        for mm in m
    )
    m = b.lookup_variants(
        "fór",
        "so",
        ("VH", "FT", "ÞT", "1P"),
        lemma="fara",
        inflection_filter=lambda b: "OP" not in b,
    )
    assert m[0].bmynd == "færum" and all(
        all(x in mm.mark for x in ("VH", "FT", "ÞT", "1P")) and "OP" not in mm.mark
        for mm in m
    )
    m = b.lookup_variants(
        "fór",
        "so",
        ("vh", "ft", "þt", "p1"),
        lemma="fara",
        inflection_filter=lambda b: "OP" not in b,
    )
    assert m[0].bmynd == "færum" and all(
        all(x in mm.mark for x in ("VH", "FT", "ÞT", "1P")) and "OP" not in mm.mark
        for mm in m
    )
    m = b.lookup_variants("fór", "so", ("NT",), lemma="fara")
    assert m[0].bmynd == "fer" and all("NT" in mm.mark for mm in m)
    m = b.lookup_variants("fór", "so", ("MM",), lemma="fara")
    assert m[0].bmynd == "fórst" and all("MM" in mm.mark for mm in m)
    m = b.lookup_variants("fór", "so", ("MM", "NT"), lemma="fara")
    assert m[0].bmynd == "ferst" and all(
        all(x in mm.mark for x in ("MM", "NT")) for mm in m
    )
    m = b.lookup_variants(
        "fór",
        "so",
        ("MM", "NT", "2P", "FT"),
        lemma="fara",
        inflection_filter=lambda b: "OP" not in b,
    )
    assert m[0].bmynd == "farist" and all(
        all(x in mm.mark for x in ("MM", "NT", "2P", "FT")) and "OP" not in mm.mark
        for mm in m
    )
    m = b.lookup_variants(
        "fór",
        "so",
        ("MM", "NT", "p2", "FT"),
        lemma="fara",
        inflection_filter=lambda b: "OP" not in b,
    )
    assert m[0].bmynd == "farist" and all(
        all(x in mm.mark for x in ("MM", "NT", "2P", "FT")) and "OP" not in mm.mark
        for mm in m
    )
    m = b.lookup_variants("skrifar", "so", ("ÞT", "1P"))
    assert m[0].bmynd == "skrifaði" and all(
        all(x in mm.mark for x in ("ÞT", "1P")) for mm in m
    )

    m = b.lookup_variants("skrifar", "so", ("ÞT", "2P"))
    assert m[0].bmynd == "skrifaðir" and all(
        all(x in mm.mark for x in ("ÞT", "2P")) for mm in m
    )
    m = b.lookup_variants("skrifuðu", "so", ("FH", "ET", "NT"))
    assert m[0].bmynd == "skrifar" and all(
        all(x in mm.mark for x in ("FH", "ET", "NT")) for mm in m
    )
    m = b.lookup_variants("skrifuðu", "so", "LHNT")
    assert m[0].bmynd == "skrifandi" and m[0].mark == "LHNT" and len(m) == 1

    m = b.lookup_variants("fallegur", "lo", "MST")
    assert m[0].bmynd == "fallegri" and all("MST" in mm.mark for mm in m)
    m = b.lookup_variants("fallegur", "lo", ("MST", "HK"))
    assert m[0].bmynd == "fallegra" and all(
        all(x in mm.mark for x in ("MST", "HK")) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", ("MST", "KVK"))
    assert m[0].bmynd == "fallegri" and all(
        all(x in mm.mark for x in ("MST", "KVK")) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", "EVB")
    assert m[0].bmynd == "fallegasti" and all(
        all(x in mm.mark for x in ("EVB",)) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", "ESB")
    assert m[0].bmynd == "fallegastur" and all(
        all(x in mm.mark for x in ("ESB",)) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", ("EVB", "KVK"))
    assert m[0].bmynd == "fallegasta" and all(
        all(x in mm.mark for x in ("EVB", "KVK")) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", ("ESB", "KVK"))
    assert m[0].bmynd == "fallegust" and all(
        all(x in mm.mark for x in ("ESB", "KVK")) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", ("EVB", "HK"))
    assert m[0].bmynd == "fallegasta" and all(
        all(x in mm.mark for x in ("EVB", "HK")) for mm in m
    )
    m = b.lookup_variants("fallegur", "lo", ("ESB", "HK"))
    assert m[0].bmynd == "fallegast" and all(
        all(x in mm.mark for x in ("ESB", "HK")) for mm in m
    )

    m = b.lookup_variants("höfuðborgarstjórnarmeirihluti", "kk", ("ÞF", "FT", "gr"))
    assert len(m) == 1
    assert m[0].bmynd == "höfuð-borgarstjórnar-meirihlutana"

    m = b.lookup_variants("höndinni", "kvk", ("NF", "nogr"))
    assert len(m) == 2
    assert m[0].bmynd == "hönd" and m[1].bmynd == "hendur"

    m = b.lookup_variants("hendinni", "kvk", ("NF", "nogr"))
    assert len(m) == 2
    assert m[0].bmynd == "hönd" and m[1].bmynd == "hendur"

    m = b.lookup_variants("langifrjádagur", "kk", ("NF", "FT"))
    assert len(m) == 2
    assert m[0].bmynd == "löngufrjádagar" and m[1].bmynd == "löngufrjádagarnir"

    m = b.lookup_variants("langifrjádagur", "kk", ("EF", "FT", "gr"))
    assert len(m) == 1
    assert m[0].bmynd == "löngufrjádaganna"

    # Test lower case variant specifications (should also work)
    m = b.lookup_variants("langifrjádagur", "kk", ("nf", "ft"))
    assert len(m) == 2
    assert m[0].bmynd == "löngufrjádagar" and m[1].bmynd == "löngufrjádagarnir"

    m = b.lookup_variants("langifrjádagur", "kk", ("ef", "ft", "gr"))
    assert len(m) == 1
    assert m[0].bmynd == "löngufrjádaganna"

    m = b.lookup_variants("langifrjádagurinn", "kk", ("ef", "ft", "nogr"))
    assert len(m) == 1
    assert m[0].bmynd == "löngufrjádaga"

    m = b.lookup_variants("sjóntækjafræðinga", "no", ("ef", "gr"))
    assert len(m) == 2
    assert m[0].bmynd == "sjóntækjafræðinganna" and m[1].bmynd == "sjóntækjafræðingsins"

    m = b.lookup_variants("margborga", "so", ("expl", "et", "nt"))
    assert len(m) == 2
    assert m[0].bmynd == "margborgar" and m[1].bmynd == "margborgi"

    m = b.lookup_variants("margborga", "so", ("expl", "et", "þt"))
    assert len(m) == 2
    assert m[0].bmynd == "margborgaði" and m[1].bmynd == "margborgaði"

    m = b.lookup_variants("margborga", "so", ("expl", "et", "þt", "vh"))
    assert len(m) == 1
    assert m[0].bmynd == "margborgaði"

    m = b.lookup_variants("margborga", "so", ("expl", "et", "nt", "vh"))
    assert len(m) == 1
    assert m[0].bmynd == "margborgi"

    m = b.lookup_variants("margborgi", "so", ("expl", "þt", "gm"))
    assert len(m) == 2
    assert m[0].bmynd == "margborgaði" and m[1].bmynd == "margborgaði"

    m = b.lookup_variants("smíða", "so", ("expl", "et", "nt"))
    assert len(m) == 0

    m = b.lookup_variants("smíðar", "so", ("expl", "et", "nt"))
    assert len(m) == 0

    # Make sure ignored variants are ignored
    m = b.lookup_variants("lenda", "so", ("0gmetp3",))
    assert all("GM" in mm.mark and "3P-ET" in mm.mark for mm in m) and len(m) > 0

    m = b.lookup_variants("lenda", "so", ("012subjnone",))
    assert len(m) > 0

    # Safety check for [123]p == p[123] conversion
    assert (
        b.lookup_variants("lenda", "so", ("gmetp3",))
        == b.lookup_variants("lenda", "so", ("gmet3p",))
        == b.lookup_variants("lenda", "so", ("gm3pet",))
        == b.lookup_variants("lenda", "so", ("gmp3et",))
        == b.lookup_variants("lenda", "so", ("3pgmet",))
        == b.lookup_variants("lenda", "so", ("p3gmet",))
        == b.lookup_variants("lenda", "so", ("3p", "gm", "et"))
        == b.lookup_variants("lenda", "so", ("p3", "gm", "et"))
    )
    assert (
        b.lookup_variants("lenda", "so", "op")
        == b.lookup_variants("lenda", "so", "op0")
        == b.lookup_variants("lenda", "so", "op1")
        == b.lookup_variants("lenda", "so", "op2")
        == b.lookup_variants("lenda", "so", "op3")
    )


def test_variants_of_words_in_bin() -> None:
    """A word that is in BÍN is not resolved as a compound: a form that its
    entry lacks does not come from the last part of the word"""
    for b in (Bin(), GreynirBin()):
        # 'hundslappadrífa' is in BÍN in the singular only. The compounder
        # resolves the unknown word form 'hundslappadrífur', but that does
        # not give the BÍN entry a plural.
        assert b.lookup_id(145887)
        assert all("ET" in k.mark for k in b.lookup_id(145887))
        for case in ("NF", "ÞF", "ÞGF", "EF"):
            assert b.lookup_variants("hundslappadrífa", "kvk", (case, "FT")) == []
            assert b.lookup_variants("hundslappadrífu", "no", (case, "FT")) == []
        m = b.lookup_variants("hundslappadrífa", "kvk", ("ÞGF", "ET"))
        assert [(k.bin_id, k.bmynd) for k in m] == [
            (145887, "hundslappadrífu"),
            (145887, "hundslappadrífunni"),
        ]
        # Capitalized, as at the start of a sentence
        assert b.lookup_variants("Hundslappadrífa", "kvk", ("NF", "FT")) == []
        # No verb forms from the verb 'drífa', the last part of the compound
        assert b.lookup_variants("hundslappadrífa", "so", ("GM", "NH")) == []
        # 'staðamál' is in BÍN in the plural only
        assert b.lookup_variants("staðamál", "hk", ("NF", "ET")) == []
        assert b.lookup_variants("staðamál", "hk", ("ÞGF", "FT"))
        # A word form that is not in BÍN still gets the forms of the compound
        m = b.lookup_variants("hundslappadrífur", "kvk", ("ÞGF", "FT", "nogr"))
        assert [(k.bin_id, k.bmynd) for k in m] == [(0, "hundslappa-drífum")]
        # 'tölvutengdur' is in BÍN in the positive degree only
        assert b.lookup_variants("tölvutengdur", "lo", ("FSB", "KVK", "NFET"))
        assert b.lookup_variants("tölvutengdur", "lo", ("MST", "KK", "NFET")) == []
    # 'vélarmur' is in the Greynir vocabulary, which plain Bin does not see
    m = Bin().lookup_variants("vélarmur", "kk", ("ÞGF", "FT", "nogr"))
    assert [(k.bin_id, k.bmynd) for k in m] == [(0, "vél-örmum")]


def test_variants_legur_and_negation() -> None:
    """The '-legur' template and the negation of adjectives give the
    requested variants, in the requested category, also for a word that is
    in BÍN without the requested form"""

    def variants(b: Bin, *args: Any, **kwargs: Any) -> List[Tuple[str, int, str, str]]:
        return [
            (k.ord, k.bin_id, k.bmynd, k.mark)
            for k in b.lookup_variants(*args, **kwargs)
        ]

    for b in (Bin(), GreynirBin()):
        # An adjective that is not in BÍN: the forms come from the template
        assert "sólarolíulegur" not in b
        assert variants(b, "sólarolíulegur", "lo", ("EVB", "HK", "NF", "FT")) == [
            ("sólarolíulegur", 0, "sólarolíulegustu", "EVB-HK-NFFT")
        ]
        assert variants(b, "Sólarolíulegt", "lo", ("MST", "KK", "NFET")) == [
            ("sólarolíulegur", 0, "sólarolíulegri", "MST-KK-NFET")
        ]
        m = variants(b, "sólarolíulegt", "lo", "MST")
        assert len(m) == 24 and all(k[3].startswith("MST-") for k in m)
        # The variants closest to the inflection of the word come first
        assert m[0] == ("sólarolíulegur", 0, "sólarolíulegra", "MST-HK-NFET")
        not_masculine: Callable[[str], bool] = lambda mark: "KK" not in mark
        m = variants(b, "sólarolíulegt", "lo", "ESB", inflection_filter=not_masculine)
        assert len(m) == 16 and all("-KK-" not in k[3] for k in m)
        assert variants(b, "sólarolíulegur", "lo", "MST", lemma="sólarolíulegur")
        assert variants(b, "sólarolíulegur", "lo", "MST", lemma="sólarolía") == []
        # Only in the requested category
        assert variants(b, "sólarolíulegur", "so", ("GM", "NH")) == []
        assert variants(b, "sólarolíulegur", "no", "NF") == []
        # A word in '-lega' is an adjective form or an adverb without degrees
        assert variants(b, "sólarolíulega", "lo", ("FSB", "KK", "NFET")) == [
            ("sólarolíulegur", 0, "sólarolíulegur", "FSB-KK-NFET")
        ]
        assert variants(b, "sólarolíulega", "ao", "EST") == []
        # 'stofnanlegur' is in BÍN in the positive degree only: the positive
        # forms come from its entry, the other degrees from the template
        assert "stofnanlegur" in b
        assert all(k.mark[0] == "F" for k in b.lookup_id(510523))
        assert variants(b, "stofnanlegur", "lo", ("FSB", "KVK", "NFET")) == [
            ("stofnanlegur", 510523, "stofnanleg", "FSB-KVK-NFET")
        ]
        assert variants(b, "stofnanlegur", "lo", ("MST", "KK", "NFET")) == [
            ("stofnanlegur", 0, "stofnanlegri", "MST-KK-NFET")
        ]
        assert variants(b, "stofnanlegur", "lo", ("ESB", "KVK", "NFET")) == [
            ("stofnanlegur", 0, "stofnanlegust", "ESB-KVK-NFET")
        ]
        # The template entries have no bin_id
        assert variants(b, "stofnanlegur", "lo", "MST", bin_id=510523) == []
        assert variants(b, "stofnanlegur", "so", ("GM", "NH")) == []
        # 'efnislega' is in BÍN as an adverb without degrees, and as a form
        # of the adjective 'efnislegur'
        assert variants(b, "efnislega", "ao", "EST") == []
        assert variants(b, "efnislega", "lo", ("MST", "KK", "NFET")) == [
            ("efnislegur", 390327, "efnislegri", "MST-KK-NFET")
        ]
        # 'óræktaður' is in BÍN in the positive degree only: the other
        # degrees come from 'ræktaður' (391699), but the generated entries
        # do not take its bin_id
        assert "óræktaður" in b
        negated = [("óræktaður", 0, "óræktaðri", "MST-KK-NFET")]
        assert variants(b, "óræktaður", "lo", ("MST", "KK", "NFET")) == negated
        assert variants(b, "óræktaður", "kk", ("NF", "FT")) == []
        # The lemma and bin_id filters apply to the negated adjective
        for bin_id in (179641, 391699):
            assert b.lookup_variants(
                "óræktaður", "lo", ("MST", "KK", "NFET"), bin_id=bin_id
            ) == []
        for lemma, expected in (("óræktaður", negated), ("ræktaður", [])):
            m = b.lookup_variants(
                "óræktaður", "lo", ("MST", "KK", "NFET"), lemma=lemma
            )
            assert [(k.ord, k.bin_id, k.bmynd, k.mark) for k in m] == expected
        # A word form in BÍN keeps its bin_id, here in the positive degree
        assert variants(b, "óræktaður", "lo", ("FSB", "KVK", "ÞGFET")) == [
            ("óræktaður", 179641, "óræktaðri", "FSB-KVK-ÞGFET")
        ]
    b = Bin(add_legur=False)
    assert b.lookup_variants("stofnanlegur", "lo", ("MST", "KK", "NFET")) == []
    assert b.lookup_variants("sólarolíulegur", "lo", "MST") == []
    b = Bin(add_negation=False)
    assert b.lookup_variants("óræktaður", "lo", ("MST", "KK", "NFET")) == []


def test_negation_has_no_bin_id() -> None:
    """An adjective that the negation rule generates is not in BÍN, so its
    entries have a bin_id of zero, not the bin_id of the adjective that it
    negates"""
    for b in (Bin(), GreynirBin()):
        # 'aggressífur' (496713) is in BÍN, and it is not a compound suffix,
        # so the compounder does not resolve 'óaggressífur'
        assert "aggressífur" in b
        assert "óaggressífum" not in b
        w, m = b.lookup("óaggressífum")
        assert w == "óaggressífum"
        assert len(m) == 4
        assert all(
            (e.ord, e.bin_id, e.ofl, e.bmynd) == ("óaggressífur", 0, "lo", w)
            for e in m
        )
        _, k = b.lookup_ksnid("óaggressífum")
        assert [e.mark for e in k] == [e.mark for e in m]
        # The other fields are those of the negated adjective
        assert all(e.bin_id == 0 and e.malfraedi == "STAFS" for e in k)
        k = b.lookup_variants("óaggressífum", "lo", ("MST", "KK", "NFET"))
        assert [(e.ord, e.bin_id, e.bmynd) for e in k] == [
            ("óaggressífur", 0, "óaggressífari")
        ]
    # Without the compounder, the rule also gives the words that are
    # otherwise resolved as compounds ('ó-fíkinn')
    b = Bin(add_compounds=False)
    _, m = b.lookup("ófíkinn")
    assert {(e.ord, e.bin_id, e.ofl) for e in m} == {("ófíkinn", 0, "lo")}
    assert Bin(add_negation=False).lookup("óaggressífum")[1] == []


def test_adverb_degree_variants() -> None:
    """Adverbs carry the degree marks FST, MST and EST"""
    b = Bin()

    m = b.lookup_variants("vel", "ao", ())
    assert m[0].bmynd == "vel" and m[0].mark == "FST"
    assert {"vel", "betur", "best"} <= {mm.bmynd for mm in m}

    m = b.lookup_variants("vel", "ao", "MST")
    assert m[0].bmynd == "betur" and all(mm.mark == "MST" for mm in m)
    m = b.lookup_variants("vel", "ao", "EST")
    assert m[0].bmynd == "best" and all(mm.mark == "EST" for mm in m)
    m = b.lookup_variants("best", "ao", "FST")
    assert m[0].bmynd == "vel" and all(mm.mark == "FST" for mm in m)
    m = b.lookup_variants("oft", "ao", ("est",))
    assert m[0].bmynd == "oftast" and all(mm.mark == "EST" for mm in m)


def test_all_marks_parse() -> None:
    """Every mark string in the data parses into known features"""
    bc = BinCompressed()
    # The meaning count precedes the first meaning string (see tools/binpack.py)
    (first,) = UINT32.unpack_from(bc._meanings, 0)
    num_meanings = bc._UINT(first - 4)
    assert 0 < num_meanings <= MEANING_MAX
    unknown: List[Tuple[str, str]] = []
    for ix in range(num_meanings):
        ofl, mark = bc.meaning(ix)
        try:
            mark_to_set(mark)
        except ValueError:
            unknown.append((ofl, mark))
    assert unknown == []


def test_sorting() -> None:
    b = Bin()
    _, r = b.lookup_ksnid("arfa")
    assert r[0].ofl == "kk"
    assert r[-1].ofl == "kvk"


def test_id() -> None:
    b = Bin()

    k = b.lookup_id(495410)
    assert len(k) == 1
    assert k[0].bin_id == 495410
    assert k[0].ofl == "uh"
    assert k[0].ord == "sko"

    k = b.lookup_id(495754)
    assert len(k) == 1
    assert k[0].bin_id == 495754
    assert k[0].ofl == "ao"
    assert k[0].ord == "sko"

    k = b.lookup_id(416784)  # 'köttur'
    assert len(k) == 17
    assert all(item.bin_id == 416784 for item in k)
    assert all(item.ord == "köttur" for item in k)
    assert all(item.ofl == "kk" for item in k)

    assert b.lookup_id(-100) == []  # No such bin_id
    assert b.lookup_id(77) == []  # No such bin_id
    assert b.lookup_id(1000000) == []  # No such bin_id


def test_non_latin1_words() -> None:
    """Test that words with non-Latin-1 characters don't crash the DAWG lookup."""
    from islenska.dawgdictionary import Wordbase

    # Polish words with characters outside Latin-1
    polish_words = [
        "ogłosiły",      # ł (U+0142) not in Latin-1
        "będzie",        # ę (U+0119) not in Latin-1
        "zajmowała",     # ł (U+0142) not in Latin-1
    ]

    # These should not raise UnicodeEncodeError - they should
    # gracefully return empty results since they're not Icelandic words
    for word in polish_words:
        result = Wordbase.slice_compound_word(word)
        assert result == [], f"Expected empty list for non-Icelandic word '{word}'"

    # Test __contains__ as well
    dawg = Wordbase.dawg()
    for word in polish_words:
        assert word not in dawg, f"Non-Icelandic word '{word}' should not be in DAWG"


def test_ksnid() -> None:
    b = Bin()

    k, m = b.lookup_ksnid("Vísindavefsins")
    assert k == "Vísindavefsins"
    assert len(m) == 1
    m0 = m[0]
    assert m0.ord == "Vísindavefur"
    assert m0.bmynd == "Vísindavefsins"
    assert m0.ofl == "kk"
    assert m0.bin_id == 487719
    assert m0.einkunn == 1
    assert m0.malsnid == ""
    assert m0.malfraedi == ""
    assert m0.millivisun == 0
    assert m0.birting == "K"
    assert m0.mark == "EFETgr2"
    assert m0.beinkunn == 2
    assert m0.bmalsnid == ""
    assert m0.bgildi == ""
    assert m0.aukafletta == "Vísindavefurinn"

    k, m = b.lookup_ksnid("nokkursstaðar")
    assert k == "nokkursstaðar"
    assert len(m) == 1
    m0 = m[0]
    assert m0.ord == "nokkursstaðar"
    assert m0.bmynd == "nokkursstaðar"
    assert m0.ofl == "ao"
    assert m0.bin_id == 506765
    assert m0.einkunn == 4
    assert m0.malsnid == ""
    assert m0.malfraedi == "STAFS"
    assert m0.millivisun == 506766
    assert m0.birting == "V"
    assert m0.mark == "OBEYGJANLEGT"
    assert m0.beinkunn == 1
    assert m0.bmalsnid == ""
    assert m0.bgildi == ""
    assert m0.aukafletta == ""


def test_readme_examples() -> None:
    """Pin each runnable example from README.md to the actual behaviour, so
    documentation drift is caught here rather than by a confused reader.
    Sections below mirror the order of the README headings."""
    b = Bin()

    # ## `lookup()` function — b.lookup("mæla") returns 9 entries
    w, m = b.lookup("mæla")
    assert w == "mæla"
    assert len(m) == 9
    # README highlights five distinct lemmas / two senses of the verb 'mæla'
    lemmas = {(e.ord, e.ofl) for e in m}
    assert ("mæla", "kvk") in lemmas
    assert ("mæla", "so") in lemmas
    assert ("mæli", "hk") in lemmas
    assert ("mælir", "kk") in lemmas
    so_ids = {e.bin_id for e in m if e.ofl == "so"}
    assert so_ids == {469210, 469211}

    # b.lookup("síamskattarkjólanna") — compound, bin_id=0, mark=EFFTgr
    w, m = b.lookup("síamskattarkjólanna")
    assert w == "síamskattarkjólanna"
    assert len(m) == 1
    assert m[0].ord == "síamskattar-kjóll"
    assert m[0].ofl == "kk"
    assert m[0].bin_id == 0
    assert m[0].bmynd == "síamskattar-kjólanna"
    assert m[0].mark == "EFFTgr"

    # b.lookup("Geysir", at_sentence_start=True) — surfaces lowercase 'geysir'
    _, m = b.lookup("Geysir", at_sentence_start=True)
    bmynds = {(e.ord, e.mark) for e in m}
    assert ("geysa", "GM-FH-NT-2P-ET") in bmynds
    assert ("Geysir", "NFET") in bmynds
    # default is at_sentence_start=False — only the uppercase entry
    _, m = b.lookup("Geysir", at_sentence_start=False)
    assert len(m) == 1
    assert m[0].ord == "Geysir"

    # b.lookup("Heftaranum", at_sentence_start=True) — fallback to lower case
    w, m = b.lookup("Heftaranum", at_sentence_start=True)
    assert w == "heftaranum"
    assert any(e.ord == "heftari" and e.mark == "ÞGFETgr" for e in m)

    # b.lookup("þýzk") — z->s substitution
    w, m = b.lookup("þýzk")
    assert w == "þýsk"
    assert all(e.ord == "þýskur" for e in m)

    # ## `lookup_ksnid()` function — Ksnid for "allskonar" carries
    # malfraedi='STAFS', einkunn=4, millivisun=496369
    w, m = b.lookup_ksnid("allskonar")
    assert w == "allskonar"
    target = next(
        (
            k for k in m
            if k.malfraedi == "STAFS" and k.einkunn == 4 and k.millivisun == 496369
        ),
        None,
    )
    assert target is not None
    assert target.ord == "allskonar"
    assert target.ofl == "lo"

    # ## `lookup_id()` function — bin_id 495410 -> 'sko' (uh)
    ks = b.lookup_id(495410)
    assert len(ks) == 1
    assert ks[0].ord == "sko"
    assert ks[0].ofl == "uh"
    assert ks[0].mark == "OBEYGJANLEGT"

    # ## `lookup_cats()` function — "laga" -> {'so', 'hk', 'kk'}
    assert b.lookup_cats("laga") == {"so", "hk", "kk"}

    # ## `lookup_lemmas_and_cats()` function — "laga" -> 5 (lemma, ofl) tuples
    assert b.lookup_lemmas_and_cats("laga") == {
        ("lagi", "kk"), ("lögur", "kk"),
        ("laga", "so"),
        ("lag", "hk"), ("lög", "hk"),
    }

    # ## `lookup_variants()` function — every README example
    m = b.lookup_variants("Laugavegur", "kk", "ÞGF")
    assert any(k.bmynd == "Laugavegi" for k in m)

    m = b.lookup_variants("heftaranum", "kk", "NF")
    assert m and m[0].bmynd == "heftarinn"
    m = b.lookup_variants("heftaranum", "kk", ("NF", "FT"))
    assert m and m[0].bmynd == "heftararnir"
    m = b.lookup_variants("heftaranum", "kk", ("NF", "FT", "nogr"))
    assert m and m[0].bmynd == "heftarar"

    m = b.lookup_variants("mæli", "no", "NF")
    bmynds = {(k.bmynd, k.mark, k.ord) for k in m}
    assert ("mæli", "NFET", "mæli") in bmynds
    assert ("mæli", "NFFT", "mæli") in bmynds
    assert ("mælir", "NFET", "mælir") in bmynds

    m = b.lookup_variants("hraðlæsi", "so", ("FH", "NT"))
    marks = {k.mark for k in m}
    assert "GM-FH-NT-1P-ET" in marks
    assert "GM-FH-NT-3P-ET" in marks

    assert b.lookup_variants("frábær", "lo", ("EVB", "KVK"))[0].bmynd == "frábærasta"
    assert (
        b.lookup_variants("frábær", "lo", ("ESB", "KVK", "NF", "ET"))[0].bmynd
        == "frábærust"
    )
    assert b.lookup_variants("frábær", "lo", ("MST", "KVK"))[0].bmynd == "frábærari"

    # The README also shows the efsta_stig() helper function
    def efsta_stig(lo: str, kyn: str, veik_beyging: bool = True) -> str:
        vlist = b.lookup_variants(
            lo, "lo", (kyn, "EVB" if veik_beyging else "ESB")
        )
        return vlist[0].bmynd if vlist else ""
    assert efsta_stig("nýr", "kvk") == "nýjasta"
    assert efsta_stig("sniðugur", "hk") == "sniðugasta"
    # A word in BÍN is not resolved as a compound; '-legur' and negation apply
    assert b.lookup_variants("hundslappadrífa", "kvk", ("NF", "FT")) == []
    m = b.lookup_variants("hundslappadrífur", "kvk", ("ÞGF", "FT"))
    assert [k.bmynd for k in m] == ["hundslappa-drífum", "hundslappa-drífunum"]
    m = b.lookup_variants("stofnanlegur", "lo", ("MST", "KK", "NFET"))
    assert [(k.bmynd, k.bin_id) for k in m] == [("stofnanlegri", 0)]
    m = b.lookup_variants("óræktaður", "lo", ("MST", "KK", "NFET"))
    assert [(k.bmynd, k.bin_id) for k in m] == [("óræktaðri", 0)]

    # ## `lookup_lemmas()` function — three cases from the README
    final_w, m = b.lookup_lemmas("þyrla")
    assert final_w == "þyrla"
    assert {(e.ord, e.ofl) for e in m} == {("þyrla", "kvk"), ("þyrla", "so")}
    final_w, m = b.lookup_lemmas("þyrlast")
    assert final_w == "þyrlast"
    assert {(e.ord, e.ofl, e.mark) for e in m} == {("þyrla", "so", "MM-NH")}
    final_w, m = b.lookup_lemmas("þyrlan")
    assert final_w == "þyrlan"
    assert m == []

    # ## `lookup_forms()` function — all dative forms of 'hestur' (kk)
    forms = b.lookup_forms("hestur", "kk", "ÞGF")
    assert {(f.bmynd, f.mark) for f in forms} == {
        ("hesti", "ÞGFET"),
        ("hestinum", "ÞGFETgr"),
        ("hestum", "ÞGFFT"),
        ("hestunum", "ÞGFFTgr"),
    }

    # ## `lookup_nominative()` etc. — default keeps input number+definiteness;
    # all_forms=True returns the full quartet
    forms = b.lookup_nominative("hestinum", cat="kk")
    assert {(f.bmynd, f.mark) for f in forms} == {("hesturinn", "NFETgr")}
    forms = b.lookup_nominative("hestinum", cat="kk", all_forms=True)
    assert {(f.bmynd, f.mark) for f in forms} == {
        ("hestur", "NFET"),
        ("hesturinn", "NFETgr"),
        ("hestar", "NFFT"),
        ("hestarnir", "NFFTgr"),
    }

    # ## `cast_to_*()` functions
    assert b.cast_to_accusative("maðurinn") == "manninn"
    assert b.cast_to_dative("maðurinn") == "manninum"
    assert b.cast_to_genitive("maðurinn") == "mannsins"
    assert b.cast_to_accusative("mennirnir") == "mennina"

    # ## `get_compound()` function
    w, m = b.get_compound("borgarstjórnarminnihlutinn")
    assert w == "borgarstjórnarminnihlutinn"
    assert len(m) == 1
    assert m[0].ord == "borgarstjórnar-minnihluti"
    assert m[0].ofl == "kk"
    assert m[0].bin_id == 0
    assert m[0].bmynd == "borgarstjórnar-minnihlutinn"
    assert m[0].mark == "NFETgr"

    # ## `soft_hyphenate()` function
    assert b.soft_hyphenate("skólabókasafn") == "skóla\xadbóka\xadsafn"
    assert b.soft_hyphenate("EFNAHAGSRÁÐHERRA") == "EFNA\xadHAGS\xadRÁÐ\xadHERRA"
    assert b.soft_hyphenate("ásamt") == "ásamt"

    # ## `contains()` function and the `in` operator
    assert b.contains("hestur") is True
    assert "hestur" in b
    assert "xyzzy" not in b

    # ## The `Orð` class
    o = Orð("hestinum")
    assert o.word == "hestinum"
    assert o.key == "hestinum"
    assert o.ord == "hestur"
    assert o.ofl == "kk"
    assert o.bmynd == "hestinum"
    assert o.mark == "ÞGFETgr"
    assert o.bin_id == 6179
    # __format__: arbitrary variant via Python format spec
    o = Orð("maður")
    assert f"{o:ÞGF-FT-gr}" == "mönnunum"
    o = Orð("frábær", category="lo")
    assert f"{o:EVB-KVK}" == "frábærasta"


def test_soft_hyphenate() -> None:
    """Soft-hyphen insertion at compound-component boundaries."""
    from islenska.dawgdictionary import Wordbase, SOFT_HYPHEN as SH

    b = Bin()

    # The default ("natural") mode: preferred split with the head recursively
    # decomposed. Bin.soft_hyphenate additionally unpacks possessive (genitive)
    # modifiers (efnahags -> efna|hags, rauðvíns -> rauð|víns)
    assert b.soft_hyphenate("skólabókasafn") == SH.join(["skóla", "bóka", "safn"])
    assert b.soft_hyphenate("efnahagsráðherra") == SH.join(
        ["efna", "hags", "ráð", "herra"]
    )
    assert b.soft_hyphenate("rauðvínsglas") == SH.join(["rauð", "víns", "glas"])

    # Mode selection: "primary" stops at the single best split, "natural"
    # descends into the head
    assert (
        Wordbase.insert_soft_hyphens("skólabókasafn", mode="primary")
        == SH.join(["skóla", "bókasafn"])
    )
    assert (
        Wordbase.insert_soft_hyphens("skólabókasafn", mode="natural")
        == SH.join(["skóla", "bóka", "safn"])
    )
    assert (
        Wordbase.insert_soft_hyphens("efnahagsráðherra", mode="primary")
        == SH.join(["efnahags", "ráðherra"])
    )

    # Possessive (genitive) modifiers ARE unpacked: morgunverðar (gen of
    # morgunverður) -> morgun|verðar, fixing the earlier head-only blind spot
    assert b.soft_hyphenate("morgunverðarhlaðborð") == SH.join(
        ["morgun", "verðar", "hlað", "borð"]
    )
    # ríkis/byggingar are possessive too, but recursing them stays clean:
    # ríkis is atomic, and byggingar no longer splits at all since the bad
    # suffix 'ingar' was pruned from the suffix list (so no bygg|ingar) — and
    # the garbage `…|arf|lokkur` the raw DAWG offers never survives either
    assert b.soft_hyphenate("ríkisstjórnarflokkur") == SH.join(
        ["ríkis", "stjórnar", "flokkur"]
    )
    assert b.soft_hyphenate("byggingarkostnaður") == SH.join(
        ["byggingar", "kostnaður"]
    )

    # Casing: lower, Capitalized and ALL-UPPERCASE all hyphenate, and the
    # original casing is preserved verbatim in the output
    assert b.soft_hyphenate("SKÓLABÓKASAFN") == SH.join(["SKÓLA", "BÓKA", "SAFN"])
    assert b.soft_hyphenate("Skólabókasafn") == SH.join(["Skóla", "bóka", "safn"])
    assert b.soft_hyphenate("EFNAHAGSRÁÐHERRA") == SH.join(
        ["EFNA", "HAGS", "RÁÐ", "HERRA"]
    )
    assert b.soft_hyphenate("Vesturbæjarskóli") == SH.join(
        ["Vestur", "bæjar", "skóli"]
    )
    assert b.soft_hyphenate("VESTURBÆJARSKÓLI") == SH.join(
        ["VESTUR", "BÆJAR", "SKÓLI"]
    )
    # Proper nouns are stored capitalized in the DAWG, so an all-uppercase
    # form is split via the capitalized-form fallback
    assert b.soft_hyphenate("Hallgrímskirkja") == SH.join(["Hallgríms", "kirkja"])
    assert b.soft_hyphenate("HALLGRÍMSKIRKJA") == SH.join(["HALLGRÍMS", "KIRKJA"])

    # Closed-class function words are left untouched by the Bin guard, even
    # though the bare DAWG would happily split them. `gagnvart` is a pure
    # preposition (cats == {"fs"}) long enough to clear the min_word filter,
    # so the guard — not the length check — is what suppresses the split.
    assert Wordbase.insert_soft_hyphens("gagnvart") == SH.join(["gagn", "vart"])
    assert b.soft_hyphenate("gagnvart") == "gagnvart"
    # A word that is *also* an open-category form (here the noun/adverb
    # `umhverfis`) is still hyphenated — the guard only fires for pure
    # function words
    assert b.soft_hyphenate("umhverfis") == SH.join(["um", "hverfis"])

    # Real hyphens and spaces are hard boundaries and preserved; each token
    # between them is hyphenated independently
    assert b.soft_hyphenate("Ytri-Hnaus") == "Ytri-Hnaus"
    assert (
        b.soft_hyphenate("fjármála- og efnahagsráðherra")
        == SH.join(["fjár", "mála"])
        + "- og "
        + SH.join(["efna", "hags", "ráð", "herra"])
    )

    # Short words, non-Icelandic words and words with no legal split are
    # returned unchanged
    assert b.soft_hyphenate("sól") == "sól"
    assert b.soft_hyphenate("ogłosiły") == "ogłosiły"
    assert b.soft_hyphenate("") == ""

    # min_word, min_left and min_right knobs
    assert Wordbase.insert_soft_hyphens("sólarljós", min_word=99) == "sólarljós"
    assert Wordbase.insert_soft_hyphens("sólarljós") == SH.join(["sólar", "ljós"])

    # Idempotency: re-hyphenating strips and re-inserts, giving the same result
    once = b.soft_hyphenate("efnahagsráðherra")
    assert b.soft_hyphenate(once) == once
    # Removing the soft hyphens recovers the original word
    assert once.replace(SH, "") == "efnahagsráðherra"

    # Unknown mode is rejected
    try:
        Wordbase.insert_soft_hyphens("skólabókasafn", mode="bogus")
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError for unknown mode"


def test_soft_hyphenate_examples() -> None:
    """Real-world inputs covering long modern compounds, capitalized and
    all-uppercase forms, hyphenated proper nouns, abbreviation/number
    prefixes and acronyms."""
    from islenska.dawgdictionary import SOFT_HYPHEN as SH

    b = Bin()

    # Long compounds: the possessive modifier gervigreindar (gen of
    # gervigreind) is itself unpacked into gervi|greindar, and the head is
    # decomposed too
    assert b.soft_hyphenate("gervigreindarskipulagningu") == SH.join(
        ["gervi", "greindar", "skipulagningu"]
    )
    assert b.soft_hyphenate("gervigreindargagnaverin") == SH.join(
        ["gervi", "greindar", "gagna", "verin"]
    )

    # Capitalized compound: directional modifier kept whole, casing preserved
    assert b.soft_hyphenate("Suðvesturkjördæmið") == SH.join(
        ["Suðvestur", "kjör", "dæmið"]
    )

    # All-uppercase compound, split via the head chain (fals+spá+maður)
    assert b.soft_hyphenate("FALSSPÁMÖNNUM") == SH.join(["FALS", "SPÁ", "MÖNNUM"])

    # Real hyphens / number- and acronym-prefixes are hard boundaries; tokens
    # below min_word and acronyms with no BÍN reading pass through untouched
    assert b.soft_hyphenate("Ytri-Hnausum") == "Ytri-Hnausum"
    assert b.soft_hyphenate("EES") == "EES"
    assert b.soft_hyphenate("2000-vandinn") == "2000-vandinn"

    # KNOWN LIMITATION: the head chain over-segments when a head's longest
    # legal suffix is really an inflectional ending that coincides with a
    # DAWG word — `sýslunni` -> sýsl|unni, `samtakanna` -> ...|tak|anna.
    # These assertions pin current behaviour; revisit if the head recursion
    # learns to stop at inflectional boundaries.
    assert (
        b.soft_hyphenate("Suðvestur-Múlasýslunni")
        == SH.join(["Suð", "vestur"]) + "-" + SH.join(["Múla", "sýsl", "unni"])
    )
    assert b.soft_hyphenate("AA-samtakanna") == "AA-" + SH.join(
        ["sam", "tak", "anna"]
    )

    # Every result must round-trip back to the original word
    for w in [
        "gervigreindarskipulagningu", "gervigreindargagnaverin",
        "Suðvesturkjördæmið", "Suðvestur-Múlasýslunni", "Ytri-Hnausum",
        "AA-samtakanna", "FALSSPÁMÖNNUM", "EES", "2000-vandinn",
    ]:
        assert b.soft_hyphenate(w).replace(SH, "") == w


if __name__ == "__main__":

    test_lookup()
    test_bin()
    test_bindb()
    test_compounds()
    test_gauksstadamal_uses_deepest_split()
    test_key()
    test_compatibility()
    test_legur()
    test_casting()
    test_forms()
    test_variants()
    test_variants_of_words_in_bin()
    test_variants_legur_and_negation()
    test_negation_has_no_bin_id()
    test_sorting()
    test_id()
    test_non_latin1_words()
    test_soft_hyphenate()
    test_soft_hyphenate_examples()
    test_ksnid()
    test_readme_examples()
