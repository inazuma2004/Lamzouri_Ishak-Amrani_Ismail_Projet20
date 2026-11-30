import { useMemo, useRef, useState } from "react";
import Papa from "papaparse";
import { Database, Download, Upload } from "lucide-react";
import echantillon from "../../../data/sample/tickets_sample.csv?raw";
import { api, type Derive, type Prediction } from "../api";
import { Barres, Chargement, Histogramme, Kpi, Matrice, Note, Panel, num, pct } from "../ui";

type Ligne = Record<string, string>;
const TAILLE_MAX = 20 * 1024 * 1024; // 20 Mo
const TICKETS_MAX = 20_000; // 40 lots de 500 : sous la limite de 120 requêtes par minute de l'API
interface Resultat { lignes: Ligne[]; predictions: Prediction[]; derive: Derive | null; nom: string }

export default function LotVue({ seuil }: { seuil: number }) {
  const [res, setRes] = useState<Resultat | null>(null);
  const [erreur, setErreur] = useState("");
  const [attente, setAttente] = useState("");
  const [survol, setSurvol] = useState(false);
  const demande = useRef(0); // seul le dernier fichier déposé affiche son résultat

  async function traiter(csv: string, nom: string) {
    const numero = ++demande.current;
    setErreur(""); setRes(null);
    const lu = Papa.parse<Ligne>(csv, { header: true, skipEmptyLines: true });
    if (!lu.meta.fields?.includes("Document")) { setErreur("Le CSV doit contenir une colonne « Document »."); return; }
    const textes = lu.data.map((l) => l.Document ?? "");
    if (!textes.length) { setErreur("Le fichier ne contient aucun ticket."); return; }
    if (textes.length > TICKETS_MAX) {
      setErreur(`${textes.length.toLocaleString("fr-FR")} tickets : la page en traite ${TICKETS_MAX.toLocaleString("fr-FR")} au plus. Découpez le fichier.`);
      return;
    }
    setAttente(`Qualification de ${textes.length} tickets…`);
    const [p, d] = await Promise.all([api.predireLot(textes), api.derive(textes.filter((t) => t.trim()))]);
    if (numero !== demande.current) return;
    setAttente("");
    if (!p.ok) { setErreur(p.message); return; }
    setRes({ lignes: lu.data, predictions: p.data, derive: d.ok ? d.data : null, nom });
  }

  function lireFichier(f: File | undefined) {
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".csv")) { setErreur("Déposez un fichier .csv."); return; }
    if (f.size > TAILLE_MAX) { setErreur("Fichier de plus de 20 Mo : découpez-le avant de le déposer."); return; }
    f.text().then((t) => traiter(t, f.name), () => setErreur("Fichier illisible."));
  }

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-display text-[clamp(2rem,4vw,2.75rem)] font-semibold leading-[1.05] tracking-tight">Qualifier un lot de tickets</h1>
        <p className="mt-2 max-w-[62ch] text-[17px] text-muted">
          Un CSV avec une colonne <code className="font-mono text-[15px]">Document</code>. S'il contient aussi
          <code className="font-mono text-[15px]"> Topic_group</code>, la page mesure la justesse.
        </p>
      </header>

      <div className="grid gap-4 md:grid-cols-[1fr_auto]">
        <label onDragOver={(e) => { e.preventDefault(); setSurvol(true); }} onDragLeave={() => setSurvol(false)}
          onDrop={(e) => { e.preventDefault(); setSurvol(false); lireFichier(e.dataTransfer.files[0]); }}
          className={`flex cursor-pointer items-center gap-4 rounded-2xl border-2 border-dashed px-5 py-6 transition-colors ${
            survol ? "border-signal bg-signal-soft" : "border-line bg-surface hover:border-signal"}`}>
          <Upload className="size-6 text-signal" aria-hidden />
          <span><span className="font-medium">Déposer un CSV ici</span><span className="block text-sm text-muted">ou cliquer pour choisir un fichier</span></span>
          <input type="file" accept=".csv,text/csv" className="sr-only" onChange={(e) => lireFichier(e.target.files?.[0])} />
        </label>
        <button onClick={() => traiter(echantillon, "tickets_sample.csv")}
          className="flex cursor-pointer items-center gap-3 rounded-2xl border border-line bg-surface px-5 py-4 text-left hover:border-signal">
          <Database className="size-5 text-signal" aria-hidden />
          <span><span className="font-medium">Utiliser l'échantillon du dépôt</span><span className="block text-sm text-muted">120 tickets étiquetés, 15 par catégorie</span></span>
        </button>
      </div>

      {attente && <Chargement texte={attente} />}
      {erreur && <Note ton="danger">{erreur}</Note>}
      {res ? <Analyse res={res} seuil={seuil} /> : !attente && !erreur && (
        <p className="rounded-2xl border border-dashed border-line px-6 py-10 text-center text-muted">
          Déposez un fichier ou prenez l'échantillon : répartition, confiance, justesse et dérive s'afficheront ici.
        </p>
      )}
    </div>
  );
}

function Analyse({ res, seuil }: { res: Resultat; seuil: number }) {
  const { predictions: p, lignes, derive } = res;
  const n = p.length;
  const valides = p.filter((x) => x.status === "VALIDE").length;
  const aVerifier = p.filter((x) => x.status === "A_VERIFIER").length;
  const refus = n - valides - aVerifier;
  const verite = lignes[0]?.Topic_group !== undefined ? lignes.map((l) => l.Topic_group) : null;

  const repartition = useMemo(() => {
    const c = new Map<string, number>();
    p.forEach((x) => { const k = x.label === "INDETERMINE" ? "À vérifier" : x.label === "REFUS" ? "Refusé" : x.label; c.set(k, (c.get(k) ?? 0) + 1); });
    return [...c.entries()].sort((a, b) => b[1] - a[1]);
  }, [p]);

  const justesse = useMemo(() => {
    if (!verite) return null;
    const couverts = p.map((x, i) => [x, verite[i]] as const).filter(([x]) => x.status === "VALIDE");
    const justes = couverts.filter(([x, v]) => x.label === v).length;
    const classes = [...new Set(verite)].sort();
    const colonnes = [...classes, "INDETERMINE"];
    const entetes = [...classes, "À vérifier"];
    const m = classes.map((v) => colonnes.map((c) => p.filter((x, i) => verite[i] === v && x.label === c).length));
    return { taux: couverts.length ? justes / couverts.length : 0, classes, entetes, m };
  }, [p, verite]);

  function telecharger() {
    const csv = Papa.unparse(lignes.map((l, i) => ({ ...l, categorie: p[i].label, confiance: p[i].score, statut: p[i].status })));
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: res.nom.replace(/\.csv$/i, "") + "_annote.csv" });
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5" aria-live="polite">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi label="Tickets" valeur={n.toLocaleString("fr-FR")} detail={res.nom} />
        <Kpi label="Traités sans humain" valeur={pct(valides / n)} detail={`${valides} tickets`} ton="valid" />
        <Kpi label="À vérifier" valeur={aVerifier} detail="confiance sous le seuil" ton="review" />
        <Kpi label="Refusés" valeur={refus} detail="vides ou trop longs" />
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Panel titre="Répartition des catégories"><Barres donnees={repartition} accent={(k) => k === "À vérifier"} /></Panel>
        <Panel titre="Confiance du modèle" aside={`seuil ${pct(seuil)}`}>
          <Histogramme valeurs={p.filter((x) => x.status !== "REFUS").map((x) => x.score)} seuil={seuil} />
        </Panel>
      </div>
      {justesse && (
        <Panel titre="Vérité contre prédiction" aside={<>justesse des tickets traités sans humain : <strong className="text-ink">{pct(justesse.taux, 1)}</strong></>}>
          <Matrice classes={justesse.classes} entetes={justesse.entetes} m={justesse.m} lignes="vraie catégorie" colonnes="prédiction" />
        </Panel>
      )}
      {derive && (
        <Panel titre="Dérive par rapport aux données d'entraînement">
          <div className="grid gap-3 sm:grid-cols-3">
            <Kpi label="Mots inconnus du modèle" valeur={pct(derive.lot.hors_vocabulaire, 1)} detail={`${derive.ecarts.hors_vocabulaire >= 0 ? "+" : ""}${pct(derive.ecarts.hors_vocabulaire, 1)} vs entraînement`} />
            <Kpi label="Confiance moyenne" valeur={num(derive.lot.confiance_moyenne)} detail={`${derive.ecarts.confiance_moyenne >= 0 ? "+" : ""}${num(derive.ecarts.confiance_moyenne, 3)} vs entraînement`} />
            <Kpi label="Taux d'abstention" valeur={pct(derive.lot.taux_abstention)} detail={`${derive.ecarts.taux_abstention >= 0 ? "+" : ""}${pct(derive.ecarts.taux_abstention, 1)} vs entraînement`} />
          </div>
          <div className="mt-4">
            {derive.alerte ? <Note ton="danger">Le vocabulaire s'éloigne de l'entraînement : étiqueter un nouvel échantillon avant tout réentraînement.</Note>
              : !derive.lot_suffisant ? <Note>Lot trop petit (moins de 20 tickets) pour juger la dérive.</Note>
              : <Note ton="valid">Pas de dérive détectée sur ce lot.</Note>}
          </div>
        </Panel>
      )}
      <Panel titre="Tickets annotés" aside={
        <button onClick={telecharger} className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-line px-3 py-1.5 text-ink hover:border-signal">
          <Download className="size-4" aria-hidden />Télécharger le CSV annoté
        </button>}>
        <div className="max-h-[420px] overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-surface text-muted"><tr>
              <th className="py-2 pr-4 font-normal">Ticket</th><th className="pr-4 font-normal">Catégorie</th>
              {verite && <th className="pr-4 font-normal">Vérité</th>}<th className="w-40 font-normal">Confiance</th></tr></thead>
            <tbody className="divide-y divide-line">
              {p.slice(0, 300).map((x, i) => (
                <tr key={i}>
                  <td className="max-w-[44ch] truncate py-2 pr-4" title={x.text}>{x.text}</td>
                  <td className={`pr-4 ${x.status === "VALIDE" ? "" : "text-review"}`}>{x.label === "INDETERMINE" ? "À vérifier" : x.label === "REFUS" ? "Refusé" : x.label}</td>
                  {verite && <td className="pr-4 text-muted">{verite[i]}</td>}
                  <td><span className="flex items-center gap-2"><span className="h-1.5 flex-1 rounded-full bg-sunken">
                    <span className={`block h-full rounded-full ${x.status === "VALIDE" ? "bg-signal" : "bg-review"}`} style={{ width: `${x.score * 100}%` }} /></span>
                    <span className="w-12 whitespace-nowrap text-right">{pct(x.score)}</span></span></td>
                </tr>
              ))}
            </tbody>
          </table>
          {n > 300 && <p className="pt-3 text-sm text-muted">300 premières lignes affichées sur {n} ; le CSV téléchargé contient tout.</p>}
        </div>
      </Panel>
    </div>
  );
}
