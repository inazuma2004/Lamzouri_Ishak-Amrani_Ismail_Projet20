import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api, type Stats } from "../api";
import type { Element } from "../App";
import { Barres, Kpi, Note, Panel, pct } from "../ui";
import Correction from "./Correction";

export default function SupervisionVue({ historique, onCorrige }: { historique: Element[]; onCorrige: (id: number, c: string) => void }) {
  const [stats, setStats] = useState<Stats | null>(null);
  const [erreur, setErreur] = useState("");
  const charger = () => api.stats().then((r) => (r.ok ? (setStats(r.data), setErreur("")) : setErreur(r.message)));
  useEffect(() => { charger(); }, []);

  const attente = historique.filter((e) => e.mission.statut === "A_VERIFIER" && !e.corrige);
  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-display text-[clamp(2rem,4vw,2.75rem)] font-semibold leading-[1.05] tracking-tight">Supervision</h1>
        <p className="mt-2 max-w-[62ch] text-[17px] text-muted">Les tickets qui attendent un technicien, et la santé de l'API.</p>
      </header>

      <Panel titre="File des techniciens" aside={`${attente.length} en attente dans cette session`}>
        {attente.length === 0 ? <Note ton="valid">Aucun ticket n'attend de vérification humaine.</Note> : (
          <ul className="divide-y divide-line">
            {attente.map((e) => (
              <li key={e.id} className="space-y-3 py-4 first:pt-0">
                <p className="max-w-[78ch] [overflow-wrap:anywhere]"><span className="text-muted">#{e.id}</span> {e.texte}</p>
                <p className="text-sm text-muted">Pressenti : {e.mission.categorie === "INDETERMINE" ? "indéterminé" : e.mission.categorie} ({pct(e.mission.score)}) · priorité {e.mission.priorite.niveau}</p>
                <Correction element={e} onCorrige={onCorrige} />
              </li>
            ))}
          </ul>
        )}
      </Panel>

      <section className="space-y-4" aria-label="Santé de l'API">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-xl font-semibold tracking-tight">Santé de l'API</h2>
          <button onClick={charger} className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-line bg-surface px-3 py-1.5 text-sm hover:border-signal">
            <RefreshCw className="size-4" aria-hidden />Actualiser
          </button>
        </div>
        {erreur && <Note ton="danger">{erreur}</Note>}
        {stats && (
          <>
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Kpi label="Requêtes" valeur={stats.requetes} detail="1 000 dernières au plus" />
              <Kpi label="Latence p95" valeur={`${Math.round(stats.latence_p95_ms)} ms`} detail="toutes routes, lots compris" />
              <Kpi label="Erreurs 4xx / 5xx" valeur={`${pct(stats.taux_4xx)} / ${pct(stats.taux_5xx)}`} ton={stats.taux_5xx > 0 ? "danger" : undefined} />
              <Kpi label="Abstentions" valeur={`${stats.abstentions} / ${stats.predictions}`} detail={`${stats.retours} correction${stats.retours > 1 ? "s" : ""} reçue${stats.retours > 1 ? "s" : ""}`} />
            </div>
            {Object.keys(stats.par_route).length > 0 && (
              <Panel titre="Requêtes par route">
                <Barres donnees={Object.entries(stats.par_route).sort((a, b) => b[1] - a[1])} />
              </Panel>
            )}
          </>
        )}
      </section>

      {historique.length > 0 && (
        <Panel titre="Historique de la session">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-muted"><tr><th className="py-2 pr-4 font-normal">Ticket</th><th className="pr-4 font-normal">Catégorie</th><th className="pr-4 font-normal">Confiance</th><th className="pr-4 font-normal">Priorité</th><th className="pr-4 font-normal">Statut</th><th className="font-normal">Corrigé en</th></tr></thead>
              <tbody className="divide-y divide-line">
                {historique.map((e) => (
                  <tr key={e.id}>
                    <td className="max-w-[40ch] truncate py-2 pr-4" title={e.texte}>{e.texte}</td>
                    <td className="pr-4">{e.mission.categorie}</td><td className="pr-4">{pct(e.mission.score)}</td>
                    <td className="pr-4">{e.mission.priorite.niveau}</td>
                    <td className={`pr-4 ${e.mission.statut === "VALIDE" ? "text-valid" : "text-review"}`}>{e.mission.statut === "VALIDE" ? "Validé" : "À vérifier"}</td>
                    <td>{e.corrige ?? ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </div>
  );
}
