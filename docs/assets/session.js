/* Kata Lab : logique pure de la séance du jour et de la file d'examens.
   Aucun DOM, aucun réseau : le module est testable avec Node.
   app.js lui passe le catalogue et l'état sauvegardé, puis affiche le résultat. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.KataSession = factory();
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const LANGS = ["sql", "pyspark", "python"];
  const DEFAULT_THRESHOLD = 80;

  /* Ordre conseillé de chaque langage : des bases vers le niveau du test BCG X
     (CodeSignal Data Engineer), par marches. Les trois files sont vérifiées par
     tests/session.test.js : chaque exo hors examen y figure une seule fois. */
  const SQL_ORDER = [
    // Marche 1 : agrégation, filtre, GROUP BY, NULL
    "p1m6", "bs03", "bs07",
    // Marche 2 : CASE WHEN, jointures, sous-requêtes
    "bs05", "bs04", "bs09", "bs08", "bs02", "bs01", "e08t3",
    // Marche 3 : fonctions fenêtres (SUM OVER, RANK, gaps & islands)
    "p1x6", "e09t3", "bs06", "bs10",
    // Marche 4 : niveau examen (séries, LAG, cohortes, calendriers)
    "e16t3", "e12t3", "e18t3", "e14t3", "e11t3", "e17t3", "e15t3", "e10t3", "e13t3", "h18t3",
  ];
  const SPARK_ORDER = [
    // Marche 1 : bases DataFrame — select, filter, colonnes, expressions
    "k02", "k03", "k04", "k05", "k06", "k07", "k08", "k09", "k10", "k11", "k12", "k13", "k14", "k15", "k16", "k17", "k18", "k19", "k20",
    // Marche 2 : agrégations — groupBy, agg, compteurs conditionnels
    "k21", "k22", "k23", "k24", "k25", "k26", "k27", "k28", "k29",
    // Marche 3 : jointures
    "k31", "k32", "k33", "k34", "k35", "k36", "k37", "k39", "k40",
    // Marche 4 : fonctions fenêtres — row_number, lag, rank, cumul, dédoublonnage
    "k41", "k42", "k43", "k44", "k45", "k46", "k47", "k48", "k49", "k50",
    // Marche 5 : dates, timestamps, événements
    "k51", "k52", "k53", "k54", "k55", "k56", "k57", "k58", "k59", "k60",
    // Marche 6 : nettoyage, nulls, doublons, CDC, JSON
    "k61", "k62", "k63", "k64", "k65", "k67", "k68", "k69",
    // Marche 7 : ETL, qualité, production
    "k71", "k77", "k78", "k79",
    // Marche 8 : réflexes guidés (mini-exos puis exos chronométrés)
    "p1m1", "p1m2", "p1m3", "p1m4", "p1m5", "p1m7",
    "p1x1", "p1x2", "p1x3", "p1x4", "p1x5", "p1x7",
    "p2x1", "p2x2", "p2x3", "p2x4", "p2x5", "p2x6",
    // Marche 9 : tasks longues format examen (fichiers, JSON, nettoyage)
    "e10t2", "e11t1", "e11t2", "e12t1", "e12t2", "e13t1", "e13t2", "e14t1", "e14t2", "e15t1", "e15t2", "e16t1", "e16t2", "e17t1", "e17t2", "e18t1", "e18t2",
    "f16t1", "f16t2", "f17t1", "f17t2", "f18t1", "f18t2",
    // Marche 10 : niveau test BCG
    "g07",
  ];
  const PY_ORDER = [
    // Marche 1 : bases Python — chaînes, dict, set, tri
    "p1m8", "bp08", "bp02", "g01", "d01", "d02", "g03", "bp07",
    // Marche 2 : deux pointeurs, fenêtre glissante
    "d03", "d04", "d05", "d06",
    // Marche 3 : piles, recherche binaire, tri et intervalles
    "d07", "d08", "bp01", "d09", "d10", "d11", "d12",
    // Marche 4 : grilles et simulation
    "bp03", "bp04", "bp05", "bp06", "bp10",
    // Marche 5 : récursion et backtracking
    "d17", "d13", "d14",
    // Marche 6 : listes chaînées et arbres
    "d15", "d16", "d18",
    // Marche 7 : tas et glouton
    "d19", "d20", "d25",
    // Marche 8 : graphes, programmation dynamique, trie
    "d21", "d22", "d23", "d24", "d26",
    // Marche 9 : niveau du test (API, ingestion, simulations longues)
    "p1x8", "bp09", "e10t4", "e12t4", "e13t4", "e14t4", "e15t4", "e11t4", "e17t4", "e16t4", "e18t4", "e08t4", "e09t4", "h17t4", "h18t4",
  ];

  function finiteNumber(value) {
    return typeof value === "number" && Number.isFinite(value);
  }

  function attemptPassed(scores, taskCount, threshold) {
    return Array.isArray(scores) && scores.length === taskCount
      && scores.every((score) => finiteNumber(score) && score >= threshold);
  }

  function attemptFailed(scores, taskCount, threshold) {
    return Array.isArray(scores) && scores.length === taskCount
      && scores.some((score) => !finiteNumber(score) || score < threshold);
  }

  function examStatus(history, taskCount, threshold) {
    if (!Array.isArray(history)) return { attempted: false, passed: false, firstFailTs: 0 };
    const valid = history.filter((h) => h && Array.isArray(h.scores) && h.scores.length === taskCount);
    if (!valid.length) return { attempted: false, passed: false, firstFailTs: 0 };
    const latest = valid[valid.length - 1];
    const passed = attemptPassed(latest.scores, taskCount, threshold);
    let lastPass = -1;
    valid.forEach((h, index) => { if (attemptPassed(h.scores, taskCount, threshold)) lastPass = index; });
    const firstFail = valid.find((h, index) => index > lastPass && attemptFailed(h.scores, taskCount, threshold));
    return {
      attempted: true,
      passed,
      firstFailTs: firstFail && finiteNumber(firstFail.ts) ? firstFail.ts : 0,
    };
  }

  /* File des examens à refaire.
     - un examen dont la dernière tentative est réussie sort de la file ;
     - un examen raté déjà dans la file garde sa place (il ne repasse pas derrière) ;
     - un nouvel examen raté est ajouté par ordre de premier échec. */
  function buildExamQueue(exams, historyOf, previousQueue, threshold) {
    const limit = finiteNumber(threshold) ? threshold : DEFAULT_THRESHOLD;
    const list = Array.isArray(exams) ? exams : [];
    const known = new Set(list.map((e) => e.id));
    const previous = (Array.isArray(previousQueue) ? previousQueue : [])
      .filter((id, index, arr) => known.has(id) && arr.indexOf(id) === index);
    const candidates = [];
    list.forEach((e, index) => {
      const status = examStatus(historyOf(e.id), e.tasks.length, limit);
      if (!status.attempted || status.passed) return;
      candidates.push({ id: e.id, index, ts: status.firstFailTs });
    });
    const byId = new Map(candidates.map((c) => [c.id, c]));
    const queue = previous.filter((id) => byId.has(id));
    candidates
      .slice()
      .sort((a, b) => a.ts - b.ts || a.index - b.index)
      .forEach((c) => { if (queue.indexOf(c.id) < 0) queue.push(c.id); });
    return queue;
  }

  function updateExamQueue(queue, examId, passed) {
    const next = (Array.isArray(queue) ? queue : []).filter((id) => id !== examId);
    if (!passed) next.push(examId);
    return next;
  }

  function nextRetryExam(queue) {
    return Array.isArray(queue) && queue.length ? queue[0] : null;
  }

  function reviewIdsOf(review, tasks, closed) {
    const ids = new Set();
    (Array.isArray(review) ? review : []).forEach((item) => {
      if (!item || !tasks[item.task] || closed.has(item.task)) return;
      ids.add(item.task);
    });
    return ids;
  }

  function dueReviewForLanguage(review, tasks, lang, sessCount, closed, taken) {
    return (Array.isArray(review) ? review : [])
      .filter((item) => item && tasks[item.task]
        && tasks[item.task].lang === lang
        && !closed.has(item.task)
        && !taken.has(item.task)
        && finiteNumber(item.due)
        && item.due <= sessCount)
      .sort((a, b) => a.due - b.due || String(a.task).localeCompare(String(b.task)))[0] || null;
  }

  function firstOpenInQueue(queue, tasks, lang, closed, taken) {
    return (Array.isArray(queue) ? queue : [])
      .find((id) => tasks[id] && tasks[id].lang === lang && !closed.has(id) && !taken.has(id)) || null;
  }

  function shuffle(items) {
    for (let i = items.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = items[i]; items[i] = items[j]; items[j] = tmp;
    }
    return items;
  }

  /* Construit la séance du jour : un exo par langage, au maximum.
     - le premier exo non terminé de la file garde toujours sa place ;
     - s'il a déjà été tenté (ou mis de côté), il revient en révision ;
     - une révision due peut prendre la place d'un nouvel exo, mais le curseur
       du nouvel exo ne bouge pas : il sera repris à la séance suivante ;
     - aucune fiche de cours n'est ajoutée à la séance. */
  function planDay(opts) {
    const options = opts || {};
    const dayN = finiteNumber(options.dayN) ? options.dayN : 1;
    const sessCount = finiteNumber(options.sessCount) ? options.sessCount : 0;
    const threshold = finiteNumber(options.threshold) ? options.threshold : DEFAULT_THRESHOLD;
    const tasks = options.tasks || {};
    const queues = options.queues || {};
    const review = Array.isArray(options.review) ? options.review : [];
    const closed = options.closed instanceof Set ? options.closed : new Set(options.closed || []);
    const attemptsOf = typeof options.attemptsOf === "function"
      ? options.attemptsOf
      : (id) => (options.taskAttempts && finiteNumber(options.taskAttempts[id]) ? options.taskAttempts[id] : 0);
    const at = finiteNumber(options.at) ? options.at : 0;
    const nextExamId = options.nextExamId || null;

    if (dayN % 7 === 0 && nextExamId) {
      return { n: dayN, at, exam: nextExamId, h0: 0, items: [], v: 3 };
    }

    const taken = new Set();
    const items = [];
    const reviewIds = reviewIdsOf(review, tasks, closed);

    LANGS.forEach((lang) => {
      const head = firstOpenInQueue(queues[lang], tasks, lang, closed, taken);
      const headIsReview = !!head && (reviewIds.has(head) || attemptsOf(head) > 0);
      if (head && headIsReview) {
        taken.add(head);
        items.push({ kind: "redo", id: head, want: lang, n0: attemptsOf(head) });
        return;
      }
      const due = dueReviewForLanguage(review, tasks, lang, sessCount, closed, taken);
      if (due) {
        taken.add(due.task);
        items.push({ kind: "redo", id: due.task, want: lang, n0: attemptsOf(due.task) });
        return;
      }
      if (head) {
        taken.add(head);
        items.push({ kind: "exo", id: head, want: lang });
      }
    });

    if (options.shuffle !== false) shuffle(items);
    if (!items.length) {
      return nextExamId
        ? { n: dayN, at, exam: nextExamId, h0: 0, items: [], v: 3 }
        : { n: dayN, at, end: true, items: [], v: 3 };
    }
    return { n: dayN, at, items, shuf: 1, v: 3 };
  }

  /* Ancienne séance (3 exos + une fiche ou une révision à part) -> nouvelle séance.
     La fiche disparaît ; une révision est intégrée à la place de l'exo de son langage.
     Si aucun langage ne correspond, elle reste dans P.review et reviendra plus tard. */
  /* Remettre un examen à plus tard : le temps restant est figé (pausedLeft),
     l'échéance absolue (endsAt) disparaît, donc le temps d'absence ne compte pas. */
  function freezeExamClock(clock, now) {
    if (!clock || typeof clock !== "object") return null;
    const at = finiteNumber(now) ? now : Date.now();
    const dur = finiteNumber(clock.dur) ? Math.max(0, clock.dur) : 0;
    let rem;
    if (finiteNumber(clock.pausedLeft)) rem = Math.max(0, clock.pausedLeft);
    else if (finiteNumber(clock.endsAt)) rem = Math.max(0, clock.endsAt - at);
    else rem = dur;
    return Object.assign({}, clock, { endsAt: null, pausedLeft: rem });
  }

  /* Reprise : le chrono redémarre exactement avec le temps restant figé. */
  function resumeExamClock(clock, now) {
    if (!clock || typeof clock !== "object") return null;
    const at = finiteNumber(now) ? now : Date.now();
    const dur = finiteNumber(clock.dur) ? Math.max(0, clock.dur) : 0;
    const out = Object.assign({}, clock);
    if (finiteNumber(out.pausedLeft)) {
      out.endsAt = at + Math.max(0, out.pausedLeft);
      out.pausedLeft = null;
    } else if (!finiteNumber(out.endsAt)) {
      out.endsAt = at + dur;
      out.pausedLeft = null;
    }
    return out;
  }

  /* Instantané sérialisable d'un examen mis de côté : code, résultats, task
     en cours et chrono figé. Aucun historique d'examen n'est modifié. */
  function deferExamState(state, now) {
    if (!state || typeof state !== "object" || state.mode !== "exam" || !state.key) return null;
    const clock = freezeExamClock(state.clock, now);
    if (!clock) return null;
    const at = finiteNumber(now) ? now : Date.now();
    return {
      v: 1,
      key: state.key,
      mode: "exam",
      id: state.id,
      drafts: Array.isArray(state.drafts) ? state.drafts.slice() : [],
      results: state.results && typeof state.results === "object" ? Object.assign({}, state.results) : {},
      lastSub: state.lastSub && typeof state.lastSub === "object" ? Object.assign({}, state.lastSub) : {},
      clock,
      recorded: !!state.recorded,
      ruleProof: state.ruleProof || null,
      reviewExam: !!state.reviewExam,
      cur: Number.isInteger(state.cur) && state.cur >= 0 ? state.cur : 0,
      hints: state.hints && typeof state.hints === "object" ? Object.assign({}, state.hints) : {},
      at,
    };
  }

  function migrateDay(day, tasks) {
    if (!day || typeof day !== "object") return day;
    if (day.v === 3) return day;
    const out = Object.assign({}, day);
    const items = (Array.isArray(day.items) ? day.items : []).map((item) => {
      if (!item || !item.id) return null;
      const copy = { kind: item.kind === "redo" ? "redo" : "exo", id: item.id, want: item.want };
      if (item.kind === "redo" && finiteNumber(item.n0)) copy.n0 = item.n0;
      return copy;
    }).filter(Boolean);
    if (day.rev && day.rev.kind === "redo" && day.rev.id && tasks[day.rev.id]) {
      const lang = tasks[day.rev.id].lang;
      const redo = { kind: "redo", id: day.rev.id, want: lang, n0: finiteNumber(day.rev.n0) ? day.rev.n0 : 0 };
      const index = items.findIndex((item) => item.want === lang
        || (tasks[item.id] && tasks[item.id].lang === lang));
      if (index >= 0) items[index] = redo;
      else if (items.length < 3) items.push(redo);
    }
    out.items = items.slice(0, 3);
    delete out.rev;
    out.v = 3;
    return out;
  }

  return {
    LANGS,
    SQL_ORDER,
    SPARK_ORDER,
    PY_ORDER,
    DEFAULT_THRESHOLD,
    attemptPassed,
    attemptFailed,
    examStatus,
    buildExamQueue,
    updateExamQueue,
    nextRetryExam,
    planDay,
    migrateDay,
    freezeExamClock,
    resumeExamClock,
    deferExamState,
  };
});
