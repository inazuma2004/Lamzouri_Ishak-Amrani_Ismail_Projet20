import { useState } from "react";
import { Search } from "lucide-react";
import { api, CATEGORIES, type Passage } from "../api";
import { Chargement, Note, num } from "../ui";

export default function ProceduresVue() {
  const [question, setQuestion] = useState("");
  const [filtre, setFiltre] = useState("");
  const [passages, setPassages] = useState<Passage[] | null>(null);
  const [erreur, setErreur] = useState("");
  const [attente, setAttente] = useState(false);

  async function chercher(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setAttente(true); setErreur("");
    const r = await api.rechercher(question, filtre || null);
    setAttente(false);
    if (r.ok) setPassages(r.data.passages); else setErreur(r.message);
  }

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-display text-[clamp(2rem,4vw,2.75rem)] font-semibold leading-[1.05] tracking-tight">Chercher une procédure</h1>
        <p className="mt-2 max-w-[62ch] text-[17px] text-muted">
          8 runbooks, 27 sections. Sous le seuil de pertinence, aucune source n'est citée : mieux vaut pas de réponse qu'une procédure hors sujet.
        </p>
      </header>
      <form onSubmit={chercher} role="search" className="grid gap-3 rounded-2xl border border-line bg-surface p-4 sm:grid-cols-[1fr_14rem_auto]">
        <label className="sr-only" htmlFor="q">Problème ou question</label>
        <input id="q" value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={2000}
          placeholder="ex. backup job failed last night"
          className="rounded-xl bg-sunken px-4 py-2.5 text-[16px] outline-none focus:ring-2 focus:ring-signal" />
        <label className="sr-only" htmlFor="filtre">Catégorie</label>
        <select id="filtre" value={filtre} onChange={(e) => setFiltre(e.target.value)}
          className="rounded-xl border border-line bg-surface px-3 py-2.5">
          <option value="">Toutes les catégories</option>
          {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>
        <button disabled={attente || !question.trim()} className="flex cursor-pointer items-center justify-center gap-2 rounded-xl bg-signal px-5 py-2.5 font-medium text-surface hover:opacity-90 disabled:opacity-50">
          <Search className="size-4" aria-hidden />Chercher
        </button>
      </form>
      {attente && <Chargement texte="Recherche dans les runbooks…" />}
      {erreur && <Note ton="danger">{erreur}</Note>}
      {passages && !attente && (passages.length === 0
        ? <Note>Aucune procédure ne dépasse le seuil de pertinence pour cette question : aucune source n'est citée.</Note>
        : (
          <ol className="space-y-3" aria-live="polite">
            {passages.map((p, i) => (
              <li key={i}>
                <details open={i === 0} className="rounded-2xl border border-line bg-surface">
                  <summary className="flex cursor-pointer list-none flex-wrap items-center gap-x-4 gap-y-2 px-5 py-4">
                    <span className="font-mono text-[14px]">{p.source}</span>
                    <span className="ml-auto flex items-center gap-2 text-sm text-muted">
                      <span className="h-1.5 w-24 rounded-full bg-sunken"><span className="block h-full rounded-full bg-signal" style={{ width: `${Math.min(p.score, 1) * 100}%` }} /></span>
                      {num(p.score)}
                    </span>
                  </summary>
                  <div className="border-t border-line px-5 py-4">
                    <p className="mb-3 text-sm text-muted">sens {num(p.dense)} · mots-clés {num(p.lexical)}</p>
                    <div className="max-w-[78ch] whitespace-pre-line leading-relaxed">{p.contenu}</div>
                  </div>
                </details>
              </li>
            ))}
          </ol>
        ))}
    </div>
  );
}
