import { Check, X } from "lucide-react";
import type { Info } from "../api";
import { Matrice, Note, Panel, Pill, num, pct } from "../ui";

export default function ModeleVue({ info }: { info: Info | null }) {
  if (!info) return <Note ton="danger">Mesures indisponibles : /info ne répond pas.</Note>;
  const m = info.metriques;
  const seuils: [string, string, string, boolean][] = [
    ["F1 macro", "≥ 0,85", num(m.f1_macro, 3), (m.f1_macro ?? 0) >= 0.85],
    ["Couverture automatique", "≥ 70 %", pct(m.couverture, 1), (m.couverture ?? 0) >= 0.7],
    ["Précision des tickets traités seuls", "≥ 90 %", pct(m.precision_couverts, 1), (m.precision_couverts ?? 0) >= 0.9],
    ["Qualification globale", "≥ 80 %", pct(m.taux_global, 1), (m.taux_global ?? 0) >= 0.8],
    ["Bon runbook (jeu d'or)", "≥ 90 %", pct(m.pertinence_runbook, 1), (m.pertinence_runbook ?? 0) >= 0.9],
    ["Réponses VALIDE citant une source", "100 %", pct(m.sources_citees_valides), m.sources_citees_valides === 1],
    ["Latence p95 de /v1/resolve", "< 100 ms", `${Math.round(m.latence_p95_ms_resolve ?? 0)} ms`, (m.latence_p95_ms_resolve ?? 1e9) < 100],
  ];
  const atteints = seuils.filter((s) => s[3]).length;
  const retenue = m.experience_retenue;

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-display text-[clamp(2rem,4vw,2.75rem)] font-semibold leading-[1.05] tracking-tight">Le modèle et ses mesures</h1>
        <p className="mt-2 max-w-[62ch] text-[17px] text-muted">
          Mesures sur {m.n_test?.toLocaleString("fr-FR") ?? "–"} tickets jamais vus à l'entraînement, lues dans <code className="font-mono text-[15px]">models/metrics.json</code>.
        </p>
      </header>

      <Panel titre="Critères fixés au cadrage" aside={<Pill ton={atteints === seuils.length ? "valid" : "review"}>{atteints} sur {seuils.length} atteints</Pill>}>
        <ul className="divide-y divide-line">
          {seuils.map(([nom, objectif, mesure, ok]) => (
            <li key={nom} className="grid grid-cols-[1fr_auto_auto] items-center gap-4 py-3">
              <span>{nom}</span>
              <span className="text-sm text-muted">objectif {objectif}</span>
              <span className={`inline-flex w-28 items-center justify-end gap-1.5 font-display text-lg font-semibold ${ok ? "text-valid" : "text-danger"}`}>
                {ok ? <Check className="size-4" aria-label="atteint" /> : <X className="size-4" aria-label="non atteint" />}{mesure}
              </span>
            </li>
          ))}
        </ul>
      </Panel>

      {m.calibration && (
        <Panel titre="Que vaut un score ?" aside="score annoncé contre justesse réelle, par tranche">
          <p className="mb-2 flex flex-wrap gap-5 text-sm text-muted">
            <span className="inline-flex items-center gap-2"><span className="size-3 rounded-full border-2 border-muted" />score moyen annoncé</span>
            <span className="inline-flex items-center gap-2"><span className="size-3 rounded-full bg-valid" />justesse réelle</span>
            <span className="inline-flex items-center gap-2"><svg viewBox="0 0 4 14" className="h-3.5 w-1" aria-hidden><line x1="2" x2="2" y1="0" y2="14" stroke="var(--ink)" strokeWidth="1.5" strokeDasharray="3 2" /></svg>seuil d'abstention</span>
          </p>
          <Calibration tranches={m.calibration} seuil={info.seuil_abstention} />
          <p className="mt-4 max-w-[70ch] text-sm text-muted">
            Le modèle est sous-confiant : il a raison plus souvent que son score ne l'annonce. Le seuil de {pct(info.seuil_abstention)} est donc prudent.
          </p>
        </Panel>
      )}

      <div className="grid gap-5 xl:grid-cols-2">
        {m.par_classe && (
          <Panel titre="Par catégorie" className="min-w-0">
            <div className="overflow-x-auto">
            <table className="w-full min-w-[30rem] text-sm">
              <thead className="text-muted"><tr><th className="py-2 text-left font-normal">Catégorie</th><th className="font-normal">Précision</th><th className="font-normal">Rappel</th><th className="font-normal">F1</th><th className="text-right font-normal">Tickets</th></tr></thead>
              <tbody className="divide-y divide-line">
                {Object.entries(m.par_classe).sort((a, b) => b[1]["f1-score"] - a[1]["f1-score"]).map(([c, v]) => (
                  <tr key={c}>
                    <td className="py-2">{c}</td>
                    {[v.precision, v.recall, v["f1-score"]].map((x, i) => (
                      <td key={i} className="px-2"><span className="flex items-center gap-2"><span className="h-1.5 flex-1 rounded-full bg-sunken">
                        <span className="block h-full rounded-full bg-signal" style={{ width: `${x * 100}%` }} /></span>{num(x)}</span></td>
                    ))}
                    <td className="text-right text-muted">{v.support}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          </Panel>
        )}
        {m.matrice_confusion && m.classes && (
          <Panel titre="Matrice de confusion" className="min-w-0"><Matrice classes={m.classes} m={m.matrice_confusion} /></Panel>
        )}
      </div>

      {m.experiences && (
        <Panel titre="Grille d'expériences" aside={m.experiences_mesure ? `mesurée sur la ${m.experiences_mesure}` : undefined}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-muted"><tr><th className="py-2 text-left font-normal">Configuration</th><th className="text-right font-normal">F1 macro</th><th className="text-right font-normal">Couverture</th><th className="text-right font-normal">Précision des traités seuls</th></tr></thead>
              <tbody className="divide-y divide-line">
                {[...m.experiences].sort((a, b) => b.f1_macro - a.f1_macro).map((x) => {
                  const choisie = retenue && x.classifieur === retenue.classifieur && x.ngram_max === retenue.ngram_max && x.C === retenue.C;
                  return (
                    <tr key={`${x.classifieur}-${x.ngram_max}-${x.C}`} className={choisie ? "bg-signal-soft" : ""}>
                      <td className="py-2 pl-2">{x.classifieur} · n-grammes 1 à {x.ngram_max} · C = {Number(x.C)} {choisie && <Pill ton="signal">retenue</Pill>}</td>
                      <td className="text-right">{num(x.f1_macro, 4)}</td><td className="text-right">{pct(x.couverture, 1)}</td>
                      <td className="pr-2 text-right">{pct(x.precision_couverts, 1)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-sm text-muted">À F1 quasi égal (écart sous 0,01), la configuration retenue garde la meilleure précision sur les tickets traités sans humain.</p>
        </Panel>
      )}
    </div>
  );
}

/** Deux points par tranche : le score moyen annoncé et la justesse observée ; l'écart se lit d'un coup d'œil. */
function Calibration({ tranches, seuil }: { tranches: NonNullable<Info["metriques"]["calibration"]>; seuil: number }) {
  const x = (v: number) => 190 + v * 780;
  return (
    <svg viewBox="0 0 1000 260" className="w-full" role="img" aria-label="Score moyen et justesse réelle par tranche de score">
      {[0, 0.25, 0.5, 0.75, 1].map((t) => (
        <g key={t}>
          <line x1={x(t)} x2={x(t)} y1={10} y2={225} stroke="var(--line)" />
          <text x={x(t)} y={245} fontSize="12" textAnchor="middle" fill="var(--muted)">{pct(t)}</text>
        </g>
      ))}
      <line x1={x(seuil)} x2={x(seuil)} y1={10} y2={225} stroke="var(--ink)" strokeDasharray="4 3" />
      {tranches.map((t, i) => {
        const y = 28 + i * 36;
        return (
          <g key={t.tranche}>
            <text x={0} y={y + 4} fontSize="13" fill="var(--ink)">{t.tranche.replace(/\./g, ",")}</text>
            <text x={0} y={y + 19} fontSize="11" fill="var(--muted)">{t.n.toLocaleString("fr-FR")} tickets</text>
            <line x1={x(t.confiance_moyenne)} x2={x(t.justesse)} y1={y} y2={y} stroke="var(--valid)" strokeWidth="4" opacity="0.35" />
            <circle cx={x(t.confiance_moyenne)} cy={y} r="6" fill="var(--surface)" stroke="var(--muted)" strokeWidth="2.5" />
            <circle cx={x(t.justesse)} cy={y} r="6.5" fill="var(--valid)" />
          </g>
        );
      })}
    </svg>
  );
}
