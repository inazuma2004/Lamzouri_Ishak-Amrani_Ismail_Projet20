import { useState } from "react";
import { Send } from "lucide-react";
import { api, CATEGORIES } from "../api";
import type { Element } from "../App";
import { Note } from "../ui";

/** Un technicien corrige la catégorie : la correction alimente le prochain réentraînement. */
export default function Correction({ element, onCorrige }: { element: Element; onCorrige: (id: number, c: string) => void }) {
  const pressentie = element.mission.categorie;
  const [categorie, setCategorie] = useState<string>(
    (CATEGORIES as readonly string[]).includes(pressentie) ? pressentie : CATEGORIES[0]);
  const [commentaire, setCommentaire] = useState("");
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);

  async function envoyer(e: React.FormEvent) {
    e.preventDefault();
    setEnvoi(true);
    const r = await api.retour(element.texte, pressentie, categorie, commentaire);
    setEnvoi(false);
    if (r.ok) onCorrige(element.id, categorie);
    else setErreur(r.message);
  }

  if (element.corrige) return <Note ton="valid">Correction enregistrée : {element.corrige}. Elle servira au prochain réentraînement.</Note>;
  const id = `corr-${element.id}`;
  return (
    <form onSubmit={envoyer} className="grid gap-3 sm:grid-cols-[minmax(0,14rem)_1fr_auto] sm:items-end">
      <label className="grid gap-1.5 text-sm" htmlFor={`${id}-cat`}>
        <span className="text-muted">Bonne catégorie</span>
        <select id={`${id}-cat`} value={categorie} onChange={(e) => setCategorie(e.target.value)}
          className="rounded-xl border border-line bg-surface px-3 py-2.5 text-[15px] text-ink">
          {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>
      </label>
      <label className="grid gap-1.5 text-sm" htmlFor={`${id}-com`}>
        <span className="text-muted">Commentaire (facultatif)</span>
        <input id={`${id}-com`} value={commentaire} maxLength={500} onChange={(e) => setCommentaire(e.target.value)}
          className="rounded-xl border border-line bg-surface px-3 py-2.5 text-[15px] text-ink" />
      </label>
      <button disabled={envoi} className="flex cursor-pointer items-center justify-center gap-2 rounded-xl bg-ink px-4 py-2.5 font-medium text-surface hover:opacity-90 disabled:opacity-50">
        <Send className="size-4" aria-hidden />{envoi ? "Envoi…" : "Enregistrer la correction"}
      </button>
      {erreur && <div className="sm:col-span-3"><Note ton="danger">{erreur}</Note></div>}
    </form>
  );
}
