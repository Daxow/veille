import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
import collect  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
NOW = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
SRC_CERT = {"name": "CERT-FR Alertes", "url": "x", "lang": "fr", "tier": 4, "kind": "rss", "hint": "alerte"}
SRC_MEDIA = {"name": "Example News", "url": "y", "lang": "en", "tier": 3, "kind": "rss", "filter": True}
SRC_FR = {"name": "Autre Média", "url": "w", "lang": "fr", "tier": 3, "kind": "rss"}
SRC_KEV = {"name": "CISA KEV", "url": "z", "lang": "en", "tier": 4, "kind": "cisa_kev"}


def results(monkeypatch):
    files = {"x": "certfr.xml", "y": "media.xml", "z": "kev.json", "w": "media2.xml"}
    monkeypatch.setattr(collect, "fetch", lambda url: (FIX / files[url]).read_bytes())
    monkeypatch.setattr(collect, "now_utc", lambda: NOW)
    return [collect.collect_source(s, 30) for s in (SRC_MEDIA, SRC_CERT, SRC_KEV, SRC_FR)]


def test_merge_and_scoring(monkeypatch):
    stories = collect.build(results(monkeypatch), [], 30, NOW)
    titles = [s["title"] for s in stories]
    assert not any("laptops" in t for t in titles)  # filtré : hors sujet

    forti = [s for s in stories if "CVE-2026-1111" in s["cves"]]
    assert len(forti) == 1, titles  # CERT-FR + média fusionnés
    f = forti[0]
    assert f["sources"][0]["name"] == "CERT-FR Alertes"  # la source officielle est la référence
    assert len(f["sources"]) == 2
    assert f["kev"] and f["severity"] == "critique"
    assert f["reliability"] == 5

    europol = [s for s in stories if "Europol" in s["title"]]
    assert len(europol) == 1 and europol[0]["cat"] == "justice"
    assert "defense" in europol[0]["categories"]

    nestle = [s for s in stories if "Nestl" in s["title"]]
    assert len(nestle) == 1 and len(nestle[0]["sources"]) == 2  # regroupement EN + FR

    # deux avis distincts d'une même source ne sont jamais fusionnés
    multi = [s for s in stories if s["title"].startswith("Multiples vuln") and "Autre" in s["sources"][0]["name"]]
    assert len(multi) == 2 and all(len(s["sources"]) == 1 for s in multi)

    ivanti = [s for s in stories if "CVE-2026-2222" in s["cves"]]
    assert ivanti and ivanti[0]["categories"][0] == "exploitation"
    assert "rançongiciel" in ivanti[0]["summary"]


def test_rerun_keeps_first_seen(monkeypatch):
    first = collect.build(results(monkeypatch), [], 30, NOW)
    seen = {s["id"]: s["first_seen"] for s in first}
    later = NOW.replace(hour=15)
    second = collect.build(results(monkeypatch), json.loads(json.dumps(first)), 30, later)
    assert len(second) == len(first)
    assert all(seen[s["id"]] == s["first_seen"] for s in second)
    assert all(len(s["sources"]) == len({x["url"] for x in s["sources"]}) for s in second)


def test_broken_source_is_reported(monkeypatch):
    def boom(url):
        raise TimeoutError("trop long")
    monkeypatch.setattr(collect, "fetch", boom)
    r = collect.collect_source(SRC_MEDIA, 30)
    assert not r["ok"] and "trop long" in r["error"]


def test_emojis_are_removed():
    from collect import clean_text
    assert clean_text("🚨 Faille critique 🔥 dans Chrome ✅") == "Faille critique dans Chrome"
    assert clean_text("Rapport 🇫🇷 : 👨‍💻 attaques") == "Rapport : attaques"
    assert clean_text("Microsoft® et l'IA → résultats") == "Microsoft® et l'IA → résultats"


def test_feed_footer_is_stripped():
    from collect import strip_feed_footer
    assert strip_feed_footer("Texte. The article X appeared first on The Decoder .") == "Texte."
    assert strip_feed_footer("Texte. Cet article X : Y est apparu en premier sur ZATAZ.COM .") == "Texte."
    assert strip_feed_footer("Rien à retirer.") == "Rien à retirer."
    assert strip_feed_footer("Texte. The article Dutch court orders Meta to stop…") == "Texte."  # mention coupée
    assert strip_feed_footer("Texte. The article says nothing more…") == "Texte. The article says nothing more…"


def test_double_escaped_markup_is_stripped():
    from collect import clean_text
    assert clean_text("&lt;p&gt;Un &lt;a href='https://x.fr/'&gt;lien&lt;/a&gt; ici, 3 &lt; 5&lt;/p&gt;") == "Un lien ici, 3 < 5"


def test_summary_never_stops_mid_sentence():
    from collect import clean_summary, is_image_caption, strip_feed_footer, whole_sentences
    full = "Une faille touche Vibe. " + "Elle permet de lire des fichiers. " * 60
    out = whole_sentences(full)
    assert 1100 < len(out) <= 1200 and out.endswith("fichiers.")
    assert whole_sentences(out) == out
    # phrase déjà tronquée par le flux : retirée, avec sa marque de coupure
    for cut in (" The attacker also read or", " Le script tourne en […]", " Le script tourne en...", " Le script tourne…", " [...]"):
        assert whole_sentences("A" + "a" * 260 + " b. The end." + cut) == "A" + "a" * 260 + " b. The end."
    assert whole_sentences("Les annonces de la NSA et de grands [...]") == ""
    # accroche courte sans point : complète ; sigles et mois abrégés ne finissent pas une phrase
    assert whole_sentences("Predator spyware has been central to privacy violations") == "Predator spyware has been central to privacy violations"
    assert whole_sentences("It is safe. Even so, the NSA on Dec. 2 told U.S. Agencies to…") == "It is safe."
    assert whole_sentences("Fixed today.The company agrees.") == "Fixed today. The company agrees."
    assert whole_sentences("Tout commence par une page compromise. " * 5 + "Une seule personne suit la") == ("Tout commence par une page compromise. " * 5).strip()
    assert strip_feed_footer("Un déficit de compétences. >Lire l’ article de Valéry Rieß-Marchive") == "Un déficit de compétences."
    assert is_image_caption("Google IA (The Keyword)", "A barn in a grass field") and not is_image_caption("The Register Security", "The carrier didn’t ask for a PIN")
    assert clean_summary("Coupé en plein […]", "<p>Texte complet du flux.</p>") == "Texte complet du flux."


def test_longer_summary_of_same_article_replaces_the_short_one():
    from collect import merge
    base = {"title": "T", "url": "https://x.fr/a", "lang": "fr", "sources": [{"name": "X", "url": "https://x.fr/a", "tier": 3}],
            "categories": ["actualite"], "cves": [], "severity": "info", "published": "2026-12-28T00:00:00Z"}
    a, b, other = {**base, "summary": "Un."}, {**base, "summary": "Un. Deux."}, {**base, "url": "https://y.fr/b", "summary": "Un. Autre."}
    merge(a, other)
    assert a["summary"] == "Un."
    merge(a, b)
    assert a["summary"] == "Un. Deux."
