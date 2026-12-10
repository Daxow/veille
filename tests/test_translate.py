import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
import translate  # noqa: E402


def fake(prefix):
    return lambda texts: [f"{prefix} {t}" for t in texts]


def item(**kw):
    return {"title": "Big flaw in CVE-2026-1234", "summary": "First sentence. Second one.", "lang": "en", "published": "2026-12-20T10:00:00Z", **kw}


def test_translates_title_and_each_sentence():
    it = item()
    todo = translate.pending([it])
    n = translate.translate_items(todo, {("en", "fr"): fake("FR"), ("fr", "en"): fake("EN")}, 60, time.time())
    assert n == 1
    assert it["tr"]["fr"]["t"] == "FR Big flaw in CVE-2026-1234"
    assert it["tr"]["fr"]["s"] == "FR First sentence. FR Second one."
    assert it["tr"]["fr"]["h"] == translate.fingerprint(it)


def test_up_to_date_translation_is_kept_and_stale_one_redone():
    it = item()
    it["tr"] = {"fr": {"t": "x", "s": "y", "h": translate.fingerprint(it)}}
    assert translate.pending([it]) == []
    it["title"] = "Changed title"
    assert translate.pending([it]) == [it] and "tr" not in it


def test_language_switch_drops_old_target():
    it = item(lang="fr")
    it["tr"] = {"fr": {"t": "x", "s": "y", "h": "0"}}
    assert translate.pending([it]) == [it] and "tr" not in it


def test_kev_cards_are_skipped():
    it = item(title="Quantum CatDV : faille CVE-2026-1 activement exploitée", tr={"en": {}})
    assert translate.pending([it]) == [] and "tr" not in it


def test_lost_cve_rejects_translation():
    it = item()
    n = translate.translate_items([it], {("en", "fr"): lambda ts: ["sans identifiant"] * len(ts)}, 60, time.time())
    assert n == 0 and it["tr"]["fr"] == {"h": translate.fingerprint(it)}
    assert translate.pending([it]) == []  # pas retentée tant que le texte ne change pas


def test_budget_stops_early():
    its = [item(title=f"t{i}") for i in range(60)]
    n = translate.translate_items(its, {("en", "fr"): fake("FR")}, -1, time.time())
    assert n == 0


def test_french_punctuation():
    assert translate.tidy("A", "Faille: corrigez!", "fr") == "Faille : corrigez !"
    assert translate.tidy("A", "flaw : fix now !", "en") == "Flaw: fix now!"


def test_title_case_is_lowered_except_names():
    common = {"exploit", "bug", "steal", "corporate", "deposit"}
    assert translate.sentence_case("Hackers Exploit Coinbase Deposit Bug to Steal Corporate Funds", common) \
        == "Hackers exploit Coinbase deposit bug to steal corporate Funds"
    assert translate.sentence_case("Dutch court orders Meta to stop", common) == "Dutch court orders Meta to stop"


def test_sentencepiece_marker_is_removed():
    class Res:
        hypotheses = [["\u2581Bonjour", "\u2581le", "\u2581monde"]]
    m = translate.Model.__new__(translate.Model)
    m.sp = type("SP", (), {"encode": lambda self, t, out_type: [["x"]] * len(t)})()
    m.tr = type("TR", (), {"translate_batch": lambda self, toks, **kw: [Res()] * len(toks)})()
    assert m(["Hello world"]) == ["Bonjour le monde"]
