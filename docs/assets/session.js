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

  /* Ordre Python : des bases vers le niveau du test, par marches.
     Toute la file est vérifiée par tests/session.test.js (53 exos, sans doublon). */
  const PY_ORDER = [
    // Marche 1 : chaînes, dict, set, comparer au précédent, trier
    "p1m8", "bp08", "d01", "bp02", "g01", "d02", "d12", "bp01", "d04", "d03", "p1x8", "bp07", "d11", "g03",
    // Marche 2 : grilles, fenêtres, piles, recherche binaire
    "bp03", "bp04", "bp05", "d05", "d06", "d07", "d08", "d09", "bp06", "bp10", "d10",
    // Marche 3 : récursion, listes chaînées, arbres, tas, glouton
    "d17", "d15", "d16", "d18", "d13", "d14", "d19", "d20", "d25",
    // Marche 4 : graphes, programmation dynamique, trie
    "d21", "d22", "d23", "d24", "d26",
    // Marche 5 : niveau du test (API, ingestion, simulations longues)
    "e10t4", "e12t4", "e13t4", "e14t4", "e15t4", "e11t4", "bp09", "e17t4", "e16t4", "e18t4", "e08t4", "e09t4", "h17t4", "h18t4",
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
  };
});
