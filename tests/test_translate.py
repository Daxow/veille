import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
import translate  # noqa: E402

GOOD = ("Une faille CVE-2026-1234 touche la sandbox de Vibe", "Un attaquant peut sortir de la sandbox. Il y a 351 000 sites exposés.")


def item(**kw):
    return {"id": "a", "title": "Flaw CVE-2026-1234 Hits Vibe Sandbox", "summary": "An attacker can escape the sandbox. There are 351,000 exposed sites.",
            "lang": "en", "published": "2026-12-20T10:00:00Z", **kw}


def fake(*answers):
    """Faux modèle : renvoie les réponses prévues dans l'ordre (la dernière est répétée) et garde les demandes reçues."""
    def model(messages, temperature):
        model.calls.append(messages)
        a = answers[min(len(model.calls), len(answers)) - 1]
        return a if isinstance(a, str) else json.dumps({"title": a[0], "summary": a[1]}, ensure_ascii=False)
    model.calls = []
    return model


def test_good_answer_is_stored():
    it, m = item(), fake(GOOD)
    assert translate.translate_items(translate.pending([it]), m, 60, time.time()) == 1
    assert it["tr"]["fr"] == {"t": GOOD[0], "s": GOOD[1], "h": translate.fingerprint(it)}
    assert len(m.calls) == 1 and translate.pending([it]) == []


def test_francised_term_is_asked_again():
    m = fake((GOOD[0].replace("sandbox", "bac à sable"), GOOD[1]), GOOD)
    assert translate.translate(item(), m) == GOOD
    assert "bac à sable" in m.calls[1][-1]["content"] and "sandbox" in m.calls[1][-1]["content"]


def test_minor_defect_keeps_best_answer():
    bad = (GOOD[0], GOOD[1].replace("351 000", "nombreux"))
    assert translate.translate(item(), fake(bad)) == bad


def test_unusable_answers_keep_the_original():
    it = item()
    for answer in (("Une faille touche Vibe", GOOD[1]), (GOOD[0], ""), "pas du JSON", (GOOD[0], "<p>" + GOOD[1]), (item()["title"], item()["summary"] + " And the rest of it is here.")):
        assert translate.translate(it, fake(answer)) is None
    assert translate.translate_items([it], fake("pas du JSON"), 60, time.time()) == 0
    assert it["tr"]["fr"] == {"h": translate.fingerprint(it)}
    assert translate.pending([it]) == []  # pas retentée tant que le texte ne change pas


def test_stale_translation_or_language_switch_is_redone():
    it = item(tr={"fr": {"t": "x", "s": "y", "h": "ancienne"}})
    assert translate.pending([it]) == [it] and it["tr"]["fr"]["t"] == "x"  # l'ancienne reste affichée en attendant
    it = item(lang="fr")
    it["tr"] = {"fr": {"t": "x", "s": "y", "h": translate.fingerprint(it)}}
    assert translate.pending([it]) == [it] and "tr" not in it


def test_kev_card_gets_only_a_french_summary():
    it = item(title="Quantum CatDV : faille CVE-2026-1234 activement exploitée")
    assert translate.translate_items(translate.pending([it]), fake(("peu importe", GOOD[1])), 60, time.time()) == 1
    assert it["tr"]["fr"] == {"s": GOOD[1], "h": translate.fingerprint(it)}


def test_reviewed_translation_comes_first():
    a, b = item(), item(id="b")
    left = translate.apply_reviewed([a, b], {"a": {"h": translate.fingerprint(a), "t": "T", "s": "S"}, "b": {"h": "autre texte", "t": "T", "s": "S"}})
    assert left == [b] and a["tr"]["fr"]["t"] == "T" and "tr" not in b


def test_budget_stops_early():
    assert translate.translate_items([item(id=str(i)) for i in range(60)], fake(GOOD), -1, time.time()) == 0


def test_numbers_and_names():
    assert translate.defects("1,214 users, 06 December, 1.1 million", "1 214 utilisateurs, 6 décembre, 1,1 million", "fr") == []
    assert translate.defects("wolfSSL and GPT-5.5 fixed", "loup SSL et GPT corrigés", "fr")


def test_typography():
    assert translate.tidy("Faille: “corrigez”!", "fr") == "Faille : « corrigez » !"
    assert translate.tidy("l’attaque «vise» 1.2.3[.]4:80", "fr") == "l'attaque « vise » 1.2.3[.]4:80"
    assert translate.tidy("flaw : fix « now » !", "en") == 'flaw: fix "now"!'


def test_shipped_reviewed_file_is_valid():
    if translate.REVIEWED.exists():
        for r in json.loads(translate.REVIEWED.read_text(encoding="utf-8")).values():
            assert r["h"] and (r["t"] or r["s"])
