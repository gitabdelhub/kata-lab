# kata-lab



- `docs/` : le site (GitHub Pages, branche `main`, dossier `/docs`). SQL (PGlite) et Python (Pyodide) tournent dans la page.
- `runner/` + `.devcontainer/` : le Codespace que le site allume pour le vrai PySpark (`runner/server.py`, port 8765).
- `content_src/` : les exos, leurs tests et leurs solutions de référence ; `course.py` = le parcours ; `patterns.py` = la taxonomie des patterns, leurs fiches et l'association de chaque exo.
- `tools/build.py` : recalcule les sorties attendues (vrai Spark, PostgreSQL 16, Python) et vérifie que les erreurs fréquentes échouent.
- `docs/assets/patterns.js` : moteur de progression des patterns (découverte, consolidation, reconnaissance, maîtrise), sans dépendance au DOM.

Reconstruire le contenu : `python tools/build.py` (Spark 4.3 + PostgreSQL 16 locaux).
Sans Spark ni PostgreSQL, ne recalculer que les métadonnées de patterns : `python tools/build.py --metadata-only`.

Tests : `python -m unittest discover -s tests -p "test_*.py"`, `node tests/patterns.test.js` et `node tests/session.test.js`.


