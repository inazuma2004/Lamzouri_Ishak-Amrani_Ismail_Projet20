// Briques de l'application : notifications, boîte de dialogue, palette de commandes, thème.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { CheckCircle2, CornerDownLeft, Search, TriangleAlert, X } from "lucide-react";

// ------------------------------------------------------------------ notifications
type Toast = { id: number; texte: string; ton: "valid" | "danger" };
const ContexteToast = createContext<(texte: string, ton?: Toast["ton"]) => void>(() => {});
export const useNotifier = () => useContext(ContexteToast);

export function Notifications({ children }: { children: ReactNode }) {
  const [liste, setListe] = useState<Toast[]>([]);
  const notifier = useCallback((texte: string, ton: Toast["ton"] = "valid") => {
    const id = Date.now() + Math.random();
    setListe((l) => [...l, { id, texte, ton }]);
    setTimeout(() => setListe((l) => l.filter((t) => t.id !== id)), 4000);
  }, []);
  return (
    <ContexteToast.Provider value={notifier}>
      {children}
      {/* aria-live : annoncé par les lecteurs d'écran sans voler le focus */}
      <div aria-live="polite" className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2">
        <AnimatePresence>
          {liste.map((t) => (
            <motion.div key={t.id} layout initial={{ opacity: 0, y: 12, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, x: 24, transition: { duration: 0.15 } }}
              className="pointer-events-auto flex items-start gap-3 rounded-xl border border-line bg-surface px-4 py-3 shadow-[0_8px_30px_rgb(0_0_0/0.12)]">
              {t.ton === "valid" ? <CheckCircle2 className="mt-0.5 size-[18px] shrink-0 text-valid" aria-hidden />
                : <TriangleAlert className="mt-0.5 size-[18px] shrink-0 text-danger" aria-hidden />}
              <p className="text-[15px]">{t.texte}</p>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </ContexteToast.Provider>
  );
}

// ------------------------------------------------------------------ boîte de dialogue
export function Dialogue({ ouvert, titre, onFermer, children }:
  { ouvert: boolean; titre: string; onFermer: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (ouvert && !d.open) d.showModal(); // élément natif : focus piégé, Échap, fond inerte
    if (!ouvert && d.open) d.close();
  }, [ouvert]);
  return (
    <dialog ref={ref} onClose={onFermer} aria-label={titre}
      className="m-auto w-[min(32rem,calc(100vw-2rem))] rounded-2xl border border-line bg-surface p-0 text-ink shadow-2xl backdrop:bg-[rgb(12_17_27/0.55)] backdrop:backdrop-blur-sm">
      <div className="flex items-center justify-between border-b border-line px-5 py-4">
        <h2 className="font-display text-lg font-semibold tracking-tight">{titre}</h2>
        <button onClick={onFermer} aria-label="Fermer" className="grid size-9 cursor-pointer place-items-center rounded-lg text-muted hover:bg-sunken hover:text-ink">
          <X className="size-[18px]" aria-hidden />
        </button>
      </div>
      <div className="p-5">{children}</div>
    </dialog>
  );
}

// ------------------------------------------------------------------ palette de commandes (Ctrl+K)
export interface Commande { id: string; titre: string; groupe: string; icone: ReactNode; action: () => void; raccourci?: string }

export function Palette({ commandes }: { commandes: Commande[] }) {
  const [ouverte, setOuverte] = useState(false);
  const [requete, setRequete] = useState("");
  const [actif, setActif] = useState(0);
  const champ = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const clavier = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setOuverte((o) => !o); }
    };
    const ouvrir = () => setOuverte(true);
    window.addEventListener("keydown", clavier);
    window.addEventListener("ouvrir-palette", ouvrir);
    return () => { window.removeEventListener("keydown", clavier); window.removeEventListener("ouvrir-palette", ouvrir); };
  }, []);
  useEffect(() => {
    if (!ouverte) return;
    setRequete(""); setActif(0);
    // l'effet de Dialogue (enfant) a déjà appelé showModal, qui donne le focus au bouton Fermer :
    // on le rend tout de suite au champ de recherche
    champ.current?.focus();
  }, [ouverte]);

  const filtrees = useMemo(() => {
    const q = requete.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "");
    return commandes.filter((c) => c.titre.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "").includes(q));
  }, [commandes, requete]);
  const lancer = (c?: Commande) => { if (!c) return; setOuverte(false); c.action(); };

  return (
    <Dialogue ouvert={ouverte} titre="Aller à, ou faire…" onFermer={() => setOuverte(false)}>
      <div className="-m-5">
        <label className="flex items-center gap-3 border-b border-line px-5 py-3">
          <Search className="size-[18px] text-muted" aria-hidden />
          <span className="sr-only">Rechercher une commande</span>
          <input ref={champ} value={requete} onChange={(e) => { setRequete(e.target.value); setActif(0); }}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") { e.preventDefault(); setActif((a) => Math.min(a + 1, filtrees.length - 1)); }
              if (e.key === "ArrowUp") { e.preventDefault(); setActif((a) => Math.max(a - 1, 0)); }
              if (e.key === "Enter") { e.preventDefault(); lancer(filtrees[actif]); }
            }}
            placeholder="Écran, action…" className="w-full bg-transparent py-1 text-[16px] outline-none" />
        </label>
        <ul role="listbox" aria-label="Commandes" className="max-h-80 overflow-y-auto p-2">
          {filtrees.length === 0 && <li className="px-3 py-6 text-center text-muted">Aucune commande ne correspond.</li>}
          {filtrees.map((c, i) => (
            <li key={c.id} role="option" aria-selected={i === actif}>
              <button onMouseEnter={() => setActif(i)} onClick={() => lancer(c)}
                className={`flex w-full cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 text-left ${i === actif ? "bg-signal-soft text-signal" : ""}`}>
                <span className="text-muted">{c.icone}</span>
                <span className="flex-1">{c.titre}</span>
                <span className="text-xs text-muted">{c.raccourci ?? c.groupe}</span>
                {i === actif && <CornerDownLeft className="size-4" aria-hidden />}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </Dialogue>
  );
}

// ------------------------------------------------------------------ thème
export type Theme = "systeme" | "clair" | "sombre";
export function useTheme(): [Theme, (t: Theme) => void] {
  const [theme, setTheme] = useState<Theme>(() => {
    try { return (localStorage.getItem("incidents.theme") as Theme) || "systeme"; } catch { return "systeme"; }
  });
  useEffect(() => {
    const racine = document.documentElement;
    if (theme === "systeme") racine.removeAttribute("data-theme");
    else racine.setAttribute("data-theme", theme === "sombre" ? "dark" : "light");
    try { localStorage.setItem("incidents.theme", theme); } catch { /* préférence non gardée */ }
  }, [theme]);
  return [theme, setTheme];
}
