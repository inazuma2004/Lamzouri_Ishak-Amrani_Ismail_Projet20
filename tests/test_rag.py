"""Mini-RAG (semaine 9) : découpage, citation « document > section », recherche hybride, refus."""
from __future__ import annotations

from pathlib import Path

import pytest

from incidents_app.rag import DEFAULT_RUNBOOKS_DIR, MiniRAG, decouper, score_lexical

CATEGORIES = {"Access", "Administrative rights", "HR Support", "Hardware",
              "Internal Project", "Miscellaneous", "Purchase", "Storage"}


@pytest.fixture(scope="module")
def rag(tmp_path_factory):
    return MiniRAG(persist_directory=str(tmp_path_factory.mktemp("chroma"))).charger_ou_indexer()


# --- découpage : du texte, vérifiable sans modèle ---

def test_decoupage_par_section_et_source_citable():
    passages = decouper(Path(DEFAULT_RUNBOOKS_DIR) / "Access.md")
    assert len(passages) >= 3
    assert all(p["source"].startswith("Access.md > ") for p in passages)
    assert all(len(p["contenu"]) >= 40 for p in passages)


def test_decoupage_ecarte_les_sections_trop_courtes(tmp_path):
    (tmp_path / "X.md").write_text("# X\n\n## Vide\n\ncourt\n\n## Pleine\n\n" + "mot " * 20, encoding="utf-8")
    assert [p["section"] for p in decouper(tmp_path / "X.md")] == ["Pleine"]


def test_score_lexical_ignore_les_mots_vides():
    assert score_lexical("the printer", "printer jam") == 1.0
    assert score_lexical("please thanks", "anything") == 0.0


# --- index et recherche ---

def test_chaque_categorie_ml_a_ses_passages(rag):
    compte = rag.indexer_runbooks()
    assert set(compte) == CATEGORIES
    assert rag.compter() == sum(compte.values())


def test_bon_passage_cite_avec_sa_section(rag):
    r = rag.rechercher("Access", "account locked after failed login attempts")
    assert r and r[0]["source"] == "Access.md > Compte verrouillé"
    assert 0.0 <= r[0]["score"] <= 1.0 and r[0]["contenu"]


def test_filtre_par_categorie(rag):
    assert all(r["categorie"] == "Hardware" for r in rag.rechercher("Hardware", "printer paper jam"))


def test_trois_passages_au_plus(rag):
    assert len(rag.rechercher(None, "password vpn account", k=3)) <= 3


def test_hors_corpus_aucune_source(rag):
    """Une source citée à tort est pire qu'un refus."""
    assert rag.rechercher(None, "what is the recipe for apple pie") == []


def test_index_vide_ne_repond_rien(tmp_path):
    assert MiniRAG(persist_directory=str(tmp_path / "vide")).rechercher("Hardware", "screen") == []


def test_index_reconstruit_quand_un_runbook_change(tmp_path):
    dossier = tmp_path / "rb"
    dossier.mkdir()
    (dossier / "Hardware.md").write_text("# H\n\n## Ecran\n\nMots-clés (EN) : screen monitor display\n\n1. Vérifier le câble.\n", encoding="utf-8")
    rag = MiniRAG(persist_directory=str(tmp_path / "c")).charger_ou_indexer(str(dossier))
    assert rag.compter() == 1
    (dossier / "Storage.md").write_text("# S\n\n## Disque\n\nMots-clés (EN) : disk full storage\n\n1. Nettoyer le disque.\n", encoding="utf-8")
    assert rag.charger_ou_indexer(str(dossier)).compter() == 2


def test_hors_du_depot_runbooks_embarques_et_index_utilisateur(tmp_path, monkeypatch):
    """Paquet installé, lancé depuis un dossier quelconque : ni data/runbooks ni chroma_db relatifs."""
    from incidents_app import rag as module

    monkeypatch.delenv(module.ENV_RUNBOOKS, raising=False)
    monkeypatch.delenv(module.ENV_INDEX, raising=False)
    monkeypatch.chdir(tmp_path)
    assert module._dossier_runbooks() == str(module.PAQUET_RUNBOOKS)
    assert MiniRAG().persist_directory == str(module.INDEX_UTILISATEUR)
    monkeypatch.setenv(module.ENV_INDEX, str(tmp_path / "index"))
    assert MiniRAG().persist_directory == str(tmp_path / "index")


def test_index_reconstruit_par_un_autre_processus(tmp_path):
    """Le serveur garde une collection ; `incidents index` la remplace : la recherche suit, sans 500."""
    dossier = str(tmp_path / "partage")
    serveur = MiniRAG(persist_directory=dossier).charger_ou_indexer()
    assert serveur.rechercher("Access", "account locked after failed login")
    MiniRAG(persist_directory=dossier).indexer_runbooks()  # l'autre processus
    assert serveur.rechercher("Access", "account locked after failed login")
