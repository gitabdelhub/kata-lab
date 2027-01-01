/* Tests de la séance du jour et de la file d'examens (Node, sans navigateur).
   Lancer : node tests/session.test.js */
"use strict";

const assert = require("assert");
const path = require("path");
const fs = require("fs");
const KS = require(path.join(__dirname, "..", "docs", "assets", "session.js"));

const CAT = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "docs", "content", "catalog.json"), "utf8"));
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

function tasksOf(ids) {
  const out = {};
  ids.forEach((id) => {
    const lang = id[0] === "s" ? "sql" : id[0] === "p" ? "pyspark" : "python";
    out[id] = { lang };
  });
  return out;
}

function plan(opts) {
  return KS.planDay(Object.assign({
    dayN: 1,
    sessCount: 0,
    tasks: tasksOf(["s1", "s2", "p1", "p2", "y1", "y2", "y3"]),
    queues: { sql: ["s1", "s2"], pyspark: ["p1", "p2"], python: ["y1", "y2", "y3"] },
    closed: new Set(),
    review: [],
    taskAttempts: {},
    shuffle: false,
  }, opts || {}));
}

test("une séance normale donne 3 exos, un par langage, sans fiche", () => {
  const day = plan();
  assert.deepStrictEqual(day.items.map((i) => i.id), ["s1", "p1", "y1"]);
  assert.ok(day.items.every((i) => i.kind === "exo"));
  assert.strictEqual(day.v, 3);
  assert.ok(!day.rev);
});

test("toutes les 7 séances, la séance est l'examen du jour", () => {
  const day = plan({ dayN: 7, nextExamId: "exam-1" });
  assert.strictEqual(day.exam, "exam-1");
  assert.deepStrictEqual(day.items, []);
});

test("un exo mis de côté garde sa place et revient en révision", () => {
  const day = plan({
    sessCount: 1,
    review: [{ task: "y1", stage: 0, due: 3 }],
    taskAttempts: { y1: 0 },
  });
  const py = day.items.find((i) => i.want === "python");
  assert.strictEqual(py.id, "y1");
  assert.strictEqual(py.kind, "redo");
  assert.strictEqual(py.n0, 0);
});

test("un exo raté reste en tête de la file Python, pas l'exo suivant", () => {
  const day = plan({
    sessCount: 2,
    review: [{ task: "y1", stage: 0, due: 5 }],
    taskAttempts: { y1: 2 },
  });
  const py = day.items.find((i) => i.want === "python");
  assert.strictEqual(py.id, "y1");
  assert.strictEqual(py.kind, "redo");
  assert.strictEqual(py.n0, 2);
});

test("une révision due peut prendre la place du jour, mais le curseur ne saute pas", () => {
  const first = plan({
    sessCount: 2,
    review: [{ task: "y2", stage: 0, due: 1 }],
  });
  const py1 = first.items.find((i) => i.want === "python");
  assert.strictEqual(py1.id, "y2");
  assert.strictEqual(py1.kind, "redo");

  const next = plan({
    sessCount: 3,
    closed: new Set(["y2"]),
    review: [],
  });
  const py2 = next.items.find((i) => i.want === "python");
  assert.strictEqual(py2.id, "y1", "le nouvel exo attendu reste y1, pas y3");
  assert.strictEqual(py2.kind, "exo");
});

test("une révision d'un exo déjà réussi ne prend pas de place", () => {
  const day = plan({
    sessCount: 4,
    closed: new Set(["y2"]),
    review: [{ task: "y2", stage: 0, due: 1 }],
  });
  const py = day.items.find((i) => i.want === "python");
  assert.strictEqual(py.id, "y1");
  assert.strictEqual(py.kind, "exo");
});

test("un langage épuisé donne moins de 3 exos, sans doublon", () => {
  const day = plan({
    tasks: tasksOf(["s1", "y1"]),
    queues: { sql: ["s1"], pyspark: [], python: ["y1"] },
  });
  assert.deepStrictEqual(day.items.map((i) => i.id), ["s1", "y1"]);
  assert.strictEqual(new Set(day.items.map((i) => i.id)).size, 2);
});

test("migration : l'ancienne fiche de cours disparaît de la séance", () => {
  const old = {
    n: 1, at: 1, items: [{ id: "s1", want: "sql" }, { id: "p1", want: "pyspark" }, { id: "y1", want: "python" }],
    rev: { kind: "fiche", lang: "pyspark", sec: "lecture", read: false },
  };
  const day = KS.migrateDay(old, tasksOf(["s1", "p1", "y1"]));
  assert.strictEqual(day.v, 3);
  assert.ok(!day.rev);
  assert.deepStrictEqual(day.items.map((i) => i.id), ["s1", "p1", "y1"]);
});

test("migration : l'ancienne révision est intégrée à la place de son langage", () => {
  const old = {
    n: 1, at: 1, items: [{ id: "s1", want: "sql" }, { id: "p1", want: "pyspark" }, { id: "y1", want: "python" }],
    rev: { kind: "redo", id: "y2", n0: 1 },
  };
  const day = KS.migrateDay(old, tasksOf(["s1", "p1", "y1", "y2"]));
  assert.strictEqual(day.items.length, 3);
  assert.deepStrictEqual(day.items.map((i) => i.id), ["s1", "p1", "y2"]);
  assert.strictEqual(day.items[2].kind, "redo");
  assert.strictEqual(day.items[2].n0, 1);
});

function exams() {
  return [
    { id: "e1", tasks: ["a", "b"] },
    { id: "e2", tasks: ["c", "d"] },
    { id: "e3", tasks: ["e", "f"] },
    { id: "e4", tasks: ["g", "h"] },
  ];
}

test("la file d'examens garde les ratés et sort les réussis", () => {
  const history = {
    e1: [{ ts: 10, scores: [90, 90] }],
    e2: [{ ts: 200, scores: [70, 90] }],
    e3: [{ ts: 300, scores: [80, 80] }],
    e4: [{ ts: 100, scores: [90, 40] }],
  };
  const queue = KS.buildExamQueue(exams(), (id) => history[id], [], 80);
  assert.deepStrictEqual(queue, ["e4", "e2"]);
});

test("un examen raté déjà affiché reste en tête", () => {
  const history = {
    e2: [{ ts: 200, scores: [70, 90] }],
    e4: [{ ts: 100, scores: [90, 40] }],
  };
  const queue = KS.buildExamQueue(exams(), (id) => history[id], ["e2"], 80);
  assert.deepStrictEqual(queue, ["e2", "e4"]);
});

test("un examen réussi puis raté repart avec sa nouvelle date d'échec", () => {
  const history = {
    e2: [
      { ts: 10, scores: [70, 90] },
      { ts: 100, scores: [90, 90] },
      { ts: 300, scores: [70, 90] },
    ],
    e4: [{ ts: 200, scores: [90, 40] }],
  };
  const queue = KS.buildExamQueue(exams(), (id) => history[id], [], 80);
  assert.deepStrictEqual(queue, ["e4", "e2"]);
});

test("dès qu'un examen est réussi, le suivant passe en tête", () => {
  const history = {
    e2: [{ ts: 200, scores: [70, 90] }, { ts: 400, scores: [90, 90] }],
    e4: [{ ts: 100, scores: [90, 40] }],
  };
  const queue = KS.buildExamQueue(exams(), (id) => history[id], ["e2", "e4"], 80);
  assert.deepStrictEqual(queue, ["e4"]);
});

test("updateExamQueue ajoute un raté et retire un réussi", () => {
  assert.deepStrictEqual(KS.updateExamQueue(["e1"], "e2", false), ["e1", "e2"]);
  assert.deepStrictEqual(KS.updateExamQueue(["e1", "e2"], "e1", true), ["e2"]);
  assert.strictEqual(KS.nextRetryExam(["e4", "e2"]), "e4");
  assert.strictEqual(KS.nextRetryExam([]), null);
});

test("l'ordre Python couvre les 53 exos hors examen, sans doublon", () => {
  const examIds = new Set();
  CAT.exams.forEach((e) => e.tasks.forEach((id) => examIds.add(id)));
  const expected = Object.keys(CAT.tasks).filter((id) => CAT.tasks[id].lang === "python" && !examIds.has(id));
  assert.strictEqual(KS.PY_ORDER.length, expected.length);
  assert.strictEqual(new Set(KS.PY_ORDER).size, KS.PY_ORDER.length);
  expected.forEach((id) => assert.ok(KS.PY_ORDER.includes(id), id + " manque dans PY_ORDER"));
  assert.strictEqual(KS.PY_ORDER[0], "p1m8");
});

test("l'ordre Python place les exos du test après les bases DSA", () => {
  const firstTest = KS.PY_ORDER.findIndex((id) => /^[eh]/.test(id));
  assert.ok(firstTest > 0);
  KS.PY_ORDER.forEach((id, index) => {
    if (/^d\d/.test(id)) assert.ok(index < firstTest, id + " est avant les exos du test");
  });
});

test("les ordres SQL, PySpark et Python couvrent exactement les exos hors examen, sans doublon", () => {
  const examIds = new Set();
  CAT.exams.forEach((e) => e.tasks.forEach((id) => examIds.add(id)));
  const orders = { sql: KS.SQL_ORDER, pyspark: KS.SPARK_ORDER, python: KS.PY_ORDER };
  Object.keys(orders).forEach((lang) => {
    const expected = Object.keys(CAT.tasks).filter((id) => CAT.tasks[id].lang === lang && !examIds.has(id));
    const got = orders[lang];
    assert.strictEqual(got.length, expected.length, lang + " : nombre d'exos");
    assert.strictEqual(new Set(got).size, got.length, lang + " : doublon");
    expected.forEach((id) => assert.ok(got.includes(id), lang + " : " + id + " manque"));
  });
});

test("l'ordre SQL va des agrégats aux fenêtres puis au niveau examen", () => {
  const at = (id) => KS.SQL_ORDER.indexOf(id);
  assert.strictEqual(KS.SQL_ORDER[0], "p1m6");
  assert.ok(at("p1m6") < at("bs03"));
  assert.ok(at("bs05") < at("p1x6"));
  assert.ok(at("bs04") < at("p1x6"));
  assert.ok(at("p1x6") < at("bs06"));
  assert.ok(at("bs06") < at("e16t3"));
});

test("l'ordre PySpark commence par la banque k (bases) et finit par le niveau BCG", () => {
  const at = (id) => KS.SPARK_ORDER.indexOf(id);
  assert.strictEqual(KS.SPARK_ORDER[0], "k02");
  assert.strictEqual(KS.SPARK_ORDER[KS.SPARK_ORDER.length - 1], "g07");
  KS.SPARK_ORDER.forEach((id) => { if (/^k\d/.test(id)) assert.ok(at(id) < at("p1m1"), id + " doit précéder les réflexes"); });
  assert.ok(at("p1m1") < at("p1x1"));
  assert.ok(at("p1x1") < at("p2x1"));
  assert.ok(at("p2x1") < at("e10t2"));
  assert.ok(at("e10t2") < at("f16t1"));
  assert.ok(at("f16t1") < at("g07"));
});

test("l'ordre Python suit les prérequis (pile après d07/d08, tri avant d12, grilles après la fenêtre glissante)", () => {
  const at = (id) => KS.PY_ORDER.indexOf(id);
  assert.ok(at("p1m8") < at("bp08"));
  assert.ok(at("d07") < at("bp01") && at("d08") < at("bp01"));
  assert.ok(at("d11") < at("d12"));
  assert.ok(at("d06") < at("bp03"));
});

test("remettre un examen à plus tard fige le temps restant et garde code, task et résultats", () => {
  const state = {
    key: "exam:e01", mode: "exam", id: "e01",
    drafts: ["code task 1", ""],
    results: { 0: { sub: true, score: 100 } },
    lastSub: { 0: 100 },
    clock: { endsAt: 1_000_000 + 42 * 60000, pausedLeft: null, mode: "strict", baseMin: 70, dur: 70 * 60000 },
    cur: 1,
    hints: { 0: [0] },
    recorded: false,
    ruleProof: null,
    reviewExam: false,
  };
  const rec = KS.deferExamState(state, 1_000_000);
  assert.ok(rec);
  assert.strictEqual(rec.clock.pausedLeft, 42 * 60000);
  assert.strictEqual(rec.clock.endsAt, null);
  assert.strictEqual(rec.clock.mode, "strict");
  assert.deepStrictEqual(rec.drafts, ["code task 1", ""]);
  assert.deepStrictEqual(rec.lastSub, { 0: 100 });
  assert.strictEqual(rec.cur, 1);
  assert.deepStrictEqual(rec.hints, { 0: [0] });
  assert.strictEqual(rec.key, "exam:e01");
  assert.ok(!("history" in rec) && !("scores" in rec));
  assert.notStrictEqual(rec.drafts, state.drafts);
});

test("reprendre un examen relance le chrono avec exactement le temps restant", () => {
  const frozen = { endsAt: null, pausedLeft: 17 * 60000, mode: "strict", baseMin: 70, dur: 70 * 60000 };
  const away = 5 * 3600000; // 5 heures d'absence : ne comptent pas
  const resumed = KS.resumeExamClock(frozen, 2_000_000 + away);
  assert.strictEqual(resumed.pausedLeft, null);
  assert.strictEqual(resumed.endsAt, 2_000_000 + away + 17 * 60000);
  assert.strictEqual(resumed.mode, "strict");
  const at = 2_000_000 + away;
  assert.strictEqual(resumed.endsAt - at, 17 * 60000);
});

test("remettre à plus tard deux fois de suite ne fait pas perdre de temps", () => {
  const c1 = KS.freezeExamClock({ endsAt: 1000 + 30 * 60000, pausedLeft: null, mode: "strict", dur: 60 * 60000 }, 1000);
  const c2 = KS.freezeExamClock(c1, 1000 + 10 * 60000);
  assert.strictEqual(c2.pausedLeft, 30 * 60000);
  const resumed = KS.resumeExamClock(c2, 5_000_000);
  assert.strictEqual(resumed.endsAt - 5_000_000, 30 * 60000);
});

test("un examen mis de côté sans historique n'entre pas dans la file des examens à refaire", () => {
  const history = {};
  const queue = KS.buildExamQueue(exams(), (id) => history[id], [], 80);
  assert.deepStrictEqual(queue, []);
  assert.strictEqual(KS.examStatus(undefined, 2, 80).attempted, false);
});

if (!process.exitCode) console.log("\n" + passed + " tests réussis.");
