/**
 * The Yellow Clearance Black Box Blues for Paranoia (GM Jeremy): imports the adventure into the world.
 * Documents keep fixed ids, so links, pins and tokens work. Re-importing replaces only the module's own documents.
 */
const MID = "paranoia-ycbbb", SYS = "paranoia-gmj", TITLE = "Black Box Blues", DATA_VERSION = "1";
const Dialog2 = () => foundry.applications.api.DialogV2;
const json = f => fetch(`modules/${MID}/data/${f}.json`, { cache: "no-store" }).then(r => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); });
const esc = t => foundry.utils.escapeHTML(String(t ?? ""));

async function folderFor(type, name, parent = null) {
  return game.folders.find(f => f.type === type && f.name === name && (f.folder?.id ?? null) === (parent?.id ?? null))
    ?? Folder.create({ name, type, folder: parent?.id ?? null, sorting: "m", color: "#8a6d00" });
}
async function place(cls, type, docs) {
  const root = await folderFor(type, TITLE), subs = new Map(), out = [];
  for (const { folder, ...d } of docs) {
    if (folder && !subs.has(folder)) subs.set(folder, await folderFor(type, folder, root));
    out.push({ ...d, folder: (folder ? subs.get(folder) : root).id });
  }
  const coll = game.collections.get(type);
  // Players keep the characters they were given: remember who owns what before replacing.
  for (const d of out) { const old = coll.get(d._id); if (old && type === "Actor") d.ownership = { ...old.ownership }; }
  const holders = type === "Actor" ? game.users.filter(u => u.character && out.some(d => d._id === u.character.id)).map(u => [u, u.character.id]) : [];
  const old = out.map(d => d._id).filter(id => coll.has(id));
  if (old.length) await cls.deleteDocuments(old);
  for (let i = 0; i < out.length; i += 25) await cls.createDocuments(out.slice(i, i + 25), { keepId: true });
  for (const [u, id] of holders) await u.update({ character: id });
}

export async function importAdventure() {
  if (!game.user.isGM) return;
  if (game.system.id !== SYS) return void ui.notifications.warn("The Yellow Clearance Black Box Blues needs the Paranoia (GM Jeremy) system.");
  const again = !!game.settings.get(MID, "dataVersion");
  const ok = await Dialog2().confirm({ window: { title: "The Yellow Clearance Black Box Blues" }, rejectClose: false,
    content: `<p>Import the adventure into this world: journals, handouts, cast, team, items, tables, macros and ten maps?</p>${again ? "<p><strong>You have imported it before.</strong> The module's own documents will be replaced, including changes to them, such as injuries, equipment and tokens on its maps.</p>" : "<p>You can do this later from the module settings.</p>"}` });
  if (!ok) { if (!again) await game.settings.set(MID, "dataVersion", "skipped"); return; }
  ui.notifications.info("Black Box Blues: importing. Please remain calm.");
  const [items, actors, journals, tables, macros, scenes] = await Promise.all(["items", "actors", "journals", "tables", "macros", "scenes"].map(json));
  await place(Item, "Item", items);
  await place(Actor, "Actor", actors);
  await place(JournalEntry, "JournalEntry", journals);
  await place(RollTable, "RollTable", tables);
  await place(Macro, "Macro", macros);
  await place(Scene, "Scene", scenes);
  for (const s of scenes) {
    const scene = game.scenes.get(s._id);
    if (!scene) { console.error(`${MID} | scene missing: ${s.name}`); continue; }
    try {
      const src = s.levels[0].background.src, level = scene.levels?.contents?.[0];
      if (!level) await scene.createEmbeddedDocuments("Level", s.levels, { keepId: true });
      else if (level.background?.src !== src) await level.update({ "background.src": src });
    } catch (err) { console.warn(`${MID} | map image: ${s.name}`, err); }
    try { const t = await scene.createThumbnail(); if (t?.thumb) await scene.update({ thumb: t.thumb }); } catch (err) { console.warn(`${MID} | thumbnail: ${s.name}`, err); }
  }
  await game.settings.set(MID, "dataVersion", DATA_VERSION);
  ui.notifications.info("Black Box Blues is ready. Start with the journal 'Black Box Blues 0: For the GM'.");
  game.journal.get(journals[0]._id)?.sheet?.render(true);
}

/* ------------------------------------------------------------------ */
/*  Table toys, used by the macros                                     */
/* ------------------------------------------------------------------ */
const say = (title, body) => ChatMessage.create({ speaker: { alias: title }, content: `<div class="ycb-chat">${body}</div>` });

/** The starting 25 Perversity for every player with an assigned character. */
async function issuePerversity() {
  if (!game.user.isGM) return;
  const users = game.users.filter(u => !u.isGM && u.character);
  if (!users.length) return void ui.notifications.warn("No player has an assigned character yet.");
  if (!(await Dialog2().confirm({ window: { title: "Issue Perversity" }, rejectClose: false, content: `<p>Set Perversity to 25 for ${users.map(u => esc(u.name)).join(", ")}?</p>` }))) return;
  for (const u of users) await u.setFlag(SYS, "perversity", 25);
  ui.notifications.info("Perversity issued.");
}

/** Everybody's microphone except Doss-V's. */
export function garble(text, rnd = Math.random) {
  const noise = ["skrrrk", "FZZT", "weeEEEEE", "hsssss", "pop", "mmmf", "bzzzt"];
  return String(text).split(/\s+/).filter(Boolean).map(w => {
    const r = rnd();
    if (r < .22) return noise[Math.floor(rnd() * noise.length)];
    if (r < .74) return w.replace(/[a-z]/gi, c => (rnd() < .45 ? (/[aeiou]/i.test(c) ? "uoh"[Math.floor(rnd() * 3)] : "fmzhr"[Math.floor(rnd() * 5)]) : c));
    return w;
  }).join(" ");
}
async function badMicrophone() {
  const res = await Dialog2().prompt({ window: { title: "Bad Microphone" }, rejectClose: false,
    content: `<label>Speaker <input type="text" name="who" value="Byre-B-WER-6"></label><label>What they actually say <textarea name="text" rows="3" autofocus></textarea></label>`,
    ok: { label: "Broadcast", callback: (ev, button) => ({ who: button.form.elements.who.value, text: button.form.elements.text.value }) } });
  if (res?.text?.trim()) await say(res.who || "Loudspeaker", `<p class="ycb-noise">${esc(garble(res.text))}</p>`);
}
async function fromTable(name, title, kicker) {
  const table = game.tables.find(t => t.name === name);
  if (!table) return void ui.notifications.warn(`Import the adventure first: the table "${name}" is missing.`);
  const { results } = await table.roll();
  const r = results[0];
  // Stage directions in brackets are for the GM.
  const text = (r.description ?? "").replace(/\s*\([^)]*\)/g, "");
  await say(title, `<h4>${kicker}</h4><p><strong>${r.name}</strong></p>${text}`);
}
const commercial = () => fromTable("YCBBB: Pirate Commercials", "Every screen in the sector", "We interrupt this programme");
const newOrders = () => fromTable("YCBBB: New Orders", "The Computer", "Attention, Troubleshooters");

Hooks.once("init", () => {
  game.settings.register(MID, "dataVersion", { scope: "world", config: false, type: String, default: "" });
  game.settings.registerMenu(MID, "import", { name: "The Yellow Clearance Black Box Blues", label: "Import adventure", hint: "Import the adventure, or replace it with a fresh copy.", icon: "fa-solid fa-cube", restricted: true,
    type: class extends foundry.applications.api.ApplicationV2 { async render() { await importAdventure(); return this; } } });
  const mod = game.modules.get(MID);
  if (mod) mod.api = { importAdventure, issuePerversity, badMicrophone, commercial, newOrders, garble };
});
Hooks.once("ready", () => {
  if (game.user.isGM && game.users.activeGM === game.user && !game.settings.get(MID, "dataVersion")) importAdventure().catch(err => { console.error(`${MID} | import`, err); ui.notifications.error("Black Box Blues: the import stopped with an error. Press F12 for details."); });
});
