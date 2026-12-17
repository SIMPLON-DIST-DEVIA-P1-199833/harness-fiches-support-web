# User Story

**En tant que** technicien,  
**je veux** voir en temps réel les appels d’outils effectués par l’assistant pendant son tour de réponse,  
**pour** suivre son raisonnement, comprendre ses actions et avoir un suivi précis de son avancement.

# Critères d’acceptation

## Appel en cours :
**Étant donné** que l'assistant a identifié un outil à utiliser pour répondre à une question,  
**Quand** il commence l'exécution de cet outil,  
**Alors** une ligne apparaît dans le fil de discussion indiquant le nom de l'outil avec l'état "En cours".

## Appel exécuté :
**Étant donné** qu'un appel d'outil a été initié par l'assistant,  
**Quand** l'exécution de cet outil réussit,  
**Alors** l'état de la ligne correspondante passe de "En cours" à "Exécuté" et le résultat est affiché.

## Appel refusé :
**Étant donné** qu'un appel d'outil a été initié par l'assistant,  
**Quand** l'exécution de cet outil échoue (ex: fiche inexistante ou droit refusé),  
**Alors** l'état de la ligne correspondante passe de "En cours" à "Refusé" et le motif du refus est affiché.

## Tour sans appel :
**Étant donné** qu'une question est posée à l'assistant,  
**Quand** l'assistant répond directement sans avoir besoin de consulter ou modifier de fiches,  
**Alors** aucune ligne d'outil n'apparaît dans le fil de discussion, seule la réponse finale est affichée.

## Accessibilité - Ouverture au clavier :
**Étant donné** que l'utilisateur navigue au clavier dans la conversation,  
**Quand** il se place sur une ligne d'appel d'outil et appuie sur la touche Espace ou Entrée,  
**Alors** le détail des arguments ou du résultat se déplie.

## Accessibilité - État sans couleur :
**Étant donné** que l'utilisateur consulte le fil de discussion,  
**Quand** un appel d'outil est terminé (exécuté ou refusé),  
**Alors** l'état est explicitement indiqué par du texte (ex: "Exécuté", "Refusé") afin que l'information soit compréhensible sans se fier uniquement à une couleur.