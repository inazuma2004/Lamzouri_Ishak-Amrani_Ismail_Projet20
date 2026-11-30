import { useEffect, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { api } from "../api";
import { Dialogue, useNotifier } from "../shell";
import { Note } from "../ui";

/** Mêmes règles que l'API (app/comptes.py) : le message s'affiche avant l'envoi. */
export function erreurMotDePasse(mdp: string, identifiant: string): string {
  if (mdp.length < 12 || mdp.length > 128) return "Le mot de passe doit faire de 12 à 128 caractères.";
  if (identifiant && mdp.toLowerCase().includes(identifiant.trim().toLowerCase())) return "Le mot de passe ne doit pas contenir l'identifiant.";
  if (new Set(mdp).size < 6) return "Le mot de passe est trop répétitif (6 caractères différents au moins).";
  return "";
}

function force(mdp: string): number {
  // indication seulement : longueur et variété ; la règle qui décide reste celle de l'API
  const familles = [/[a-z]/, /[A-Z]/, /\d/, /[^a-zA-Z\d]/].filter((r) => r.test(mdp)).length;
  return Math.min(4, Math.floor(mdp.length / 6) + familles - 1);
}
const NIVEAUX = ["très faible", "faible", "moyen", "bon", "solide"];

export function ChampMotDePasse({ id, label, valeur, onChange, nouveau = false }:
  { id: string; label: string; valeur: string; onChange: (v: string) => void; nouveau?: boolean; identifiant?: string }) {
  const [visible, setVisible] = useState(false);
  const f = force(valeur);
  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="font-medium">{label}</label>
      <div className="relative">
        {/* collage et gestionnaires de mots de passe autorisés (WCAG 2.2, authentification accessible) */}
        <input id={id} type={visible ? "text" : "password"} value={valeur} onChange={(e) => onChange(e.target.value)}
          autoComplete={nouveau ? "new-password" : "current-password"} required maxLength={128}
          aria-describedby={nouveau ? `${id}-aide` : undefined}
          className="w-full rounded-xl border border-line bg-sunken py-2.5 pl-3.5 pr-12 outline-none focus:border-signal" />
        <button type="button" onClick={() => setVisible((v) => !v)} aria-label={visible ? "Masquer le mot de passe" : "Afficher le mot de passe"}
          aria-pressed={visible} className="absolute inset-y-0 right-1 my-auto grid size-10 cursor-pointer place-items-center rounded-lg text-muted hover:text-ink">
          {visible ? <EyeOff className="size-[18px]" aria-hidden /> : <Eye className="size-[18px]" aria-hidden />}
        </button>
      </div>
      {nouveau && (
        <div id={`${id}-aide`} className="mt-1 space-y-1.5">
          <div className="grid grid-cols-5 gap-1" aria-hidden>
            {NIVEAUX.map((_, i) => (
              <span key={i} className={`h-1 rounded-full transition-colors ${valeur && i <= f ? (f < 2 ? "bg-danger" : f < 3 ? "bg-review" : "bg-valid") : "bg-line"}`} />
            ))}
          </div>
          <p className="text-sm text-muted">
            12 caractères au moins, sans l'identifiant{valeur ? <> · force : <span className="text-ink">{NIVEAUX[Math.max(f, 0)]}</span></> : null}
          </p>
        </div>
      )}
    </div>
  );
}

export function DialogueMotDePasse({ ouvert, identifiant, onFermer, onChange }:
  { ouvert: boolean; identifiant: string; onFermer: () => void; onChange: () => void }) {
  const notifier = useNotifier();
  const [ancien, setAncien] = useState("");
  const [nouveau, setNouveau] = useState("");
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);
  useEffect(() => { if (ouvert) { setAncien(""); setNouveau(""); setErreur(""); } }, [ouvert]);

  async function valider(e: React.FormEvent) {
    e.preventDefault();
    const local = erreurMotDePasse(nouveau, identifiant);
    if (local) { setErreur(local); return; }
    setEnvoi(true);
    const r = await api.changerMotDePasse(ancien, nouveau);
    setEnvoi(false);
    if (!r.ok) { setErreur(r.message); return; }
    notifier("Mot de passe changé : reconnectez-vous avec le nouveau.");
    onFermer();
    onChange();
  }
  return (
    <Dialogue ouvert={ouvert} titre="Changer mon mot de passe" onFermer={onFermer}>
      <form onSubmit={valider} className="space-y-4" noValidate>
        <input type="text" autoComplete="username" value={identifiant} readOnly hidden />
        <ChampMotDePasse id="mdp-actuel" label="Mot de passe actuel" valeur={ancien} onChange={setAncien} />
        <ChampMotDePasse id="mdp-nouveau" label="Nouveau mot de passe" valeur={nouveau} onChange={setNouveau} nouveau identifiant={identifiant} />
        {erreur && <Note ton="danger">{erreur}</Note>}
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onFermer} className="cursor-pointer rounded-xl border border-line px-4 py-2.5 hover:bg-sunken">Annuler</button>
          <button disabled={envoi} className="cursor-pointer rounded-xl bg-signal px-4 py-2.5 font-medium text-surface hover:opacity-90 disabled:opacity-50">
            {envoi ? "Enregistrement…" : "Changer le mot de passe"}
          </button>
        </div>
      </form>
    </Dialogue>
  );
}
