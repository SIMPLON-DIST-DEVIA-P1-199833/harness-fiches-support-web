# BAT-1 — Reformulation du besoin de Nadia

**Demandeuse :** Nadia Ferrand, responsable du support.
**Source :** [`BAT-1.md`](BAT-1.md).

## Parcours

| Étape | Qui | Fait quoi |
| :---: | --- | --- |
| 1 | Technicien | Saisit une question, par exemple « lis modifier-taux-tva.md », et l'envoie depuis la page. |
| 2 | Application | Crée la ligne de la question dans le fil, envoie une seule requête `POST` et ouvre le flux SSE. |
| 3 | Serveur (harness) | Envoie la conversation au modèle et reçoit une demande d'outil `lire_fiche`. |
| 4 | Serveur | Émet l'événement `appel` (identifiant, outil, arguments) avant l'exécution. |
| 5 | Application | Ajoute une ligne « En cours » entre la question et la réponse : outil, fiche si connue, attente. |
| 6 | Serveur | Vérifie les limites, exécute l'outil ou le refuse, puis émet `resultat` avec le même identifiant. |
| 7 | Application | Retrouve la ligne par son identifiant et affiche « Exécuté » ou « Refusé : motif ». |
| 8 | Serveur | Renvoie le résultat au modèle, reçoit sa réponse et émet `reponse`. |
| 9 | Application | Affiche la réponse dans le même tour, retire l'attente. |

Entre la réception de `appel` et celle de `resultat`, le fil affiche **une seule ligne « En cours »**, sans arguments, sans résultat et sans réponse finale.

## User story

> **En tant que** responsable du support Batifact, **je veux** voir, pendant que l'assistant travaille, quelles fiches il consulte ou enregistre et ce qui a été refusé, **pour** ne pas avoir à le déduire de sa réponse finale.

## Critères d'acceptation

| Étant donné… | Quand… | Alors… |
| --- | --- | --- |
| **Appel en cours.** Une question `lis modifier-taux-tva.md` et le service simulé | L'assistant lance l'outil de lecture | Le fil affiche une ligne **« En cours »** avec le nom de l'outil `lire_fiche` et la fiche `modifier-taux-tva.md`, avant la réponse finale |
| **Appel exécuté.** Cette ligne « En cours » | La lecture réussit et `resultat` arrive avec le même identifiant et le statut `execute` | La même ligne passe à **« Exécuté »** ; son détail contient les arguments et le contenu de la fiche transmis au modèle |
| **Appel refusé.** Une lecture refusée, par exemple `lis fiche-absente.md` | `resultat` arrive avec le statut `refuse` | La ligne passe à **« Refusé : motif »**, la fiche reste inchangée et la réponse finale s'affiche après |
| **Tour sans appel.** Une question qui ne déclenche aucun appel d'outil | Le tour se termine | Seule la réponse apparaît dans le fil, sans aucune ligne d'appel |
| **Accessibilité — clavier (WCAG 2.2 · 2.1.1).** Une ligne d'appel avec son détail | L'utilisateur atteint le résumé avec Tab et presse Entrée ou Espace | Le détail (arguments ou motif de refus) s'ouvre sans souris |
| **Accessibilité — couleur (WCAG 2.2 · 1.4.1).** Un appel en cours, exécuté ou refusé | L'état est affiché dans le fil | Il est indiqué par un texte explicite (« En cours », « Exécuté », « Refusé ») et reste compréhensible sans se fier à la couleur |

## Relecture

- Relu par : Wetzstein Anthony.

