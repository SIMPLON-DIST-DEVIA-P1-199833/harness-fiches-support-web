# BAT-1 reformulé : voir les appels d'outil pendant le tour

Ticket d'origine : [docs/tickets/BAT-1.md](https://github.com/kabweb712-hash/harness-fiches-support-web/blob/main/docs/tickets/BAT-1.md)

## Le besoin

Nadia, responsable du support, veut voir ce que fait l'assistant pendant qu'il prépare sa réponse : quelles fiches il consulte ou enregistre, au moment où il le fait, et quels appels le serveur refuse. Aujourd'hui, le fil n'affiche que la réponse finale : il faut deviner le reste à partir de ce texte.

Chaque appel d'outil doit donc apparaître dans le fil, entre la question et la réponse. Son détail montre les arguments envoyés par le modèle et le résultat renvoyé. 

## Parcours

Acteurs : la personne du support, l'assistant (page web et serveur) et le service d'IA (le modèle).

| Étape | Qui | Fait quoi |
|---|---|---|
| 1 | Technicien | Pose sa question dans la page |
| 2 | Assistant | Transmet la question au service d'IA |
| 3 | Service d'IA | Demande un outil, par exemple lire une fiche |
| 4 | Assistant | Ajoute une ligne dans le fil : l'outil, la fiche, état « En cours » |
| 5 | Assistant | Vérifie la demande, puis exécute l'outil ou la refuse |
| 6 | Assistant | Met à jour la même ligne : « Exécuté » ou « Refusé » |
| 7 | Technicien | Peut déplier le détail de la ligne, à la souris ou au clavier |
| 8 | Assistant | Renvoie le résultat au service d'IA ; les étapes 3 à 7 se répètent pour chaque appel |
| 9 | Service d'IA | Rédige la réponse finale |
| 10 | Assistant | Affiche la réponse sous les lignes d'appel |

## User story

En tant que responsable du support, je veux voir en direct quelles fiches l'assistant consulte ou enregistre, et ce qu'il a refusé, afin de ne pas avoir à le déduire de sa réponse finale.

## Critères d'acceptation

Les exemples utilisent le service simulé.

| # | Cas | Étant donné… | Quand… | Alors… |
|---|---|---|---|---|
| 1 | Appel en cours | Nadia est sur la page avec une conversation ouverte | Elle envoie « lis modifier-taux-tva.md » | Une ligne `lire_fiche` apparaît dans le fil avec l'état écrit « En cours », avant la réponse finale |
| 2 | Appel exécuté | La fiche `essai-brouillon.md` n'existe pas | Elle envoie « écris essai-brouillon.md » | Une ligne `ecrire_fiche` passe à « Exécuté », et la fiche apparaît ensuite dans la liste des fiches |
| 3 | Appel refusé | La fiche `fiche-absente.md` n'existe pas | Elle envoie « lis fiche-absente.md » | Une ligne `lire_fiche` passe à « Refusé » et non « Exécuté ». Son détail donne le motif du refus |
| 4 | Tour sans appel | Nadia pose une question qui n'appelle aucun outil | Elle l'envoie | Seule la réponse de l'assistant apparaît dans le fil, sans ligne d'appel |
| 5 | Clavier (WCAG 2.1.1) | Un appel est affiché dans le fil | Elle navigue avec Tab, puis déplie le détail | Le focus est visible sur la ligne, et le détail (arguments et résultat) s'ouvre sans souris avec seulement le clavier |
| 6 | Sans couleur (WCAG 1.4.1) | Des lignes « Exécuté » et « Refusé » sont dans le fil | Elle les lit avec les couleurs désactivées (par exemple, page en niveaux de gris) | Elle reconnaît chaque état grâce au texte écrit sur la ligne |

## Trajet de l'événement `appel`

```mermaid
sequenceDiagram
    participant M as Modèle
    participant P as poser (conversation.py)
    participant S as suivre_tour et format_sse (web.py)
    participant A as lireEvenements (api.js)
    participant U as suivreEvenement (app.js)
    participant T as afficherAppel (tour.js)
    M-->>P: demande l'outil lire_fiche
    Note over P: yield appel avec id, outil, arguments
    P-->>S: événement appel
    Note over P: l'outil est exécuté après le yield
    S-->>A: event appel, data JSON, ligne vide
    A-->>U: objet appel décodé
    U->>T: case appel
    Note over T: ajoute la ligne En cours
    P-->>S: yield resultat avec le même id
    S-->>A: event resultat
    A-->>U: objet resultat décodé
    Note over U: afficherResultat retrouve la ligne par son id
```

## Essais complémentaires (tests automatiques)

- `invalide` : une ligne passe à « Refusé » et son détail montre les arguments mal formés.
- `boucle` : les appels apparaissent un par un dans le fil, puis un message indique que la limite d'appels est atteinte.
- Le terminal affiche aussi chaque appel et son résultat.

## Aide de l'IA

Rédaction aidée par un assistant d'IA.
