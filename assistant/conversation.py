"""Cœur de l’assistant : la conversation et la boucle des appels d’outil."""

import json
from assistant import client, outils

CONSIGNES = """Tu es l’assistant de l’équipe support de Batifact, éditeur d’un logiciel de facturation pour artisans.
Réponds en français, brièvement, à partir des fiches de procédure, et cite la fiche utilisée.
Utilise lire_fiche pour consulter une fiche et ecrire_fiche pour enregistrer un brouillon de fiche.
Fiches disponibles : {fiches}"""


class LimiteAtteinte(Exception):
    """La question en cours s’arrête sur une limite fixée par l’équipe."""


def nouvelle_conversation(limites):
    """Renvoie la liste des messages d’une nouvelle conversation."""
    fiches = ", ".join(outils.lister_fiches(limites))
    # format remplace {fiches} dans CONSIGNES par la valeur donnée.
    return [{"role": "system", "content": CONSIGNES.format(fiches=fiches)}]


def joindre_fiche(nom, question, limites):
    """Renvoie la question suivie du contenu de la fiche jointe, ou lève AccesRefuse."""
    contenu = outils.lire_fiche(nom, limites)
    return f"{question}\n\nFiche jointe {nom} :\n\n{contenu}"


def poser(question, messages, service, modele, limites, confirmer, signaler):
    """Ajoute la question aux messages, exécute les appels d’outil et produit les événements du tour.

    Générateur : chaque yield transmet un événement à l’interface dès qu’il se produit.
    Le dernier est {"type": "reponse", "texte": ...}.
    """
    messages.append({"role": "user", "content": question})
    appels = 0
    while True:
        reponse = client.envoyer(service, modele, messages, outils.DEFINITIONS)
        message = reponse.choices[0].message
        messages.append(message.model_dump(exclude_none=True))  # objet du SDK converti en dictionnaire
        if not message.tool_calls:
            # yield transmet une valeur à la boucle qui lit poser, puis reprend au même endroit.
            # content vaut None sans texte : or "" donne alors ""
            yield {"type": "reponse", "texte": message.content or ""}
            return
        for appel in message.tool_calls:
            # BAT-1 : émets 'appel' avec l’identifiant, le nom de l’outil et ses arguments.
            yield {
                "type": "appel", 
                "id": appel.id, 
                "outil": appel.function.name, 
                "arguments": lire_arguments(appel),
            }
            appels += 1
            if appels > limites["appels_outil_max"]:
                statut = "refuse"
                resultat = "Non exécuté : nombre maximal d’appels d’outil atteint."
            else:
                statut, resultat = executer_et_signaler(appel, limites, confirmer, signaler)
            # BAT-1 : émets 'resultat' après la tentative, avec le même identifiant et son statut.
            yield {
                "type": "resultat", 
                "id": appel.id, 
                "outil": appel.function.name, 
                "statut" : statut,
                "resultat" : resultat,
            }
            messages.append({"role": "tool", "tool_call_id": appel.id, "content": resultat})
        if appels > limites["appels_outil_max"]:
            raise LimiteAtteinte(f"Question arrêtée : {limites['appels_outil_max']} appels d’outil au plus par question.")


def executer_et_signaler(appel, limites, confirmer, signaler):
    """Exécute un appel d’outil, signale l’opération à l’utilisateur et renvoie (statut, texte).
    Le statut vaut "execute" ou "refuse". Le texte est destiné au modèle."""
    try:
        resultat = outils.executer(appel, limites, confirmer)
    except outils.AccesRefuse as refus:
        signaler(str(refus))
        return "refuse", str(refus)
    signaler(f"Outil {appel.function.name} exécuté.")
    return "execute", resultat


def lire_arguments(appel):
    """Renvoie les arguments décodés, ou le texte brut s'ils ne sont pas du JSON valide"""
    try:
        return json.loads(appel.function.arguments)
    except json.JSONDecodeError:
        return appel.function.arguments
