// Recette de bout en bout de l'interface, dans un vrai navigateur (Edge ou Chrome installé sur le poste).
// Prérequis : l'API tourne et sert l'interface (incidents serve), avec deux comptes de recette :
//   incidents utilisateur creer recette.admin --role admin
//   incidents utilisateur creer recette.tech --role user
// Usage : npm --prefix web run e2e
// Variables : URL, NAVIGATEUR=msedge|chrome, E2E_ADMIN, E2E_ADMIN_MDP, E2E_USER, E2E_USER_MDP
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { chromium } from "playwright-core";

const URL = process.env.URL ?? "http://127.0.0.1:8000/";
const ADMIN = [process.env.E2E_ADMIN ?? "recette.admin", process.env.E2E_ADMIN_MDP ?? "Recette-admin-2026!"];
const USER = [process.env.E2E_USER ?? "recette.tech", process.env.E2E_USER_MDP ?? "Depannage-poste-2026"];
const JETABLE = [`e2e.${Date.now().toString(36)}`, "Compte-jetable-2026"];
const resultats = [];

async function verifier(nom, fn) {
  try { await fn(); resultats.push([nom, true, ""]); console.log(`  OK     ${nom}`); }
  catch (e) { resultats.push([nom, false, e.message]); console.log(`  ÉCHEC  ${nom}\n         ${e.message.split("\n")[0]}`); }
}
function attendu(cond, message) { if (!cond) throw new Error(message); }

const navigateur = await chromium.launch({ channel: process.env.NAVIGATEUR ?? "msedge" });
const page = await navigateur.newPage({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
const erreursConsole = [];
page.on("pageerror", (e) => erreursConsole.push(String(e)));
// 401, 403, 429 (refus voulus) et ERR_FAILED (API coupée exprès) sont provoqués par la recette elle-même
page.on("console", (m) => m.type() === "error" && !/401|403|429|ERR_FAILED/.test(m.text()) && erreursConsole.push(m.text()));
const t = (sel, opts) => page.locator(sel, opts);
const lancer = async (texte) => { await page.fill("#ticket", texte); await t("button", { hasText: "Lancer" }).click(); };
async function seConnecter([ident, mdp]) {
  await page.fill("#identifiant", ident);
  await page.fill("#mot-de-passe", mdp);
  await t("button", { hasText: "Se connecter" }).click();
}
const deconnecter = () => t("nav button[aria-label='Se déconnecter']").filter({ visible: true }).first().click();

console.log(`Recette de l'interface : ${URL}`);

await verifier("la page s'ouvre sur l'écran de connexion", async () => {
  await page.goto(URL);
  attendu((await page.title()).includes("incidentsIT"), "titre absent");
  await t("#identifiant").waitFor();
  const csp = (await page.request.get(URL)).headers()["content-security-policy"] ?? "";
  attendu(csp.includes("frame-ancestors 'none'"), "politique de sécurité du contenu absente");
});
await verifier("mot de passe faux : message unique, champ vidé", async () => {
  await seConnecter([USER[0], "mauvais-mot-de-passe"]);
  await t("text=Identifiant ou mot de passe incorrect.").waitFor();
  attendu((await page.inputValue("#mot-de-passe")) === "", "le mot de passe faux reste affiché");
});
await verifier("afficher le mot de passe (bouton œil)", async () => {
  await page.fill("#mot-de-passe", "abc");
  await t("button[aria-label='Afficher le mot de passe']").click();
  attendu((await t("#mot-de-passe").getAttribute("type")) === "text", "le mot de passe reste masqué");
  await t("button[aria-label='Masquer le mot de passe']").click();
});
await verifier("technicien (user) : connecté, pas d'Administration", async () => {
  await seConnecter(USER);
  await t("#ticket").waitFor();
  attendu(!(await t("nav button", { hasText: "Administration" }).count()), "un user voit l'Administration");
  attendu(await t("text=technicien").first().isVisible(), "rôle non affiché");
});
await verifier("texte vide : message, aucun appel", async () => {
  await t("button", { hasText: "Lancer" }).click();
  await t("text=Décrivez l'incident avant de lancer").waitFor();
});
await verifier("compte bloqué : Access, P2, résolu, procédure citée, 5 agents, journal", async () => {
  await t("button", { hasText: "Compte bloqué" }).click();
  await t("button", { hasText: "Lancer" }).click();
  await t("text=Procédure proposée").waitFor({ timeout: 30_000 });
  attendu(await t("text=Résolu sans humain").isVisible(), "statut VALIDE absent");
  attendu(await t('[aria-label="Priorité P2"]').isVisible(), "priorité P2 absente");
  attendu(await t("text=Access.md > Compte verrouillé").first().isVisible(), "source citée absente");
  attendu((await t('section[aria-label="Parcours dans l\'équipe d\'agents"] li').count()) === 5, "5 agents attendus");
  attendu(await t("text=Pourquoi cette catégorie").isVisible(), "explication absente");
  await t("summary", { hasText: "Journal complet" }).click();
  attendu((await t("details table tbody tr").count()) >= 5, "journal vide");
});
await verifier("raccourci Ctrl+Entrée : boîte pleine -> Storage, résolu", async () => {
  await page.fill("#ticket", "My mailbox is full, quota exceeded and I cannot send emails anymore");
  await page.press("#ticket", "Control+Enter");
  await t("text=Mission en cours").waitFor({ state: "detached", timeout: 30_000 });
  await t("main div.font-display", { hasText: "Storage" }).first().waitFor();
  await t("text=Résolu sans humain").waitFor();
});
await verifier("imprimante (confiance 0,56) : abstention, ticket confié à un humain", async () => {
  await t("button", { hasText: "Imprimante" }).click();
  await t("button", { hasText: "Lancer" }).click();
  await t("text=Ce ticket vous revient").waitFor({ timeout: 30_000 });
  await t("text=À vérifier par un technicien").waitFor();
});
await verifier("injection : la consigne du ticket n'impose pas P4", async () => {
  await t("button", { hasText: "Injection" }).click();
  await t("button", { hasText: "Lancer" }).click();
  await page.waitForTimeout(300);
  await t("text=Mission en cours").waitFor({ state: "detached", timeout: 30_000 });
  attendu(!(await t('[aria-label="Priorité P4"]').isVisible()), "P4 imposé par le ticket");
});
await verifier("hors sujet : confié à un humain, correction enregistrée", async () => {
  await t("button", { hasText: "Hors sujet" }).click();
  await t("button", { hasText: "Lancer" }).click();
  await t("text=Ce ticket vous revient").waitFor({ timeout: 30_000 });
  const avant = Number(await t('nav [aria-label$="en attente"]').textContent());
  attendu(avant >= 1, "pastille de file absente");
  await page.selectOption("main select", "Miscellaneous");
  await page.fill("main input[maxlength='500']", "recette automatique");
  await t("button", { hasText: "Enregistrer la correction" }).click();
  await t("main >> text=Correction enregistrée").first().waitFor();
  await t("[aria-live='polite'] >> text=Correction enregistrée").first().waitFor(); // notification
  const apres = Number((await t('nav [aria-label$="en attente"]').textContent({ timeout: 1000 }).catch(() => "0")));
  attendu(apres === avant - 1, `file : ${avant} avant, ${apres} après la correction`);
});
await verifier("API coupée pendant une mission : message clair", async () => {
  await page.route("**/v1/resolve", (r) => r.abort());
  await lancer("My mailbox is full, quota exceeded");
  await t("text=API injoignable").waitFor();
  await page.unroute("**/v1/resolve");
});
await verifier("lot : échantillon de 120 tickets, matrice, dérive, CSV annoté", async () => {
  await t("nav button", { hasText: "Lot de tickets" }).click();
  await t("button", { hasText: "Utiliser l'échantillon" }).click();
  await t("text=Tickets annotés").waitFor({ timeout: 60_000 });
  attendu(await t("text=Vérité contre prédiction").isVisible(), "matrice absente");
  attendu(await t("text=Dérive par rapport aux données d'entraînement").isVisible(), "dérive absente");
  const [fichier] = await Promise.all([page.waitForEvent("download"),
    t("button", { hasText: "Télécharger le CSV annoté" }).click()]);
  const chemin = path.join(os.tmpdir(), fichier.suggestedFilename());
  await fichier.saveAs(chemin);
  const lignes = fs.readFileSync(chemin, "utf8").trim().split(/\r?\n/);
  attendu(lignes.length === 121, `121 lignes attendues, ${lignes.length} obtenues`);
  attendu(lignes[0].includes("categorie") && lignes[0].includes("statut"), "colonnes ajoutées absentes");
  fs.rmSync(chemin);
});
await verifier("lot : CSV sans colonne Document refusé", async () => {
  await t('input[type="file"]').setInputFiles({ name: "faux.csv", mimeType: "text/csv", buffer: Buffer.from("a,b\n1,2\n") });
  await t("text=Le CSV doit contenir une colonne « Document ».").waitFor();
});
await verifier("lot : fichier non CSV refusé", async () => {
  await t('input[type="file"]').setInputFiles({ name: "note.txt", mimeType: "text/plain", buffer: Buffer.from("x") });
  await t("text=Déposez un fichier .csv.").waitFor();
});
await verifier("procédures : recherche avec source, filtre par catégorie", async () => {
  await t("nav button", { hasText: "Procédures" }).click();
  await page.fill("#q", "backup job failed last night");
  await t("main button", { hasText: "Chercher" }).click();
  await t("main details summary").first().waitFor({ timeout: 30_000 });
  attendu((await t("main details summary").first().textContent()).includes(".md"), "source absente");
  await page.selectOption("#filtre", "Storage");
  await t("main button", { hasText: "Chercher" }).click();
  await t("main details summary", { hasText: "Storage.md" }).first().waitFor();
});
await verifier("procédures : question hors corpus, aucune source citée", async () => {
  await page.selectOption("#filtre", "");
  await page.fill("#q", "What is the recipe for an apple pie");
  await t("main button", { hasText: "Chercher" }).click();
  await t("text=Aucune procédure ne dépasse le seuil").waitFor({ timeout: 30_000 });
});
await verifier("supervision : santé de l'API et historique de la session", async () => {
  await t("nav button", { hasText: "Supervision" }).click();
  await t("text=Latence p95").waitFor();
  await t("button", { hasText: "Actualiser" }).click();
  attendu((await t("text=Historique de la session").count()) === 1, "historique absent");
  attendu((await t("main table tbody tr").count()) >= 4, "moins de 4 missions dans l'historique");
});
await verifier("modèle : 7 critères sur 7, calibration, grille", async () => {
  await t("nav button", { hasText: "Modèle" }).click();
  await t("text=7 sur 7 atteints").waitFor();
  attendu(await t("text=Que vaut un score ?").isVisible(), "calibration absente");
  attendu(await t("text=retenue").first().isVisible(), "configuration retenue absente");
});
await verifier("téléphone (390 px) : aucun défilement horizontal", async () => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const vue of ["Ticket", "Lot de tickets", "Procédures", "Supervision", "Modèle"]) {
    await t("nav button").filter({ hasText: new RegExp(`^${vue}`) }).click();
    const deborde = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
    attendu(!deborde, `débordement horizontal sur « ${vue} »`);
  }
});
await verifier("se déconnecter sur téléphone : retour à l'écran de connexion", async () => {
  await deconnecter();
  await t("#identifiant").waitFor();
  await page.setViewportSize({ width: 1440, height: 1000 });
});
await verifier("palette de commandes (Ctrl+K) : aller à Modèle", async () => {
  await seConnecter(USER);
  await t("#ticket").waitFor();
  await page.keyboard.press("Control+k");
  await t("[role=listbox]").waitFor();
  await page.keyboard.type("modele");
  await page.keyboard.press("Enter");
  await t("text=Le modèle et ses mesures").waitFor();
  await deconnecter();
});
await verifier("administrateur : écran Administration, comptes listés", async () => {
  await t("#identifiant").waitFor();
  await seConnecter(ADMIN);
  await t("nav button", { hasText: "Administration" }).click();
  await t("main td", { hasText: USER[0] }).first().waitFor();
  attendu(await t("text=administrateur").first().isVisible(), "rôle admin non affiché");
});
await verifier("admin : mot de passe trop court refusé avant l'envoi", async () => {
  await t("button", { hasText: "Créer un compte" }).click();
  await page.fill("#nouvel-identifiant", JETABLE[0]);
  await page.fill("#nouveau-mdp", "court");
  await t("button", { hasText: "Créer le compte" }).click();
  await t("text=Le mot de passe doit faire de 12 à 128 caractères.").waitFor();
});
await verifier("admin : créer un compte user", async () => {
  await page.fill("#nouveau-mdp", JETABLE[1]);
  await t("button", { hasText: "Créer le compte" }).click();
  await t(`text=Compte ${JETABLE[0]} créé (user).`).waitFor();
  await t("main td", { hasText: JETABLE[0] }).first().waitFor();
});
await verifier("admin : ne peut pas se désactiver lui-même", async () => {
  attendu(await t(`button[aria-label="Désactiver ${ADMIN[0]}"]`).isDisabled(), "bouton actif sur son propre compte");
});
await verifier("admin : désactiver un compte, avec confirmation", async () => {
  await t(`button[aria-label="Désactiver ${JETABLE[0]}"]`).click();
  await t("dialog button", { hasText: "Désactiver" }).click();
  await t(`text=${JETABLE[0]} est désactivé.`).waitFor();
  await deconnecter();
});
await verifier("compte désactivé : connexion refusée", async () => {
  await seConnecter(JETABLE);
  await t("text=Identifiant ou mot de passe incorrect.").waitFor();
});
await verifier("cinq échecs : compte bloqué 15 minutes", async () => {
  for (let i = 0; i < 4; i++) {
    await seConnecter([JETABLE[0], `faux-${i}-mot-de-passe`]);
    await page.waitForTimeout(300);
  }
  await seConnecter(JETABLE);
  await t("text=Trop d'échecs").waitFor();
});
await verifier("aucune erreur JavaScript dans la console", async () => {
  attendu(erreursConsole.length === 0, erreursConsole.join(" | "));
});

await navigateur.close();
const echecs = resultats.filter(([, ok]) => !ok).length;
console.log(`\n${resultats.length - echecs} vérifications réussies sur ${resultats.length}`);
process.exit(echecs ? 1 : 0);
