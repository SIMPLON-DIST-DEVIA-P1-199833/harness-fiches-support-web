# BAT-1

## User story 1
- En tant que... responsable d'équipe Batifact
- Je veux… voir le détail des appels outils et leurs erreurs éventuelles 
- Pour comprendre en profondeur si le système fonctionne. ».

## Critères d'acceptation

|Nom | Etant donné que... | Quand... | Alors... |
|---|---|---|---|
|Appel en cours|Un appel long est en cours|Je fais un autre appel sans que l'autre soit terminé|Les deux appels se finissent à leur rythme et le résultat de chacun s'inscrit graphiquement dans leur mini-rapports respectifs, dans l'ordre de demande de chacun|
|Appel executé|Une demande a fait un appel outil|L'appel est placé, puis retourné|Un mini-rapport s'affiche avec nom de l'outil, ses paramètres d'appel - au placement d'appel ; et un détail du résultat, à son retour|
|Appel refusé|Un appel outil malformé est placé ou tout autre refus du serveur (ex : `invalide` en mode simulé)|Cet appel part et revient en erreur du serveur|L'interface présente une erreur avec détails (dans le cas d'un appel outil malformé : l'outil et ses arguments tentés)|
|Tour sans appel|Je place une demande ne faisant appeler aucun outil (ex : `comment dire bonjour en anglais ?`)|Je reçois ma réponse|Il n'y a aucune mention d'appel outil ni d'erreur|


## Critères d'accessibilité
| Nom | Etant donné que... | Quand... | Alors... |
|---|---|---|---|
|[WCAG 2.1.1](https://www.w3.org/WAI/WCAG21/Understanding/keyboard.html)|Je n'utilise que le clavier pour naviguer|J'utilise les touches TABULATION, ESPACE (pour ouvrir/fermer), les lettres/accents pour rédiger des phrases, ENTREE|Je peux faire tout ce qu'une personne avec souris peut faire (saisir & envoyer des messages, naviguer aux différents résultats)|
|[WCAG 1.4.1](https://www.w3.org/WAI/WCAG21/Understanding/use-of-color)|Support daltonien|L'interface et tous ses symboles (de succès, d'erreur, de réflexion) se présente à moi|J'ai assez de contraste pour de la lisibilité et de détail en textes ou en forme d'icônes pour ne pas confondre des choses entre elles si je n'étais pas sensible aux couleurs|
