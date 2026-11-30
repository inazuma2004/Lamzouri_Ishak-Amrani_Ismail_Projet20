// Client de l'API : tout ce que l'interface sait de l'application passe par ici.
// Chaque appel renvoie une Reponse, jamais une exception : la page n'a qu'un cas d'échec à afficher.

export type Reponse<T> = { ok: true; data: T } | { ok: false; status: number; message: string };

export const CATEGORIES = ["Access", "Administrative rights", "HR Support", "Hardware",
  "Internal Project", "Miscellaneous", "Purchase", "Storage"] as const;
export const LOT = 500; // taille maximale d'un lot accepté par l'API
export const LONGUEUR_MAX = 2000;
export const DELAI_MS = 30_000; // au-delà, on rend la main à l'utilisateur au lieu d'attendre sans limite

export interface Info {
  version: string; modele: string; seuil_abstention: number; seuil_rag: number;
  classes: string[]; redaction: string; metriques: Metriques;
}
export interface Metriques {
  f1_macro?: number; couverture?: number; precision_couverts?: number; taux_global?: number;
  pertinence_runbook?: number; sources_citees_valides?: number; latence_p95_ms_resolve?: number;
  n_test?: number; classes?: string[]; matrice_confusion?: number[][];
  par_classe?: Record<string, { precision: number; recall: number; "f1-score": number; support: number }>;
  calibration?: { tranche: string; n: number; confiance_moyenne: number; justesse: number }[];
  experiences?: { classifieur: string; ngram_max: string; C: string; f1_macro: number; couverture: number;
    precision_couverts: number }[];
  experience_retenue?: { classifieur: string; ngram_max: string; C: string };
  experiences_mesure?: string;
  rag?: Record<string, unknown> & { n_questions?: number };
}
export interface Passage { source: string | null; section: string | null; categorie: string | null;
  contenu: string; score: number; dense: number; lexical: number }
export interface Message { emetteur: string; destinataire?: string; sujet: string; resume: string }
export interface Mission {
  categorie: string; score: number; statut: "VALIDE" | "A_VERIFIER";
  priorite: { niveau: "P1" | "P2" | "P3" | "P4"; raison: string; mots: string[] };
  runbook: string | null; resolution: string; sources: { source: string }[]; passages: Passage[];
  message_humain: string | null; problemes: string[]; iterations: number; mode_redaction: string;
  journal: Message[]; duree_ms: number;
}
export interface Explication { categorie: string; base: number; marge: number; part_bigrammes: number;
  contributions: { terme: string; contribution: number }[] }
export interface Prediction { text: string; label: string; score: number; status: "VALIDE" | "A_VERIFIER" | "REFUS" }
export interface Derive { lot: Record<string, number>; reference: Record<string, number>;
  ecarts: Record<string, number>; alerte: boolean; lot_suffisant: boolean }
export interface Stats { requetes: number; par_route: Record<string, number>; taux_4xx: number; taux_5xx: number;
  latence_p95_ms: number; abstentions: number; predictions: number; retours: number }

// Session d'un compte : jeton Bearer court (30 min), rôle et échéance. sessionStorage : elle
// disparaît avec l'onglet ; illisible en navigation privée, d'où les try et la copie en mémoire.
export interface Session { jeton: string; identifiant: string; role: "user" | "admin"; expire: number }
const STOCKAGE = "incidents.session";
let memoire: Session | null = null;
export const session = {
  lire(): Session | null {
    try { const s = sessionStorage.getItem(STOCKAGE); if (s) memoire = JSON.parse(s) as Session; } catch { /* mémoire seule */ }
    return memoire && memoire.expire > Date.now() ? memoire : null;
  },
  ecrire(s: Session) { memoire = s; try { sessionStorage.setItem(STOCKAGE, JSON.stringify(s)); } catch { /* mémoire seule */ } },
  effacer() { memoire = null; try { sessionStorage.removeItem(STOCKAGE); } catch { /* rien à effacer */ } },
};

export const INJOIGNABLE = "API injoignable : lancez « incidents serve », puis rechargez la page.";
export const TROP_LONG = "L'API n'a pas répondu à temps : réessayez ; si cela se répète, vérifiez le serveur.";
const MESSAGES: Record<number, string> = {
  401: "Session absente ou expirée : reconnectez-vous.",
  403: "Votre rôle ne donne pas accès à cette fonction.",
  422: "Texte refusé : vide, fait d'espaces, ou de plus de 2 000 caractères.",
  429: "Trop de requêtes : patientez une minute.",
  503: "Service indisponible : modèle ou index absent côté API.",
};
const GENERIQUE_422 = "Entrée refusée par le contrat de l'API";

async function message(r: Response): Promise<string> {
  // le message précis de l'API (« Compte bloqué… », « mot de passe : 12 à 128 caractères ») s'il existe
  try {
    const m = ((await r.json()) as { erreur?: { message?: string } }).erreur?.message;
    if (m && m !== GENERIQUE_422) return m.charAt(0).toUpperCase() + m.slice(1);
  } catch { /* corps vide ou non JSON */ }
  return MESSAGES[r.status] ?? `Erreur de l'API (${r.status}).`;
}

export async function appeler<T>(methode: "GET" | "POST" | "PATCH", route: string, corps?: unknown,
  delai = DELAI_MS, formulaire?: URLSearchParams): Promise<Reponse<T>> {
  let r: Response;
  const jeton = session.lire()?.jeton;
  try {
    r = await fetch(route, {
      method: methode,
      headers: {
        ...(formulaire ? {} : { "Content-Type": "application/json" }),
        ...(jeton ? { Authorization: `Bearer ${jeton}` } : {}),
      },
      body: formulaire ?? (corps === undefined ? undefined : JSON.stringify(corps)),
      signal: AbortSignal.timeout(delai),
    });
  } catch (e) {
    // délai dépassé et réseau coupé sont deux pannes différentes : deux messages
    return { ok: false, status: 0, message: (e as Error).name === "TimeoutError" ? TROP_LONG : INJOIGNABLE };
  }
  if (r.ok) return { ok: true, data: (r.status === 204 ? null : await r.json()) as T };
  if (r.status === 401 && jeton) window.dispatchEvent(new Event("session-expiree"));
  return { ok: false, status: r.status, message: await message(r) };
}

export interface Utilisateur { identifiant: string; role: "user" | "admin"; actif: boolean; cree_le: string; modifie_le: string }

/** Connexion OAuth2 (flux password) : la session est enregistrée si elle réussit. */
export async function connecter(identifiant: string, motDePasse: string): Promise<Reponse<Session>> {
  const r = await appeler<{ access_token: string; expires_in: number; identifiant: string; role: "user" | "admin" }>(
    "POST", "/v1/auth/token", undefined, DELAI_MS, new URLSearchParams({ username: identifiant, password: motDePasse }));
  if (!r.ok) return r.status === 401 ? { ...r, message: "Identifiant ou mot de passe incorrect." } : r;
  const s: Session = { jeton: r.data.access_token, identifiant: r.data.identifiant, role: r.data.role,
    expire: Date.now() + r.data.expires_in * 1000 };
  session.ecrire(s);
  return { ok: true, data: s };
}

export const api = {
  info: () => appeler<Info>("GET", "/info"),
  stats: () => appeler<Stats>("GET", "/v1/stats"),
  utilisateurs: () => appeler<Utilisateur[]>("GET", "/v1/utilisateurs"),
  creerUtilisateur: (identifiant: string, mot_de_passe: string, role: "user" | "admin") =>
    appeler<Utilisateur>("POST", "/v1/utilisateurs", { identifiant, mot_de_passe, role }),
  modifierUtilisateur: (identifiant: string, changement: { role?: "user" | "admin"; actif?: boolean; mot_de_passe?: string }) =>
    appeler<Utilisateur>("PATCH", `/v1/utilisateurs/${encodeURIComponent(identifiant)}`, changement),
  changerMotDePasse: (ancien: string, nouveau: string) =>
    appeler<null>("POST", "/v1/auth/mot-de-passe", { ancien, nouveau }),
  reindexer: () => appeler<{ passages: number; par_runbook: Record<string, number> }>("POST", "/v1/index", undefined, 120_000),
  resoudre: (text: string) => appeler<Mission>("POST", "/v1/resolve", { text }),
  expliquer: (text: string) => appeler<Explication>("POST", "/v1/explain", { text }),
  rechercher: (text: string, categorie: string | null) =>
    appeler<{ passages: Passage[]; trouve: boolean }>("POST", "/v1/search", { text, categorie }),
  derive: (textes: string[]) => appeler<Derive>("POST", "/v1/drift", { textes: textes.slice(0, LOT) }),
  retour: (text: string, predite: string, corrigee: string, commentaire: string) =>
    appeler<{ enregistre: boolean }>("POST", "/v1/feedback",
      { text, categorie_predite: predite, categorie_corrigee: corrigee, commentaire }),

  /** Découpe en lots de 500 ; un texte vide ou trop long est refusé ici, sans faire échouer le lot. */
  async predireLot(textes: string[]): Promise<Reponse<Prediction[]>> {
    const valides = textes.map((t, i) => [t, i] as const).filter(([t]) => t.trim() && t.length <= LONGUEUR_MAX);
    const sortie: Prediction[] = textes.map((t) => ({ text: t, label: "REFUS", score: 0, status: "REFUS" }));
    for (let d = 0; d < valides.length; d += LOT) {
      const morceau = valides.slice(d, d + LOT);
      const r = await appeler<{ resultats: Prediction[] }>("POST", "/v1/predict/lot",
        { textes: morceau.map(([t]) => t) });
      if (!r.ok) return r;
      r.data.resultats.forEach((p, k) => { sortie[morceau[k][1]] = p; });
    }
    return { ok: true, data: sortie };
  },
};
