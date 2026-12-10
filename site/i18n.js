// Textes du site en français et en anglais. La langue est choisie en tête de page (index.html), avant le premier affichage :
// choix enregistré sur l'appareil, sinon français. Les textes fixes de la page portent data-i18n (texte)
// ou data-i18n-attr ("attribut:clé;…") ; app.js et le script de fin de page utilisent tx() pour le reste.
"use strict";
(() => {
  const S = {
    fr: {
      locale: "fr-FR",
      desc: "Veille personnelle cybersécurité et intelligence artificielle, sources françaises et anglaises vérifiées",
      chooseWatch: "Choisir la veille", views: "Vues", cats: "Catégories", sources: "Sources", menu: "Menu", pages: "Pages",
      cyber: "Cyber", ia: "IA", une: "À la une", tout: "Tout le fil", favoris: "Favoris",
      filters: "Filtres", period: "Période", importance: "Importance", language: "Langue des sources",
      p1: "24 h", p3: "3 j", p7: "7 j", p30: "30 j", sevAll: "Toutes", sevMajor: "Majeures", sevCrit: "Critiques",
      trusted: "Sources sûres", hideRead: "Masquer les lus", reset: "Réinitialiser",
      qCyber: "Rechercher un produit, une CVE, un groupe…", qIa: "Rechercher un modèle, une entreprise, un sujet…", search: "Rechercher",
      siteLang: "Langue du site", blur: "Flou du fond", blurOff: "Retirer le flou du fond", blurOn: "Flouter le fond",
      markAll: "Tout marquer lu", undo: "Annuler", undoTitle: "Remettre les articles dans leur état précédent",
      clock: "Heure actuelle", close: "Fermer", srcTitle: "État des sources",
      srcIntro: "Fiabilité de base : 4 pour une source officielle, 3 pour un média spécialisé ou une équipe de recherche, 2 pour un média généraliste filtré. Une actualité gagne un point si plusieurs sources la recoupent, et un autre si une source officielle ou le catalogue CISA des failles exploitées la confirme.",
      loadErr: "Impossible de charger les données ({0}).",
      minAgo: "il y a {0} min", hAgo: "il y a {0} h", today: "Aujourd'hui", yesterday: "Hier", updated: "Mise à jour {0}",
      dist: "Répartition sur 24 heures", activeOne: "{0} actif", activeMany: "{0} actifs", all: "Toutes",
      act7: "Activité sur 7 jours", story: "actualité", stories: "actualités", dayTitle: "{0} actualités, dont {1} {2}",
      hotCyber: "importantes", hotIa: "annonces officielles", allLegend: "toutes",
      vCyber: "Éditeurs les plus cités", vIa: "Acteurs les plus cités", gCyber: "Groupes et campagnes", gIa: "Modèles et produits cités", days7: "7 jours",
      translate: "Traduire en français", isNew: "Nouveau", details: "Détails", fav: "Favori", markUnread: "Marquer non lu", markRead: "Marquer lu", read: "Lu",
      crit: "Critique", exploited: "Exploitée", exploitedTitle: "Confirmée par le catalogue CISA des failles activement exploitées",
      offCyber: "Confirmé par une source officielle (CERT, agence publique)", offIa: "Annonce officielle (laboratoire, éditeur)",
      more: "Fiabilité {0}/5, {1}, article en {2}", source: "source", sourcesN: "sources", inFr: "français", inEn: "anglais",
      none: "Aucune actualité ne correspond.", prev: "Page précédente", next: "Page suivante", jump: "Aller à la page…", jumpAria: "Aller à une page", pageOf: "Page (1 à {0})",
      srcDown: "en panne", srcOk: "{0} sur {1} sources ont répondu à la dernière collecte, {2}.", srcErr: "État des sources indisponible.",
      thSource: "Source", thWatch: "Veille", thLang: "Langue", thRel: "Fiabilité", thCount: "Articles",
      c_failles: "Failles", c_attaques: "Attaques et fuites", c_menaces: "Menaces", c_justice: "Enquêtes et justice", c_reglementation: "Réglementation",
      c_recherche: "Recherche", c_autres: "Autres", c_modeles: "Modèles et produits", c_business: "Entreprises et marché",
      c_regulation: "Réglementation et société", c_securite: "Sécurité de l'IA", c_usages: "Usages et outils",
    },
    en: {
      locale: "en-GB",
      desc: "Personal cybersecurity and artificial intelligence watch, from trusted French and English sources",
      chooseWatch: "Choose a watch", views: "Views", cats: "Categories", sources: "Sources", menu: "Menu", pages: "Pages",
      cyber: "Cyber", ia: "AI", une: "Top stories", tout: "All news", favoris: "Favourites",
      filters: "Filters", period: "Period", importance: "Importance", language: "Source language",
      p1: "24 h", p3: "3 d", p7: "7 d", p30: "30 d", sevAll: "All", sevMajor: "Major", sevCrit: "Critical",
      trusted: "Trusted sources", hideRead: "Hide read", reset: "Reset",
      qCyber: "Search for a product, a CVE, a group…", qIa: "Search for a model, a company, a topic…", search: "Search",
      siteLang: "Site language", blur: "Background blur", blurOff: "Remove background blur", blurOn: "Blur the background",
      markAll: "Mark all read", undo: "Undo", undoTitle: "Restore the previous read state",
      clock: "Current time", close: "Close", srcTitle: "Source status",
      srcIntro: "Base reliability: 4 for an official source, 3 for a specialist outlet or a research team, 2 for a filtered general outlet. A story gains one point when several sources cover it, and another when an official source or the CISA catalogue of exploited vulnerabilities confirms it.",
      loadErr: "Could not load the data ({0}).",
      minAgo: "{0} min ago", hAgo: "{0} h ago", today: "Today", yesterday: "Yesterday", updated: "Updated {0}",
      dist: "Breakdown over 24 hours", activeOne: "{0} active", activeMany: "{0} active", all: "All",
      act7: "Activity over 7 days", story: "story", stories: "stories", dayTitle: "{0} stories, {1} {2}",
      hotCyber: "important", hotIa: "official announcements", allLegend: "all",
      vCyber: "Most cited vendors", vIa: "Most cited companies", gCyber: "Groups and campaigns", gIa: "Models and products cited", days7: "7 days",
      translate: "Translate to English", isNew: "New", details: "Details", fav: "Favourite", markUnread: "Mark unread", markRead: "Mark read", read: "Read",
      crit: "Critical", exploited: "Exploited", exploitedTitle: "Confirmed by the CISA catalogue of actively exploited vulnerabilities",
      offCyber: "Confirmed by an official source (CERT, public agency)", offIa: "Official announcement (lab, vendor)",
      more: "Reliability {0}/5, {1}, article in {2}", source: "source", sourcesN: "sources", inFr: "French", inEn: "English",
      none: "No matching stories.", prev: "Previous page", next: "Next page", jump: "Go to page…", jumpAria: "Go to a page", pageOf: "Page (1 to {0})",
      srcDown: "down", srcOk: "{0} of {1} sources responded to the last collection, {2}.", srcErr: "Source status unavailable.",
      thSource: "Source", thWatch: "Watch", thLang: "Language", thRel: "Reliability", thCount: "Articles",
      c_failles: "Vulnerabilities", c_attaques: "Attacks and leaks", c_menaces: "Threats", c_justice: "Law enforcement", c_reglementation: "Regulation",
      c_recherche: "Research", c_autres: "Other", c_modeles: "Models and products", c_business: "Business and market",
      c_regulation: "Regulation and society", c_securite: "AI safety", c_usages: "Uses and tools",
    },
  };
  const html = document.documentElement;
  let ui;
  try { ui = JSON.parse(localStorage.getItem("vc:ui")); } catch {}
  if (ui !== "fr" && ui !== "en") ui = "fr"; // français par défaut, tant que l'anglais n'a pas été choisi sur cet appareil
  const tx = (k, ...a) => String(S[window.UI][k] ?? S.fr[k] ?? k).replace(/\{(\d)\}/g, (_, i) => a[i] ?? "");
  // textes fixes de la page (ceux déjà présents dans le DOM sous root)
  const apply = (root = document) => {
    for (const el of root.querySelectorAll("[data-i18n]")) { const v = tx(el.dataset.i18n); if (el.textContent !== v) el.textContent = v; }
    for (const el of root.querySelectorAll("[data-i18n-attr]")) for (const p of el.dataset.i18nAttr.split(";")) {
      const [a, k] = p.split(":"); el.setAttribute(a, tx(k));
    }
    for (const b of root.querySelectorAll(".lng")) b.setAttribute("aria-checked", b.dataset.lang === window.UI);
    const m = document.querySelector('meta[name="description"]'); if (m) m.content = tx("desc");
  };
  Object.assign(window, { I18N: S, UI: ui, tx, i18nApply: apply });
  html.lang = ui;
})();
