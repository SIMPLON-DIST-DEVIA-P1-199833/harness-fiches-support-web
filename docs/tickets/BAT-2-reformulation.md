# BAT-2 — Reformulation du besoin de Nadia

**Demandeuse :** Nadia Ferrand, responsable du support.
**Source :** [`BAT-2.md`](BAT-2.md).

## Parcours

| Étape | Qui | Fait quoi |
| :---: | --- | --- |
| 1 | Technicien | Saisit une demande visant une fiche existante, par exemple « écris essai-brouillon.md », et l'envoie depuis la page. |
| 2 | Application | Crée la ligne de la question dans le fil, envoie une seule requête `POST` et ouvre le flux SSE. |
| 3 | Serveur (harness) | Le modèle demande l'outil `ecrire_fiche` : le serveur émet l'événement `appel` (BAT-1), constate que la fiche existe, puis enregistre une proposition (nom, contenu proposé, empreinte de la fiche actuelle) **sans modifier le fichier**. |
| 4 | Serveur | Émet le `resultat` de l'appel (refus différé : la décision appartient à la personne, la ligne d'appel garde son badge), puis l'événement `confirmation` avec l'`id` de la proposition et le `nom` de la fiche. |
| 5 | Application | Affiche, dans le tour, une demande nommant la fiche et proposant deux boutons : **Écraser** et **Garder**. La réponse finale du modèle s'affiche ensuite dans le même tour. |
| 6 | Technicien | Décide lui-même, à la souris ou au clavier, d'écraser ou de garder la fiche. |
| 7 | Application | Envoie la décision par une seconde requête `POST …/propositions/{id}` (le flux SSE ne va que du serveur vers le navigateur, ADR 003). |
| 8 | Serveur | Vérifie que la proposition appartient à cette conversation, qu'elle n'a pas déjà été appliquée et que la fiche n'a pas changé depuis la proposition (empreinte). Il applique la décision **une seule fois**, ajoute la décision à l'historique de la conversation — sans interroger le modèle — et renvoie le résultat en JSON. |
| 9 | Application | Les boutons disparaissent ; une ligne sous la réponse indique que la fiche a été remplacée ou gardée. |

## User story

> **En tant que** responsable du support Batifact, **je veux** décider moi-même depuis le navigateur de remplacer ou de garder une fiche existante quand l'assistant propose de l'écraser, **pour** qu'aucun écrasement ne se fasse sans mon accord explicite et que je garde le contrôle des fiches support, comme dans le terminal.

## Critères d'acceptation

| Étant donné… | Quand… | Alors… |
| :---: | --- | --- |
| **Création sans confirmation.** Une demande `écris essai-brouillon.md` avec un nom disponible et le service simulé | L'assistant enregistre la fiche | La fiche est créée, **sans** demande de confirmation ; aucun événement `confirmation` n'apparaît. |
| **Proposition d'écrasement.** Une demande visant une fiche existante | L'assistant veut l'écraser | Le fichier reste **inchangé** tant que la personne n'a pas décidé ; le fil montre le badge de l'appel, puis une demande nommant la fiche avec les boutons **Écraser** et **Garder**. |
| **Décision « Écraser ».** Une proposition en attente | Le technicien clique Écraser (souris ou clavier) | La fiche contient le contenu proposé ; les boutons disparaissent et le fil indique, sous la réponse, que la fiche a été **remplacée**. |
| **Décision « Garder ».** Une proposition en attente | Le technicien clique Garder (souris ou clavier) | La fiche est **inchangée** ; les boutons disparaissent et le fil indique qu'elle a été **gardée**. |
| **Fiche modifiée entre-temps.** Une proposition en attente, et le fichier a été modifié sur disque depuis | Le technicien envoie sa décision | La décision est refusée (**409**) avec un motif, et la fiche n'est **pas** écrasée. |
| **Double décision.** Une proposition déjà décidée | La même décision est renvoyée une seconde fois | La seconde reçoit un **409** ; rien n'est réappliqué. |
| **Proposition étrangère.** Une proposition d'une autre conversation, ou un identifiant inconnu | Le technicien (ou un client) envoie la décision | Réponse **404**, aucune fiche touchée. |
| **Décision invalide.** Une proposition en attente | Le corps de la demande ne vaut ni `ecraser` ni `garder` | Réponse **422**, la proposition reste en attente. |
| **Question suivante.** Une décision a été appliquée | Le technicien pose la question suivante | L'historique transmis au modèle **mentionne la décision** (fiche remplacée ou gardée). |
| **Accessibilité — clavier (WCAG 2.2 · 2.1.1).** Une demande de confirmation affichée | L'utilisateur atteint les boutons avec Tab et active Écraser ou Garder avec Entrée/Espace | La décision est prise sans souris ; après disparition des boutons, le focus revient à la zone de saisie. |
| **Terminal inchangé.** La même demande dans l'interface terminal | L'assistant veut écraser une fiche existante | Le terminal garde sa confirmation interactive habituelle, sans passer par le navigateur. |

## Relecture

- Relu par : Wetzstein Anthony
