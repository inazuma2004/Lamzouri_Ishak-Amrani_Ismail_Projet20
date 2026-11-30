import { useCallback, useEffect, useMemo, useState } from "react";
import { AnimatePresence, MotionConfig, motion, useReducedMotion } from "motion/react";
import {
  BookMarked, BookOpen, ChartNoAxesColumn, Command, Files, Flag, KeyRound, LogOut, Monitor, Moon, PenLine, Radio,
  Shapes, ShieldCheck, Sun, Ticket as TicketIcon, UserCog, Users,
} from "lucide-react";
import { api, connecter, session as stockSession, type Explication, type Info, type Mission, type Session } from "./api";
import { Notifications, Palette, useNotifier, useTheme, type Commande, type Theme } from "./shell";
import { Note, num, pct } from "./ui";
import TicketVue from "./views/Ticket";
import LotVue from "./views/Lot";
import ProceduresVue from "./views/Procedures";
import SupervisionVue from "./views/Supervision";
import ModeleVue from "./views/Modele";
import AdminVue from "./views/Admin";
import { ChampMotDePasse, DialogueMotDePasse } from "./views/MotDePasse";

export interface Element { id: number; texte: string; mission: Mission; explication: Explication | null; corrige?: string }

const VUES = [
  { id: "ticket", titre: "Ticket", icone: TicketIcon, admin: false },
  { id: "lot", titre: "Lot de tickets", icone: Files, admin: false },
  { id: "procedures", titre: "Procédures", icone: BookOpen, admin: false },
  { id: "supervision", titre: "Supervision", icone: Users, admin: false },
  { id: "modele", titre: "Modèle", icone: ChartNoAxesColumn, admin: false },
  { id: "admin", titre: "Administration", icone: UserCog, admin: true },
] as const;
type Vue = (typeof VUES)[number]["id"];

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <Notifications><Application /></Notifications>
    </MotionConfig>
  );
}

function Application() {
  const notifier = useNotifier();
  const [theme, setTheme] = useTheme();
  const [info, setInfo] = useState<Info | null>(null);
  const [erreurInfo, setErreurInfo] = useState("");
  const [sess, setSess] = useState<Session | null>(() => stockSession.lire());
  const [motif, setMotif] = useState("");
  const [vue, setVue] = useState<Vue>("ticket");
  const [historique, setHistorique] = useState<Element[]>([]);
  const [mdpOuvert, setMdpOuvert] = useState(false);

  const fermer = useCallback((raison = "") => { stockSession.effacer(); setSess(null); setMotif(raison); setVue("ticket"); }, []);

  useEffect(() => {
    api.info().then((r) => (r.ok ? setInfo(r.data) : setErreurInfo(r.message)));
    const expiree = () => fermer("Votre session a expiré ou a été fermée : reconnectez-vous.");
    window.addEventListener("session-expiree", expiree);
    return () => window.removeEventListener("session-expiree", expiree);
  }, [fermer]);

  useEffect(() => {
    // déconnexion à l'échéance du jeton, même sans requête : pas d'écran « connecté » trompeur
    if (!sess) return;
    const t = setTimeout(() => fermer("Session de 30 minutes terminée : reconnectez-vous."), sess.expire - Date.now());
    return () => clearTimeout(t);
  }, [sess, fermer]);

  const ajouter = useCallback((e: Omit<Element, "id">) =>
    setHistorique((h) => [{ ...e, id: h.length + 1 }, ...h]), []);
  const corriger = useCallback((id: number, categorie: string) => {
    setHistorique((h) => h.map((e) => (e.id === id ? { ...e, corrige: categorie } : e)));
    notifier(`Correction enregistrée : ${categorie}.`);
  }, [notifier]);

  const admin = sess?.role === "admin";
  const vues = VUES.filter((v) => !v.admin || admin);
  const commandes: Commande[] = useMemo(() => [
    ...vues.map((v) => ({ id: v.id, titre: `Aller à ${v.titre}`, groupe: "Écran", icone: <v.icone className="size-4" />, action: () => setVue(v.id) })),
    ...(["clair", "sombre", "systeme"] as Theme[]).map((t) => ({ id: `theme-${t}`, titre: `Thème ${t === "systeme" ? "du système" : t}`,
      groupe: "Affichage", icone: t === "clair" ? <Sun className="size-4" /> : t === "sombre" ? <Moon className="size-4" /> : <Monitor className="size-4" />,
      action: () => setTheme(t) })),
    { id: "mdp", titre: "Changer mon mot de passe", groupe: "Compte", icone: <KeyRound className="size-4" />, action: () => setMdpOuvert(true) },
    { id: "sortie", titre: "Se déconnecter", groupe: "Compte", icone: <LogOut className="size-4" />, action: () => fermer() },
  ], [vues, setTheme, fermer]);

  if (!sess) return <Connexion info={info} erreur={erreurInfo} motif={motif} onOk={(s) => { setMotif(""); setSess(s); }} />;

  const seuil = info?.seuil_abstention ?? 0.6;
  const enAttente = historique.filter((e) => e.mission.statut === "A_VERIFIER" && !e.corrige).length;

  return (
    <>
      <a href="#contenu" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-surface focus:px-4 focus:py-2">
        Aller au contenu
      </a>
      <div className="min-h-dvh lg:grid lg:grid-cols-[248px_1fr]">
        <nav aria-label="Sections" className="sticky top-0 z-20 flex flex-col border-b border-line bg-surface/90 backdrop-blur lg:h-dvh lg:border-b-0 lg:border-r">
          <div className="flex items-center gap-2.5 px-5 pb-2 pt-4 lg:pt-6">
            <img src="/favicon.svg" alt="" className="size-8" />
            <div>
              <div className="font-display text-lg font-semibold leading-none tracking-tight">incidentsIT</div>
              <div className="text-xs text-muted">helpdesk assisté</div>
            </div>
            <button onClick={() => fermer()} aria-label="Se déconnecter"
              className="ml-auto grid size-10 cursor-pointer place-items-center rounded-xl text-muted hover:bg-sunken hover:text-ink lg:hidden">
              <LogOut className="size-[18px]" aria-hidden />
            </button>
          </div>
          <ul className="flex gap-1 overflow-x-auto px-3 pb-2 lg:mt-5 lg:flex-col">
            {vues.map(({ id, titre, icone: Icone }) => (
              <li key={id} className={id === "admin" ? "lg:mt-3 lg:border-t lg:border-line lg:pt-3" : ""}>
                <button onClick={() => setVue(id)} aria-current={vue === id ? "page" : undefined}
                  className={`relative flex w-full cursor-pointer items-center gap-3 whitespace-nowrap rounded-xl px-3 py-2.5 text-[15px] transition-colors ${
                    vue === id ? "font-medium text-signal" : "text-muted hover:bg-sunken hover:text-ink"}`}>
                  {vue === id && <motion.span layoutId="nav-actif" className="absolute inset-0 rounded-xl bg-signal-soft" transition={{ type: "spring", stiffness: 500, damping: 40 }} />}
                  <Icone className="relative size-[18px]" aria-hidden />
                  <span className="relative">{titre}</span>
                  {id === "supervision" && enAttente > 0 && (
                    <span className="relative ml-auto rounded-full bg-review px-1.5 text-xs font-semibold text-surface"
                      aria-label={`${enAttente} en attente`}>{enAttente}</span>
                  )}
                </button>
              </li>
            ))}
          </ul>
          <button onClick={() => window.dispatchEvent(new Event("ouvrir-palette"))}
            className="mx-3 mt-4 hidden cursor-pointer items-center gap-2 rounded-xl border border-line px-3 py-2 text-sm text-muted hover:border-signal hover:text-ink lg:flex">
            <Command className="size-4" aria-hidden />Actions<kbd className="ml-auto whitespace-nowrap rounded border border-line px-1.5 font-sans text-xs">Ctrl K</kbd>
          </button>
          {info && (
            <dl className="mx-5 mt-6 hidden space-y-2.5 text-sm lg:block">
              <div className="flex items-center gap-2 text-valid"><Radio className="size-4" aria-hidden />API v{info.version} connectée</div>
              <div className="flex justify-between"><dt className="text-muted">F1 macro</dt><dd>{num(info.metriques.f1_macro, 3)}</dd></div>
              <div className="flex justify-between"><dt className="text-muted">Traités sans humain</dt><dd>{pct(info.metriques.couverture, 1)}</dd></div>
              <div className="flex justify-between"><dt className="text-muted">Seuil d'abstention</dt><dd>{pct(seuil)}</dd></div>
            </dl>
          )}
          <div className="mt-auto hidden border-t border-line p-3 lg:block">
            <div className="flex items-center gap-3 rounded-xl px-2 py-2">
              <span className="grid size-9 place-items-center rounded-full bg-signal-soft font-medium text-signal" aria-hidden>
                {sess.identifiant.slice(0, 2).toUpperCase()}
              </span>
              <div className="min-w-0">
                <div className="truncate font-medium">{sess.identifiant}</div>
                <div className="flex items-center gap-1 text-xs text-muted">
                  {admin && <ShieldCheck className="size-3.5" aria-hidden />}{admin ? "administrateur" : "technicien"}
                </div>
              </div>
            </div>
            <div className="mt-1 grid grid-cols-3 gap-1">
              <SelecteurTheme theme={theme} setTheme={setTheme} />
              <button onClick={() => setMdpOuvert(true)} aria-label="Changer mon mot de passe"
                className="grid h-10 cursor-pointer place-items-center rounded-lg text-muted hover:bg-sunken hover:text-ink"><KeyRound className="size-[18px]" aria-hidden /></button>
              <button onClick={() => fermer()} aria-label="Se déconnecter"
                className="grid h-10 cursor-pointer place-items-center rounded-lg text-muted hover:bg-danger-soft hover:text-danger"><LogOut className="size-[18px]" aria-hidden /></button>
            </div>
          </div>
        </nav>

        <main id="contenu" className="mx-auto w-full max-w-[1240px] px-4 py-6 sm:px-8 lg:py-10">
          <AnimatePresence mode="wait">
            <motion.div key={vue} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, transition: { duration: 0.1 } }}
              transition={{ duration: 0.2 }}>
              {vue === "ticket" && <TicketVue seuil={seuil} dernier={historique[0]} onMission={ajouter} onCorrige={corriger} />}
              {vue === "lot" && <LotVue seuil={seuil} />}
              {vue === "procedures" && <ProceduresVue />}
              {vue === "supervision" && <SupervisionVue historique={historique} onCorrige={corriger} />}
              {vue === "modele" && <ModeleVue info={info} />}
              {vue === "admin" && admin && <AdminVue moi={sess} />}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
      <Palette commandes={commandes} />
      <DialogueMotDePasse ouvert={mdpOuvert} identifiant={sess.identifiant} onFermer={() => setMdpOuvert(false)}
        onChange={() => fermer("Mot de passe changé : reconnectez-vous avec le nouveau.")} />
    </>
  );
}

function SelecteurTheme({ theme, setTheme }: { theme: Theme; setTheme: (t: Theme) => void }) {
  const suivant: Record<Theme, Theme> = { systeme: "clair", clair: "sombre", sombre: "systeme" };
  const Icone = theme === "clair" ? Sun : theme === "sombre" ? Moon : Monitor;
  return (
    <button onClick={() => setTheme(suivant[theme])} aria-label={`Thème : ${theme === "systeme" ? "celui du système" : theme}. Changer`}
      className="grid h-10 cursor-pointer place-items-center rounded-lg text-muted hover:bg-sunken hover:text-ink">
      <Icone className="size-[18px]" aria-hidden />
    </button>
  );
}

// ------------------------------------------------------------------ connexion
function Connexion({ info, erreur, motif, onOk }: { info: Info | null; erreur: string; motif: string; onOk: (s: Session) => void }) {
  const [identifiant, setIdentifiant] = useState("");
  const [mdp, setMdp] = useState("");
  const [message, setMessage] = useState("");
  const [attente, setAttente] = useState(false);

  async function valider(e: React.FormEvent) {
    e.preventDefault();
    if (!identifiant.trim() || !mdp) { setMessage("Saisissez votre identifiant et votre mot de passe."); return; }
    setAttente(true);
    const r = await connecter(identifiant.trim(), mdp);
    setAttente(false);
    if (r.ok) onOk(r.data);
    else { setMessage(r.message); setMdp(""); }
  }

  return (
    <main className="grid min-h-dvh lg:grid-cols-[1.1fr_1fr]">
      <section aria-label="Présentation" className="relative hidden overflow-hidden bg-[#0e1526] text-white lg:flex lg:flex-col lg:justify-between lg:p-12">
        <div className="pointer-events-none absolute inset-0 opacity-[0.07] [background-image:linear-gradient(#fff_1px,transparent_1px),linear-gradient(90deg,#fff_1px,transparent_1px)] [background-size:40px_40px]" aria-hidden />
        <div className="relative flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="size-10" />
          <span className="font-display text-2xl font-semibold tracking-tight">incidentsIT</span>
        </div>
        <div className="relative">
          <h1 className="max-w-[16ch] font-display text-[clamp(2.4rem,3.6vw,3.6rem)] font-semibold leading-[1.02] tracking-tight">
            Un ticket entre, une procédure citée sort.
          </h1>
          <p className="mt-4 max-w-[46ch] text-[17px] leading-relaxed text-white/70">
            Cinq agents se passent le ticket : catégorie, priorité, recherche dans les runbooks, rédaction, vérification.
            Sous {pct(info?.seuil_abstention ?? 0.6)} de confiance, le ticket revient à un technicien.
          </p>
          <DemoRelais />
        </div>
        <dl className="relative grid grid-cols-3 gap-6 text-sm">
          {[["F1 macro", num(info?.metriques.f1_macro, 3)], ["Traités sans humain", pct(info?.metriques.couverture, 1)],
            ["Latence p95", info?.metriques.latence_p95_ms_resolve ? `${Math.round(info.metriques.latence_p95_ms_resolve)} ms` : "–"]].map(([k, v]) => (
            <div key={k}><dt className="text-white/55">{k}</dt><dd className="font-display text-2xl font-semibold">{v}</dd></div>
          ))}
        </dl>
      </section>

      <section className="grid place-items-center px-4 py-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <img src="/favicon.svg" alt="" className="size-10" />
            <span className="font-display text-2xl font-semibold tracking-tight">incidentsIT</span>
          </div>
          <h2 className="font-display text-[30px] font-semibold leading-tight tracking-tight">Connexion</h2>
          <p className="mt-1.5 text-muted">Compte fourni par l'administrateur du helpdesk.</p>
          {motif && <div className="mt-5"><Note ton="review">{motif}</Note></div>}
          <form onSubmit={valider} className="mt-6 space-y-4" noValidate>
            <label className="grid gap-1.5" htmlFor="identifiant">
              <span className="font-medium">Identifiant</span>
              <input id="identifiant" value={identifiant} onChange={(e) => setIdentifiant(e.target.value)} autoComplete="username"
                autoCapitalize="none" spellCheck={false} required aria-invalid={!!message}
                className="rounded-xl border border-line bg-sunken px-3.5 py-2.5 outline-none focus:border-signal" />
            </label>
            <ChampMotDePasse id="mot-de-passe" label="Mot de passe" valeur={mdp} onChange={setMdp} />
            {message && <Note ton="danger">{message}</Note>}
            <button disabled={attente}
              className="w-full cursor-pointer rounded-xl bg-signal px-4 py-3 font-medium text-surface transition-opacity hover:opacity-90 disabled:cursor-wait disabled:opacity-60">
              {attente ? "Vérification…" : "Se connecter"}
            </button>
          </form>
          <p className="mt-6 text-sm text-muted">
            Session de 30 minutes. Cinq essais manqués bloquent le compte 15 minutes.
          </p>
          {erreur && <div className="mt-4"><Note ton="danger">{erreur}</Note></div>}
          {info && <p className="mt-4 text-sm text-muted">API v{info.version} joignable · {info.modele}</p>}
        </div>
      </section>
    </main>
  );
}

/** La démonstration du relais, en boucle : un vrai exemple (compte bloqué -> Access, P2, source citée). */
function DemoRelais() {
  const reduit = useReducedMotion();
  const [etape, setEtape] = useState(reduit ? 6 : 0);
  useEffect(() => {
    if (reduit) return;
    const t = setInterval(() => setEtape((e) => (e + 1) % 9), 900);
    return () => clearInterval(t);
  }, [reduit]);
  const agents = [Shapes, Flag, BookMarked, PenLine, ShieldCheck];
  return (
    <div className="mt-10 max-w-[30rem] rounded-2xl border border-white/10 bg-white/[0.04] p-5" aria-hidden>
      <p className="text-[15px] text-white/80">« My account is locked after several failed login attempts »</p>
      <div className="relative mt-5 flex items-center justify-between">
        <span className="absolute inset-x-4 top-1/2 h-px -translate-y-1/2 bg-white/15" />
        <motion.span className="absolute left-4 top-1/2 h-px -translate-y-1/2 bg-[#7d93ff]"
          animate={{ width: `calc(${Math.min(etape, 5) / 5} * (100% - 2rem))` }} transition={{ duration: 0.5 }} />
        {agents.map((Icone, i) => (
          <motion.span key={i} className="relative grid size-10 place-items-center rounded-full border"
            animate={{ backgroundColor: etape > i ? "#3355ff" : "#0e1526", borderColor: etape > i ? "#7d93ff" : "rgba(255,255,255,0.2)",
              scale: etape === i + 1 ? 1.12 : 1 }} transition={{ duration: 0.3 }}>
            <Icone className="size-[18px]" />
          </motion.span>
        ))}
      </div>
      <motion.div className="mt-5 flex flex-wrap gap-2 text-sm" animate={{ opacity: etape >= 6 ? 1 : 0.15 }}>
        <span className="rounded-full bg-[#10302a] px-2.5 py-1 text-[#3fc792]">Access · 96 %</span>
        <span className="rounded-full bg-[#352612] px-2.5 py-1 text-[#f0a53a]">P2</span>
        <span className="rounded-full bg-white/10 px-2.5 py-1 font-mono text-[13px]">Access.md › Compte verrouillé</span>
      </motion.div>
    </div>
  );
}
