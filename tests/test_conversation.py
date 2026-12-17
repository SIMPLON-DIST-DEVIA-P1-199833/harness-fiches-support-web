import pytest

from assistant import client, conversation

# Entre parenthèses, un import peut s’écrire sur plusieurs lignes.
from assistant.service_simule import (
    ServiceSimule,
    appel_outil,
    cle_refusee,
    delai_depasse,
    panne,
    texte,
    appel_mal_forme,
)


# lambda nom: False : petite fonction sans nom, qui refuse toujours l’écrasement.
def evenements(question, service, limites, messages=None, confirmer=lambda nom: False):
    """Pose la question et renvoie la liste de tous les événements produits."""
    # a if condition else b : la liste fournie, sinon une nouvelle conversation.
    messages = (
        messages
        if messages is not None
        else conversation.nouvelle_conversation(limites)
    )
    # list() parcourt le générateur jusqu’au bout, comme le ferait une boucle for.
    return list(
        conversation.poser(
            question,
            messages,
            service,
            "simule",
            limites,
            confirmer,
            signaler=lambda texte: None,
        )
    )


def poser(question, service, limites, messages=None, confirmer=lambda nom: False):
    """Pose la question et renvoie le texte de la réponse, dernier événement du tour."""
    return evenements(question, service, limites, messages, confirmer)[-1]["texte"]


def test_la_reponse_est_le_dernier_evenement(limites):
    service = ServiceSimule([texte("Bonjour.")])
    assert evenements("Bonjour", service, limites) == [
        {"type": "reponse", "texte": "Bonjour."}
    ]


def test_garde_l_historique(limites):
    service = ServiceSimule([texte("Bonjour."), texte("Toujours là.")])
    messages = conversation.nouvelle_conversation(limites)
    poser("Bonjour", service, limites, messages)
    poser("Tu te souviens ?", service, limites, messages)
    contenus = [m["content"] for m in service.requetes[1]["messages"]]
    assert "Bonjour" in contenus and "Bonjour." in contenus


@pytest.mark.parametrize("erreur", [panne(), delai_depasse(), cle_refusee()])
def test_une_panne_du_service_produit_un_message(limites, erreur):
    with pytest.raises(client.ServiceIndisponible):
        poser("Bonjour", ServiceSimule([erreur]), limites)


def test_la_question_s_arrete_apres_le_nombre_maximal_d_appels(limites):
    limites["appels_outil_max"] = 3
    service = ServiceSimule([appel_outil("lire_fiche", nom="modifier-taux-tva.md")] * 4)
    messages = conversation.nouvelle_conversation(limites)
    with pytest.raises(conversation.LimiteAtteinte):
        poser("Boucle", service, limites, messages)
    assert len(service.requetes) == 4
    assert messages[-1]["role"] == "tool"


def test_executed_call_gives_appel_then_resultat_then_reponse(limites):
    service = ServiceSimule(
        [appel_outil("lire_fiche", nom="modifier-taux-tva.md"), texte("Done")]
    )
    events = evenements("Read the file", service, limites)
    assert [event["type"] for event in events] == ["appel", "resultat", "reponse"]
    call, result = events[0], events[1]
    assert call["arguments"] == {"nom": "modifier-taux-tva.md"}
    # Same id for result and its call
    assert result["id"] == call["id"]
    assert result["statut"] == "execute"
    # result > text sent back to model > file content
    assert "Modifier le taux de TVA" in result["resultat"]


def test_missing_file_gives_refused_resultat(limites):
    service = ServiceSimule(
        [appel_outil("lire_fiche", nom="fiche-absente.md"), texte("Done")]
    )
    events = evenements("Read the file", service, limites)
    assert events[1]["type"] == "resultat"
    assert events[1]["statut"] == "refuse"


def test_invalid_arguments_sent_as_raw_text_then_refused(limites):
    service = ServiceSimule([appel_mal_forme("lire_fiche", '{"nom": '), texte("Done")])
    events = evenements("Read the file", service, limites)
    # Not valid Jayson
    assert events[0]["arguments"] == '{"nom": '
    assert events[1]["statut"] == "refuse"
