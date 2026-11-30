// Briques visuelles partagées : graphiques en SVG maison (pas de bibliothèque de graphiques à charger).
import { motion } from "motion/react";
import { AlertTriangle, Info as InfoIcon } from "lucide-react";
import type { ReactNode } from "react";

export const pct = (x: number | undefined, d = 0) =>
  x === undefined ? "–" : `${(x * 100).toLocaleString("fr-FR", { maximumFractionDigits: d, minimumFractionDigits: d })} %`; // espace insécable : « 60 % » ne se coupe pas
export const num = (x: number | undefined, d = 2) =>
  x === undefined ? "–" : x.toLocaleString("fr-FR", { maximumFractionDigits: d, minimumFractionDigits: d });

export function Panel({ titre, aside, children, className = "" }:
  { titre?: ReactNode; aside?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-line bg-surface p-5 ${className}`}>
      {(titre || aside) && (
        <header className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
          {titre && <h3 className="font-display text-lg font-semibold tracking-tight">{titre}</h3>}
          {aside && <div className="text-sm text-muted">{aside}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

const TONS = {
  valid: "bg-valid-soft text-valid", review: "bg-review-soft text-review",
  danger: "bg-danger-soft text-danger", signal: "bg-signal-soft text-signal", neutre: "bg-sunken text-muted",
};
export type Ton = keyof typeof TONS;

export function Pill({ ton, children, icone }: { ton: Ton; children: ReactNode; icone?: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-sm font-medium ${TONS[ton]}`}>
      {icone}{children}
    </span>
  );
}

export function Note({ ton = "neutre", children }: { ton?: Ton; children: ReactNode }) {
  const Icone = ton === "danger" || ton === "review" ? AlertTriangle : InfoIcon;
  return (
    <div role={ton === "danger" ? "alert" : "status"} className={`flex gap-3 rounded-xl px-4 py-3 text-[15px] ${TONS[ton]}`}>
      <Icone className="mt-0.5 size-[18px] shrink-0" aria-hidden />
      <div className="text-ink">{children}</div>
    </div>
  );
}

export function Kpi({ label, valeur, detail, ton }: { label: string; valeur: ReactNode; detail?: ReactNode; ton?: Ton }) {
  return (
    <div className="rounded-2xl border border-line bg-surface px-4 py-3">
      <div className="text-sm text-muted">{label}</div>
      <div className={`font-display text-[28px] font-semibold leading-tight tracking-tight ${ton ? TONS[ton].split(" ")[1] : ""}`}>{valeur}</div>
      {detail && <div className="text-sm text-muted">{detail}</div>}
    </div>
  );
}

/** Cadran de confiance : l'aiguille du seuil d'abstention reste visible, la couleur suit la décision. */
export function Cadran({ score, seuil, valide }: { score: number; seuil: number; valide: boolean }) {
  const pointe = (f: number, r: number) => {
    const a = Math.PI * (1 - f);
    return [100 + r * Math.cos(a), 100 - r * Math.sin(a)];
  };
  const [x1, y1] = pointe(seuil, 66);
  const [x2, y2] = pointe(seuil, 94);
  const [lx, ly] = pointe(seuil, 108);
  return (
    <figure className="relative w-full max-w-[260px]" aria-label={`Confiance ${pct(score)} ; seuil ${pct(seuil)}`}>
      <svg viewBox="0 0 200 118" className="w-full overflow-visible" aria-hidden>
        <path d="M 20 100 A 80 80 0 0 1 180 100" fill="none" stroke="var(--line)" strokeWidth="14" strokeLinecap="round" />
        <motion.path d="M 20 100 A 80 80 0 0 1 180 100" fill="none" pathLength={1}
          stroke={valide ? "var(--valid)" : "var(--review)"} strokeWidth="14" strokeLinecap="round"
          initial={{ pathLength: 0 }} animate={{ pathLength: Math.max(score, 0.001) }}
          transition={{ duration: 0.9, ease: [0.2, 0.8, 0.2, 1] }} />
        <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--ink)" strokeWidth="3" strokeLinecap="round" />
        <text x={lx} y={ly} textAnchor="middle" fontSize="10" fill="var(--muted)">seuil</text>
      </svg>
      <figcaption className="absolute inset-x-0 bottom-0 text-center">
        <div className="font-display text-[40px] font-semibold leading-none tracking-tight">{pct(score)}</div>
        <div className="mt-1 text-sm text-muted">confiance · seuil {pct(seuil)}</div>
      </figcaption>
    </figure>
  );
}

/** Barres horizontales triées ; `accent` met une barre en avant (ex. « À vérifier »). */
export function Barres({ donnees, max, accent, format = (v) => String(v) }:
  { donnees: [string, number][]; max?: number; accent?: (k: string) => boolean; format?: (v: number) => string }) {
  const haut = max ?? Math.max(1, ...donnees.map(([, v]) => v));
  return (
    <ul className="space-y-2">
      {donnees.map(([k, v]) => (
        <li key={k} className="grid grid-cols-[minmax(7rem,10rem)_1fr_3.5rem] items-center gap-3 text-sm">
          <span className="truncate text-muted" title={k}>{k}</span>
          <span className="h-2.5 rounded-full bg-sunken">
            <motion.span className={`block h-full rounded-full ${accent?.(k) ? "bg-review" : "bg-signal"}`}
              initial={{ width: 0 }} animate={{ width: `${(v / haut) * 100}%` }} transition={{ duration: 0.5 }} />
          </span>
          <span className="text-right font-medium">{format(v)}</span>
        </li>
      ))}
    </ul>
  );
}

/** Contributions signées autour de zéro : vers la catégorie (signal) ou contre (danger). */
export function BarresSignees({ donnees }: { donnees: { terme: string; contribution: number }[] }) {
  const m = Math.max(...donnees.map((d) => Math.abs(d.contribution)), 1e-9);
  return (
    <ul className="space-y-1.5">
      {donnees.map(({ terme, contribution: c }) => (
        <li key={terme} className="grid grid-cols-[1fr_minmax(6rem,8rem)_1fr] items-center gap-2 text-sm">
          <span className="flex justify-end">
            {c < 0 && <motion.span className="h-3 rounded-l-full bg-danger" initial={{ width: 0 }}
              animate={{ width: `${(-c / m) * 100}%` }} />}
          </span>
          <span className={`truncate text-center font-medium ${c < 0 ? "text-danger" : "text-ink"}`}>{terme}</span>
          <span className="flex">
            {c > 0 && <motion.span className="h-3 rounded-r-full bg-signal" initial={{ width: 0 }}
              animate={{ width: `${(c / m) * 100}%` }} />}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** Histogramme des scores (20 classes) avec la ligne du seuil. */
export function Histogramme({ valeurs, seuil }: { valeurs: number[]; seuil: number }) {
  const n = 20;
  const bacs = Array.from({ length: n }, () => 0);
  valeurs.forEach((v) => { bacs[Math.min(n - 1, Math.floor(v * n))] += 1; });
  const haut = Math.max(1, ...bacs);
  return (
    <svg viewBox="0 0 400 170" className="w-full" role="img"
      aria-label={`Répartition des confiances de ${valeurs.length} tickets, seuil ${pct(seuil)}`}>
      {bacs.map((b, i) => (
        <rect key={i} x={i * 20 + 2} width={16} y={140 - (b / haut) * 125} height={(b / haut) * 125} rx={3}
          fill={(i + 0.5) / n < seuil ? "var(--review)" : "var(--signal)"} opacity={0.9}>
          <title>{`${pct(i / n)}–${pct((i + 1) / n)} : ${b} tickets`}</title>
        </rect>
      ))}
      <line x1={seuil * 400} x2={seuil * 400} y1={6} y2={142} stroke="var(--ink)" strokeDasharray="4 3" strokeWidth={1.5} />
      <text x={seuil * 400 + 5} y={16} fontSize="11" fill="var(--ink)">seuil</text>
      <line x1={0} x2={400} y1={140} y2={140} stroke="var(--line)" />
      {[0, 0.5, 1].map((t) => (
        <text key={t} x={t * 400} y={158} fontSize="11" fill="var(--muted)" textAnchor={t === 0 ? "start" : t === 1 ? "end" : "middle"}>{pct(t)}</text>
      ))}
    </svg>
  );
}

/** Matrice de confusion : l'intensité suit la part de la ligne, la diagonale en signal. */
export function Matrice({ classes, m, entetes = classes, lignes = "vrai", colonnes = "prédit" }:
  { classes: string[]; m: number[][]; entetes?: string[]; lignes?: string; colonnes?: string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-0.5 text-xs">
        <caption className="mb-2 text-left text-sm text-muted">Lignes : {lignes} · colonnes : {colonnes}</caption>
        <thead>
          <tr><th />{entetes.map((c) => <th key={c} scope="col" className="h-24 align-bottom font-normal text-muted">
            <span className="inline-block max-w-6 [writing-mode:vertical-rl] rotate-180 text-left">{c}</span></th>)}</tr>
        </thead>
        <tbody>
          {m.map((ligne, i) => {
            const total = ligne.reduce((a, b) => a + b, 0) || 1;
            return (
              <tr key={classes[i]}>
                <th scope="row" className="whitespace-nowrap pr-2 text-right font-normal text-muted">{classes[i]}</th>
                {ligne.map((v, j) => (
                  <td key={j} className="h-9 min-w-9 rounded text-center tabular-nums"
                    style={{ background: `color-mix(in srgb, ${entetes[j] === classes[i] ? "var(--signal)" : "var(--danger)"} ${Math.round((v / total) * 100)}%, var(--sunken))`,
                      color: v / total > 0.5 ? "var(--surface)" : "var(--ink)" }}>{v}</td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function Chargement({ texte }: { texte: string }) {
  return (
    <div role="status" className="flex items-center gap-3 text-muted">
      <span className="size-4 animate-spin rounded-full border-2 border-signal border-t-transparent" aria-hidden />
      {texte}
    </div>
  );
}
