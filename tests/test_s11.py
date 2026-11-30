"""Semaine 11 : explication additive, dérive écoutant le vocabulaire, priorité par règles."""
import pandas as pd
import pytest

from incidents_app.derive import LOT_MINIMAL, comparer, signaux
from incidents_app.explication import expliquer
from incidents_app.priorite import prioriser


@pytest.fixture(scope="module")
def modele():
    from train import Configuration, construire_pipeline

    df = pd.read_csv("data/sample/tickets_sample.csv")
    return construire_pipeline(Configuration(min_df=1)).fit(df["Document"], df["Topic_group"])


def test_explication_exactement_additive(modele):
    e = expliquer("password expired cannot login vpn", modele)
    assert e["ecart_additivite"] < 1e-9
    assert e["contributions"] and all(" " not in c["terme"] for c in e["contributions"])


def test_explication_texte_inconnu_ne_donne_que_la_base(modele):
    e = expliquer("zzqx wvvk", modele)
    assert e["contributions"] == [] and e["marge"] == e["base"]


def test_signaux_hors_vocabulaire(modele):
    assert signaux(["password reset"], modele)["hors_vocabulaire"] < signaux(["zzqx wvvk"], modele)["hors_vocabulaire"]


def test_pas_d_alerte_sur_un_lot_trop_petit():
    ref = {"n": 100, "hors_vocabulaire": 0.0, "confiance_moyenne": 0.8, "taux_abstention": 0.2}
    lot = {"n": LOT_MINIMAL - 1, "hors_vocabulaire": 0.5, "confiance_moyenne": 0.8, "taux_abstention": 0.2}
    assert comparer(lot, ref)["alerte"] is False


@pytest.mark.parametrize("texte,categorie,niveau", [
    ("ransomware on the file server", "Storage", "P1"),
    ("account locked I cannot work", "Access", "P2"),
    ("urgent purchase of a laptop", "Purchase", "P3"),  # plafonné : un achat n'est pas bloquant
    ("request for training on excel", "Miscellaneous", "P4"),
    ("my screen looks a bit dim", "Hardware", "P3"),
])
def test_priorite_par_regles(texte, categorie, niveau):
    assert prioriser(texte, categorie)["niveau"] == niveau


@pytest.mark.parametrize("texte,francais", [
    ("Ma boîte mail est pleine, je ne peux plus envoyer de messages", True),
    ("La sauvegarde de cette nuit a échoué", True),
    ("my mailbox is full and I cannot send emails", False),
    ("need access to shared network drive folder permissions", False),
])
def test_detection_du_francais(texte, francais):
    from incidents_app.predict import langue_non_prise_en_charge

    assert langue_non_prise_en_charge(texte) is francais


def test_ticket_francais_part_chez_un_humain_avec_sa_raison(modele):
    from incidents_app.predict import predire

    r = predire("La sauvegarde de cette nuit a échoué", modele)
    assert (r["status"], r["raison"]) == ("A_VERIFIER", "langue")
