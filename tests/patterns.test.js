/* Tests du moteur de patterns (Node, sans navigateur).
   Lancer : node tests/patterns.test.js
   Les tests lisent le vrai catalogue docs/content/catalog.json. */
"use strict";

const assert = require("assert");
const path = require("path");
const fs = require("fs");
const PT = require(path.join(__dirname, "..", "docs", "assets", "patterns.js"));

const CAT = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "docs", "content", "catalog.json"), "utf8"));
const DAY = 24 * 60 * 60 * 1000;
const T0 = Date.parse("2026-01-10T10:00:00Z");
let passed = 0;

function test(name, fn) {
  try {
    fn();
    passed += 1;
    console.log("ok   - " + name);
  } catch (err) {
    console.error("FAIL - " + name);
    console.error(err && err.stack ? err.stack : err);
    process.exitCode = 1;
  }
}

function fresh() {
  return { v: 1, tasks: {}, solSeen: {}, patterns: PT.createState() };
}

function submit(P, tid, score, opts) {
  const o = Object.assign({ score: score, hints: 0, recognition: false, solutionViewed: false }, opts || {});
  return PT.recordSubmission(P, CAT, tid, o);
}

/* 1. Catalogue inchangé */
test("le catalogue garde 282 exercices, 24 examens et 3 phases", () => {
  assert.strictEqual(Object.keys(CAT.tasks).length, 282);
  assert.strictEqual(CAT.exams.length, 24);
  assert.strictEqual(CAT.phases.length, 3);
});

/* 2. Couverture : chaque exercice a un pattern principal connu */
test("les 282 exercices sont classés avec un pattern principal connu", () => {
  Object.keys(CAT.tasks).forEach((tid) => {
    const p = CAT.tasks[tid].patterns;
    assert.ok(p && p.primary, tid + " sans pattern principal");
    assert.ok(CAT.patterns[p.primary], tid + " : pattern principal inconnu " + p.primary);
    (p.secondary || []).forEach((pid) => assert.ok(CAT.patterns[pid], tid + " : secondaire inconnu " + pid));
  });
});

/* 3. Associations secondaires obligatoires */
test("les associations secondaires demandées sont présentes", () => {
  const required = {
    e12t3: "sql_calendar_series",
    h19t3: "sql_window_offset",
    e10t1: "spark_window_dedup_lag",
    f13t2: "spark_window_dedup_lag",
    f14t2: "spark_window_dedup_lag",
    f17t1: "spark_window_dedup_lag",
    f18t2: "spark_joins_anti",
    e02t1: "spark_cleaning_try_cast",
    e16t1: "spark_cleaning_try_cast",
    e18t1: "spark_cleaning_try_cast",
    f11t1: "spark_cleaning_try_cast",
  };
  Object.keys(required).forEach((tid) => {
    assert.ok(CAT.tasks[tid].patterns.secondary.indexOf(required[tid]) >= 0,
      tid + " doit avoir " + required[tid] + " en secondaire");
  });
});

/* 4. Fiches complètes */
test("les 84 fiches ont tous les champs, dont les alternatives", () => {
  const keys = ["name", "lang", "category", "difficulty", "signals", "principle", "template",
    "explanation", "complexity", "pitfalls", "edge_cases", "alternatives"];
  assert.strictEqual(Object.keys(CAT.patterns).length, 84);
  Object.keys(CAT.patterns).forEach((pid) => {
    const p = CAT.patterns[pid];
    keys.forEach((k) => assert.ok(p[k] != null && p[k] !== "", pid + " : champ manquant " + k));
    assert.ok(Array.isArray(p.alternatives) && p.alternatives.length > 0, pid + " : alternatives vides");
    assert.ok(Array.isArray(p.pitfalls) && p.pitfalls.length > 0, pid + " : pièges vides");
    assert.ok(p.complexity && p.complexity.time && p.complexity.space, pid + " : complexité incomplète");
  });
});

/* 5. Migration : les clés existantes sont préservées */
test("ensure() ajoute patterns sans toucher aux données existantes", () => {
  const P = { v: 1, tasks: { e12t3: { best: 90 } }, exams: { e00: { hist: [] } }, review: [{ task: "e12t3" }], cards: { c1: 1 }, day: { n: 1 }, tnotes: {}, errors: {}, solSeen: {} };
  const before = JSON.stringify({ tasks: P.tasks, exams: P.exams, review: P.review, cards: P.cards, day: P.day });
  PT.ensure(P);
  assert.ok(P.patterns && P.patterns.v === 1);
  assert.strictEqual(JSON.stringify({ tasks: P.tasks, exams: P.exams, review: P.review, cards: P.cards, day: P.day }), before);
});

/* 6. Découverte */
test("un pattern nouveau propose la fiche, puis passe à découvert après lecture", () => {
  const P = fresh();
  assert.strictEqual(PT.shouldDiscover(P, CAT, "e12t3"), true);
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "new");
  PT.markFicheRead(P, "e12t3", "sql_running_total", T0);
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "discovered");
  assert.strictEqual(PT.shouldDiscover(P, CAT, "e12t3"), false);
});

/* 7. Lire la fiche ne suffit jamais */
test("lire la fiche ne donne ni consolidation ni maîtrise", () => {
  const P = fresh();
  PT.markFicheRead(P, "e12t3", "sql_running_total", T0);
  const ev = PT.evidence(P, "sql_running_total");
  assert.strictEqual(ev.status, "discovered");
  assert.strictEqual(ev.hintFree, 0);
  assert.strictEqual(ev.recognition, 0);
  assert.strictEqual(ev.combination, 0);
});

/* 8. Réussite avec indice : jamais suffisante */
test("une réussite avec indice ne fait pas progresser le pattern", () => {
  const P = fresh();
  PT.markFicheRead(P, "e12t3", "sql_running_total", T0);
  submit(P, "e12t3", 100, { hints: 1 });
  const ev = PT.evidence(P, "sql_running_total");
  assert.strictEqual(ev.status, "discovered");
  assert.strictEqual(ev.hintFree, 0);
});

/* 9. Réussite sans indice -> consolidation */
test("une réussite sans indice consolide le pattern", () => {
  const P = fresh();
  submit(P, "e05t3", 90);
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "consolidating");
  assert.strictEqual(PT.evidence(P, "sql_running_total").hintFree, 1);
});

/* 10. Les réussites distinctes, pas les répétitions */
test("refaire le même exercice ne compte pas comme une réussite distincte", () => {
  const P = fresh();
  submit(P, "e05t3", 90);
  submit(P, "e05t3", 90);
  submit(P, "e05t3", 100);
  const ev = PT.evidence(P, "sql_running_total");
  assert.strictEqual(ev.hintFree, 1);
  assert.strictEqual(ev.status, "consolidating");
});

/* 11. Reconnaissance après quelques jours, jamais avant */
test("le mode reconnaissance arrive après 3 jours, pas avant", () => {
  const P = fresh();
  submit(P, "e05t3", 90, { now: T0 });
  assert.strictEqual(PT.isRecognitionMode(P, CAT, "e05t3", T0 + 2 * DAY), false);
  assert.strictEqual(PT.isRecognitionMode(P, CAT, "e05t3", T0 + 3 * DAY), true);
  assert.strictEqual(PT.isRecognitionMode(P, CAT, "e05t3", T0 + 8 * DAY), true);
});

/* 12. Une reconnaissance compte dans l'évidence */
test("une réussite en mode reconnaissance est enregistrée comme reconnaissance", () => {
  const P = fresh();
  submit(P, "e05t3", 90, { now: T0 });
  const r = submit(P, "e05t3", 90, { now: T0 + 4 * DAY, recognition: true });
  assert.strictEqual(r.clean, true);
  const ev = PT.evidence(P, "sql_running_total");
  assert.strictEqual(ev.recognition, 1);
});

/* 13. Maîtrise complète */
test("la maîtrise exige 3 réussites distinctes, 2 reconnaissances et 1 combinaison", () => {
  const P = fresh();
  submit(P, "e05t3", 90, { now: T0 });                       // 1re réussite distincte
  submit(P, "e12t3", 90, { now: T0 });                       // 2e + combinaison (secondaires)
  submit(P, "e12t3", 90, { now: T0 + 4 * DAY, recognition: true }); // reconnaissance 1
  submit(P, "e17t3", 90, { now: T0 + 9 * DAY });             // 3e réussite distincte
  submit(P, "e17t3", 90, { now: T0 + 13 * DAY, recognition: true }); // reconnaissance 2
  const ev = PT.evidence(P, "sql_running_total");
  assert.strictEqual(ev.hintFree, 3);
  assert.strictEqual(ev.recognition, 2);
  assert.ok(ev.combination >= 1, "au moins une combinaison");
  assert.strictEqual(ev.status, "mastered");
});

/* 14. La maîtrise n'est pas donnée sans combinaison */
test("sans combinaison, le pattern reste reconnu et ne passe pas maîtrisé", () => {
  const P = fresh();
  const pid = "p_linked_list";
  const cat = {
    tasks: {
      x: { patterns: { primary: pid, secondary: [] } },
      y: { patterns: { primary: pid, secondary: [] } },
    },
    patterns: { [pid]: CAT.patterns[pid] },
  };
  PT.recordSubmission(P, cat, "x", { score: 90, now: T0 });
  PT.recordSubmission(P, cat, "x", { score: 90, now: T0 + 4 * DAY, recognition: true });
  PT.recordSubmission(P, cat, "y", { score: 90, now: T0 + 9 * DAY });
  PT.recordSubmission(P, cat, "y", { score: 90, now: T0 + 13 * DAY, recognition: true });
  const ev = PT.evidence(P, pid);
  assert.strictEqual(ev.hintFree, 2);
  assert.strictEqual(ev.recognition, 2);
  assert.strictEqual(ev.combination, 0);
  assert.strictEqual(ev.status, "recognized");
});

/* 15. Démotion après échec */
test("un échec fait redescendre le statut et retire une reconnaissance", () => {
  const P = fresh();
  submit(P, "e05t3", 90, { now: T0 });
  submit(P, "e12t3", 90, { now: T0 });
  submit(P, "e12t3", 90, { now: T0 + 4 * DAY, recognition: true });
  submit(P, "e17t3", 90, { now: T0 + 9 * DAY });
  submit(P, "e17t3", 90, { now: T0 + 13 * DAY, recognition: true });
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "mastered");
  submit(P, "e05t3", 20, { now: T0 + 20 * DAY });
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "recognized");
  submit(P, "e05t3", 20, { now: T0 + 21 * DAY });
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "consolidating");
  submit(P, "e05t3", 20, { now: T0 + 22 * DAY });
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "discovered");
});

/* 16. Un échec avec indice ne vaut pas réussite */
test("une réussite assistée après un échec ne restaure pas le statut", () => {
  const P = fresh();
  submit(P, "e05t3", 90, { now: T0 });
  submit(P, "e05t3", 20, { now: T0 + 1 });
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "discovered");
  submit(P, "e05t3", 90, { now: T0 + 2, hints: 2 });
  assert.strictEqual(PT.statusOf(P, "sql_running_total"), "discovered");
});

/* 17. Migration des anciennes données */
test("seedFromLegacy marque les patterns déjà rencontrés comme découverts, sans maîtrise", () => {
  const P = { v: 1, tasks: { e12t3: { n: 2, last: 95, hist: [{ at: "2026-01-01", score: 95 }] } }, solSeen: {} };
  PT.seedFromLegacy(P, CAT);
  const ev = PT.evidence(P, "sql_running_total");
  assert.strictEqual(ev.status, "discovered");
  assert.strictEqual(ev.hintFree, 0);
  assert.strictEqual(ev.recognition, 0);
});

/* 18. Sauvegarde pré-migration */
test("la sauvegarde pré-migration est valide, fidèle et conservée", () => {
  const legacy = { v: 1, tasks: { e12t3: { best: 90 } }, review: [{ task: "e12t3" }], cards: { a: 1 }, day: { n: 3 } };
  const b = PT.makeBackup(legacy, T0);
  assert.strictEqual(PT.isValidBackup(b), true);
  assert.strictEqual(PT.isValidBackup(null), false);
  assert.strictEqual(PT.isValidBackup({ v: 1 }), false);
  assert.strictEqual(PT.isValidBackup({ v: 1, data: {} }), false);
  const payload = PT.restorePayload(b);
  assert.deepStrictEqual(payload, legacy);
  payload.tasks.e12t3.best = 1;
  assert.strictEqual(b.data.tasks.e12t3.best, 90, "restaurer ne doit pas modifier la sauvegarde");
  assert.ok(PT.BACKUP_KEY === "kata.v1.pre_patterns_backup");
});

/* 19. Résumé et compteurs */
test("les compteurs de progression sont cohérents", () => {
  const P = fresh();
  const before = PT.summary(P, CAT);
  assert.ok(before.total > 0);
  assert.strictEqual(before.counts.new, before.total);
  submit(P, "e05t3", 90);
  const after = PT.summary(P, CAT);
  assert.ok(after.counts.consolidating > before.counts.consolidating, "au moins un pattern consolidé");
  assert.ok(after.counts.new < before.counts.new, "moins de patterns nouveaux");
  const pid = "sql_running_total";
  assert.strictEqual(PT.statusOf(P, pid), "consolidating");
});

/* 20. Examens : aucune révélation avant soumission (contrat de données) */
test("les métadonnées de pattern sont disponibles pour l'analyse d'examen", () => {
  CAT.exams.forEach((e) => e.tasks.forEach((tid) => {
    assert.ok(CAT.tasks[tid].patterns && CAT.tasks[tid].patterns.primary, tid + " sans pattern");
  }));
});

console.log("\n" + passed + " test(s) réussi(s).");
if (process.exitCode) process.exit(process.exitCode);
