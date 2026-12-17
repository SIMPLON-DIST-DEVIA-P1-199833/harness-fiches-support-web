## Besoin: harness fiches support web

Quand l’assistant travaille, je veux voir quelles fiches il consulte ou enregistre, au moment où il le fait, et ce qui a été refusé. Je ne veux pas le déduire de sa réponse.

## Parcours utilisateur

| Action de l’utilisateur | Ce que l’utilisateur voit |
|---|---|
| L’utilisateur saisit et envoie une question. Par exemple : `lis modifier-taux-tva.md`. | Sa question apparaît dans le fil de conversation. |
| Il attend le traitement de sa question. | Les appels d’outils apparaissent au fur et à mesure, dans l’ordre de leur traitement, avec le nom de l’outil, la fiche si elle est connue et l’état « En cours ». |
| Il suit le traitement de sa question. | La ligne correspondant à chaque appel est mise à jour avec l’état « Exécuté » ou « Refusé ». |
| Il ouvre le détail d’un appel au clavier ou à la souris. | Il peut consulter les arguments et le résultat lorsqu’il est disponible. |
| Il consulte la réponse finale. | La réponse de l’assistant apparaît dans le fil après les appels d’outils. |


## User Story
En tant que membre de l’équipe support de Batifact,

Je souhaite visualiser en temps réel les fiches consultées ou enregistrées par l’assistant ainsi que l’état de ses appels d’outils,

Afin de suivre les actions effectuées, identifier celles qui ont été refusées et comprendre le traitement de ma question sans avoir à le déduire de la réponse finale.

## Critères d’acceptation

| Critère | Étant donné | Quand | Alors |
|---|---|---|---|
| CA1 – Lecture | La fiche existe. | L’utilisateur saisit `lis modifier-taux-tva.md`. | L’appel `lire_fiche` apparaît en cours puis exécuté. Le détail affiche le contenu de la fiche. |
| CA2 – Écriture | Le nom du fichier est disponible. | L’utilisateur saisit `écris essai-brouillon.md`. | L’appel `ecrire_fiche` apparaît comme exécuté et le fichier est créé. |
| CA3 – Fichier existant | La fiche existe déjà. | L’utilisateur demande de créer la même fiche. | L’appel est refusé, la raison est affichée et le fichier reste inchangé. |
| CA4 – Fiche absente | La fiche n’existe pas. | L’utilisateur saisit `lis fiche-absente.md`. | L’appel apparaît comme refusé. |
| CA5 – Arguments invalides | Le service simulé est lancé. | L’utilisateur saisit `invalide`. | L’appel est refusé et le détail affiche les arguments invalides. |
| CA6 – Sans outil | Une question ne nécessite aucun outil. | L’utilisateur envoie sa question. | Seule la réponse apparaît après la question. |
| CA7 – Limite des appels | Le service simulé est lancé. | L’utilisateur saisit `boucle`. | Les appels apparaissent un par un, puis le message d’erreur de limite s’affiche. |
| CA8 – Clavier | L’utilisateur utilise uniquement le clavier. | Il envoie une question et ouvre le détail d’un refus. | Il peut consulter et fermer le détail sans souris. |

### Références WCAG 2.2

- CA3 : 2.1.1 – Clavier.
- CA4 : 1.4.1 – Utilisation de la couleur.




