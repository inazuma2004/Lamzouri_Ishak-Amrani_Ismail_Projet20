import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { DatabaseZap, KeyRound, ShieldCheck, UserPlus, UserRound, UserX } from "lucide-react";
import { api, type Session, type Utilisateur } from "../api";
import { Dialogue, useNotifier } from "../shell";
import { Chargement, Note, Panel, Pill } from "../ui";
import { ChampMotDePasse, erreurMotDePasse } from "./MotDePasse";

const date = (iso: string) => new Date(iso).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });

export default function AdminVue({ moi }: { moi: Session }) {
  const notifier = useNotifier();
  const [comptes, setComptes] = useState<Utilisateur[] | null>(null);
  const [erreur, setErreur] = useState("");
  const [creation, setCreation] = useState(false);
  const [reinit, setReinit] = useState<Utilisateur | null>(null);
  const [desactiver, setDesactiver] = useState<Utilisateur | null>(null);
  const [index, setIndex] = useState("");

  const charger = () => api.utilisateurs().then((r) => (r.ok ? (setComptes(r.data), setErreur("")) : setErreur(r.message)));
  useEffect(() => { charger(); }, []);

  async function changer(c: Utilisateur, changement: { role?: "user" | "admin"; actif?: boolean }, texte: string) {
    const r = await api.modifierUtilisateur(c.identifiant, changement);
    if (r.ok) { notifier(texte); charger(); } else notifier(r.message, "danger");
  }

  async function reindexer() {
    setIndex("en cours");
    const r = await api.reindexer();
    setIndex("");
    if (r.ok) notifier(`Index reconstruit : ${r.data.passages} sections de runbooks.`);
    else notifier(r.message, "danger");
  }

  const actifs = comptes?.filter((c) => c.actif).length ?? 0;
  const admins = comptes?.filter((c) => c.actif && c.role === "admin").length ?? 0;

  return (
    <div className="space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-[clamp(2rem,4vw,2.75rem)] font-semibold leading-[1.05] tracking-tight">Administration</h1>
          <p className="mt-2 max-w-[62ch] text-[17px] text-muted">
            Comptes des techniciens et base de connaissances. Chaque changement de compte ferme ses sessions ouvertes.
          </p>
        </div>
        <button onClick={() => setCreation(true)}
          className="flex cursor-pointer items-center gap-2 rounded-xl bg-signal px-5 py-2.5 font-medium text-surface hover:opacity-90">
          <UserPlus className="size-[18px]" aria-hidden />Créer un compte
        </button>
      </header>

      {erreur && <Note ton="danger">{erreur}</Note>}
      {!comptes && !erreur && <Chargement texte="Chargement des comptes…" />}
      {comptes && (
        <Panel titre="Comptes" aside={`${actifs} actif${actifs > 1 ? "s" : ""} · ${admins} administrateur${admins > 1 ? "s" : ""}`}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[40rem] text-left text-[15px]">
              <thead className="text-sm text-muted"><tr>
                <th className="py-2 pr-4 font-normal">Compte</th><th className="pr-4 font-normal">Rôle</th>
                <th className="pr-4 font-normal">État</th><th className="pr-4 font-normal">Modifié le</th>
                <th className="text-right font-normal">Actions</th></tr></thead>
              <tbody className="divide-y divide-line">
                {comptes.map((c, i) => {
                  const soi = c.identifiant === moi.identifiant;
                  return (
                    <motion.tr key={c.identifiant} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.04 }} className={c.actif ? "" : "text-muted"}>
                      <td className="py-3 pr-4">
                        <span className="flex items-center gap-3">
                          <span className={`grid size-9 place-items-center rounded-full font-medium ${c.role === "admin" ? "bg-signal-soft text-signal" : "bg-sunken"}`} aria-hidden>
                            {c.identifiant.slice(0, 2).toUpperCase()}
                          </span>
                          <span>{c.identifiant}{soi && <span className="ml-2 text-sm text-muted">(vous)</span>}</span>
                        </span>
                      </td>
                      <td className="pr-4">
                        <label className="sr-only" htmlFor={`role-${c.identifiant}`}>Rôle de {c.identifiant}</label>
                        <select id={`role-${c.identifiant}`} value={c.role} disabled={soi || !c.actif}
                          onChange={(e) => changer(c, { role: e.target.value as "user" | "admin" }, `${c.identifiant} est maintenant ${e.target.value}.`)}
                          className="rounded-lg border border-line bg-surface px-2 py-1.5 disabled:opacity-50">
                          <option value="user">user</option><option value="admin">admin</option>
                        </select>
                      </td>
                      <td className="pr-4">{c.actif ? <Pill ton="valid">actif</Pill> : <Pill ton="neutre">désactivé</Pill>}</td>
                      <td className="pr-4 text-sm text-muted">{date(c.modifie_le)}</td>
                      <td className="py-3 text-right">
                        <span className="inline-flex gap-1">
                          <button onClick={() => setReinit(c)} disabled={!c.actif} aria-label={`Nouveau mot de passe pour ${c.identifiant}`}
                            className="grid size-10 cursor-pointer place-items-center rounded-lg text-muted hover:bg-sunken hover:text-ink disabled:cursor-not-allowed disabled:opacity-40">
                            <KeyRound className="size-[18px]" aria-hidden />
                          </button>
                          {c.actif ? (
                            <button onClick={() => setDesactiver(c)} disabled={soi} aria-label={`Désactiver ${c.identifiant}`}
                              className="grid size-10 cursor-pointer place-items-center rounded-lg text-danger hover:bg-danger-soft disabled:cursor-not-allowed disabled:opacity-40">
                              <UserX className="size-[18px]" aria-hidden />
                            </button>
                          ) : (
                            <button onClick={() => changer(c, { actif: true }, `${c.identifiant} est réactivé.`)} aria-label={`Réactiver ${c.identifiant}`}
                              className="grid size-10 cursor-pointer place-items-center rounded-lg text-valid hover:bg-valid-soft">
                              <UserRound className="size-[18px]" aria-hidden />
                            </button>
                          )}
                        </span>
                      </td>
                    </motion.tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel titre="Base de connaissances">
          <p className="mb-4 text-muted">Après l'ajout ou la modification d'un runbook, reconstruire l'index de recherche.</p>
          <button onClick={reindexer} disabled={!!index}
            className="flex cursor-pointer items-center gap-2 rounded-xl border border-line px-4 py-2.5 hover:border-signal disabled:opacity-50">
            <DatabaseZap className="size-[18px]" aria-hidden />{index ? "Reconstruction…" : "Reconstruire l'index"}
          </button>
        </Panel>
        <Panel titre="Règles de sécurité appliquées">
          <ul className="space-y-2 text-[15px]">
            {["Mots de passe hachés en Argon2id, jamais stockés en clair",
              "12 caractères au moins, sans l'identifiant",
              "5 échecs : compte bloqué 15 minutes",
              "Session de 30 minutes, fermée par tout changement du compte",
              "Chaque connexion et chaque changement est journalisé (audit)"].map((r) => (
              <li key={r} className="flex gap-2"><ShieldCheck className="mt-0.5 size-[18px] shrink-0 text-valid" aria-hidden />{r}</li>
            ))}
          </ul>
        </Panel>
      </div>

      <Creation ouvert={creation} onFermer={() => setCreation(false)} onCree={(c) => { notifier(`Compte ${c.identifiant} créé (${c.role}).`); charger(); }} />
      <Reinitialisation compte={reinit} onFermer={() => setReinit(null)} onFait={(c) => notifier(`Nouveau mot de passe enregistré pour ${c.identifiant}.`)} />
      <Dialogue ouvert={!!desactiver} titre="Désactiver le compte" onFermer={() => setDesactiver(null)}>
        <p className="text-[15px]">« {desactiver?.identifiant} » ne pourra plus se connecter et ses sessions ouvertes seront fermées immédiatement. Le compte peut être réactivé ensuite.</p>
        <div className="mt-6 flex justify-end gap-2">
          <button onClick={() => setDesactiver(null)} className="cursor-pointer rounded-xl border border-line px-4 py-2.5 hover:bg-sunken">Annuler</button>
          <button onClick={() => { if (desactiver) changer(desactiver, { actif: false }, `${desactiver.identifiant} est désactivé.`); setDesactiver(null); }}
            className="cursor-pointer rounded-xl bg-danger px-4 py-2.5 font-medium text-surface hover:opacity-90">Désactiver</button>
        </div>
      </Dialogue>
    </div>
  );
}

function Creation({ ouvert, onFermer, onCree }: { ouvert: boolean; onFermer: () => void; onCree: (c: Utilisateur) => void }) {
  const [ident, setIdent] = useState("");
  const [mdp, setMdp] = useState("");
  const [role, setRole] = useState<"user" | "admin">("user");
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);
  useEffect(() => { if (ouvert) { setIdent(""); setMdp(""); setRole("user"); setErreur(""); } }, [ouvert]);

  async function valider(e: React.FormEvent) {
    e.preventDefault();
    const local = erreurMotDePasse(mdp, ident);
    if (local) { setErreur(local); return; }
    setEnvoi(true);
    const r = await api.creerUtilisateur(ident.trim().toLowerCase(), mdp, role);
    setEnvoi(false);
    if (r.ok) { onCree(r.data); onFermer(); } else setErreur(r.message);
  }

  return (
    <Dialogue ouvert={ouvert} titre="Créer un compte" onFermer={onFermer}>
      <form onSubmit={valider} className="space-y-4" noValidate>
        <label className="grid gap-1.5" htmlFor="nouvel-identifiant">
          <span className="font-medium">Identifiant</span>
          <input id="nouvel-identifiant" required value={ident} onChange={(e) => setIdent(e.target.value)} autoComplete="off"
            pattern="[a-z0-9][a-z0-9._\-]{2,31}" aria-describedby="aide-identifiant"
            className="rounded-xl border border-line bg-sunken px-3.5 py-2.5 outline-none focus:border-signal" />
          <span id="aide-identifiant" className="text-sm text-muted">3 à 32 caractères : minuscules, chiffres, « . », « _ », « - ».</span>
        </label>
        <ChampMotDePasse id="nouveau-mdp" label="Mot de passe initial" valeur={mdp} onChange={setMdp} nouveau identifiant={ident} />
        <fieldset>
          <legend className="mb-1.5 font-medium">Rôle</legend>
          <div className="grid grid-cols-2 gap-2">
            {(["user", "admin"] as const).map((r) => (
              <label key={r} className={`cursor-pointer rounded-xl border px-3.5 py-2.5 ${role === r ? "border-signal bg-signal-soft" : "border-line"}`}>
                <input type="radio" name="role" value={r} checked={role === r} onChange={() => setRole(r)} className="sr-only" />
                <span className="font-medium">{r}</span>
                <span className="block text-sm text-muted">{r === "user" ? "qualifie et corrige les tickets" : "gère aussi les comptes et l'index"}</span>
              </label>
            ))}
          </div>
        </fieldset>
        {erreur && <Note ton="danger">{erreur}</Note>}
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onFermer} className="cursor-pointer rounded-xl border border-line px-4 py-2.5 hover:bg-sunken">Annuler</button>
          <button disabled={envoi} className="cursor-pointer rounded-xl bg-signal px-4 py-2.5 font-medium text-surface hover:opacity-90 disabled:opacity-50">
            {envoi ? "Création…" : "Créer le compte"}
          </button>
        </div>
      </form>
    </Dialogue>
  );
}

function Reinitialisation({ compte, onFermer, onFait }: { compte: Utilisateur | null; onFermer: () => void; onFait: (c: Utilisateur) => void }) {
  const [mdp, setMdp] = useState("");
  const [erreur, setErreur] = useState("");
  useEffect(() => { setMdp(""); setErreur(""); }, [compte]);
  async function valider(e: React.FormEvent) {
    e.preventDefault();
    if (!compte) return;
    const local = erreurMotDePasse(mdp, compte.identifiant);
    if (local) { setErreur(local); return; }
    const r = await api.modifierUtilisateur(compte.identifiant, { mot_de_passe: mdp });
    if (r.ok) { onFait(compte); onFermer(); } else setErreur(r.message);
  }
  return (
    <Dialogue ouvert={!!compte} titre={`Nouveau mot de passe pour ${compte?.identifiant ?? ""}`} onFermer={onFermer}>
      <form onSubmit={valider} className="space-y-4" noValidate>
        <ChampMotDePasse id="reinit-mdp" label="Nouveau mot de passe" valeur={mdp} onChange={setMdp} nouveau identifiant={compte?.identifiant ?? ""} />
        <p className="text-sm text-muted">Transmettez-le à la personne par un autre canal ; elle pourra le changer depuis son menu.</p>
        {erreur && <Note ton="danger">{erreur}</Note>}
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onFermer} className="cursor-pointer rounded-xl border border-line px-4 py-2.5 hover:bg-sunken">Annuler</button>
          <button className="cursor-pointer rounded-xl bg-signal px-4 py-2.5 font-medium text-surface hover:opacity-90">Enregistrer</button>
        </div>
      </form>
    </Dialogue>
  );
}
