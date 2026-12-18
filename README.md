# Batifact · Assistant des fiches support

L’assistant aide l’équipe support à retrouver ses procédures et à préparer de nouvelles fiches. Il peut lire une fiche à la demande du modèle, joindre une fiche choisie par le technicien et enregistrer un brouillon dans `fiches/`.

## Démarrer en local

Prérequis : Python 3.11 ou supérieur. Les commandes supposent que l’environnement virtuel est activé.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm install
SERVICE=simule python -m uvicorn assistant.web:creer_application --factory
```

`pip` installe les paquets Python listés dans `requirements.txt`. `npm` fait de même pour les paquets JavaScript du navigateur : il lit `package.json`, installe les versions notées dans `package-lock.json` et les place dans `node_modules/`, que Git ignore.

Ouvre [http://127.0.0.1:8000](http://127.0.0.1:8000). L’[interface OpenAPI](http://127.0.0.1:8000/docs) complète le [contrat HTTP](docs/api.md).

Le service simulé ne nécessite ni accès réseau ni clé. Il marque une pause de 0,6 s avant chaque réponse pour laisser voir la boucle avancer : `SIMULE_PAUSE_S=0` la supprime. Pour utiliser LiteLLM, copie `.env.example` en `.env`, renseigne la configuration et lance la même commande sans `SERVICE=simule`. La clé reste côté serveur.

Le serveur est prévu pour une exécution locale sur un seul processus. Les historiques sont conservés en mémoire jusqu’à l’arrêt du processus. Les fiches enregistrées restent sur disque.

## Essayer les parcours

| Dans la WebUI avec `SERVICE=simule` | Résultat |
| --- | --- |
| `lis modifier-taux-tva.md` | La réponse s’appuie sur la fiche. Ses titres et listes Markdown sont mis en forme. |
| Maj+Entrée, puis Entrée | Maj+Entrée ajoute une ligne, Entrée envoie le message. Trois points animent la réponse en attente. |
| Choisir une fiche et poser une question | La fiche est jointe à la demande transmise au service. |
| `écris essai-brouillon.md` (nom disponible) | Un brouillon apparaît dans `fiches/` et dans la liste des fiches. |
| Répéter `écris essai-brouillon.md` | La fiche reste inchangée. |
| `panne` | L’erreur s’affiche dans le fil et la question reste dans la zone de saisie. Une autre question reste possible. |

Après l’essai, supprime uniquement la fiche créée pour cet essai.

## Développement

- `assistant/conversation.py` : conversation et boucle d’appels d’outil, partagées entre les interfaces. `poser` est un générateur : il produit les événements du tour au fil de la boucle.
- `assistant/outils.py` : accès aux fiches et validation des opérations.
- `assistant/web.py` : API FastAPI et service des fichiers statiques de `web/`. La route des questions transmet les événements de `poser` en SSE (Server-Sent Events).
- `web/index.html` : structure de la page et `<template id="tour">`, cloné pour chaque message envoyé. La réponse de l’assistant rejoint le même tour dans le fil.
- `web/api.js` : appels HTTP. `poserQuestion` lit le flux SSE avec `fetch` et livre chaque événement dès son arrivée.
- `web/app.js` : raccordement des événements de la page et de ceux du flux.
- `web/global.css` : reset, palette, typographie, espacements et règles communes. Réutilise les propriétés de `:root` avec `var()`.
- `web/composants/<nom>/` : un dossier par composant. `<nom>.css` limite ses styles avec `@scope (.<nom>)`, la classe racine du composant dans le HTML. `<nom>.js`, quand il existe, remplit ou met à jour sa partie du DOM.
- `package.json` : paquets npm de l’interface. [marked](https://marked.js.org/) convertit le Markdown des réponses en HTML. [DOMPurify](https://github.com/cure53/DOMPurify) retire de ce HTML tout ce qui pourrait exécuter du code, ainsi que les images, qui feraient charger une adresse externe sans clic. Le message du technicien reste affiché avec `textContent`.
- La table d’import (`<script type="importmap">` dans `web/index.html`) associe chaque nom de paquet, comme `"marked"`, à son fichier servi sous `/modules/` depuis `node_modules/`. Le navigateur charge ces modules tels quels, sans étape de compilation.

```sh
SERVICE=simule python -m assistant
python -m pytest -q
```

Les [décisions d’architecture](docs/adr/) décrivent les choix techniques. L’[ADR 004](docs/adr/004-evenements-du-tour-en-sse.md) montre le trajet d’une question entre la WebUI, le serveur et le modèle. Commence par [BAT-1 : Montrer les appels d’outil pendant le tour](docs/tickets/BAT-1.md). Quand BAT-1 fonctionne, tu peux passer à [BAT-2 : Confirmer un écrasement depuis le navigateur](docs/tickets/BAT-2.md).

## Spécifications (JD)
Ajout effectués dans un nouveau fichier de [spécifications agiles](docs/bdd/specs.md) (1x user story, 4x critères d'acceptation, 2x critères d'accessibilité WCAG).