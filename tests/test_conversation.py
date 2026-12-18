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
)


# lambda nom: False : petite fonction sans nom, qui refuse toujours l’écrasement.
def evenements(question, service, limites, messages=None, confirmer=lambda nom: False):
    """Pose la question et renvoie la liste de tous les événements produits."""
    # a if condition else b : la liste fournie, sinon une nouvelle conversation.
    messages = messages if messages is not None else conversation.nouvelle_conversation(limites)
    # list() parcourt le générateur jusqu’au bout, comme le ferait une boucle for.
    return list(conversation.poser(question, messages, service, "simule", limites, confirmer, signaler=lambda texte: None))


def poser(question, service, limites, messages=None, confirmer=lambda nom: False):
    """Pose la question et renvoie le texte de la réponse, dernier événement du tour."""
    return evenements(question, service, limites, messages, confirmer)[-1]["texte"]


def test_la_reponse_est_le_dernier_evenement(limites):
    service = ServiceSimule([texte("Bonjour.")])
    assert evenements("Bonjour", service, limites) == [{"type": "reponse", "texte": "Bonjour."}]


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


def test_un_appel_execute_produit_appel_puis_resultat_puis_reponse(limites):
    service = ServiceSimule([appel_outil("lire_fiche", nom="modifier-taux-tva.md"), texte("Voilà.")])
    produits = evenements("lis modifier-taux-tva.md", service, limites)
    assert [e["type"] for e in produits] == ["appel", "resultat", "reponse"]
    appel, resultat = produits[0], produits[1]
    assert resultat["id"] == appel["id"]
    assert resultat["statut"] == "execute"
    assert appel["outil"] == "lire_fiche"

def test_un_appel_refuse_produit_appel_puis_resultat_refuse_puis_reponse(limites):
    service = ServiceSimule([appel_outil("lire_fiche", nom="fiche-absente.md"), texte("Voilà.")])
    produits = evenements("lis fiche-absente.md", service, limites)
    assert [e["type"] for e in produits] == ["appel", "resultat", "reponse"]
    appel, resultat = produits[0], produits[1]
    assert resultat["id"] == appel["id"]
    assert resultat["statut"] == "refuse"
    assert "fiche-absente.md" in resultat["resultat"]