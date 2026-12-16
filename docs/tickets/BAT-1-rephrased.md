# BAT-1 reformulé : voir les appels d’outil pendant le tour

Ticket d’origine : [BAT-1](BAT-1.md).

## Le besoin

Nadia Ferrand, responsable du support, veut voir ce que fait l’assistant pendant qu’il prépare sa réponse : quelles fiches il lit ou enregistre, au moment où il le fait, et ce qui a été refusé. Aujourd’hui, le fil n’affiche que la réponse finale. Il faut deviner le reste à partir de cette réponse.

Chaque appel d’outil apparaît donc dans le fil, entre la question et la réponse. Son détail montre les arguments envoyés par le modèle et le résultat qui lui est renvoyé. La confirmation d’un écrasement depuis le navigateur n’en fait pas partie : c’est le ticket [BAT-2](BAT-2.md).

## Parcours

Acteurs : le **technicien du support**, l’**assistant** (la page web et le serveur) et le **service d’IA** (le modèle, joint par la passerelle LiteLLM).

| Étape | Qui | Fait quoi |
| :---: | --- | --- |
| 1 | Technicien | Pose sa question dans la page |
| 2 | Assistant | Transmet la question au service d’IA |
| 3 | Service d’IA | Demande un outil, par exemple lire une fiche |
| 4 | Assistant | Ajoute une ligne dans le fil : l’outil, la fiche, état « En cours » |
| 5 | Assistant | Vérifie la demande, puis exécute l’outil ou le refuse |
| 6 | Assistant | Met à jour la même ligne : « Exécuté » ou « Refusé » |
| 7 | Technicien | Peut déplier le détail de la ligne, à la souris ou au clavier |
| 8 | Assistant | Renvoie le résultat au service d’IA. Les étapes 3 à 7 se répètent pour chaque appel |
| 9 | Service d’IA | Rédige la réponse finale |
| 10 | Assistant | Affiche la réponse sous les lignes d’appel |

## User story

> **En tant que** technicien du support, **je veux** voir dans le fil les fiches que l’assistant lit ou enregistre, au moment où il le fait, et si chaque opération a marché ou a été refusée, **pour** ne pas avoir à le deviner dans sa réponse.

## Critères d’acceptation

Les exemples utilisent le service simulé.

| # | Cas | Situation<br>*Étant donné…* | Action<br>*Quand…* | Résultat attendu<br>*Alors…* |
| :---: | --- | --- | --- | --- |
| 1 | Appel en cours | Le technicien a demandé `lis modifier-taux-tva.md` | L’assistant a demandé la fiche, mais la lecture n’est pas terminée | Une ligne `lire_fiche` indique la fiche et l’état « En cours » |
| 2 | Appel exécuté | La fiche `modifier-taux-tva.md` existe | Le technicien demande `lis modifier-taux-tva.md` | La ligne `lire_fiche` passe à « Exécuté » avant la réponse. Son détail montre le contenu de la fiche transmis au modèle |
| 3 | Appel refusé | La fiche `fiche-absente.md` n’existe pas | Le technicien demande `lis fiche-absente.md` | La ligne `lire_fiche` passe à « Refusé ». Son détail montre le motif du refus |
| 4 | Tour sans appel | La question ne demande aucun outil | Le technicien pose sa question | Seules la question et la réponse apparaissent, sans ligne d’appel |
| 5 | Clavier (WCAG 2.1.1) | Une ligne refusée est dans le fil | Le technicien n’utilise que le clavier | Il atteint la ligne avec Tab et déplie son détail avec Entrée ou Espace |
| 6 | Sans couleur (WCAG 1.4.1) | Des lignes « Exécuté » et « Refusé » sont dans le fil | Le technicien les regarde sans tenir compte des couleurs (par exemple, page affichée en niveaux de gris) | Il reconnaît chaque état grâce au texte écrit sur la ligne |
| 7 | Écrasement refusé | La fiche `essai-brouillon.md` existe déjà | Le technicien demande `écris essai-brouillon.md` | La ligne `ecrire_fiche` passe à « Refusé » avec le motif. La fiche est inchangée |
| 8 | Fiche jointe | Le technicien joint une fiche depuis le formulaire | Il pose sa question | Aucune ligne d’appel n’est ajoutée pour cette fiche |
| 9 | Terminal | L’assistant est lancé dans le terminal | Le technicien demande `lis modifier-taux-tva.md` | Le terminal affiche l’appel, puis son résultat |
| 10 | Plusieurs appels | L’assistant enchaîne plusieurs appels | Le technicien demande `boucle` | Les lignes apparaissent une à une, dans l’ordre, puis le message de limite s’affiche |