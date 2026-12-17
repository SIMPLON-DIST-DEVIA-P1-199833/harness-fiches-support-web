# Contrat HTTP

La page et l’API sont servies depuis la même origine. Les demandes envoyées à l’API sont en JSON.

| Méthode et route | Résultat |
| --- | --- |
| `GET /api/fiches` | `200` : liste triée des noms de fiches disponibles, en JSON. |
| `POST /api/conversations` | `201` : objet JSON `{ "id": "…" }` pour une nouvelle conversation. |
| `POST /api/conversations/{id}/questions` | `200` : flux `text/event-stream` des événements du tour. |

## Poser une question

Corps de la demande :

```json
{ "question": "Comment corriger le taux de TVA ?", "fiche": "modifier-taux-tva.md" }
```

`fiche` est facultatif et accepte `null`. Avant l’ouverture du flux, une fiche jointe refusée produit un `400`, une conversation inconnue un `404` et un corps de requête invalide un `422`. Ces erreurs sont en JSON, avec leur message dans `detail`.

## Événements du tour

Chaque événement comporte une ligne `event:` avec son type, une ligne `data:` avec un objet JSON, puis une ligne vide. Le champ `type` de l’objet répète le type de l’événement.

Les événements arrivent dans l’ordre de la boucle : pour chaque appel d’outil, un `appel` puis son `resultat`, et à la fin une `reponse` ou une `erreur`.

| Type | Données | Quand |
| --- | --- | --- |
| `appel` | `id` : identifiant de l’appel<br>`outil` : nom de l’outil, `lire_fiche` ou `ecrire_fiche`<br>`arguments` : objet JSON, ou le texte brut si le modèle a envoyé un JSON invalide | Le modèle demande un outil, avant son exécution. |
| `resultat` | `id` : le même que l’`appel`<br>`outil` : nom de l’outil<br>`statut` : `execute` ou `refuse`<br>`resultat` : texte renvoyé au modèle, contenu de la fiche ou motif du refus | Après l’exécution ou le refus de l’appel. |
| `reponse` | `texte` : réponse du modèle, en Markdown | Fin du tour. Le tour est ajouté à l’historique. |
| `erreur` | `message` : explication pour la personne | Le service d’IA n’a pas répondu ou la limite d’appels d’outil est atteinte. Le tour n’est pas ajouté à l’historique. |

`id` lie un `resultat` à son `appel`. Uunique que dans un tour : le client cherche l’appel correspondant dans le tour en cours.

Exemple, lecture refusée d’une fiche absente :

```text
event: appel
data: {"type": "appel", "id": "appel-1", "outil": "lire_fiche", "arguments": {"nom": "fiche-absente.md"}}

event: resultat
data: {"type": "resultat", "id": "appel-1", "outil": "lire_fiche", "statut": "refuse", "resultat": "Refusé : la fiche fiche-absente.md n’existe pas."}

event: reponse
data: {"type": "reponse", "texte": "Consulte la liste des fiches disponibles."}

```

Le flux se termine après `reponse` ou `erreur`. Un refus lors d’un appel d’outil fait partie du tour : il apparaît dans un `resultat` avec `statut` à `refuse` et ne produit pas d’erreur à lui seul. Une erreur ne garantit pas qu’aucune fiche n’a été créée avant l’arrêt. Le client ne renvoie pas automatiquement la demande.