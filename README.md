# Veille

Deux veilles personnelles (FR/EN) sur le même site, cybersécurité et intelligence artificielle, mises à jour toutes les heures : **https://daxow.github.io/veille/**

[![Le site Veille : menu, articles à la une et modules d’activité de la semaine](site/icons/preview.webp)](https://daxow.github.io/veille/)

## Fonctionnement

- Cyber : sources officielles (CERT-FR, ANSSI, Cybermalveillance, Europol, NCSC, catalogue KEV de la CISA), médias spécialisés (BleepingComputer, The Record, The Register, Wired…) et équipes de recherche (Google, Microsoft, Talos, Unit 42, Check Point…).
- IA : laboratoires (OpenAI, Anthropic, Google DeepMind, Mistral AI…) et médias spécialisés français et internationaux.
- 40 sources choisies pour l'essentiel, listées dans `collector/sources.py` avec leur veille. Chaque article est rangé dans une seule veille, d'après sa source et son titre.
- Les articles sur un même sujet sont regroupés, y compris entre le français et l'anglais.
- Titres et résumés sont traduits automatiquement dans l'autre langue par un modèle de langue ouvert (Gemma 4, exécuté dans GitHub Actions avec llama.cpp, gratuit et sans clé), en gardant les termes techniques en anglais.
- Chaque actualité reçoit une catégorie, une gravité et une note de fiabilité sur 5 (source officielle, recoupement, exploitation confirmée).
- L'historique couvre 30 jours.
- GitHub Actions lance la collecte toutes les heures et publie le site sur GitHub Pages. Le dépôt ne garde qu'un seul commit.

## Utilisation

- Bascule Cyber / IA en haut du menu, même mise en page pour les deux.
- Bouton FR / EN en haut de page : tout le site, articles compris, passe en français ou en anglais.
- Vues : À la une (par importance), Tout le fil (par date), Favoris ; filtres et recherche. Un point signale les articles pas encore vus.
- Installable comme une app : sur téléphone, « Ajouter à l'écran d'accueil ».

## Alertes push (optionnel)

Abonne-toi à un sujet secret dans l'app [ntfy](https://ntfy.sh), puis ajoute ce sujet dans le secret `NTFY_TOPIC` du dépôt (Settings → Secrets → Actions). Tu recevras alors une notification pour chaque faille exploitée ou alerte critique fiable.

## Structure

- `collector/` : collecte des flux (`collect.py`), liste des sources (`sources.py`), classement (`classify.py`), alertes push (`notify.py`), traduction FR/EN (`translate.py`) et page pré-remplie au déploiement (`prerender.mjs`).
- `site/` : le site (HTML, CSS, JS, textes FR/EN dans `i18n.js`, service worker), avec `icons/`, `bg/` (fond d'écran) et `fonts/`.
- `tests/` : tests du collecteur et du classement, avec un jeu de référence relu à la main.
- `.github/workflows/update.yml` : collecte horaire et publication.

## En local

```sh
pip install -r requirements.txt
python collector/collect.py && cp -r data site/ && python -m http.server -d site
```
