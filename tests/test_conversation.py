import pytest

from assistant import client, conversation

# Entre parenthèses, un import peut s’écrire sur plusieurs lignes.
from assistant.service_simule import (
    ServiceSimule,
    appel_mal_forme,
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


def test_appel_puis_resultat_puis_reponse(limites):
    service = ServiceSimule(
        [appel_outil("lire_fiche", nom="modifier-taux-tva.md"), texte("Voir la fiche.")]
    )
    liste = evenements("lis modifier-taux-tva.md", service, limites)
    assert [e["type"] for e in liste] == ["appel", "resultat", "reponse"]
    appel, resultat, _ = liste
    assert appel["outil"] == "lire_fiche"
    assert appel["arguments"] == {"nom": "modifier-taux-tva.md"}
    assert resultat["id"] == appel["id"]
    assert resultat["statut"] == "execute"
    assert "Modifier le taux de TVA" in resultat["resultat"]


def test_une_fiche_absente_est_refusee(limites):
    service = ServiceSimule(
        [appel_outil("lire_fiche", nom="fiche-absente.md"), texte("Introuvable.")]
    )
    appel, resultat, _ = evenements("lis fiche-absente.md", service, limites)
    assert resultat["id"] == appel["id"]
    assert resultat["statut"] == "refuse"


def test_des_arguments_mal_formes_restent_du_texte(limites):
    service = ServiceSimule(
        [appel_mal_forme("lire_fiche", '{"nom": '), texte("Arguments invalides.")]
    )
    appel, resultat, _ = evenements("invalide", service, limites)
    assert appel["arguments"] == '{"nom": '
    assert resultat["statut"] == "refuse"


def test_une_ecriture_refusee_ne_modifie_pas_la_fiche(limites):
    fiche = limites["dossier_fiches"] / "modifier-taux-tva.md"
    avant = fiche.read_text(encoding="utf-8")
    service = ServiceSimule(
        [
            appel_outil("ecrire_fiche", nom="modifier-taux-tva.md", contenu="Autre"),
            texte("Refusé."),
        ]
    )
    _, resultat, _ = evenements("écris modifier-taux-tva.md", service, limites)
    assert resultat["statut"] == "refuse"
    assert fiche.read_text(encoding="utf-8") == avant
