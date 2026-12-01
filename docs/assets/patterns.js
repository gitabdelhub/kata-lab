/* Kata Lab : moteur pédagogique des patterns.
   Découverte -> consolidation -> reconnaissance -> maîtrise.
   Ce fichier ne touche ni au DOM ni au réseau : il ne manipule que l'état
   sauvegardé (P.patterns) et les métadonnées du catalogue. app.js s'en sert
   pour l'interface. Toutes les fonctions sont pures ou mutent explicitement
   l'état passé en argument. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.KataPatterns = factory();
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const VERSION = 1;
  const BACKUP_KEY = "kata.v1.pre_patterns_backup";
  const SUCCESS_SCORE = 80;
  const RECOGNITION_DAYS = 3;
  const DAY_MS = 24 * 60 * 60 * 1000;

  const STATUS_ORDER = { new: 0, discovered: 1, consolidating: 2, recognized: 3, mastered: 4 };
  const STATUS_LABEL = {
    new: "Nouveau",
    discovered: "Découvert",
    consolidating: "En consolidation",
    recognized: "Reconnu",
    mastered: "Maîtrisé",
  };
  const STATUS_HINT = {
    new: "Tu ne l'as pas encore rencontré.",
    discovered: "Fiche lue. Il faut réussir un exercice sans indice pour consolider.",
    consolidating: "Première réussite sans indice. Il faut une deuxième réussite et une reconnaissance.",
    recognized: "Pattern reconnu sans aide. Il faut une réussite en combinaison pour maîtriser.",
    mastered: "Trois réussites sans indice, deux reconnaissances et une combinaison.",
  };
  const THRESHOLDS = {
    consolidatingHintFree: 1,
    recognizedHintFree: 2,
    recognizedRecognition: 1,
    masteredHintFree: 3,
    masteredRecognition: 2,
    masteredCombination: 1,
  };

  function nowIso(now) {
    const d = now == null ? new Date() : new Date(now);
    return d.toISOString();
  }

  function clone(value) {
    return value == null ? value : JSON.parse(JSON.stringify(value));
  }

  function createState() {
    return { v: VERSION, start: nowIso(), p: {}, t: {}, events: [] };
  }

  function uniquePush(list, value) {
    if (!Array.isArray(list)) list = [];
    if (list.indexOf(value) < 0) list.push(value);
    return list;
  }

  function normalizeRec(rec, pid) {
    if (!rec || typeof rec !== "object") rec = {};
    rec.pid = rec.pid || pid;
    rec.status = STATUS_ORDER[rec.status] != null ? rec.status : "new";
    rec.hintFree = Array.isArray(rec.hintFree) ? rec.hintFree.filter((x, i, a) => a.indexOf(x) === i) : [];
    rec.recognition = Array.isArray(rec.recognition) ? rec.recognition.filter((x, i, a) => a.indexOf(x) === i) : [];
    rec.combination = Array.isArray(rec.combination) ? rec.combination.filter((x, i, a) => a.indexOf(x) === i) : [];
    rec.fails = Number.isFinite(rec.fails) ? rec.fails : 0;
    if (!rec.lastOutcome) rec.lastOutcome = "none";
    return rec;
  }

  function normalizeTask(t) {
    if (!t || typeof t !== "object") t = {};
    t.attempts = Number.isFinite(t.attempts) ? t.attempts : 0;
    t.hintFree = Number.isFinite(t.hintFree) ? t.hintFree : 0;
    t.recognitionSuccess = Number.isFinite(t.recognitionSuccess) ? t.recognitionSuccess : 0;
    t.lastHints = Number.isFinite(t.lastHints) ? t.lastHints : 0;
    return t;
  }

  function ensure(P) {
    if (!P || typeof P !== "object") return createState();
    const old = P.patterns && typeof P.patterns === "object" ? P.patterns : null;
    if (!old) {
      P.patterns = createState();
    } else if (old.v !== VERSION) {
      P.patterns = createState();
      if (old.p && typeof old.p === "object") P.patterns.p = old.p;
      if (old.t && typeof old.t === "object") P.patterns.t = old.t;
      if (Array.isArray(old.events)) P.patterns.events = old.events;
      if (old.start) P.patterns.start = old.start;
    }
    const s = P.patterns;
    if (!s.p || typeof s.p !== "object") s.p = {};
    if (!s.t || typeof s.t !== "object") s.t = {};
    if (!Array.isArray(s.events)) s.events = [];
    if (!s.start) s.start = nowIso();
    Object.keys(s.p).forEach((pid) => normalizeRec(s.p[pid], pid));
    Object.keys(s.t).forEach((tid) => normalizeTask(s.t[tid]));
    return s;
  }

  function patternOf(cat, tid) {
    const task = cat && cat.tasks && cat.tasks[tid];
    const p = task && task.patterns;
    if (!p || !p.primary) return null;
    return {
      primary: p.primary,
      secondary: Array.isArray(p.secondary) ? p.secondary.slice() : [],
    };
  }

  function recFor(state, pid) {
    return state.p[pid] || (state.p[pid] = normalizeRec({ pid: pid }, pid));
  }

  function taskFor(state, tid) {
    return state.t[tid] || (state.t[tid] = normalizeTask({}));
  }

  function statusOf(P, pid) {
    const s = ensure(P);
    return s.p[pid] ? s.p[pid].status : "new";
  }

  function isNew(P, pid) {
    return statusOf(P, pid) === "new";
  }

  function markFicheRead(P, tid, pid, now) {
    const s = ensure(P);
    const at = nowIso(now);
    const rec = recFor(s, pid);
    if (rec.status === "new") rec.status = "discovered";
    rec.ficheReadAt = rec.ficheReadAt || at;
    rec.lastAt = at;
    const t = taskFor(s, tid);
    t.firstAt = t.firstAt || at;
    t.ficheReadAt = t.ficheReadAt || at;
    return rec.status;
  }

  function seedFromLegacy(P, cat) {
    const s = ensure(P);
    if (s.seeded) return s;
    const doneTasks = Object.keys(P.tasks || {});
    const seenTasks = Object.keys(P.solSeen || {});
    const ids = doneTasks.concat(seenTasks).filter((x, i, a) => a.indexOf(x) === i);
    ids.forEach((tid) => {
      const pat = patternOf(cat, tid);
      if (!pat) return;
      const legacy = P.tasks[tid] || {};
      const t = taskFor(s, tid);
      if (!t.attempts) t.attempts = legacy.n || 1;
      if (legacy.last != null && t.lastScore == null) t.lastScore = legacy.last;
      if (!t.lastAt) {
        const hist = Array.isArray(legacy.hist) ? legacy.hist[legacy.hist.length - 1] : null;
        t.lastAt = hist && hist.at ? new Date(hist.at + "T12:00:00").toISOString() : nowIso();
      }
      [pat.primary].concat(pat.secondary).forEach((pid) => {
        const rec = recFor(s, pid);
        if (rec.status === "new") rec.status = "discovered";
      });
    });
    s.seeded = 1;
    return s;
  }

  function hasRecognition(rec) {
    return Array.isArray(rec.recognition) && rec.recognition.length > 0;
  }

  function hasCombination(rec) {
    return Array.isArray(rec.combination) && rec.combination.length > 0;
  }

  function promote(rec) {
    const hf = rec.hintFree.length;
    const rg = rec.recognition.length;
    const cb = rec.combination.length;
    let target = "new";
    if (hf >= THRESHOLDS.consolidatingHintFree) target = "consolidating";
    if (hf >= THRESHOLDS.recognizedHintFree && rg >= THRESHOLDS.recognizedRecognition) target = "recognized";
    if (hf >= THRESHOLDS.masteredHintFree && rg >= THRESHOLDS.masteredRecognition && cb >= THRESHOLDS.masteredCombination) target = "mastered";
    if (STATUS_ORDER[target] > STATUS_ORDER[rec.status]) rec.status = target;
    return rec.status;
  }

  function demote(rec) {
    if (rec.status === "mastered") {
      rec.status = "recognized";
      if (rec.recognition.length) rec.recognition.pop();
    } else if (rec.status === "recognized") {
      rec.status = "consolidating";
      if (rec.recognition.length) rec.recognition.pop();
    } else if (rec.status === "consolidating") {
      rec.status = "discovered";
    }
    return rec.status;
  }

  /* Enregistre une soumission d'exercice (jamais un examen). */
  function recordSubmission(P, cat, tid, info) {
    const s = ensure(P);
    const pat = patternOf(cat, tid);
    if (!pat) return null;
    const score = Math.max(0, Math.min(100, Math.round(Number(info && info.score) || 0)));
    const hints = Math.max(0, Number(info && info.hints) || 0);
    const recognition = !!(info && info.recognition);
    const solutionViewed = !!(info && info.solutionViewed);
    const at = nowIso(info && info.now);
    const clean = score >= SUCCESS_SCORE && hints === 0 && !solutionViewed;

    const t = taskFor(s, tid);
    t.attempts += 1;
    t.lastAt = at;
    t.lastScore = score;
    t.lastHints = hints;
    t.firstAt = t.firstAt || at;
    if (score >= SUCCESS_SCORE) {
      t.lastSuccessAt = at;
      if (clean) {
        t.hintFree += 1;
        t.lastCleanAt = at;
        if (recognition) t.recognitionSuccess += 1;
      }
    }

    const involved = [pat.primary].concat(pat.secondary);
    const statuses = {};
    involved.forEach((pid) => {
      const rec = recFor(s, pid);
      rec.lastAt = at;
      rec.lastScore = score;
      rec.lastTid = tid;
      if (clean) {
        uniquePush(rec.hintFree, tid);
        if (recognition) uniquePush(rec.recognition, tid);
        const combines = (pid === pat.primary && pat.secondary.length > 0) || pat.secondary.indexOf(pid) >= 0;
        if (combines) uniquePush(rec.combination, tid);
        rec.lastOutcome = "success";
        promote(rec);
      } else if (score >= SUCCESS_SCORE) {
        rec.lastOutcome = "assisted";
      } else {
        rec.lastOutcome = "fail";
        rec.fails += 1;
        demote(rec);
      }
      statuses[pid] = rec.status;
    });

    s.events.push({ at: at, tid: tid, score: score, hints: hints, recognition: recognition, clean: clean, statuses: statuses });
    if (s.events.length > 500) s.events = s.events.slice(-500);
    return { clean: clean, recognition: recognition, statuses: statuses, primary: pat.primary };
  }

  function isRecognitionMode(P, cat, tid, now) {
    const s = ensure(P);
    const pat = patternOf(cat, tid);
    if (!pat) return false;
    const rec = s.p[pat.primary];
    if (!rec || STATUS_ORDER[rec.status] < STATUS_ORDER.consolidating) return false;
    const t = s.t[tid];
    if (!t || !t.lastSuccessAt) return false;
    const last = Date.parse(t.lastSuccessAt);
    if (!Number.isFinite(last)) return false;
    return (now == null ? Date.now() : now) - last >= RECOGNITION_DAYS * DAY_MS;
  }

  function shouldDiscover(P, cat, tid) {
    const s = ensure(P);
    const pat = patternOf(cat, tid);
    if (!pat) return false;
    if (!(cat.patterns && cat.patterns[pat.primary])) return false;
    const t = s.t[tid];
    if (t && (t.attempts > 0 || t.ficheReadAt)) return false;
    const rec = s.p[pat.primary];
    return !rec || rec.status === "new";
  }

  function evidence(P, pid) {
    const s = ensure(P);
    const rec = s.p[pid] || normalizeRec({ pid: pid }, pid);
    return {
      status: rec.status,
      hintFree: rec.hintFree.length,
      recognition: rec.recognition.length,
      combination: rec.combination.length,
      fails: rec.fails,
      lastOutcome: rec.lastOutcome,
      lastAt: rec.lastAt || null,
      lastScore: rec.lastScore == null ? null : rec.lastScore,
      hintFreeTasks: rec.hintFree.slice(),
      recognitionTasks: rec.recognition.slice(),
      combinationTasks: rec.combination.slice(),
      thresholds: THRESHOLDS,
    };
  }

  function usedPatternIds(cat) {
    const seen = {};
    Object.keys((cat && cat.tasks) || {}).forEach((tid) => {
      const p = cat.tasks[tid].patterns;
      if (!p || !p.primary) return;
      seen[p.primary] = 1;
      (p.secondary || []).forEach((pid) => { seen[pid] = 1; });
    });
    return Object.keys(seen).sort();
  }

  function summary(P, cat) {
    const s = ensure(P);
    const ids = usedPatternIds(cat);
    const counts = { new: 0, discovered: 0, consolidating: 0, recognized: 0, mastered: 0 };
    ids.forEach((pid) => {
      const st = s.p[pid] ? s.p[pid].status : "new";
      counts[st] += 1;
    });
    return { total: ids.length, counts: counts };
  }

  function makeBackup(data, now) {
    return {
      v: VERSION,
      createdAt: nowIso(now),
      source: "kata.v1",
      data: clone(data),
    };
  }

  function isValidBackup(backup) {
    return !!(backup && typeof backup === "object" && backup.v === VERSION
      && backup.data && typeof backup.data === "object" && backup.data.v);
  }

  function restorePayload(backup) {
    return isValidBackup(backup) ? clone(backup.data) : null;
  }

  function daysSince(value, now) {
    const t = Date.parse(value);
    if (!Number.isFinite(t)) return null;
    return Math.floor(((now == null ? Date.now() : now) - t) / DAY_MS);
  }

  return {
    VERSION: VERSION,
    BACKUP_KEY: BACKUP_KEY,
    SUCCESS_SCORE: SUCCESS_SCORE,
    RECOGNITION_DAYS: RECOGNITION_DAYS,
    STATUS_ORDER: STATUS_ORDER,
    STATUS_LABEL: STATUS_LABEL,
    STATUS_HINT: STATUS_HINT,
    THRESHOLDS: THRESHOLDS,
    createState: createState,
    ensure: ensure,
    patternOf: patternOf,
    statusOf: statusOf,
    isNew: isNew,
    markFicheRead: markFicheRead,
    seedFromLegacy: seedFromLegacy,
    recordSubmission: recordSubmission,
    isRecognitionMode: isRecognitionMode,
    shouldDiscover: shouldDiscover,
    evidence: evidence,
    usedPatternIds: usedPatternIds,
    summary: summary,
    makeBackup: makeBackup,
    isValidBackup: isValidBackup,
    restorePayload: restorePayload,
    daysSince: daysSince,
  };
});
