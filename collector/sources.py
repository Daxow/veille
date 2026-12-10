"""Sources suivies.

tier : confiance
  4 = officielle (agence nationale, CERT, autorité)
  3 = média spécialisé reconnu ou équipe de recherche d'un éditeur
  2 = média généraliste ou blog (souvent filtré par mots-clés)
filter : True si le flux est généraliste : chaque article est gardé seulement s'il relève d'un des domaines
domains : veilles alimentées par la source ("cyber", "ia" ou les deux)
urls : adresses à essayer dans l'ordre (la première qui répond est utilisée)
"""


def src(name, url, lang, tier, filter=False, kind="rss", hint=None, urls=None, domains=("cyber",)):
    d = {"name": name, "url": url, "lang": lang, "tier": tier, "kind": kind, "domains": list(domains)}
    if filter:
        d["filter"] = True
    if hint:
        d["hint"] = hint
    if urls:
        d["urls"] = urls
    return d


SOURCES = [
    # ---------------------------------------------------------------- officielles France
    src("CERT-FR Alertes", "https://www.cert.ssi.gouv.fr/alerte/feed/", "fr", 4, hint="alerte"),
    src("CERT-FR Actualités", "https://www.cert.ssi.gouv.fr/actualite/feed/", "fr", 4),
    src("ANSSI", "https://cyber.gouv.fr/actualites/rss/", "fr", 4,
        urls=["https://cyber.gouv.fr/actualites/rss/", "https://cyber.gouv.fr/rss/"]),
    src("Cybermalveillance.gouv.fr", "https://www.cybermalveillance.gouv.fr/feed/atom-flux-actualites", "fr", 4,
        urls=["https://www.cybermalveillance.gouv.fr/feed/atom-flux-actualites",
              "https://www.cybermalveillance.gouv.fr/feed/", "https://www.cybermalveillance.gouv.fr/rss"]),
    src("CNIL", "https://www.cnil.fr/fr/rss.xml", "fr", 4, filter=True, domains=("cyber", "ia")),
    # ---------------------------------------------------------------- officielles francophones / Europe
    src("Europol", "https://www.europol.europa.eu/rss/news", "en", 4, filter=True,
        urls=["https://www.europol.europa.eu/rss/news", "https://www.europol.europa.eu/cms/api/rss/news"]),
    src("NCSC UK", "https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml", "en", 4),
    # ---------------------------------------------------------------- officielles monde
    src("CISA KEV", "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json", "en", 4, kind="cisa_kev"),
    # ---------------------------------------------------------------- médias spécialisés France
    src("Le Monde Cybercriminalité", "https://www.lemonde.fr/cybercriminalite/rss_full.xml", "fr", 3),
    src("LeMagIT", "https://www.lemagit.fr/rss/ContentSyndication.xml", "fr", 3, filter=True,
        urls=["https://www.lemagit.fr/rss/ContentSyndication.xml", "https://www.lemagit.fr/rss/Securite.xml"], domains=("cyber", "ia")),
    src("ZATAZ", "https://www.zataz.com/feed/", "fr", 3),
    src("Numerama Cyberguerre", "https://www.numerama.com/cyberguerre/feed/", "fr", 3),
    src("Next", "https://next.ink/feed/", "fr", 3, filter=True, domains=("cyber", "ia")),
    # ---------------------------------------------------------------- médias spécialisés international
    src("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "en", 3),
    src("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "en", 3),
    src("The Record", "https://therecord.media/feed", "en", 3),
    src("SecurityWeek", "https://www.securityweek.com/feed/", "en", 3),
    src("Krebs on Security", "https://krebsonsecurity.com/feed/", "en", 3),
    src("Ars Technica Security", "https://arstechnica.com/security/feed/", "en", 3, filter=True, domains=("cyber", "ia"),
        urls=["https://arstechnica.com/security/feed/", "https://arstechnica.com/tag/security/feed/"]),
    src("Have I Been Pwned (fuites)", "https://feeds.feedburner.com/HaveIBeenPwnedLatestBreaches", "en", 3),
    # ---------------------------------------------------------------- recherche (éditeurs, labos)
    src("Google Threat Intelligence", "https://cloudblog.withgoogle.com/topics/threat-intelligence/rss/", "en", 3),
    src("Google Security Blog", "https://blog.google/security/rss/", "en", 3),
    src("Google Project Zero", "https://projectzero.google/feed.xml", "en", 3,
        urls=["https://projectzero.google/feed.xml", "https://googleprojectzero.blogspot.com/feeds/posts/default"]),
    src("Microsoft Security Blog", "https://www.microsoft.com/en-us/security/blog/feed/", "en", 3),
    src("Cisco Talos", "https://blog.talosintelligence.com/rss/", "en", 3),
    src("Unit 42", "https://unit42.paloaltonetworks.com/feed/", "en", 3),
    src("Securelist (Kaspersky)", "https://securelist.com/feed/", "en", 3),
    src("Check Point Research", "https://research.checkpoint.com/feed/", "en", 3),
    src("Citizen Lab", "https://citizenlab.ca/feed/", "en", 3),
    # ================================================================ VEILLE IA
    # ---------------------------------------------------------------- laboratoires et éditeurs (annonces officielles)
    # Anthropic ne publie pas de flux : miroir automatique (github.com/Olshansk/rss-feeds) de anthropic.com/news et /research
    src("Anthropic", "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml", "en", 4, domains=("ia",)),
    src("Anthropic Research", "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml", "en", 4, domains=("ia",)),
    src("OpenAI", "https://openai.com/news/rss.xml", "en", 4, domains=("ia",)),
    src("Google DeepMind", "https://deepmind.google/blog/rss.xml", "en", 4, domains=("ia",)),
    src("Google IA (The Keyword)", "https://blog.google/innovation-and-ai/technology/ai/rss/", "en", 4, domains=("ia",),
        urls=["https://blog.google/innovation-and-ai/technology/ai/rss/", "https://blog.google/technology/ai/rss/"]),
    src("Mistral AI", "https://mistral.ai/news/rss", "en", 4, domains=("ia",)),
    # ---------------------------------------------------------------- médias IA français
    src("Le Monde IA", "https://www.lemonde.fr/intelligence-artificielle/rss_full.xml", "fr", 3, domains=("ia",)),
    src("ActuIA", "https://www.actuia.com/feed", "fr", 3, domains=("ia",)),
    # ---------------------------------------------------------------- médias IA internationaux
    src("Import AI", "https://jack-clark.net/feed/", "en", 2, domains=("ia",)),
    src("MIT Technology Review IA", "https://www.technologyreview.com/topic/artificial-intelligence/feed", "en", 3, domains=("ia",)),
    src("The Decoder", "https://the-decoder.com/feed/", "en", 3, domains=("ia",)),
    src("Simon Willison", "https://simonwillison.net/atom/everything/", "en", 2, filter=True, domains=("ia",)),
]
