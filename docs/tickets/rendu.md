## BAT-1 : montrer les appels d’outil pendant le tour + BAT-2 : confirmer un écrasement depuis le navigateur

### Ticket reformulé

- [BAT-1-reformulation.md](docs/tickets/BAT-1-reformulation.md) : parcours en 9 étapes, user story (« voir, pendant que l’assistant travaille, quelles fiches il consulte ou enregistre et ce qui a été refusé »), critères d’acceptation (en cours / exécuté / refusé, tour sans appel, clavier WCAG 2.2 §2.1.1, état lisible sans la couleur §1.4.1).
- [BAT-2-reformulation.md](docs/tickets/BAT-2-reformulation.md) : parcours en 9 étapes, user story (« décider moi-même depuis le navigateur de remplacer ou de garder une fiche existante »), critères d’acceptation (création sans confirmation, proposition sans modification du fichier, Écraser/Garder, 409 si fiche modifiée ou décision déjà appliquée, 404 si proposition étrangère, 422 si décision invalide, historique mentionnant la décision, clavier, terminal inchangé).

### Schéma du trajet d’un événement

D’après l’[ADR 004](docs/adr/004-evenements-du-tour-en-sse.md) :

```mermaid
sequenceDiagram
    participant W as WebUI
    participant S as Serveur (harness)
    participant M as LiteLLM et modèle
    W->>S: POST /questions
    S-->>W: 200, en-têtes text/event-stream
    S->>M: messages et définitions des outils
    M-->>S: appel d’outil lire_fiche
    Note over S: exécute l’outil dans les limites fixées
    S->>M: messages et résultat de l’outil
    M-->>S: texte de la réponse
    S-->>W: event: reponse
    Note over W,S: fin du flux, la connexion se ferme
```

Chaîne concrète dans le code :

```text
BAT-1 : poser() yield appel/resultat -> format_sse() (assistant/web.py) -> StreamingResponse
        -> lireEvenements() (web/api.js) -> for await (web/app.js) -> addCall()/updateCall() (web/composants/tour/tour.js)
BAT-2 : … -> resultat (refus différé) -> confirmation {id, nom} -> tour.js affiche Écraser/Garder
        -> POST /api/conversations/{id}/propositions/{id} {decision} (web/api.js, sans rappeler le modèle)
```

Le modèle n’accède jamais aux fiches : il demande un outil, le serveur vérifie, exécute et renvoie le résultat au modèle. Le flux SSE ne va que du serveur vers le navigateur, donc la décision de la personne passe par une seconde requête HTTP.

### Démarche

1. Reformulation des tickets BAT-1 puis BAT-2 (parcours, user story, critères d’acceptation) avant de coder.
2. Lecture de l’ADR 004, du contrat HTTP (`docs/api.md`) et du cœur partagé (`assistant/conversation.py`, générateur `poser`).
3. BAT-1 côté serveur : émission d’un événement `appel` avant chaque outil et d’un `resultat` après, avec le même `id` ; arguments mal formés transmis bruts puis refusés.
4. BAT-1 côté client : une ligne « En cours » par appel dans le tour, mise à jour en « Exécuté » / « Refusé : motif » à la réception du `resultat`, détail dépliable au clavier (`<details>`), même affichage dans le terminal.
5. BAT-2 : le serveur enregistre une proposition (nom, contenu proposé, empreinte de la fiche actuelle) sans modifier le fichier, émet l’événement `confirmation`, et la WebUI affiche Écraser/Garder dans le tour ; la décision revient par `POST …/propositions/{id}`.
6. Tests à chaque étape : `tests/test_conversation.py` (séquence d’événements du générateur) et `tests/test_web.py` (flux SSE et route de décision), plus vérification manuelle avec le service simulé.

### Choix de code

- **Événements plutôt qu’une réponse finale unique** : `poser` reste un générateur partagé navigateur/terminal ; seul le transport diffère (SSE côté web).
- **Proposition + empreinte plutôt qu’un réenvoi de la question** : la décision ne rappelle pas le modèle, elle est appliquée une seule fois (409 si déjà décidée ou si la fiche a changé sur disque depuis la proposition, 404 si proposition inconnue ou d’une autre conversation, 422 si `decision` invalide), puis ajoutée à l’historique de la conversation.
- **Deux templates dans `web/index.html`** : le tour de conversation et le bloc de décision (Écraser/Garder), clonés/remplis par `web/composants/tour/tour.js` ; les boutons disparaissent après décision et le focus revient à la zone de saisie.
- **Terminal inchangé** : la confirmation interactive du terminal passe toujours par le même point d’entrée (`confirmer` dans `assistant/outils.py` / `assistant/interface.py`).

### Essais à rejouer

Vérifié le 18/12/2026, commandes du README :

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm install
SERVICE=simule python -m uvicorn assistant.web:creer_application --factory
```

Puis sur http://127.0.0.1:8000 (service simulé, aucun réseau ni clé) :

| Question / action | Résultat observé |
| --- | --- |
| `lis modifier-taux-tva.md` | `appel` → `resultat execute` → `reponse` ; ligne « Exécuté » |
| `lis fiche-absente.md` | `appel` → `resultat refuse` (motif affiché) → `reponse` |
| `écris essai-brouillon.md` (nom libre) | fiche créée, aucun événement `confirmation` |
| `écris <fiche existante>` | `appel` → `resultat` → `confirmation` → `reponse` ; fichier inchangé tant qu’aucune décision |
| Bouton **Garder** (souris ou Tab+Entrée) | fiche inchangée, boutons retirés, mention « gardée » sous la réponse |
| Bouton **Écraser** | fiche remplacée par le contenu proposé, mention « remplacée » |
| Renvoyer la même décision | 409, rien n’est réappliqué |
| `panne` | événement `erreur`, la question reste dans la zone de saisie |
| `python -m pytest -q` | **40 tests passent** (1 warning de dépréciation OpenTelemetry sans rapport) |

Après l’essai `écris essai-brouillon.md`, supprimer uniquement la fiche créée pour cet essai.
