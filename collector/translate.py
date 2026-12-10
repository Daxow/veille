"""Traduit le titre et le résumé de chaque actualité dans l'autre langue (FR <-> EN), pour la bascule de langue du site.

Gratuit et hors ligne : un modèle de langue ouvert (Gemma 4 12B, licence Apache 2.0) tourne avec llama.cpp sur la machine
de GitHub Actions, sans clé ni service extérieur. Contrairement à un traducteur mot à mot, il comprend l'actualité et suit
les consignes ci-dessous (termes techniques gardés en anglais, noms propres intacts). Chaque réponse est contrôlée (CVE,
nombres, sigles, termes francisés à tort…) ; en cas de problème elle est redemandée une fois avec l'erreur signalée, et
le site garde le texte d'origine si le résultat reste inutilisable.

Le résultat est rangé dans item["tr"][langue] = {"t": titre, "s": résumé, "h": empreinte du texte d'origine} ; seuls les
articles nouveaux ou dont le texte a changé sont traduits, le reste est repris de l'historique. Le temps est borné
(--budget) : ce qui n'est pas traduit à cette collecte l'est à la suivante, le site affiche l'original en attendant.

Usage : python collector/translate.py data/items.json --model modele.gguf [--budget SECONDES]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

VERSION = "2"  # à augmenter pour refaire toutes les traductions (changement de modèle ou de consignes)
# corrections ou traductions relues à la main : {id: {"h": empreinte de l'original, "t": titre, "s": résumé}}, prioritaires
REVIEWED = Path(__file__).with_name("traductions.json")
# fiches du catalogue CISA : titre déjà en français (le site en a une version anglaise fixe), seul le résumé est à traduire
KEV_TITLE = re.compile(r"^.* : faille CVE-\d+-\d+ activement exploitée$")

TERMS = (
    "sandbox, backdoor, poisoning, phishing, ransomware, malware, infostealer, stealer, loader, wiper, rootkit, bootkit, "
    "spyware, botnet, exploit, zero-day, zero-click, patch, payload, web shell, RCE, SSRF, XSS, prompt injection, jailbreak, "
    "buffer overflow, use-after-free, path traversal, supply chain, credential stuffing, skimmer, C2, DDoS, SIM swapping, "
    "deepfake, bug bounty, driver, firmware, token, plugin, prompt, benchmark, fine-tuning, open source, open weight, LLM, "
    "RAG, vibe coding, world model, chatbot, framework, checkpoint, dataset, workflow, playbook"
)
SYSTEM = {
    "fr": f"""Tu es journaliste tech français, expert en cybersécurité et en IA. Tu traduis des titres et résumés d'actualités de l'anglais vers le français pour des professionnels.

Règles :
1. Le sens d'abord. Comprends l'actualité, puis écris ce qu'un bon journaliste français écrirait : des phrases naturelles, avec articles et prépositions, jamais de mot à mot. Titre : majuscule au premier mot et aux noms propres seulement.
2. Les termes techniques que les professionnels disent en anglais RESTENT EN ANGLAIS : {TERMS}. Dans le doute, garde l'anglais.
3. Se traduisent : vulnerability/flaw = faille ; data breach = fuite de données ou piratage ; breached accounts = comptes compromis ; threat actor = groupe malveillant ; attacker = attaquant ; hacker = pirate ; privilege escalation = élévation de privilèges ; authentication bypass = contournement d'authentification ; frontier model = modèle de pointe ; safety = sécurité ; reasoning = raisonnement ; inference = inférence ; weights = poids ; firewall = pare-feu ; steps down = démissionne ; claims = affirme ; cyber fraud operation (police) = opération contre la cyberfraude ; cyber-enabled crime = criminalité en ligne ; Exchange 0-day = zero-day dans Exchange.
4. Ne traduis jamais les noms propres : entreprises, produits, modèles, malwares, groupes, campagnes (Movable Type, Adminer, wolfSSL, Vibe, Codex, Patch Tuesday...). Un mot courant peut être un produit : Exchange (Microsoft), Teams, Edge, Word, Dots.
5. Recopie à l'identique chiffres, dates, versions, CVE et adresses. Garde le doute (may, could, allegedly = pourrait, aurait). N'ajoute rien, n'explique rien. Si le résumé est coupé, coupe-le au même endroit.
6. Guillemets « », espace avant : ; ? !, « 1,1 million », « 351 000 », « 142 millions de dollars ». TB = To ; GB = Go ; 1M-token = 1 million de tokens ; on day zero = dès sa sortie.

Réponds uniquement en JSON : {{"title": "...", "summary": "..."}}""",
    "en": """You are an English-language tech journalist, an expert in cybersecurity and AI. You translate news headlines and summaries from French into English for professionals.

Rules:
1. Meaning first. Understand the story, then write what a good reporter at BleepingComputer or The Decoder would write: natural sentences, never word for word. Headlines use sentence case: capitalise only the first word and proper nouns.
2. Use the terms professionals use: faille = flaw or vulnerability; rançongiciel = ransomware; hameçonnage = phishing; fuite de données = data breach or data leak; piratage = hack; pirate = hacker; cyberattaque = cyberattack; IA = AI; puces = chips; amendes = fines; mise en demeure = formal notice; garde à vue = police custody; élévation de privilèges = privilege escalation; exécution de code à distance = remote code execution; souveraineté = sovereignty; collectivité = local authority; assurés = policyholders; adhérents = members; immatriculation = vehicle registration; pointer du doigt = blame; cellule de crise = crisis unit; éditeur (logiciel) = vendor.
3. Never translate proper nouns: companies, products, models, malware, groups, campaigns, laws. Keep French institutions under their own name or acronym (CNIL, ANSSI, CERT-FR, France Travail).
4. Copy figures, dates, versions, CVE identifiers and addresses exactly. Keep any doubt (pourrait, aurait = could, reportedly). Add nothing, explain nothing. If the summary is cut off, cut it off at the same place.
5. Straight quotes "", no space before : ; ? !, "1.1 million", "351,000", "$430,000".

Answer only in JSON: {"title": "...", "summary": "..."}""",
}
SHOTS = {
    "fr": [
        (("Hackers Exploit Coinbase Deposit Processing Bug to Steal Corporate Funds",
          "Attackers exploited a bug in Coinbase’s deposit processing today to steal the exchange’s own cryptocurrency, the company said."),
         ("Des pirates exploitent un bug dans le traitement des dépôts de Coinbase pour voler des fonds de l'entreprise",
          "Des attaquants ont exploité aujourd'hui un bug dans le traitement des dépôts de Coinbase pour voler des cryptomonnaies appartenant à la plateforme elle-même, a indiqué l'entreprise.")),
        (("Attacker Abuses University’s Firewall in WordPress Campaign That Scanned Over 351,000 Sites",
          "Cybersecurity researchers have disclosed details of a large-scale campaign in which a threat actor used a firewall belonging to an Indonesian university's network as attack infrastructure to target WordPress sites."),
         ("Un attaquant détourne le pare-feu d'une université dans une campagne WordPress qui a scanné plus de 351 000 sites",
          "Des chercheurs en cybersécurité ont dévoilé les détails d'une vaste campagne dans laquelle un groupe malveillant s'est servi du pare-feu d'une université indonésienne comme infrastructure d'attaque pour cibler des sites WordPress.")),
        (("Even top AI agents still miss nearly a third of everyday tasks, new Google Deepmind benchmark finds",
          "Google Deepmind's new MultiVerse benchmark tests 12 AI models on everyday tasks in replicas of Gmail, Slack, and 33 other services."),
         ("Même les meilleurs agents IA échouent à près d'un tiers des tâches du quotidien, selon un nouveau benchmark de Google Deepmind",
          "MultiVerse, le nouveau benchmark de Google Deepmind, teste 12 modèles d'IA sur des tâches du quotidien dans des répliques de Gmail, de Slack et de 33 autres services.")),
        (("Europol-Led Dark Web Drug Operation Nets 270 Arrests, Seizes €184 Million",
          "Police in ten countries arrested 270 people in a months-long operation dubbed RapTor that targeted dark web drug vendors, including"),
         ("Drogue sur le dark web : une opération menée par Europol aboutit à 270 arrestations et à la saisie de 184 millions d'euros",
          "La police de dix pays a arrêté 270 personnes lors d'une opération de plusieurs mois, baptisée RapTor, qui visait des vendeurs de drogue du dark web, dont")),
    ],
    "en": [
        (("Rançongiciel : une collectivité paralysée depuis trois jours, les agents reviennent au papier",
          "La communauté de communes a déposé plainte après l'attaque de ses serveurs. Les données de 12 000 habitants pourraient avoir été volées, selon l'ANSSI."),
         ("Ransomware leaves a local authority paralysed for three days, with staff back to pen and paper",
          "The group of municipalities filed a complaint after its servers were attacked. Data on 12,000 residents may have been stolen, according to ANSSI.")),
        (("Multiples vulnérabilités dans les produits Fortinet (15 décembre 2026)",
          "De multiples vulnérabilités ont été découvertes dans les produits Fortinet. Certaines d'entre elles permettent à un attaquant de provoquer une exécution de code arbitraire à distance et une élévation de privilèges."),
         ("Multiple vulnerabilities in Fortinet products (15 December 2026)",
          "Multiple vulnerabilities have been discovered in Fortinet products. Some of them allow an attacker to achieve remote arbitrary code execution and privilege escalation.")),
        (("IA générative : la Cnil inflige 1,5 million d'euros d'amende à un éditeur français",
          "L'éditeur aurait entraîné son modèle sur des conversations d'utilisateurs sans les en informer. Il dispose de deux mois pour faire appel…"),
         ("Generative AI: CNIL fines a French software company €1.5 million",
          "The company reportedly trained its model on user conversations without informing them. It has two months to appeal…")),
    ],
}

# rendus français jamais voulus -> terme à garder (contrôlés seulement quand le terme anglais est dans l'original)
BAD_FRENCH = [
    (r"sandbox", r"bacs? à sable", "sandbox"),
    (r"poison", r"poisonnage|empoisonne", "poisoning"),
    (r"backdoor", r"portes? dérobée|porte arrière", "backdoor"),
    (r"phishing", r"hameçonnage|pêche", "phishing"),
    (r"ransomware", r"rançongiciel|logiciels? de rançon", "ransomware"),
    (r"zero.day", r"jours? zéro|zéro.jours?", "zero-day"),
    (r"supply.chain", r"chaînes? d.approvisionnement", "supply chain"),
    (r"stealer", r"voleurs? d.information", "infostealer"),
    (r"spyware", r"logiciels? espion", "spyware"),
    (r"benchmark", r"référentiel|banc d.essai", "benchmark"),
    (r"open.source", r"source ouverte|sources ouvertes", "open source"),
    (r"open.weight", r"poids ouvert", "open weight"),
    (r"payload", r"charges? utile", "payload"),
    (r"prompt", r"\binvites?\b|invites? de commande", "prompt"),
    (r"web.?shell", r"coquille", "web shell"),
    (r"training", r"(?:données|prompts?|jeux?) de formation", "données d'entraînement"),
    (r"in the wild", r"dans la nature|à l.état sauvage", "activement (exploitée) ou en circulation"),
]
CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}", re.I)
NUMBER = re.compile(r"\d{1,3}(?:[ \u202f\u00a0,.]\d{3})+(?!\d)|\d+(?:[.,]\d+)*")
# sigles, noms à majuscule interne ou mêlant lettres et chiffres : wolfSSL, CISA, GPT-5.5, APT28…
NAME = re.compile(r"\b(?:[A-Za-z]+[a-z][A-Z]\w*|[A-Z]{3,}\w*|[A-Za-z]+-?\d[\w.]*\w|[A-Z]{2,}\d+)\b")
# sigles qui ont un équivalent dans l'autre langue
TRANSLATED = {"US", "USA", "UK", "EU", "UN", "UAE", "AI", "NATO", "DOJ", "GDPR", "CEO", "CFO", "CTO", "CISO", "CISOS", "SME", "SMES", "DOS",
              "RGPD", "PME", "ETI", "OTAN", "ONU", "PDG", "RSSI", "DSI", "ADN", "DNA", "BCE", "OCDE", "OECD", "IPO", "VAT", "TVA", "PLC", "PLCS", "HMRC", "MFA", "VPNS", "APIS", "LLMS", "CVES", "GPUS", "SDKS"}
MARKUP = re.compile(r"</?[a-z][^>]*>|\*\*|\\[nu]|\"(?:title|summary)\"", re.I)
FOREIGN = re.compile(r"[\u0400-\u04ff\u0590-\u06ff\u0900-\u0dff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\ufffd]")
COMMON = {"fr": re.compile(r"\b(?:le|la|les|des|une?|du|et|est|dans|pour|sur|qui|aux?|par|avec)\b|\b[ld]'", re.I),
          "en": re.compile(r"\b(?:the|of|and|to|in|is|for|with|that|on|by|from|are|an?)\b", re.I)}


def target_of(item: dict) -> str:
    return "en" if item.get("lang") == "fr" else "fr"


def is_kev(item: dict) -> bool:
    return bool(KEV_TITLE.match(item.get("title", "")))


def fingerprint(item: dict) -> str:
    return hashlib.sha1(f"{VERSION}\n{item.get('title', '')}\n{item.get('summary', '')}".encode()).hexdigest()[:12]


def pending(items: list[dict]) -> list[dict]:
    """Actualités à traduire, les plus récentes d'abord. Une traduction périmée (texte complété ou corrigé depuis) reste
    affichée jusqu'à la suivante ; elle n'est retirée que si la langue d'origine a changé (autre source principale)."""
    todo = []
    for it in items:
        tgt = target_of(it)
        tr = (it.get("tr") or {}).get(tgt)
        if tr:
            it["tr"] = {tgt: tr}
        else:
            it.pop("tr", None)
        if (tr or {}).get("h") != fingerprint(it) and (it.get("summary") or not is_kev(it)):
            todo.append(it)
    return sorted(todo, key=lambda it: it.get("published", ""), reverse=True)


def store(item: dict, title: str, summary: str) -> None:
    tr = {"s": summary, "h": fingerprint(item)}
    if not is_kev(item):
        tr["t"] = title
    item["tr"] = {target_of(item): tr}


def apply_reviewed(todo: list[dict], reviewed: dict) -> list[dict]:
    """Applique les traductions relues à la main ; renvoie ce qui reste à traduire."""
    left = []
    for it in todo:
        r = reviewed.get(it.get("id"))
        if r and r.get("h") == fingerprint(it):
            store(it, r.get("t", ""), r.get("s", ""))
        else:
            left.append(it)
    return left


def tidy(text: str, tgt: str) -> str:
    """Retouches typographiques : espaces, apostrophes droites, ponctuation de la langue cible."""
    text = re.sub(r"\s+", " ", (text or "").replace("**", "")).strip().replace("’", "'")
    if tgt == "fr":
        text = re.sub(r"“\s*([^”]*?)\s*”", r"« \1 »", text)
        text = re.sub(r"(?<=[^\s:;?!])\s?([:;?!])(?=\s|$)", r" \1", text)
        text = re.sub(r"«\s*", "« ", re.sub(r"\s*»", " »", text))
    else:
        text = re.sub(r"«\s*|\s*»|[“”]", '"', text)
        text = re.sub(r"\s+([:;?!])(?=\s|$)", r"\1", text)
    return text


def numbers(text: str) -> set[str]:
    return {n for n in (re.sub(r"\D", "", m).lstrip("0") for m in NUMBER.findall(text)) if len(n) > 1}


def fatal(src: str, out: str, tgt: str) -> str | None:
    """Défaut qui rend la traduction inutilisable."""
    if bool(src) != bool(out):
        return "un champ est vide" if src else "le résumé doit rester vide"
    if {c.upper() for c in CVE_RE.findall(src)} != {c.upper() for c in CVE_RE.findall(out)}:
        return "les identifiants CVE doivent être recopiés à l'identique"
    if (MARKUP.search(out) and not MARKUP.search(src)) or (FOREIGN.search(out) and not FOREIGN.search(src)):
        return "texte simple uniquement, sans balise ni autre alphabet"
    if len(src) > 60 and not 0.4 < len(out) / len(src) < 2.2:
        return "la longueur doit rester proche de l'original"
    if len(src) > 60:
        other = "en" if tgt == "fr" else "fr"
        if len(COMMON[other].findall(out)) > max(1, len(COMMON[tgt].findall(out))):
            return "le texte n'est pas traduit" if tgt == "fr" else "the text is not translated"
    return None


def defects(src: str, out: str, tgt: str) -> list[str]:
    """Défauts qui méritent un second essai, sans rendre la traduction inutilisable."""
    found = []
    low = out.lower()
    if len(src) > 45 and src == out:
        found.append("le texte n'est pas traduit")
    lost = [n for n in numbers(src) if n not in numbers(out) and n.rstrip("0") not in re.sub(r"\D", "", out)]
    if lost:
        found.append(f"nombres absents ou modifiés : {', '.join(sorted(lost))}")
    names = [n for n in dict.fromkeys(NAME.findall(src)) if n.upper() not in TRANSLATED and n.lower().rstrip("s") not in low]
    if names and not src.isupper():
        found.append(f"noms à recopier tels quels : {', '.join(names[:6])}")
    if tgt == "fr":
        for en, bad, keep in BAD_FRENCH:
            if re.search(en, src, re.I) and (m := re.search(bad, out, re.I)):
                found.append(f"n'écris pas « {m.group(0)} », écris : {keep}")
    return found


class Model:
    """Modèle de langue local (llama.cpp). Le début commun des requêtes (consignes, exemples) n'est lu qu'une fois."""

    def __init__(self, path: str):
        from llama_cpp import Llama

        self.llm = Llama(path, n_ctx=6144, n_threads=os.cpu_count(), verbose=False)

    def __call__(self, messages: list[dict], temperature: float) -> str:
        schema = {"type": "object", "properties": {"title": {"type": "string"}, "summary": {"type": "string"}}, "required": ["title", "summary"]}
        res = self.llm.create_chat_completion(messages, temperature=temperature, seed=1, max_tokens=1000,
                                              response_format={"type": "json_object", "schema": schema})
        return res["choices"][0]["message"]["content"]


def conversation(item: dict, tgt: str) -> list[dict]:
    pack = lambda title, summary: json.dumps({"title": title, "summary": summary}, ensure_ascii=False)  # noqa: E731
    msgs = [{"role": "system", "content": SYSTEM[tgt]}]
    for src, out in SHOTS[tgt]:
        msgs += [{"role": "user", "content": pack(*src)}, {"role": "assistant", "content": pack(*out)}]
    return msgs + [{"role": "user", "content": pack(item["title"], item.get("summary") or "")}]


def translate(item: dict, model) -> tuple[str, str] | None:
    """Traduction contrôlée d'une actualité, ou None si aucun des deux essais n'est utilisable."""
    tgt, kev = target_of(item), is_kev(item)
    src = ("" if kev else item["title"], item.get("summary") or "")
    msgs, best = conversation(item, tgt), None
    for temperature in (0, 0.3):
        raw = model(msgs, temperature)
        try:
            data = json.loads(raw)
            out = ("" if kev else tidy(data["title"], tgt).rstrip("."), tidy(data["summary"], tgt))
        except (ValueError, KeyError, TypeError, AttributeError):  # réponse coupée ou mal formée
            continue
        broken = next((e for s, o in zip(src, out) if (e := fatal(s, o, tgt))), None)
        issues = [broken] if broken else [d for s, o in zip(src, out) for d in defects(s, o, tgt)]
        if not broken and (best is None or len(issues) < best[0]):
            best = (len(issues), out)
        if not issues:
            break
        ask = "Corrige la traduction : " if tgt == "fr" else "Fix the translation (problems listed in French): "
        msgs = msgs[:len(conversation(item, tgt))] + [{"role": "assistant", "content": raw}, {"role": "user", "content": ask + " ; ".join(dict.fromkeys(issues)) + "."}]
    return best and best[1]


def translate_items(todo: list[dict], model, budget: float, start: float, save=lambda: None) -> int:
    """Traduit jusqu'à épuisement du temps imparti ; renvoie le nombre d'actualités traduites."""
    # par groupes de 12, un sens après l'autre : changer de sens oblige le modèle à relire ses consignes
    order = sorted(range(len(todo)), key=lambda i: (i // 12, target_of(todo[i])))
    done = 0
    for i in order:
        if time.time() - start > budget:
            break
        it, t0 = todo[i], time.time()
        out = translate(it, model)
        if out:
            store(it, *out)
            done += 1
        else:
            # l'empreinte seule est gardée : pas de nouvel essai à chaque collecte tant que le texte ne change pas
            it["tr"] = {target_of(it): {"h": fingerprint(it)}}
        print(f"[{time.time() - t0:.0f} s] {it['title'][:90]} => {out[0][:110] or out[1][:110] if out else 'REJETÉE, original gardé'}", flush=True)
        save()
    return done


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("items", nargs="?", default="data/items.json")
    ap.add_argument("--model", required=True, help="fichier GGUF du modèle de langue")
    ap.add_argument("--budget", type=float, default=900, help="secondes de traduction au plus par collecte")
    args = ap.parse_args()
    path = Path(args.items)
    data = json.loads(path.read_text(encoding="utf-8"))

    def save() -> None:
        # écriture atomique : un arrêt brutal pendant l'écriture laisse l'ancien fichier intact
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, path)

    todo = pending(data["items"])
    total = len(todo)
    if REVIEWED.exists():
        todo = apply_reviewed(todo, json.loads(REVIEWED.read_text(encoding="utf-8")))
    save()  # les traductions relues sont gardées même si le modèle est indisponible
    done, start = 0, time.time()
    if todo:
        try:
            model = Model(args.model)
        except Exception as exc:  # modèle indisponible : on garde les textes d'origine, le site reste utilisable
            print(f"modèle indisponible : {type(exc).__name__}: {exc}", file=sys.stderr)
        else:
            done = translate_items(todo, model, args.budget, start, save)
            save()
    print(f"traductions : {total - len(todo)} relues reprises, {done} nouvelles, {len(todo) - done} en attente, {time.time() - start:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
