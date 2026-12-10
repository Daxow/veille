"""Traduit le titre et le résumé de chaque actualité dans l'autre langue (FR <-> EN), pour la bascule de langue du site.

Traduction automatique gratuite et hors ligne : modèles Argos Translate (OpenNMT), exécutés avec CTranslate2 et
SentencePiece, sans clé ni service extérieur. Les modèles sont téléchargés une fois puis gardés en cache par le workflow.
Le résultat est rangé dans item["tr"][langue] = {"t": titre, "s": résumé, "h": empreinte du texte d'origine} ; seuls les
articles nouveaux ou dont le texte a changé sont traduits, le reste est repris de l'historique. Le temps est borné
(--budget) : ce qui n'est pas traduit à cette collecte l'est à la suivante, le site affiche l'original en attendant.

Usage : python collector/translate.py data/items.json [--models DIR] [--budget SECONDES]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

INDEX_URL = "https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json"
PAIRS = (("en", "fr"), ("fr", "en"))
BATCH = 24
# fiches du catalogue CISA rédigées en français par la collecte : le site en a une version anglaise fixe
KEV_TITLE = re.compile(r"^.* : faille CVE-\d+-\d+ activement exploitée$")
CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9«\"“(])")


def target_of(item: dict) -> str:
    return "en" if item.get("lang") == "fr" else "fr"


def fingerprint(item: dict) -> str:
    return hashlib.sha1(f"{item.get('title', '')}\n{item.get('summary', '')}".encode()).hexdigest()[:12]


def pending(items: list[dict]) -> list[dict]:
    """Actualités à traduire (les plus récentes d'abord) ; retire au passage les traductions périmées."""
    todo = []
    for it in items:
        tr = it.get("tr") or {}
        if KEV_TITLE.match(it.get("title", "")):
            it.pop("tr", None)
            continue
        tgt = target_of(it)
        tr = {k: v for k, v in tr.items() if k == tgt}  # la langue d'origine a pu changer (autre source principale)
        if tr.get(tgt, {}).get("h") != fingerprint(it):
            tr.pop(tgt, None)
            todo.append(it)
        if tr:
            it["tr"] = tr
        else:
            it.pop("tr", None)
    return sorted(todo, key=lambda it: it.get("published", ""), reverse=True)


def common_words(items: list[dict]) -> set[str]:
    """Mots courants : vus en minuscules dans les résumés plus souvent qu'avec une majuscule (les noms propres restent à part)."""
    low, cap = {}, {}
    for it in items:
        text = it.get("summary") or ""
        # titres déjà en minuscules (« Dutch court orders Meta… ») : eux aussi disent quels mots sont courants
        if it.get("lang") == "en" and sum(w[:1].isupper() for w in it["title"].split()) < 0.5 * len(it["title"].split()):
            text += " " + it["title"]
        for w in re.findall(r"(?<![.!?]\s)(?<!^)\b[^\W\d_][\w'’-]*", text):
            d = low if w[:1].islower() else cap
            d[w.lower()] = d.get(w.lower(), 0) + 1
    return {w for w, n in low.items() if n >= 2 and n > cap.get(w, 0)}


def is_common(w: str, common: set[str]) -> bool:
    """Mot courant, y compris ses formes fléchies (abuses, scanned, tracking…)."""
    return w in common or any(w.endswith(suf) and w[:-len(suf)] in common for suf in ("s", "es", "ed", "d", "ing"))


def sentence_case(title: str, common: set[str]) -> str:
    """Les titres anglais « Title Case » (« Hackers Exploit Coinbase Bug ») déroutent le modèle : on remet en minuscules
    les mots courants, en gardant la première lettre du titre, les sigles et les noms propres."""
    words = re.findall(r"[^\W\d_][\w'’-]*", title)
    caps = [w for w in words if w[:1].isupper()]
    if len(words) < 4 or len(caps) < 0.7 * len(words):
        return title
    out, first = [], True
    for tok in re.split(r"(\s+)", title):
        bare = re.sub(r"^[^\w]+|[^\w]+$", "", tok)
        if bare and not first and bare[:1].isupper() and bare[1:].islower() and is_common(bare.lower(), common):
            tok = tok.replace(bare, bare.lower(), 1)
        if bare:
            first = tok.rstrip().endswith((":", "?", "!"))
        out.append(tok)
    return "".join(out)


def split_sentences(text: str) -> list[str]:
    return [s for s in SENTENCE_END.split(text.strip()) if s]


def keeps_cves(src: str, out: str) -> bool:
    return {c.upper() for c in CVE_RE.findall(src)} <= {c.upper() for c in CVE_RE.findall(out)}


def tidy(src: str, out: str, tgt: str) -> str:
    """Retouches légères : espaces, ponctuation de la langue cible (« titre : suite » en français), majuscule initiale."""
    out = re.sub(r"\s+", " ", out).strip()
    if tgt == "fr":
        out = re.sub(r"(?<=[^\s:;?!])\s?([:;?!])(?=\s|$)", r" \1", out)
    else:
        out = re.sub(r"\s+([:;?!])(?=\s|$)", r"\1", out)
    if src[:1].isupper() and out[:1].islower():
        out = out[:1].upper() + out[1:]
    return out


class Model:
    """Un sens de traduction (ex. en -> fr) : modèle CTranslate2 + découpage SentencePiece d'un paquet Argos."""

    def __init__(self, folder: Path):
        import ctranslate2
        import sentencepiece

        self.sp = sentencepiece.SentencePieceProcessor(model_file=str(folder / "sentencepiece.model"))
        self.tr = ctranslate2.Translator(str(folder / "model"), device="cpu", compute_type="int8")

    def __call__(self, texts: list[str]) -> list[str]:
        if not texts:
            return []
        toks = self.sp.encode(texts, out_type=str)
        res = self.tr.translate_batch(toks, beam_size=2, max_decoding_length=256, replace_unknowns=True)
        # même recollage que la bibliothèque Argos : le marqueur SentencePiece « ▁ » devient une espace
        return ["".join(r.hypotheses[0]).replace("\u2581", " ").strip() for r in res]


def fetch(url: str, deadline: float) -> bytes:
    """Téléchargement borné dans le temps (au total, pas seulement par lecture)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) veille-translate"})
    out = bytearray()
    with urllib.request.urlopen(req, timeout=30) as r:
        while chunk := r.read(1 << 20):
            out += chunk
            if time.time() > deadline:
                raise TimeoutError(f"téléchargement trop long : {url}")
    return bytes(out)


def ensure_model(models: Path, src: str, tgt: str, deadline: float) -> Path:
    """Dossier du modèle src -> tgt, téléchargé depuis l'index officiel Argos s'il n'est pas déjà en cache."""
    folder = models / f"{src}_{tgt}"
    if (folder / "model" / "model.bin").exists() and (folder / "sentencepiece.model").exists():
        return folder
    index = json.loads(fetch(INDEX_URL, deadline))
    pkg = max((p for p in index if p.get("from_code") == src and p.get("to_code") == tgt),
              key=lambda p: [int(x) for x in re.findall(r"\d+", p.get("package_version", "0"))])
    data = fetch(pkg["links"][0], deadline)
    folder.mkdir(parents=True, exist_ok=True)
    base = folder.resolve()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = z.namelist()[0].split("/")[0]
        for name in z.namelist():
            rel = name[len(root) + 1:]
            if not rel or name.endswith("/"):
                continue
            dest = (folder / rel).resolve()
            if base not in dest.parents:  # archive malformée : rien n'est écrit hors du dossier des modèles
                raise ValueError(f"chemin refusé dans l'archive : {name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(name))
    return folder


def translate_items(todo: list[dict], models: dict, budget: float, start: float, common: set[str] = frozenset()) -> int:
    """Traduit par lots jusqu'à épuisement du temps imparti ; renvoie le nombre d'actualités traduites."""
    done = 0
    for i in range(0, len(todo), BATCH):
        if time.time() - start > budget:
            break
        chunk = todo[i:i + BATCH]
        by_dir: dict[tuple[str, str], list[dict]] = {}
        for it in chunk:
            by_dir.setdefault((it.get("lang", "en"), target_of(it)), []).append(it)
        for (src, tgt), its in by_dir.items():
            model = models.get((src, tgt))
            if model is None:
                continue
            titles = model([sentence_case(it["title"], common) if src == "en" else it["title"] for it in its])
            sents = [split_sentences(it.get("summary") or "") for it in its]
            flat = model([s for ss in sents for s in ss])
            k = 0
            for it, title, ss in zip(its, titles, sents):
                summary = " ".join(tidy(s, o, tgt) for s, o in zip(ss, flat[k:k + len(ss)]))
                k += len(ss)
                title = tidy(it["title"], title, tgt)
                # une traduction qui perd un identifiant CVE ou revient vide est écartée : le site garde l'original, et
                # l'empreinte seule est gardée pour ne pas la retenter à chaque collecte (tant que le texte ne change pas)
                if not title or not keeps_cves(it["title"], title):
                    it.setdefault("tr", {})[tgt] = {"h": fingerprint(it)}
                    continue
                if it.get("summary") and (not summary or not keeps_cves(it["summary"], summary)):
                    summary = it["summary"]
                it.setdefault("tr", {})[tgt] = {"t": title, "s": summary, "h": fingerprint(it)}
                done += 1
    return done


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("items", nargs="?", default="data/items.json")
    ap.add_argument("--models", default=str(Path.home() / ".cache" / "veille-argos"))
    ap.add_argument("--budget", type=float, default=300, help="secondes de traduction au plus par collecte")
    args = ap.parse_args()
    start = time.time()
    path = Path(args.items)
    data = json.loads(path.read_text(encoding="utf-8"))
    todo = pending(data["items"])
    models = {}
    if todo:
        for src, tgt in PAIRS:
            try:
                models[(src, tgt)] = Model(ensure_model(Path(args.models), src, tgt, start + args.budget))
            except Exception as exc:  # modèle indisponible : on garde les textes d'origine, le site reste utilisable
                print(f"modèle {src} -> {tgt} indisponible : {type(exc).__name__}: {exc}", file=sys.stderr)
    done = translate_items(todo, models, args.budget, start, common_words(data["items"])) if models else 0
    # écriture atomique : un arrêt brutal pendant l'écriture laisse l'ancien fichier intact
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)
    left = len(todo) - done
    print(f"traductions : {done} nouvelles, {left} en attente, {time.time() - start:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
