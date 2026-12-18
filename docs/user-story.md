# BAT-1 : Montrer les appels d’outil pendant le tour

**Demande :** Nadia Ferrand, responsable du support.

## Parcours

| Étape | Qui | Fait quoi |
| :---: | --- | --- |
| 1 | Technicien du support | Pose une question, par exemple « lis modifier-taux-tva.md ». |
| 2 | Assistant | Demande à lire ou à écrire une fiche. |
| 3 | Application | Ajoute dans le fil une ligne avec l’outil, la fiche si elle est connue et l’état « En cours ». |
| 4 | Assistant | Exécute la demande, ou la refuse. |
| 5 | Application | Met la même ligne à jour : « Exécuté » ou « Refusé ». |
| 6 | Technicien du support | Ouvre le détail de la ligne pour lire les arguments et le résultat. |
| 7 | Application | Affiche la réponse finale sous les lignes d’appel. |

Si aucun outil n’est nécessaire, les étapes 2 à 6 n’ont pas lieu.

## User story

En tant que technicien du support Batifact, je veux voir quelles fiches l’assistant consulte ou enregistre, au moment où il le fait, et ce qu’il refuse, afin de ne pas avoir à le déduire de sa réponse finale.

## Critères d’acceptation

| Étant donné… | Quand… | Alors… |
| --- | --- | --- |
| **CA1 – Appel en cours.** Le service simulé est lancé. | Le technicien envoie « lis modifier-taux-tva.md ». | Une ligne avec `lire_fiche`, la fiche `modifier-taux-tva.md` et l’état « En cours » apparaît entre la question et la réponse, avant la réponse finale. |
| **CA2 – Appel exécuté.** La ligne « En cours » de `lire_fiche` est affichée. | La lecture réussit. | La même ligne passe à « Exécuté ». Son détail montre les arguments et le contenu de la fiche transmis au modèle. |
| **CA3 – Appel refusé.** La fiche `essai-brouillon.md` existe déjà. | Le technicien envoie « écris essai-brouillon.md ». | La ligne `ecrire_fiche` passe à « Refusé ». Son détail montre le motif du refus et la fiche reste inchangée. |
| **CA4 – Tour sans appel.** Le technicien pose une question qui n’a besoin d’aucun outil, par exemple « Bonjour ». | L’assistant répond. | Seule la réponse apparaît dans le fil, sans ligne d’appel. |
| **CA5 – Clavier (WCAG 2.2, 2.1.1).** Une ligne d’appel est affichée et le technicien n’utilise que le clavier. | Il atteint la ligne avec Tab et appuie sur Entrée. | Le détail s’ouvre. Une nouvelle pression sur Entrée le referme. |
| **CA6 – Couleur (WCAG 2.2, 1.4.1).** Un appel est « En cours », « Exécuté » ou « Refusé ». | Le technicien lit le fil sans distinguer les couleurs. | L’état est écrit en toutes lettres sur la ligne. |

## Relecture

- Relu par : moi-même.