// Le client de l'API sans serveur : fetch est remplacé par un double contrôlé (réponse, panne, délai).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, appeler, connecter, INJOIGNABLE, session, TROP_LONG } from "./api";

function repondre(status: number, corps: unknown = {}) {
  return vi.fn(async () => new Response(JSON.stringify(corps), { status }));
}

beforeEach(() => { vi.stubGlobal("window", new EventTarget()); }); // le navigateur, réduit à ses événements
afterEach(() => { vi.unstubAllGlobals(); session.effacer(); });
const ouvrir = () => session.ecrire({ jeton: "jeton-de-test", identifiant: "tech", role: "user", expire: Date.now() + 60_000 });

describe("appeler", () => {
  it("envoie le jeton dans l'en-tête Authorization: Bearer, jamais dans l'adresse", async () => {
    const f = repondre(200, { ok: 1 });
    vi.stubGlobal("fetch", f);
    ouvrir();
    const r = await appeler("POST", "/v1/predict", { text: "vpn down" });
    expect(r).toEqual({ ok: true, data: { ok: 1 } });
    const [route, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(route).toBe("/v1/predict");
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer jeton-de-test");
  });

  it.each([
    [401, "Session absente ou expirée : reconnectez-vous."],
    [403, "Votre rôle ne donne pas accès à cette fonction."],
    [422, "Texte refusé : vide, fait d'espaces, ou de plus de 2 000 caractères."],
    [429, "Trop de requêtes : patientez une minute."],
    [503, "Service indisponible : modèle ou index absent côté API."],
    [500, "Erreur de l'API (500)."],
  ])("traduit le statut %i en message lisible", async (status, message) => {
    vi.stubGlobal("fetch", repondre(status, { erreur: { code: "X" } }));
    expect(await appeler("GET", "/v1/stats")).toEqual({ ok: false, status, message });
  });

  it("un 401 pendant une session renvoie à l'écran de connexion", async () => {
    vi.stubGlobal("fetch", repondre(401));
    const ecoute = vi.fn();
    window.addEventListener("session-expiree", ecoute);
    ouvrir();
    await appeler("GET", "/v1/stats");
    window.removeEventListener("session-expiree", ecoute);
    expect(ecoute).toHaveBeenCalledOnce();
  });

  it("le message précis de l'API est affiché quand il existe", async () => {
    vi.stubGlobal("fetch", repondre(429, { erreur: { code: "TROP_DE_REQUETES", message: "trop d'échecs : réessayez dans 15 min" } }));
    expect(await appeler("GET", "/v1/stats")).toMatchObject({ message: "Trop d'échecs : réessayez dans 15 min" });
  });

  it("API arrêtée : message d'indisponibilité, pas d'exception", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch"); }));
    expect(await appeler("GET", "/info")).toEqual({ ok: false, status: 0, message: INJOIGNABLE });
  });

  it("API trop lente : l'appel est abandonné au délai fixé", async () => {
    vi.stubGlobal("fetch", vi.fn((_: string, init: RequestInit) => new Promise((_ok, ko) => {
      init.signal!.addEventListener("abort", () => ko(init.signal!.reason));
    })));
    expect(await appeler("GET", "/info", undefined, 20)).toEqual({ ok: false, status: 0, message: TROP_LONG });
  });
});

describe("predireLot", () => {
  it("refuse localement les textes vides ou trop longs et garde l'ordre des lignes", async () => {
    const f = vi.fn(async (_: string, init: RequestInit) => {
      const { textes } = JSON.parse(init.body as string) as { textes: string[] };
      return new Response(JSON.stringify({
        resultats: textes.map((t) => ({ text: t, label: "Access", score: 0.9, status: "VALIDE" })),
      }), { status: 200 });
    });
    vi.stubGlobal("fetch", f);
    const r = await api.predireLot(["a", "  ", "b", "x".repeat(2001)]);
    expect(r.ok && r.data.map((p) => [p.text.slice(0, 2), p.status])).toEqual(
      [["a", "VALIDE"], ["  ", "REFUS"], ["b", "VALIDE"], ["xx", "REFUS"]]);
    expect(f).toHaveBeenCalledOnce(); // seuls les 2 textes valides partent
  });

  it("découpe en paquets de 500 (limite du contrat de l'API)", async () => {
    const f = vi.fn(async (_: string, init: RequestInit) => {
      const { textes } = JSON.parse(init.body as string) as { textes: string[] };
      expect(textes.length).toBeLessThanOrEqual(500);
      return new Response(JSON.stringify({
        resultats: textes.map((t) => ({ text: t, label: "Hardware", score: 0.8, status: "VALIDE" })),
      }), { status: 200 });
    });
    vi.stubGlobal("fetch", f);
    const r = await api.predireLot(Array.from({ length: 1201 }, (_, i) => `ticket ${i}`));
    expect(f).toHaveBeenCalledTimes(3);
    expect(r.ok && r.data[1200].text).toBe("ticket 1200");
  });

  it("une erreur d'un paquet arrête le lot avec son message", async () => {
    vi.stubGlobal("fetch", repondre(429));
    const r = await api.predireLot(["a"]);
    expect(r.ok).toBe(false);
  });
});

describe("connecter", () => {
  it("envoie un formulaire OAuth2 et garde la session", async () => {
    const f = repondre(200, { access_token: "abc", token_type: "bearer", expires_in: 1800, identifiant: "chef", role: "admin" });
    vi.stubGlobal("fetch", f);
    const r = await connecter("chef", "Mot-de-passe-2026");
    expect(r.ok && r.data.role).toBe("admin");
    const [, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(String(init.body)).toBe("username=chef&password=Mot-de-passe-2026");
    expect(session.lire()?.jeton).toBe("abc");
  });

  it("refus : message unique, aucune session", async () => {
    vi.stubGlobal("fetch", repondre(401, { erreur: { code: "NON_AUTHENTIFIE", message: "x" } }));
    expect(await connecter("chef", "faux")).toMatchObject({ ok: false, message: "Identifiant ou mot de passe incorrect." });
    expect(session.lire()).toBeNull();
  });

  it("une session expirée n'est plus lue", () => {
    session.ecrire({ jeton: "j", identifiant: "t", role: "user", expire: Date.now() - 1 });
    expect(session.lire()).toBeNull();
  });
});
