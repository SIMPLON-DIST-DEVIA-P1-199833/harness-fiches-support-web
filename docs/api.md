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

| Type | Données | Quand |
| --- | --- | --- |
| `reponse` | `texte` : réponse du modèle, en Markdown | Fin du tour. Le tour est ajouté à l’historique. |
| `erreur` | `message` : explication pour la personne | Le service d’IA n’a pas répondu ou la limite d’appels d’outil est atteinte. Le tour n’est pas ajouté à l’historique. |
| `appel` | `id` : identifiant de l'appel ; `outil` : nom de l'outil demandé ; `arguments` : arguments décodés | Juste avant l'exécution d'un outil. Le tour continue. |
| `resultat` | `id` : identifiant de l'appel correspondant ; `outil` : nom de l'outil ; `statut` : `execute` ou `refuse` ; `resultat` : texte renvoyé au modèle | Juste après l'exécution ou le refus de l'outil. Le tour continue. |
```text
event: reponse
data: {"type": "reponse", "texte": "Consulte la fiche modifier-taux-tva.md."}

```

Le flux se termine après `reponse` ou `erreur`. Un refus lors d’un appel d’outil fait partie du tour et ne produit pas d’erreur à lui seul. Une erreur ne garantit pas qu’aucune fiche n’a été créée avant l’arrêt. Le client ne renvoie pas automatiquement la demande.

### Appels d'outil

Un tour sans appel d'outil ne produit que `reponse`. Quand le modèle demande un outil, le serveur envoie `appel`, exécute l'outil ou le refuse, puis envoie `resultat`. La `reponse` arrive après le dernier `resultat`. Plusieurs appels se suivent : chaque `appel` est suivi de son `resultat` avant le suivant.

`resultat` reprend l'`id` de l'`appel` correspondant. Un client retrouve la ligne d'un appel grâce à cet identifiant et met son état à jour avec `statut` :

- `execute` : l'outil a été exécuté. `resultat` contient son résultat, par exemple le contenu de la fiche lue.
- `refuse` : l'outil n'a pas été exécuté (outil inconnu, arguments mal formés, accès refusé ou nombre maximal d'appels atteint). `resultat` contient le motif du refus.

`arguments` est la valeur JSON décodée, en général un objet. Si les arguments du modèle ne sont pas du JSON valide, il contient leur texte brut. Un JSON valide qui n'est pas un objet, par exemple une liste, il est transmis tel quel.

```text
event: appel
data: {"type": "appel", "id": "appel-12", "outil": "supprimer_fiche", "arguments": {"nom": "inconnu.md"}}

event: resultat
data: {"type": "resultat", "id": "appel-12", "outil": "supprimer_fiche", "statut": "refuse", "resultat": "Refusé : l’outil supprimer_fiche n’existe pas."}

```

Un refus ne produit pas d'`erreur`. Si la limite d'appels est atteinte, le dernier `resultat` a le statut `refuse`, puis l'événement `erreur` termine le flux sans `reponse`.