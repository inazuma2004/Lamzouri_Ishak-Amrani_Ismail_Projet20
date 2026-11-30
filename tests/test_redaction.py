"""Rédaction facultative par Ollama : désactivée par défaut, et sa panne ne casse rien (mode dégradé)."""
import httpx
import pytest

from incidents_app import redaction


class _Reponse:
    def __init__(self, corps):
        self._corps = corps

    def raise_for_status(self):
        pass

    def json(self):
        return self._corps


def test_desactivee_par_defaut_aucun_appel(monkeypatch):
    monkeypatch.delenv("LLM_BACKEND", raising=False)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("appel réseau inattendu"))
    assert redaction.backend() == "aucun"
    assert redaction.rediger("1. Redémarrer le poste.") is None


def test_le_modele_ne_recoit_que_la_procedure(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "ollama")
    envoye = {}

    def faux_post(url, json, timeout):
        envoye.update(json)
        return _Reponse({"response": "  Redémarrer le poste.  "})

    monkeypatch.setattr(httpx, "post", faux_post)
    assert redaction.rediger("1. Redémarrer le poste.") == "Redémarrer le poste."
    assert "<procedure>\n1. Redémarrer le poste.\n</procedure>" in envoye["prompt"]
    assert envoye["options"] == {"temperature": 0}


@pytest.mark.parametrize("panne", [httpx.ConnectError("refusé"), httpx.ReadTimeout("trop long"), ValueError("JSON")])
def test_ollama_en_panne_retour_au_mode_extractif(monkeypatch, panne):
    monkeypatch.setenv("LLM_BACKEND", "ollama")

    def faux_post(*a, **k):
        raise panne

    monkeypatch.setattr(httpx, "post", faux_post)
    assert redaction.rediger("1. Redémarrer le poste.") is None


def test_reponse_vide_traitee_comme_absente(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "ollama")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Reponse({"response": "   "}))
    assert redaction.rediger("1. Redémarrer le poste.") is None
