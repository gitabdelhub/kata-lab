"""Catalogue pédagogique des patterns de Kata Lab.

Chaque exercice est relié à un pattern principal et, seulement quand la solution
de référence l'utilise réellement, à des patterns secondaires. Les noms
techniques restent en anglais ; les explications sont en français.

Ce module est la source unique : tools/build.py l'utilise pour enrichir chaque
task et docs/content/catalog.json. Aucun identifiant d'exercice n'est modifié.
"""

# ---------------------------------------------------------------------------
# Définitions des fiches
# ---------------------------------------------------------------------------

PATTERNS = {}


def _p(pid, name, lang, category, difficulty, signals, principle, template,
       explanation, time, space, pitfalls, edge_cases):
    PATTERNS[pid] = {
        "id": pid,
        "name": name,
        "lang": lang,
        "category": category,
        "difficulty": difficulty,
        "signals": signals,
        "principle": principle,
        "template": template.strip("\n"),
        "explanation": explanation,
        "complexity": {"time": time, "space": space},
        "pitfalls": pitfalls,
        "edge_cases": edge_cases,
    }


# ============================== SQL ========================================
_p("sql_joins", "JOINs", "sql", "Joins", 2,
   ["Deux tables reliées par une clé", "Il faut garder les lignes sans correspondance", "Agrégat puis enrichissement"],
   "Une jointure combine les lignes de deux tables sur une condition. INNER garde les correspondances, LEFT garde toute la table de gauche, FULL garde les deux côtés.",
   """SELECT o.order_id, c.full_name
FROM orders o
LEFT JOIN customers c ON c.customer_id = o.customer_id;""",
   "Choisis le côté qui doit survivre : LEFT quand la table de gauche est la vérité métier (tous les clients, toutes les commandes). FULL quand les deux côtés peuvent avoir des clés absentes de l'autre.",
   "O(n + m) avec index/hash join ; O(n log n) si tri", "O(n + m)",
   ["Une clé dupliquée à droite multiplie les lignes de gauche.", "LEFT JOIN puis WHERE sur la table de droite transforme la jointure en INNER.", "Oublier COALESCE après un LEFT JOIN pour les colonnes numériques."],
   ["Clé NULL des deux côtés", "Doublons dans la table de droite", "Tables vides"]),
_p("sql_self_join", "Self Join", "sql", "Joins", 3,
   ["Comparer des lignes de la même table", "Paires de produits, employé/manager", "Version précédente d'une ligne"],
   "On joint une table avec elle-même en donnant deux alias. La condition d'inégalité (a.id < b.id) évite les doublons de paires et l'auto-appariement.",
   """SELECT a.product_id AS product_a, b.product_id AS product_b
FROM order_items a
JOIN order_items b
  ON a.order_id = b.order_id
 AND a.product_id < b.product_id;""",
   "La condition a.id < b.id produit chaque paire une seule fois. Pour une hiérarchie, LEFT JOIN la même table sur manager_id.",
   "O(n log n) ou O(n) selon le plan", "O(n)",
   ["a.id <> b.id garde encore les deux ordres de la paire.", "Oublier la condition de même commande.", "Alias ambigus dans le SELECT."],
   ["Ligne unique", "Auto-référence", "Produit présent deux fois dans la même commande"]),
_p("sql_anti_join", "Anti Join", "sql", "Joins", 2,
   ["Je veux les lignes absentes de l'autre table", "NOT EXISTS / LEFT JOIN ... IS NULL", "Clients sans commande, commandes sans paiement"],
   "Un anti join garde les lignes de gauche qui n'ont aucune correspondance à droite. En PostgreSQL, NOT EXISTS est généralement le plus lisible et le plus sûr avec les NULL.",
   """SELECT c.customer_id
FROM customers c
WHERE NOT EXISTS (
  SELECT 1 FROM orders o
  WHERE o.customer_id = c.customer_id
);""",
   "NOT EXISTS s'arrête à la première correspondance et reste correct si la sous-requête contient des NULL. LEFT JOIN ... WHERE right.key IS NULL est équivalent quand la clé de droite est NOT NULL.",
   "O(n + m) avec index", "O(n)",
   ["NOT IN avec une sous-requête contenant NULL ne renvoie aucune ligne.", "Un LEFT JOIN sans filtre IS NULL ne filtre rien."],
   ["Aucune correspondance", "Correspondance multiple", "NULL dans la clé"]),
_p("sql_aggregation", "Aggregations", "sql", "Aggregation", 1,
   ["Une ligne par groupe", "COUNT / SUM / AVG / MIN / MAX", "GROUP BY"],
   "GROUP BY réduit les lignes d'un groupe en une seule. Les agrégats ignorent les NULL, sauf COUNT(*).",
   """SELECT customer_id,
       COUNT(*) AS orders,
       SUM(amount) AS revenue,
       AVG(amount) AS avg_order
FROM orders
GROUP BY customer_id;""",
   "COUNT(*) compte les lignes, COUNT(col) compte les valeurs non NULL. Pour un ratio, divise deux agrégats et protège le dénominateur avec NULLIF.",
   "O(n) ou O(n log n) selon le groupement", "O(groupes)",
   ["COUNT(col) ignore les NULL.", "SUM d'un groupe vide vaut NULL, pas 0.", "Colonne non agrégée absente du GROUP BY."],
   ["Groupe vide", "Tous les montants NULL", "Un seul groupe"]),
_p("sql_conditional_aggregation", "Conditional Aggregation", "sql", "Aggregation", 2,
   ["Compter seulement certaines lignes", "SUM(CASE WHEN ...)", "COUNT(*) FILTER (WHERE ...)"],
   "On agrège une expression conditionnelle : SUM(CASE WHEN condition THEN 1 ELSE 0 END) ou COUNT(*) FILTER (WHERE condition). Cela calcule plusieurs indicateurs en un seul passage.",
   """SELECT channel,
       COUNT(*) AS visits,
       COUNT(*) FILTER (WHERE purchased) AS purchases,
       ROUND(100.0 * COUNT(*) FILTER (WHERE purchased) / COUNT(*), 1) AS rate
FROM visits
GROUP BY channel;""",
   "Le FILTER PostgreSQL est plus lisible que CASE pour un comptage. Pour une somme conditionnelle, SUM(CASE WHEN ... THEN amount ELSE 0 END).",
   "O(n)", "O(groupes)",
   ["Division entière : multiplie par 100.0 ou caste en numeric.", "Un ELSE 0 est nécessaire dans SUM, sinon les lignes non concernées donnent NULL.", "Le filtre doit être dans l'agrégat, pas dans le WHERE, pour garder le dénominateur."],
   ["Aucune ligne ne satisfait la condition", "Dénominateur nul", "NULL dans la condition"]),
_p("sql_pivot", "Pivot", "sql", "Aggregation", 3,
   ["Une colonne par catégorie", "Tableau croisé", "SUM(CASE WHEN month = ...)"],
   "PostgreSQL n'a pas de PIVOT natif : on crée une colonne par valeur avec SUM(CASE WHEN ...). Chaque colonne est un agrégat conditionnel.",
   """SELECT category,
       SUM(CASE WHEN month = 1 THEN amount ELSE 0 END) AS jan,
       SUM(CASE WHEN month = 2 THEN amount ELSE 0 END) AS feb
FROM expenses
GROUP BY category;""",
   "Le GROUP BY garde une ligne par catégorie ; chaque CASE isole une colonne. COALESCE(SUM(...), 0) évite les NULL quand aucun montant n'existe.",
   "O(n)", "O(groupes × colonnes)",
   ["Oublier ELSE 0.", "Un pivot dynamique nécessite du SQL généré ou crosstab.", "Les colonnes doivent être connues à l'avance."],
   ["Catégorie sans ligne", "Mois absent", "Montants NULL"]),
_p("sql_window_functions", "Window Functions", "sql", "Window Functions", 3,
   ["Calcul par groupe sans réduire les lignes", "OVER (PARTITION BY ... ORDER BY ...)", "Part, moyenne mobile, cumul"],
   "Une fonction de fenêtre calcule sur un sous-ensemble de lignes tout en gardant chaque ligne. PARTITION BY définit le groupe, ORDER BY l'ordre, et la frame les lignes incluses.",
   """SELECT product_id, revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (PARTITION BY category), 2) AS share_pct
FROM product_revenue;""",
   "Sans ORDER BY, la frame par défaut couvre toute la partition. Avec ORDER BY, elle va du début à la ligne courante : c'est ce qui crée un cumul.",
   "O(n log n) (tri de fenêtre)", "O(n)",
   ["Oublier PARTITION BY mélange tous les groupes.", "Deux lignes ex aequo sans tie-breaker rendent row_number non déterministe.", "La frame par défaut change dès qu'il y a ORDER BY."],
   ["Partition d'une ligne", "Valeurs NULL", "Égalités"]),
_p("sql_window_rank", "ROW_NUMBER / RANK / DENSE_RANK", "sql", "Window Functions", 3,
   ["Classer dans chaque groupe", "Top N par catégorie", "Dédoublonner en gardant une ligne"],
   "ROW_NUMBER numérote sans égalité, RANK laisse des trous après une égalité, DENSE_RANK ne laisse pas de trou. On filtre ensuite sur le rang dans une CTE.",
   """WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY category ORDER BY revenue DESC, product_id
  ) AS rn
  FROM products
)
SELECT * FROM ranked WHERE rn <= 3;""",
   "ROW_NUMBER est le bon choix pour un top N déterministe ou une déduplication : ajoute toujours un tie-breaker. RANK/DENSE_RANK servent quand les ex aequo doivent partager le même rang.",
   "O(n log n)", "O(n)",
   ["Filtrer sur une fonction de fenêtre dans le même SELECT est interdit : passe par une CTE.", "RANK peut renvoyer plus de N lignes avec des ex aequo.", "Sans ORDER BY déterministe, le résultat varie."],
   ["Ex aequo", "Partition vide", "Top N plus grand que le groupe"]),
_p("sql_window_offset", "LAG / LEAD", "sql", "Window Functions", 3,
   ["Comparer à la ligne précédente ou suivante", "Croissance, écart, durée depuis", "LAG(col) OVER (PARTITION BY ... ORDER BY ...)"],
   "LAG lit une ligne avant, LEAD une ligne après, dans l'ordre de la fenêtre. Le troisième argument de LAG fixe la valeur par défaut quand il n'y a pas de ligne précédente.",
   """SELECT customer_id, month, revenue,
       LAG(revenue) OVER (PARTITION BY customer_id ORDER BY month) AS prev_revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (PARTITION BY customer_id ORDER BY month))
             / NULLIF(LAG(revenue) OVER (PARTITION BY customer_id ORDER BY month), 0), 1) AS growth_pct
FROM monthly;""",
   "La partition garantit qu'on ne compare pas deux clients. L'ORDER BY doit être unique (ajoute un id en tie-breaker). Protège toujours la division par zéro.",
   "O(n log n)", "O(n)",
   ["Sans PARTITION BY, la première ligne d'un client compare avec la dernière d'un autre.", "La première ligne a NULL : prévois COALESCE ou un filtre.", "Un ORDER BY non déterministe rend LAG instable."],
   ["Première ligne", "Valeurs NULL", "Ex aequo de date"]),
_p("sql_running_total", "Running Total", "sql", "Window Functions", 3,
   ["Cumul depuis le début", "Somme progressive", "SUM(...) OVER (ORDER BY ... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)"],
   "Une somme cumulée additionne les lignes jusqu'à la ligne courante. La frame explicite évite les surprises et rend l'intention lisible.",
   """SELECT account_id, booked_at, amount,
       SUM(amount) OVER (
         PARTITION BY account_id
         ORDER BY booked_at, movement_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS balance
FROM movements;""",
   "La frame ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW inclut toutes les lignes précédentes et la ligne courante. Ajoute un tie-breaker pour un ordre stable.",
   "O(n log n)", "O(n)",
   ["Sans frame explicite, la valeur par défaut dépend de la présence d'ORDER BY.", "Deux lignes au même timestamp peuvent inverser le cumul.", "Un LEFT JOIN peut dupliquer les mouvements."],
   ["Première ligne", "Montants négatifs", "Mouvements simultanés"]),
_p("sql_gaps_islands", "Gaps and Islands", "sql", "Advanced SQL", 4,
   ["Séries de dates ou d'identifiants consécutifs", "Plus longue série", "day - ROW_NUMBER()"],
   "Dans une série consécutive, la différence entre la date (ou l'id) et son rang est constante. On groupe sur cette différence pour former un îlot, puis on agrège chaque îlot.",
   """WITH d AS (
  SELECT DISTINCT user_id, login_day FROM logins
), g AS (
  SELECT user_id, login_day,
         login_day - ROW_NUMBER() OVER (
           PARTITION BY user_id ORDER BY login_day
         )::int AS grp
  FROM d
)
SELECT user_id, MIN(login_day), MAX(login_day), COUNT(*) AS days
FROM g GROUP BY user_id, grp;""",
   "Dédoublonne d'abord les jours : deux connexions le même jour ne doivent pas créer deux lignes. Le cast de ROW_NUMBER en int est nécessaire pour date - bigint en PostgreSQL.",
   "O(n log n)", "O(n)",
   ["Oublier DISTINCT sur les dates.", "Utiliser l'id au lieu de la date quand les ids ne sont pas consécutifs.", "Ne pas transtyper ROW_NUMBER en int."],
   ["Un seul jour", "Trous de plusieurs jours", "Doublons de date"]),
_p("sql_calendar_series", "Calendar / Series", "sql", "Advanced SQL", 3,
   ["Afficher les périodes sans données", "Trous de mois, jours ou heures", "generate_series"],
   "On génère une grille complète de dates ou d'heures, puis on LEFT JOIN les données réelles. Les périodes vides apparaissent avec 0 ou NULL.",
   """WITH months AS (
  SELECT generate_series(
    DATE '2024-01-01', DATE '2024-12-01', INTERVAL '1 month'
  )::date AS month
)
SELECT m.month, COALESCE(SUM(o.amount), 0) AS revenue
FROM months m
LEFT JOIN orders o ON date_trunc('month', o.ordered_on)::date = m.month
GROUP BY m.month ORDER BY m.month;""",
   "La grille est la table de gauche : elle survit au LEFT JOIN. Pour un calendrier par entité, CROSS JOIN les entités avec la grille avant de joindre les faits.",
   "O(n + périodes)", "O(périodes)",
   ["Joindre la grille à droite annule l'effet.", "generate_series avec des dates NULL ne renvoie rien.", "Oublier de borner la grille à la période utile."],
   ["Aucune donnée", "Une seule date", "Période vide au milieu"]),
_p("sql_recursive_cte", "Recursive CTE", "sql", "Advanced SQL", 4,
   ["Hiérarchie ou graphe", "Parcourir une profondeur arbitraire", "WITH RECURSIVE"],
   "Une CTE récursive a une ancre (le point de départ) et une partie récursive qui référence la CTE. UNION ALL combine les niveaux jusqu'à ce qu'il n'y ait plus de lignes.",
   """WITH RECURSIVE levels AS (
  SELECT emp_id, manager_id, 1 AS depth
  FROM employees WHERE manager_id IS NULL
  UNION ALL
  SELECT e.emp_id, e.manager_id, l.depth + 1
  FROM employees e JOIN levels l ON e.manager_id = l.emp_id
)
SELECT * FROM levels;""",
   "L'ancre démarre la récursion ; la partie récursive ajoute les enfants. Pour éviter les cycles, garde un chemin ou une profondeur maximale.",
   "O(n) à O(n × profondeur)", "O(n)",
   ["Cycle infini sans garde.", "UNION ALL duplique si un nœud a plusieurs parents.", "La colonne de profondeur doit être dans l'ancre et la partie récursive."],
   ["Racine sans parent", "Cycle", "Plusieurs racines"]),
_p("sql_cte", "CTE", "sql", "Query Structure", 2,
   ["Requête longue à étapes", "WITH nom AS (...)", "Réutiliser un résultat"],
   "Une CTE nomme un résultat intermédiaire. Elle rend les étapes lisibles et permet de filtrer sur une fenêtre calculée dans une étape précédente.",
   """WITH completed AS (
  SELECT * FROM orders WHERE status = 'completed'
), monthly AS (
  SELECT date_trunc('month', ordered_on) AS month, SUM(amount) AS revenue
  FROM completed GROUP BY 1
)
SELECT * FROM monthly ORDER BY month;""",
   "Chaque CTE est une étape nommée. En PostgreSQL 12+, les CTE simples peuvent être inlinées ; ne compte pas sur elles comme barrière d'optimisation.",
   "Dépend du plan", "Dépend du plan",
   ["Une CTE référencée plusieurs fois peut être recalculée.", "Trop de CTE nuit à la lecture.", "Un ORDER BY dans une CTE sans LIMIT est inutile."],
   ["CTE vide", "Nom en collision", "Référence circulaire"]),
_p("sql_subquery", "Subqueries", "sql", "Query Structure", 2,
   ["Calcul intermédiaire dans WHERE/SELECT", "EXISTS / IN / scalaire", "Comparer à un agrégat global"],
   "Une sous-requête calcule une valeur ou un ensemble utilisé par la requête principale. EXISTS teste l'existence, IN compare à une liste, une sous-requête scalaire renvoie une valeur.",
   """SELECT * FROM orders o
WHERE amount > (
  SELECT AVG(amount) FROM orders
);""",
   "Préfère EXISTS à IN quand la sous-requête peut contenir NULL. Une sous-requête corrélée peut être coûteuse : vérifie le plan.",
   "Variable selon le plan", "Variable",
   ["NOT IN avec NULL.", "Sous-requête scalaire renvoyant plusieurs lignes.", "Corrélation oubliée."],
   ["Sous-requête vide", "NULL", "Plusieurs lignes"]),
_p("sql_dedup", "Deduplication", "sql", "Data Quality", 3,
   ["Une seule ligne par clé", "Doublons d'ingestion", "DISTINCT ON / ROW_NUMBER"],
   "On classe les doublons avec ROW_NUMBER puis on garde rn = 1, ou on utilise DISTINCT ON (PostgreSQL) avec un ORDER BY qui choisit la version gagnante.",
   """WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY order_id ORDER BY updated_at DESC, change_id DESC
  ) AS rn
  FROM order_changes
)
SELECT * FROM ranked WHERE rn = 1;""",
   "Le ORDER BY de la fenêtre est la règle métier : dernière version, priorité de statut, etc. DISTINCT ON est plus court mais spécifique à PostgreSQL.",
   "O(n log n)", "O(n)",
   ["Sans tie-breaker, la ligne gardée est arbitraire.", "DISTINCT sur toutes les colonnes ne dédoublonne pas sur la clé.", "Oublier de filtrer rn = 1."],
   ["Doublons exacts", "Versions contradictoires", "Clé NULL"]),
_p("sql_cohort_analysis", "Cohort Analysis", "sql", "Analytics", 4,
   ["Grouper des utilisateurs par date d'inscription", "Rétention à J1, J7, M1", "Cohorte + activité"],
   "On définit la cohorte (première action), on joint les activités ultérieures, puis on calcule le nombre d'utilisateurs actifs par décalage temporel.",
   """WITH first AS (
  SELECT user_id, MIN(signup_date) AS cohort FROM users GROUP BY user_id
), activity AS (
  SELECT f.cohort, f.user_id, e.event_date - f.cohort AS day_n
  FROM first f JOIN events e USING (user_id)
)
SELECT cohort, COUNT(DISTINCT user_id) FILTER (WHERE day_n = 1) AS d1
FROM activity GROUP BY cohort;""",
   "La cohorte est fixe par utilisateur. Le décalage (day_n) doit être calculé après la jointure, pas avant.",
   "O(n log n)", "O(n)",
   ["Confondre cohorte et date d'activité.", "Compter les événements au lieu des utilisateurs distincts.", "Un utilisateur peut avoir plusieurs lignes par jour."],
   ["Utilisateur sans activité", "Cohorte d'un seul utilisateur", "Activité avant l'inscription"]),
_p("sql_funnel", "Funnel Analysis", "sql", "Analytics", 4,
   ["Étapes ordonnées view → cart → purchase", "Compter les utilisateurs à chaque étape", "Fenêtre temporelle"],
   "Un funnel compte les utilisateurs qui atteignent chaque étape dans l'ordre. On matérialise chaque étape comme une CTE, puis on assemble les comptes avec UNION ALL.",
   """WITH v AS (
  SELECT user_id, MIN(event_at) AS t FROM events WHERE name = 'view' GROUP BY user_id
), c AS (
  SELECT v.user_id, MIN(e.event_at) AS t
  FROM v JOIN events e ON e.user_id = v.user_id
   AND e.name = 'cart' AND e.event_at > v.t
  GROUP BY v.user_id
)
SELECT 1 AS step, COUNT(*) FROM v
UNION ALL SELECT 2, COUNT(*) FROM c;""",
   "Chaque étape ne garde que les utilisateurs de l'étape précédente. Les conditions de temps empêchent de compter un panier avant la vue.",
   "O(n log n)", "O(n)",
   ["Ne pas imposer l'ordre temporel.", "Compter les événements au lieu des utilisateurs.", "Oublier la fenêtre de 7 jours."],
   ["Étape vide", "Plusieurs événements par utilisateur", "Achat avant panier"]),
_p("sql_interval_join", "Interval Join", "sql", "Joins", 4,
   ["Jointure sur une plage, pas une égalité", "Tranches, tarifs, versions", "date BETWEEN start AND end"],
   "On joint sur une condition d'intervalle (colonne >= début AND colonne < fin). Pour les versions, on choisit la ligne dont la période contient l'événement.",
   """SELECT e.event_id, r.rate
FROM events e
JOIN rates r
  ON e.event_at >= r.valid_from
 AND e.event_at <  COALESCE(r.valid_to, 'infinity');""",
   "Utilise des bornes semi-ouvertes [début, fin) pour éviter qu'un événement tombe dans deux périodes. COALESCE gère les périodes ouvertes.",
   "O(n log n) ou O(n × périodes)", "O(n)",
   ["Bornes incluses des deux côtés : double comptage.", "Périodes qui se chevauchent.", "Pas d'index sur les bornes."],
   ["Période ouverte", "Événement à la borne", "Chevauchement"]),
_p("sql_set_ops", "Set Operations", "sql", "Query Structure", 2,
   ["Empiler des résultats", "UNION / UNION ALL / EXCEPT / INTERSECT", "Événements +1 / -1"],
   "UNION ALL empile sans dédoublonner, UNION dédoublonne, EXCEPT soustrait, INTERSECT garde l'intersection. Les colonnes doivent avoir le même type et le même ordre.",
   """SELECT started_at AS t, 1 AS delta FROM sessions
UNION ALL
SELECT ended_at, -1 FROM sessions WHERE ended_at IS NOT NULL;""",
   "Préfère UNION ALL quand les doublons sont impossibles ou voulus : c'est plus rapide. L'ordre des colonnes est positionnel.",
   "O(n log n) avec dédoublonnage", "O(n)",
   ["UNION dédoublonne et peut masquer un bug.", "Colonnes dans un ordre différent.", "Types incompatibles."],
   ["Séries vides", "Doublons volontaires", "NULL"]),
_p("sql_case_when", "CASE WHEN", "sql", "Conditional Logic", 1,
   ["Créer une catégorie", "Priorités de statut", "Valeur calculée conditionnelle"],
   "CASE évalue les branches dans l'ordre et renvoie la première vraie. Sans ELSE, la valeur est NULL.",
   """SELECT user_id,
  CASE WHEN paid_at IS NULL THEN 'unpaid'
       WHEN refunded_at IS NOT NULL THEN 'refunded'
       ELSE 'paid' END AS status
FROM invoices;""",
   "L'ordre des branches est la priorité métier. Mets le cas le plus spécifique en premier.",
   "O(1) par ligne", "O(1)",
   ["Branche trop générale en premier.", "Oublier ELSE.", "Types différents entre branches."],
   ["Toutes les conditions fausses", "NULL", "Plusieurs conditions vraies"]),
_p("sql_null_handling", "NULL Handling", "sql", "Data Quality", 2,
   ["Valeurs absentes", "COALESCE / NULLIF", "Comparaison avec NULL"],
   "NULL n'est égal à rien, pas même à NULL. Utilise IS NULL, COALESCE pour une valeur de repli, NULLIF pour éviter une division par zéro.",
   """SELECT COALESCE(SUM(amount), 0) AS revenue,
       ROUND(100.0 * paid / NULLIF(total, 0), 1) AS rate
FROM kpis;""",
   "COALESCE renvoie la première valeur non NULL. NULLIF(a, b) renvoie NULL si a = b : parfait pour neutraliser un dénominateur nul.",
   "O(1) par ligne", "O(1)",
   ["col = NULL ne matche jamais.", "COUNT(col) ignore les NULL.", "AVG ignore les NULL et change le dénominateur."],
   ["Tout NULL", "Dénominateur nul", "NULL vs chaîne vide"]),
_p("sql_date_functions", "Date Functions", "sql", "Dates", 1,
   ["Extraire un mois, une semaine", "Tronquer une date", "Différence de dates"],
   "date_trunc ramène une date au début d'une période, EXTRACT lit un champ, l'arithmétique de dates ajoute des jours ou des intervalles.",
   """SELECT date_trunc('month', ordered_on)::date AS month,
       EXTRACT(DOW FROM ordered_on) AS dow
FROM orders;""",
   "En PostgreSQL, date - date renvoie un integer (jours), timestamp - timestamp renvoie un interval. Caste explicitement quand tu compares.",
   "O(1) par ligne", "O(1)",
   ["date_trunc renvoie un timestamp : caste en date pour un GROUP BY propre.", "Les fuseaux horaires changent le jour.", "DOW dépend de la locale."],
   ["Fin de mois", "Année bissextile", "Fuseau horaire"]),
_p("sql_percentile", "Percentiles", "sql", "Aggregation", 3,
   ["Médiane, p90, p95", "Distribution", "PERCENTILE_CONT"],
   "PERCENTILE_CONT interpole une valeur continue ; PERCENTILE_DISC renvoie une valeur observée. Les deux s'utilisent avec WITHIN GROUP (ORDER BY ...).",
   """SELECT endpoint,
       PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY latency_ms) AS p90
FROM requests GROUP BY endpoint;""",
   "Le percentile se calcule après filtrage des valeurs aberrantes. Pour un percentile conditionnel, ajoute FILTER (WHERE ...).",
   "O(n log n)", "O(n)",
   ["Confondre p90 et moyenne.", "Le percentile ignore les NULL.", "Un petit échantillon rend le percentile instable."],
   ["Moins de 2 valeurs", "Tous NULL", "Valeurs extrêmes"]),

# ============================== PySpark ====================================
_p("spark_file_reading", "File Reading", "pyspark", "I/O", 2,
   ["Lire un dossier entier", "CSV / JSON / Parquet", "Fichiers hétérogènes"],
   "Spark lit un dossier comme un seul DataFrame. Pour garder le contrôle, lis en texte ou avec un schéma explicite, puis caste toi-même. _metadata.file_name donne le fichier source.",
   """df = spark.read.option("header", True).csv(input_dir)
df = df.withColumn("file", F.col("_metadata.file_name"))
# JSON lines
j = spark.read.json(path)""",
   "Un dossier = un DataFrame. Si les schémas diffèrent, lis fichier par fichier puis unionByName(allowMissingColumns=True).",
   "Distribué : O(fichiers + lignes)", "Mémoire du cluster",
   ["inferSchema transforme 007 en 7.", "Sans header, la première ligne devient une donnée.", "Un fichier vide peut casser l'inférence."],
   ["Dossier vide", "Fichier corrompu", "Colonnes dans le désordre"]),
_p("spark_schema", "Schema Handling", "pyspark", "I/O", 3,
   ["Schéma explicite", "Colonnes imbriquées", "Schéma qui dérive"],
   "Un schéma explicite évite l'inférence coûteuse et les mauvaises surprises. Pour du JSON imbriqué, sélectionne les champs avec la notation point ou explode.",
   """schema = "id string, amount double, ts timestamp"
df = spark.read.schema(schema).json(path)
nested = df.select("order.id", "order.items")""",
   "Le schéma est un contrat. Si les exports changent, lis en texte et normalise avant de caster.",
   "O(1) pour le schéma", "O(1)",
   ["Un champ absent devient NULL avec un schéma permissif.", "Les noms de colonnes sont sensibles à la casse selon les options.", "Un schéma trop strict rejette les lignes."],
   ["Champ absent", "Type inattendu", "Colonne dupliquée"]),
_p("spark_dataframe_transformations", "DataFrame Transformations", "pyspark", "DataFrame API", 1,
   ["select / withColumn / alias", "Renommer, dériver une colonne", "Enchaîner les transformations"],
   "Les transformations sont paresseuses : select choisit, withColumn ajoute ou remplace, alias renomme. Rien ne s'exécute avant une action.",
   """out = (df
  .withColumn("amount_eur", F.col("amount") * 0.92)
  .select("order_id", F.col("cust").alias("customer_id"), "amount_eur"))""",
   "Une chaîne de transformations se lit de haut en bas. Évite withColumn en boucle sur beaucoup de colonnes : utilise select.",
   "Paresseux, distribué", "Dépend du plan",
   ["withColumn qui réutilise un nom écrase la colonne.", "Les colonnes ambiguës après jointure.", "Trop de withColumn crée un plan profond."],
   ["Colonne absente", "Type NULL", "Nom en double"]),
_p("spark_filtering", "Filtering", "pyspark", "DataFrame API", 1,
   ["Garder certaines lignes", "filter / where", "Combiner des prédicats"],
   "filter garde les lignes qui satisfont une condition. Combine avec &, |, ~ et parenthèses. Pour NULL, utilise isNull / isNotNull.",
   """df = df.filter((F.col("status") == "paid") & F.col("amount").isNotNull())""",
   "Les prédicats simples sont poussés vers la source (predicate pushdown). Filtre tôt pour réduire les données.",
   "Distribué, O(n)", "O(1) par partition",
   ["a == 1 & b == 2 sans parenthèses.", "col == None ne marche pas.", "Filtrer après une fenêtre change le résultat."],
   ["Aucune ligne", "NULL", "Colonne de type string vs int"]),
_p("spark_data_cleaning", "Data Cleaning", "pyspark", "Data Quality", 2,
   ["Espaces, casse, symboles", "En-têtes sales", "Valeurs impossibles"],
   "Nettoie le texte avant de caster : trim, lower, regexp_replace. Normalise les noms de colonnes et filtre les lignes invalides.",
   """df = (df
  .withColumn("city", F.lower(F.trim("city")))
  .withColumn("amount", F.regexp_replace("amount", r"[€$ ]", ""))
  .withColumn("amount", F.regexp_replace("amount", ",", ".")))""",
   "Nettoie d'abord, caste ensuite. Une valeur impossible doit devenir NULL via try_cast, pas faire planter le job.",
   "Distribué, O(n)", "O(1) par ligne",
   ["Caster avant de nettoyer.", "Oublier les valeurs vides.", "Un regexp trop large supprime des chiffres."],
   ["Chaîne vide", "Valeur négative", "Format décimal avec virgule"]),
_p("spark_cleaning_try_cast", "Cleaning + try_cast", "pyspark", "Data Quality", 3,
   ["Valeurs sales à convertir", "Une valeur invalide ne doit pas planter", "try_cast / try_to_date"],
   "En Spark 4 avec ANSI, cast lève une erreur sur une valeur invalide. try_cast renvoie NULL à la place : filtre ensuite les NULL.",
   """clean = df.withColumn("amount", F.expr("try_cast(trim(amount) AS double)"))
clean = clean.filter(F.col("amount").isNotNull())""",
   "try_cast est l'outil de production pour les colonnes hétérogènes. Il ne remplace pas la validation métier : vérifie les bornes après.",
   "Distribué, O(n)", "O(1) par ligne",
   ["cast au lieu de try_cast en mode ANSI.", "Confondre NULL et 0.", "Oublier de filtrer les NULL après conversion."],
   ["Valeur vide", "Texte", "Nombre négatif"]),
_p("spark_null_handling", "Null Handling", "pyspark", "Data Quality", 2,
   ["Valeurs manquantes", "coalesce / fillna", "Remplacer par une valeur métier"],
   "coalesce renvoie la première colonne non NULL, fillna remplace les NULL par une constante. Choisis une valeur de repli qui ne fausse pas les agrégats.",
   """df = df.withColumn("amount", F.coalesce("amount", F.lit(0.0)))
df = df.fillna({"city": "unknown"})""",
   "Remplir avant de joindre peut créer des correspondances artificielles. Remplis plutôt après la jointure.",
   "Distribué, O(n)", "O(1) par ligne",
   ["Remplir une clé de jointure.", "Remplacer NULL par 0 dans une moyenne.", "fillna sur un type incompatible."],
   ["Tout NULL", "NULL dans une clé", "Colonne numérique vs string"]),
_p("spark_type_casting", "Type Casting", "pyspark", "Data Quality", 2,
   ["Convertir string → int/date", "Schéma implicite", "Comparer des types"],
   "cast convertit explicitement un type. Pour les dates, utilise to_date/to_timestamp avec un format ; pour les conversions risquées, try_cast.",
   """df = df.withColumn("qty", F.col("qty").cast("int"))
df = df.withColumn("d", F.to_date("day", "yyyy-MM-dd"))""",
   "Caste au plus tôt, mais après nettoyage. Un cast silencieux en NULL peut cacher une erreur de données.",
   "Distribué, O(n)", "O(1) par ligne",
   ["MM (mois) vs mm (minutes).", "cast invalide → NULL.", "Comparer un int et une string."],
   ["Format inattendu", "Débordement", "Locale"]),
_p("spark_groupby", "GroupBy", "pyspark", "Aggregation", 1,
   ["Une ligne par groupe", "groupBy(...).count()", "Distribution"],
   "groupBy partitionne les lignes par clé et applique une agrégation. C'est l'équivalent distribué de GROUP BY.",
   """counts = df.groupBy("status").count()
mix = df.groupBy("channel").agg(F.count("*").alias("n"))""",
   "Le nombre de partitions de shuffle est spark.sql.shuffle.partitions. Pour un petit groupe, un broadcast peut éviter un shuffle.",
   "Distribué, O(n) + shuffle", "O(groupes)",
   ["groupBy sur une colonne NULL crée un groupe NULL.", "Trop de groupes fait exploser le driver.", "Oublier d'agréger les autres colonnes."],
   ["Groupe vide", "Clé NULL", "Un seul groupe"]),
_p("spark_aggregations", "Aggregations", "pyspark", "Aggregation", 2,
   ["sum / avg / count / countDistinct", "KPI par groupe", "Plusieurs métriques"],
   "agg applique plusieurs agrégats en un passage. count(*) compte tout, count(col) ignore les NULL, countDistinct compte les valeurs uniques.",
   """kpi = df.groupBy("city").agg(
  F.count("*").alias("rides"),
  F.countDistinct("driver_id").alias("drivers"),
  F.round(F.sum("fare"), 2).alias("revenue"))""",
   "Nomme chaque agrégat avec alias. Pour un ratio, calcule les deux agrégats puis divise dans un withColumn.",
   "Distribué, O(n) + shuffle", "O(groupes)",
   ["count(col) ignore les NULL.", "sum d'un groupe vide donne NULL.", "Division entière si les deux opérandes sont int."],
   ["Groupe vide", "Tout NULL", "Doublons"]),
_p("spark_conditional_aggregation", "Conditional Aggregation", "pyspark", "Aggregation", 3,
   ["Compter sous condition", "SUM(when(...))", "Plusieurs KPI en un passage"],
   "On agrège une expression conditionnelle avec F.sum(F.when(cond, 1).otherwise(0)) ou F.count(F.when(...)).",
   """kpi = df.groupBy("channel").agg(
  F.sum(F.when(F.col("status") == "ok", 1).otherwise(0)).alias("ok"),
  F.count("*").alias("total"))""",
   "Le otherwise(0) est essentiel : sans lui, les lignes non concernées produisent NULL et faussent la somme.",
   "Distribué, O(n)", "O(groupes)",
   ["Oublier otherwise.", "Mettre la condition dans filter au lieu de l'agrégat.", "Compter des lignes au lieu d'utilisateurs distincts."],
   ["Aucune ligne concernée", "NULL", "Dénominateur nul"]),
_p("spark_joins", "Joins", "pyspark", "Joins", 2,
   ["Deux DataFrames reliés par une clé", "Enrichir", "Jointure conditionnelle"],
   "join combine deux DataFrames. inner, left, right, full et les variantes anti/semi. Les colonnes de jointure peuvent être données en liste ou en condition.",
   """out = orders.join(customers, "customer_id", "left")
out = orders.join(payments,
  (orders.order_id == payments.order_id) & (payments.paid_at <= orders.created_at), "left")""",
   "Une jointure sur une clé dupliquée multiplie les lignes. Dédoublonne la table de dimension avant de joindre.",
   "Distribué, O(n + m) + shuffle", "O(n + m)",
   ["Clé dupliquée à droite.", "Colonnes ambiguës après jointure.", "NULL ne matche pas NULL."],
   ["Clé NULL", "Doublons", "Aucune correspondance"]),
_p("spark_self_join", "Self Join", "pyspark", "Joins", 3,
   ["Comparer des lignes du même DataFrame", "Paires de produits", "Alias a / b"],
   "On joint le DataFrame avec lui-même en utilisant deux alias. Une condition a.id < b.id évite les doublons de paires.",
   """a, b = df.alias("a"), df.alias("b")
pairs = a.join(b,
  (F.col("a.order_id") == F.col("b.order_id")) &
  (F.col("a.product_id") < F.col("b.product_id")))""",
   "Les alias sont obligatoires pour référencer deux fois les mêmes colonnes. La condition d'inégalité stricte produit chaque paire une fois.",
   "Distribué, O(n²) potentiel", "O(n²) potentiel",
   ["Oublier l'alias.", "a.id <> b.id double les paires.", "Explosion combinatoire sur de gros groupes."],
   ["Groupe d'un seul élément", "Auto-paire", "Doublons"]),
_p("spark_broadcast_join", "Broadcast Join", "pyspark", "Performance", 3,
   ["Petite table de dimension", "Éviter un shuffle", "F.broadcast"],
   "Une broadcast join copie la petite table sur chaque executor et évite le shuffle de la grande table. C'est efficace quand la petite table tient en mémoire.",
   """from pyspark.sql.functions import broadcast
out = big.join(broadcast(small), "id", "left")""",
   "Spark peut le faire automatiquement sous spark.sql.autoBroadcastJoinThreshold. Force-le quand tu connais la taille et que le plan ne le fait pas.",
   "Distribué, O(n + m) sans shuffle de la grande table", "Mémoire de la petite table × executors",
   ["Broadcaster une table trop grosse.", "La petite table change souvent : cache-la.", "Les colonnes ambiguës."],
   ["Petite table vide", "Clé NULL", "Table qui grandit"]),
_p("spark_joins_anti", "Anti Join", "pyspark", "Joins", 2,
   ["Lignes absentes de l'autre côté", "anti join", "Clients sans commande"],
   "left_anti garde les lignes de gauche sans correspondance à droite. C'est l'équivalent distribué de NOT EXISTS.",
   """missing = customers.join(orders, "customer_id", "left_anti")""",
   "left_anti ne duplique jamais les lignes de gauche. C'est plus sûr et plus rapide qu'un left join + filter IS NULL.",
   "Distribué, O(n + m)", "O(n)",
   ["Confondre left_anti et left_semi.", "Une clé NULL ne matche pas.", "La table de droite doit être dédoublonnée si tu veux un anti exact."],
   ["Aucune correspondance", "Doublons à droite", "Clé NULL"]),
_p("spark_left_semi_join", "Left Semi Join", "pyspark", "Joins", 2,
   ["Garder les lignes qui ont une correspondance", "Sans dupliquer la gauche", "semi join"],
   "left_semi garde les lignes de gauche qui ont au moins une correspondance à droite, sans ajouter les colonnes de droite.",
   """present = customers.join(orders, "customer_id", "left_semi")""",
   "Semi join = EXISTS. Il ne duplique pas la gauche même si la droite a plusieurs correspondances.",
   "Distribué, O(n + m)", "O(n)",
   ["Attendre les colonnes de droite dans la sortie.", "Confondre avec inner join qui duplique."],
   ["Doublons à droite", "Clé NULL", "Aucune correspondance"]),
_p("spark_dedup", "Deduplication", "pyspark", "Data Quality", 3,
   ["Une ligne par clé", "Doublons d'ingestion", "dropDuplicates / row_number"],
   "dropDuplicates enlève les doublons exacts ou par sous-ensemble de colonnes. Pour choisir la version gagnante, classe avec row_number et garde rn = 1.",
   """clean = df.dropDuplicates(["event_id"])
w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())
latest = df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")""",
   "dropDuplicates sans argument compare toutes les colonnes. Avec une liste, il garde une ligne arbitraire par clé : utilise row_number si l'ordre compte.",
   "Distribué, O(n) + shuffle", "O(n)",
   ["dropDuplicates garde une ligne arbitraire.", "Oublier le tie-breaker.", "Dédoublonner après la jointure au lieu d'avant."],
   ["Doublons exacts", "Versions contradictoires", "Clé NULL"]),
_p("spark_window_functions", "Window Functions", "pyspark", "Window Functions", 3,
   ["Calcul par groupe sans réduire", "Window.partitionBy(...).orderBy(...)", "Cumul, part, moyenne mobile"],
   "Une Window définit un groupe et un ordre ; la fonction calcule sur cette fenêtre sans réduire les lignes. rowsBetween contrôle la frame.",
   """w = Window.partitionBy("store").orderBy("day")
df = df.withColumn("running", F.sum("revenue").over(w))
df = df.withColumn("share", F.col("revenue") / F.sum("revenue").over(Window.partitionBy("store")))""",
   "Sans rowsBetween, une fenêtre avec orderBy utilise la frame du début à la ligne courante. Pour une part, utilise une fenêtre sans orderBy.",
   "Distribué, O(n log n)", "O(n)",
   ["Oublier partitionBy.", "Confondre fenêtre ordonnée et non ordonnée.", "Deux lignes au même timestamp."],
   ["Partition d'une ligne", "NULL", "Ex aequo"]),
_p("spark_window_dedup_lag", "Window Dedup + LAG", "pyspark", "Window Functions", 4,
   ["Dernière version par clé", "row_number + filter rn = 1", "LAG pour l'état précédent"],
   "On combine row_number pour choisir la dernière ligne et LAG/LEAD pour comparer à l'état précédent. C'est le duo des CDC et des sessions.",
   """w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc(), F.col("change_id").desc())
latest = df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")
w2 = Window.partitionBy("order_id").orderBy("updated_at")
changes = df.withColumn("prev", F.lag("status").over(w2))""",
   "Le ORDER BY de row_number est la règle de version. LAG doit utiliser le même ordre pour comparer des états consécutifs.",
   "Distribué, O(n log n)", "O(n)",
   ["Tie-breaker manquant.", "Appliquer row_number avant de filtrer les dates.", "LAG sur un ordre différent de row_number."],
   ["Une seule version", "Ex aequo", "CDC sans version"]),
_p("spark_window_rank", "Window Rank", "pyspark", "Window Functions", 3,
   ["Top N par groupe", "rank / dense_rank", "Classement"],
   "rank laisse des trous après une égalité, dense_rank n'en laisse pas, row_number est arbitraire entre ex aequo. Filtre le rang dans une étape suivante.",
   """w = Window.partitionBy("city").orderBy(F.col("rating").desc())
top = df.withColumn("rnk", F.dense_rank().over(w)).filter("rnk <= 3")""",
   "Choisis la fonction selon la règle métier : top 3 strict (row_number) ou top 3 avec ex aequo (dense_rank).",
   "Distribué, O(n log n)", "O(n)",
   ["Filtrer sur la fenêtre dans le même select.", "RANK renvoie plus de N lignes.", "Pas de tie-breaker."],
   ["Ex aequo", "Petit groupe", "Valeurs NULL"]),
_p("spark_window_offset", "LAG / LEAD", "pyspark", "Window Functions", 3,
   ["Ligne précédente/suivante", "Durée entre événements", "Sessions"],
   "F.lag / F.lead lisent une ligne voisine dans une fenêtre ordonnée. La première ligne renvoie NULL.",
   """w = Window.partitionBy("user").orderBy("ts")
df = df.withColumn("prev_ts", F.lag("ts").over(w))
df = df.withColumn("gap", F.col("ts").cast("long") - F.col("prev_ts").cast("long"))""",
   "Convertir les timestamps en long permet de calculer des durées en secondes. Filtre la première ligne avant d'agréger.",
   "Distribué, O(n log n)", "O(n)",
   ["Partition manquante.", "NULL sur la première ligne.", "Ordre non déterministe."],
   ["Première ligne", "Ex aequo", "Timestamp NULL"]),
_p("spark_explode", "Explode", "pyspark", "Complex Types", 2,
   ["Tableau ou map à déplier", "Une ligne par élément", "JSON imbriqué"],
   "explode transforme un tableau en plusieurs lignes. posexplode ajoute la position. Pour recoller dans l'ordre, collecte des structs puis sort_array.",
   """rows = df.select("order_id", F.explode("items").alias("item"))
pos = df.select("id", F.posexplode("items").alias("pos", "item"))""",
   "explode duplique les autres colonnes pour chaque élément. Filtre les tableaux vides avant si tu ne veux pas perdre la ligne.",
   "Distribué, O(lignes × éléments)", "O(1) par ligne",
   ["Un tableau vide fait disparaître la ligne.", "collect_list ne garantit pas l'ordre.", "explode puis groupBy peut changer le grain."],
   ["Tableau vide", "NULL", "Éléments imbriqués"]),
_p("spark_pivot", "Pivot", "pyspark", "Aggregation", 3,
   ["Une colonne par catégorie", "Tableau croisé", "pivot(...).agg(...)"],
   "pivot transforme les valeurs d'une colonne en colonnes. Il faut une agrégation et souvent un fillna pour les combinaisons absentes.",
   """out = (df.groupBy("merchant")
  .pivot("method")
  .agg(F.sum("amount"))
  .fillna(0.0))""",
   "Le pivot peut être coûteux : les valeurs distinctes deviennent des colonnes. Fournis la liste des valeurs si tu veux un ordre stable.",
   "Distribué, O(n) + shuffle", "O(groupes × colonnes)",
   ["Trop de valeurs distinctes.", "Colonnes NULL.", "Ordre des colonnes non garanti."],
   ["Valeur absente", "NULL", "Une seule valeur"]),
_p("spark_union", "Union", "pyspark", "DataFrame API", 1,
   ["Empiler des DataFrames", "unionByName", "Fichiers hétérogènes"],
   "union empile par position, unionByName par nom. allowMissingColumns=True aligne les schémas qui diffèrent.",
   """all_df = a.unionByName(b, allowMissingColumns=True)""",
   "Préfère unionByName quand les colonnes ne sont pas dans le même ordre. Vérifie les types avant d'empiler.",
   "Distribué, O(n + m)", "O(n + m)",
   ["union par position mélange les colonnes.", "Types incompatibles.", "Doublons non filtrés."],
   ["DataFrame vide", "Colonnes manquantes", "Ordre différent"]),
_p("spark_sorting", "Sorting", "pyspark", "DataFrame API", 1,
   ["orderBy / sort", "Top N", "Tri multi-colonnes"],
   "orderBy trie le DataFrame. desc_nulls_last contrôle le placement des NULL. Un tri global est coûteux car il ramène les données.",
   """out = df.orderBy(F.col("amount").desc_nulls_last(), "id")""",
   "Pour un top N, trie puis limite. Pour un tri par groupe, utilise une fenêtre.",
   "Distribué, O(n log n)", "O(n)",
   ["NULL en premier par défaut en asc.", "Trier avant de filtrer.", "Un tri global réduit le parallélisme."],
   ["Ex aequo", "NULL", "Une seule ligne"]),
_p("spark_date_functions", "Date Functions", "pyspark", "Dates", 1,
   ["to_date / to_timestamp", "date_trunc / datediff", "Fenêtres temporelles"],
   "Convertis le texte avec le bon format, tronque avec date_trunc, calcule avec datediff/date_add. Utilise try_to_date pour les formats risqués.",
   """df = (df
  .withColumn("d", F.to_date("day_txt", "yyyy-MM-dd"))
  .withColumn("month", F.date_trunc("month", "d"))
  .withColumn("late", F.datediff("delivered", "promised")))""",
   "MM = mois, mm = minutes. Un format faux renvoie NULL sans erreur : vérifie le nombre de NULL après conversion.",
   "Distribué, O(n)", "O(1) par ligne",
   ["Format faux → NULL.", "Fuseau horaire.", "date_trunc renvoie un timestamp."],
   ["Fin de mois", "Année bissextile", "Timestamp NULL"]),
_p("spark_string_functions", "String Functions", "pyspark", "Data Quality", 1,
   ["trim / lower / upper", "regexp_replace / regexp_extract", "Normaliser un texte"],
   "Les fonctions de chaîne nettoient et extraient. regexp_extract renvoie la groupe capturé, regexp_replace remplace un motif.",
   """df = (df
  .withColumn("email", F.lower(F.trim("email")))
  .withColumn("code", F.regexp_extract("msg", r"code=(\\d+)", 1)))""",
   "Normalise avant de joindre ou de dédupliquer. Un regexp ancré évite les extractions partielles.",
   "Distribué, O(n)", "O(1) par ligne",
   ["Regexp non ancré.", "Casse non normalisée.", "Chaîne vide vs NULL."],
   ["Chaîne vide", "Unicode", "Motif absent"]),
_p("spark_array_functions", "Array Functions", "pyspark", "Complex Types", 2,
   ["collect_list / collect_set", "sort_array / array_distinct", "Reconstruire une liste ordonnée"],
   "collect_list garde les doublons, collect_set dédoublonne, sort_array trie. Pour un ordre métier, collecte des structs puis trie.",
   """out = df.groupBy("user").agg(
  F.sort_array(F.collect_set("category")).alias("categories"),
  F.sort_array(F.collect_list(F.struct("ts", "event"))).alias("journey"))""",
   "collect_list ne garantit aucun ordre. Un struct (position, valeur) suivi de sort_array est la solution fiable.",
   "Distribué, O(n)", "O(taille des listes)",
   ["Ordre non garanti.", "Mémoire si une liste est énorme.", "Doublons involontaires."],
   ["Liste vide", "NULL", "Éléments dupliqués"]),
_p("spark_partitioning", "Partitioning", "pyspark", "Performance", 3,
   ["Dossiers year=/month=/day=", "Partitions Hive", "Lire seulement une partition"],
   "Les colonnes de partition sont encodées dans le chemin. Spark les detecte et peut ne lire que les partitions filtrées (partition pruning).",
   """df = spark.read.parquet(root)
df = df.filter(F.col("year") == 2026)  # pruning
df.write.partitionBy("year", "month").parquet(out)""",
   "Filtre sur les colonnes de partition pour éviter de lire tout le lac. Un trop grand nombre de petites partitions nuit au driver.",
   "Distribué, O(partitions lues)", "O(partitions)",
   ["Filtrer avec une fonction qui masque la partition.", "Trop de petites partitions.", "Colonne de partition aussi dans le fichier."],
   ["Partition vide", "Schéma qui dérive", "Beaucoup de fichiers"]),
_p("spark_performance_optimization", "Performance Optimization", "pyspark", "Performance", 4,
   ["Job trop lent", "Shuffle, skew, broadcast", "cache / persist"],
   "Les leviers principaux : filtrer tôt, éviter les shuffles inutiles, broadcaster les petites tables, corriger le skew, mettre en cache ce qui est réutilisé.",
   """small = F.broadcast(dim)
df = big.join(small, "id").filter(F.col("day") >= "2026-01-01")
df.cache()""",
   "Mesure avant d'optimiser : regarde le plan (explain) et le Spark UI. Cache seulement un DataFrame réutilisé plusieurs fois.",
   "Dépend du plan", "Dépend du cache",
   ["Cache sans réutilisation.", "Broadcast trop gros.", "Trop de partitions de shuffle."],
   ["Skew", "Petite table", "Job réutilisé"]),
_p("spark_calendar_grid", "Calendar Grid", "pyspark", "Advanced", 3,
   ["Semaines/jours sans données", "sequence + explode", "Grille par entité"],
   "On génère une séquence de dates avec F.sequence puis explode, et on LEFT JOIN les faits pour faire apparaître les périodes vides.",
   """grid = (df.groupBy("merchant").agg(F.min("week").alias("first"))
  .withColumn("week", F.explode(F.sequence("first", F.lit(end), F.expr("interval 1 week"))))
  .select("merchant", "week"))
out = grid.join(facts, ["merchant", "week"], "left").fillna(0.0)""",
   "La grille est construite par entité avec groupBy puis explode. La jointure left garde les périodes sans activité.",
   "Distribué, O(entités × périodes)", "O(entités × périodes)",
   ["Séquence trop longue.", "Joindre la grille à droite.", "Oublier fillna."],
   ["Aucune donnée", "Une seule date", "Période vide"]),

# ============================== Python =====================================
_p("p_hash_map", "Hash Map", "python", "Data Structures", 1,
   ["Compter, retrouver, dédoublonner", "dict / set", "O(1) en moyenne"],
   "Un dictionnaire associe une clé à une valeur en temps constant moyen. Un set mémorise seulement les clés déjà vues.",
   """seen = {}
for i, x in enumerate(nums):
    if target - x in seen:
        return [seen[target - x], i]
    seen[x] = i""",
   "Le hash map échange de la mémoire contre du temps : on passe d'une recherche O(n) à O(1). En entretien, annonce toujours le coût mémoire.",
   "O(n)", "O(n)",
   ["Utiliser une liste pour retrouver un élément : O(n).", "Oublier les collisions conceptuelles (clés non hashables).", "Écraser une clé existante."],
   ["Liste vide", "Doublons", "Clé absente"]),
_p("p_two_sum", "Two Sum", "python", "Arrays", 1,
   ["Trouver deux éléments qui somment à une cible", "Un seul passage", "Complément target - x"],
   "On parcourt le tableau en mémorisant chaque valeur et son indice. Pour chaque x, on cherche target - x déjà vu.",
   """def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
    return []""",
   "C'est le pattern fondateur du hash map : le complément transforme une recherche de paire en une recherche d'élément.",
   "O(n)", "O(n)",
   ["Chercher la paire après avoir tout inséré peut réutiliser le même indice.", "Les doublons.", "L'ordre de sortie attendu."],
   ["Aucune paire", "Deux fois le même élément", "Nombres négatifs"]),
_p("p_two_pointers", "Two Pointers", "python", "Arrays", 2,
   ["Tableau trié", "Comparer les extrémités", "Fusionner deux séquences"],
   "Deux indices avancent selon une règle, souvent depuis les extrémités ou sur deux tableaux triés. Chaque élément est visité au plus une fois.",
   """i, j = 0, len(nums) - 1
while i < j:
    s = nums[i] + nums[j]
    if s == target: return [i, j]
    if s < target: i += 1
    else: j -= 1""",
   "Le déplacement d'un pointeur élimine une partie des candidats. C'est ce qui garantit O(n) au lieu de O(n²).",
   "O(n)", "O(1)",
   ["Déplacer les deux pointeurs en même temps.", "Oublier que le tableau doit être trié.", "Boucle infinie si aucun pointeur ne bouge."],
   ["Tableau vide", "Un seul élément", "Doublons"]),
_p("p_sliding_window", "Sliding Window", "python", "Arrays", 3,
   ["Sous-tableau ou sous-chaîne contiguë", "Fenêtre de taille fixe ou variable", "Max/min sur une fenêtre"],
   "Une fenêtre [left, right] avance sur la séquence. On ajoute l'élément droit, on retire les éléments gauches tant que la contrainte est violée, et on met à jour la réponse.",
   """left = 0
best = 0
for right, x in enumerate(nums):
    # ajouter x
    while not valid():
        # retirer nums[left]
        left += 1
    best = max(best, right - left + 1)""",
   "La fenêtre ne recule jamais : chaque indice entre et sort au plus une fois, d'où O(n). Pour une taille fixe, la fenêtre glisse d'un cran.",
   "O(n)", "O(k) ou O(1)",
   ["Oublier de retirer l'élément gauche.", "Recalculer toute la fenêtre à chaque pas.", "Confondre sous-séquence et sous-tableau."],
   ["Fenêtre plus grande que la liste", "Tous identiques", "k = 0"]),
_p("p_prefix_sum", "Prefix Sum", "python", "Arrays", 2,
   ["Somme d'un sous-tableau", "Beaucoup de requêtes de plage", "Différence de préfixes"],
   "On précalcule les sommes cumulées : sum(l..r) = prefix[r+1] - prefix[l]. Les requêtes deviennent O(1).",
   """prefix = [0]
for x in nums:
    prefix.append(prefix[-1] + x)
range_sum = prefix[r + 1] - prefix[l]""",
   "Le zéro initial simplifie les bornes. Pour compter les sous-tableaux de somme k, combine prefix sum et hash map.",
   "O(n) précalcul, O(1) par requête", "O(n)",
   ["Indice décalé d'un cran.", "Oublier le zéro initial.", "Sommes négatives."],
   ["Plage vide", "Indices hors bornes", "Nombres négatifs"]),
_p("p_binary_search", "Binary Search", "python", "Search", 2,
   ["Recherche dans un espace trié", "Réduire de moitié", "Lower bound / upper bound"],
   "On maintient un intervalle [lo, hi) et on coupe selon la comparaison avec mid. La variante lower_bound trouve le premier élément >= cible.",
   """lo, hi = 0, len(nums)
while lo < hi:
    mid = (lo + hi) // 2
    if nums[mid] < target: lo = mid + 1
    else: hi = mid
return lo""",
   "Le choix de l'intervalle fermé/ouvert évite les boucles infinies. Pour une recherche sur la réponse, écris un prédicat monotone et cherche le premier vrai.",
   "O(log n)", "O(1)",
   ["mid = (lo + hi) // 2 avec un intervalle fermé mal géré.", "Boucle infinie quand lo = hi.", "Tableau non trié."],
   ["Tableau vide", "Cible absente", "Doublons"]),
_p("p_bfs", "BFS", "python", "Graphs", 3,
   ["Plus court chemin non pondéré", "Niveau par niveau", "File (deque)"],
   "Le BFS explore les voisins dans l'ordre de distance. On marque un nœud visité au moment où on l'ajoute à la file pour éviter les doublons.",
   """from collections import deque
q = deque([start])
seen = {start}
while q:
    x = q.popleft()
    for y in adj[x]:
        if y not in seen:
            seen.add(y)
            q.append(y)""",
   "La file garantit que l'on traite d'abord les nœuds à distance 1, puis 2. C'est ce qui rend le premier chemin trouvé optimal en nombre d'arêtes.",
   "O(V + E)", "O(V)",
   ["Marquer visité trop tard : doublons et mémoire.", "Utiliser une liste pop(0) : O(n).", "Oublier le cas start == goal."],
   ["Graphe vide", "Nœud isolé", "Cycle"]),
_p("p_dfs", "DFS", "python", "Graphs", 3,
   ["Explorer tout un chemin", "Récursion ou pile", "Composantes, arbres"],
   "Le DFS descend le plus loin possible avant de revenir. On marque les nœuds visités et on traite les voisins récursivement ou avec une pile.",
   """def dfs(x):
    seen.add(x)
    for y in adj[x]:
        if y not in seen:
            dfs(y)""",
   "Le DFS est naturel pour les arbres, les composantes et le backtracking. Attention à la profondeur de récursion sur un grand graphe.",
   "O(V + E)", "O(V)",
   ["Oublier le marquage : boucle infinie.", "Récursion trop profonde.", "Confondre DFS et BFS pour un plus court chemin."],
   ["Graphe vide", "Cycle", "Nœud isolé"]),
_p("p_tree_traversal", "Tree Traversal", "python", "Trees", 2,
   ["Parcourir un arbre binaire", "Inorder / preorder / postorder", "BST"],
   "Chaque nœud est visité une fois. Pour un BST, l'inorder donne les valeurs triées ; les bornes min/max valident la propriété.",
   """def inorder(node):
    if not node: return []
    return inorder(node.left) + [node.val] + inorder(node.right)""",
   "Le parcours infixe d'un BST est trié. Pour valider un BST, passe des bornes plutôt que de comparer seulement au parent.",
   "O(n)", "O(h) récursion",
   ["Comparer seulement au parent direct.", "Oublier les bornes.", "Arbre dégénéré : profondeur O(n)."],
   ["Arbre vide", "Un seul nœud", "Doublons"]),
_p("p_stack", "Stack", "python", "Data Structures", 1,
   ["Dernier entré, premier sorti", "Parenthèses, undo", "Évaluation d'expressions"],
   "Une pile empile et dépile au même bout. C'est la structure des problèmes imbriqués et des annulations.",
   """stack = []
for ch in text:
    if ch in "([{": stack.append(ch)
    elif ch in ")]}":
        if not stack or stack.pop() != pair[ch]: return False
return not stack""",
   "Vérifie toujours la pile vide avant de dépiler. À la fin, la pile doit être vide pour une structure équilibrée.",
   "O(n)", "O(n)",
   ["Dépiler une pile vide.", "Oublier le contrôle final.", "Confondre avec une file."],
   ["Chaîne vide", "Parenthèses fermantes seules", "Imbrication profonde"]),
_p("p_monotonic_stack", "Monotonic Stack", "python", "Data Structures", 3,
   ["Prochain élément plus grand/petit", "Garder une pile croissante/décroissante", "Température, prix"],
   "On garde dans la pile des indices dont la valeur est monotone. Quand un nouvel élément casse la monotonie, il est la réponse des indices dépilés.",
   """stack = []
for i, x in enumerate(nums):
    while stack and nums[stack[-1]] < x:
        j = stack.pop()
        ans[j] = i - j
    stack.append(i)""",
   "Chaque indice entre et sort une fois : O(n). La pile stocke des indices, pas seulement des valeurs, pour calculer les distances.",
   "O(n)", "O(n)",
   ["Stocker les valeurs au lieu des indices.", "Mauvaise comparaison stricte/non stricte.", "Oublier les éléments sans réponse."],
   ["Tableau croissant", "Tableau décroissant", "Doublons"]),
_p("p_heap", "Heap", "python", "Data Structures", 3,
   ["Top K", "Deux plus petits", "Ordonnancement par priorité"],
   "Un tas binaire donne accès au minimum en O(1) et insertion/suppression en O(log n). Pour le top K, garde un tas de taille K.",
   """import heapq
h = []
for x in nums:
    heapq.heappush(h, x)
    if len(h) > k: heapq.heappop(h)
return h[0]""",
   "Pour les K plus grands, un min-heap de taille K suffit. Pour fusionner k listes triées, pousse le premier élément de chaque liste.",
   "O(n log k)", "O(k)",
   ["Trier tout le tableau quand un heap suffit.", "Confondre min-heap et max-heap (négatifs).", "Oublier de limiter la taille."],
   ["k = 0", "k > n", "Doublons"]),
_p("p_sorting", "Sorting", "python", "Arrays", 1,
   ["Ordre nécessaire avant une autre étape", "Tri multi-clés", "Top K par tri"],
   "Trier coûte O(n log n) mais simplifie beaucoup de problèmes. En Python, sorted est stable et accepte une clé tuple (priorité, départage).",
   """ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))""",
   "Un tri stable conserve l'ordre des ex aequo. Utilise des clés négatives pour inverser un critère numérique.",
   "O(n log n)", "O(n)",
   ["Trier des types incomparables.", "Oublier le départage.", "Trier à chaque itération d'une boucle."],
   ["Liste vide", "Ex aequo", "Clés mixtes"]),
_p("p_greedy", "Greedy", "python", "Algorithms", 3,
   ["Choisir le meilleur localement", "Intervalles, sauts, retries", "Pas de retour arrière"],
   "Un algorithme glouton fait le choix optimal local à chaque étape et ne revient jamais. Il n'est correct que si le problème a la propriété du choix glouton.",
   """reach = 0
for i, jump in enumerate(nums):
    if i > reach: return False
    reach = max(reach, i + jump)
return True""",
   "Prouve l'échange : un choix local ne peut pas rendre la solution globale pire. Sinon, il faut de la DP ou du backtracking.",
   "O(n) ou O(n log n) selon le tri", "O(1)",
   ["Appliquer un glouton à un problème qui exige de revenir en arrière.", "Trier puis oublier les cas limites.", "Confondre optimal local et global."],
   ["Aucun choix possible", "Ex aequo", "Valeurs négatives"]),
_p("p_backtracking", "Backtracking", "python", "Algorithms", 4,
   ["Explorer toutes les combinaisons", "Prendre / ne pas prendre", "Élaguer"],
   "On construit une solution récursivement, on l'ajoute quand elle est complète, puis on annule le dernier choix pour explorer une autre branche.",
   """def go(i, cur):
    if i == len(items):
        out.append(cur[:]); return
    cur.append(items[i]); go(i + 1, cur); cur.pop()
    go(i + 1, cur)""",
   "Le pop après l'appel récursif est le cœur du backtracking. Trie et élague quand une branche ne peut plus aboutir.",
   "O(2^n) ou O(n!)", "O(n) récursion",
   ["Oublier d'annuler le choix.", "Ajouter une référence au lieu d'une copie.", "Explorer des branches impossibles."],
   ["Ensemble vide", "Doublons", "Capacité nulle"]),
_p("p_dynamic_programming", "Dynamic Programming", "python", "Algorithms", 4,
   ["Sous-problèmes qui se répètent", "Minimum/maximum, comptage", "dp[i] / dp[i][j]"],
   "On définit un état, une transition et une base. Chaque sous-problème est résolu une fois et mémorisé.",
   """dp = [0] + [float("inf")] * target
for x in range(1, target + 1):
    for coin in coins:
        if coin <= x:
            dp[x] = min(dp[x], dp[x - coin] + 1)""",
   "Écris d'abord la récurrence naïve, puis ajoute la mémoïsation. Vérifie l'ordre de parcours pour que les dépendances soient calculées.",
   "O(états × transitions)", "O(états)",
   ["Mauvaise base.", "Parcourir dans le mauvais ordre.", "Confondre DP et glouton."],
   ["Cible 0", "Impossible", "Valeurs négatives"]),
_p("p_intervals", "Intervals", "python", "Arrays", 3,
   ["Fusionner des plages", "Chevauchements", "Salles de réunion"],
   "On trie les intervalles par début, puis on les parcourt en fusionnant si le début courant est <= à la fin du dernier intervalle fusionné.",
   """out = []
for s, e in sorted(intervals):
    if out and s <= out[-1][1]:
        out[-1][1] = max(out[-1][1], e)
    else:
        out.append([s, e])""",
   "Le tri par début rend le problème linéaire après tri. Pour des intervalles ouverts, remplace <= par <.",
   "O(n log n)", "O(n)",
   ["Oublier de trier.", "Utiliser max au lieu de remplacer la fin.", "Confondre chevauchement et inclusion."],
   ["Intervalle unique", "Intervalles imbriqués", "Intervalles adjacents"]),
_p("p_linked_list", "Linked List", "python", "Data Structures", 2,
   ["Nœuds avec next", "Inverser, fusionner", "Pointeurs prev/cur/next"],
   "On manipule les liens next sans accéder par indice. Une sentinelle (dummy) simplifie les insertions en tête.",
   """prev, cur = None, head
while cur:
    nxt = cur.next
    cur.next = prev
    prev, cur = cur, nxt
return prev""",
   "Sauvegarde next avant de modifier le lien. Pour fusionner, une sentinelle évite les cas particuliers de tête.",
   "O(n)", "O(1)",
   ["Perdre le reste de la liste.", "Oublier de mettre à jour tail.", "Boucle sur un cycle."],
   ["Liste vide", "Un seul nœud", "Cycle"]),
_p("p_trie", "Trie", "python", "Data Structures", 4,
   ["Préfixes", "Autocomplétion", "Dictionnaire de dictionnaires"],
   "Chaque nœud représente un préfixe et contient des enfants indexés par caractère. Une recherche de préfixe descend l'arbre caractère par caractère.",
   """root = {}
for word in words:
    node = root
    for ch in word:
        node = node.setdefault(ch, {})
    node["#"] = True""",
   "Un marqueur de fin (#) distingue un mot d'un simple préfixe. Stocker les meilleurs résultats à chaque nœud accélère l'autocomplétion.",
   "O(longueur du mot) par opération", "O(total des caractères)",
   ["Oublier le marqueur de fin.", "Confondre préfixe et mot.", "Trop de nœuds pour de gros alphabets."],
   ["Mot vide", "Préfixe absent", "Doublons"]),
_p("p_union_find", "Union-Find", "python", "Graphs", 4,
   ["Groupes qui fusionnent", "Composantes connexes", "Détection de cycle"],
   "Chaque élément pointe vers un parent. find remonte à la racine avec compression de chemin ; union relie deux racines.",
   """parent = list(range(n))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb""",
   "La compression de chemin rend find presque constant. Union par rang/size garde l'arbre plat.",
   "O(α(n)) amorti", "O(n)",
   ["Oublier la compression.", "Comparer les éléments au lieu des racines.", "Compter les unions avant de fusionner."],
   ["Aucun lien", "Cycle", "Éléments isolés"]),
_p("p_matrix", "Matrix", "python", "Arrays", 2,
   ["Grille 2D", "Voisins, spirale, transposition", "Bornes lignes/colonnes"],
   "On parcourt une grille avec des indices (r, c) et des directions. Les bornes et les cellules visitées sont les deux pièges principaux.",
   """for r in range(rows):
    for c in range(cols):
        for dr, dc in dirs:
            rr, cc = r + dr, c + dc
            if 0 <= rr < rows and 0 <= cc < cols:
                ...""",
   "Écris les directions dans une liste pour éviter les répétitions. Pour une spirale, change de direction quand la prochaine cellule est hors bornes ou déjà remplie.",
   "O(rows × cols)", "O(rows × cols)",
   ["Dépassement de bornes.", "Lignes de longueurs différentes.", "Cellule visitée deux fois."],
   ["Grille vide", "Une seule ligne", "Grille non rectangulaire"]),
_p("p_simulation", "Simulation", "python", "Algorithms", 3,
   ["Suivre des événements dans le temps", "État mutable", "Règles métier nombreuses"],
   "On modélise l'état et on applique les événements dans l'ordre. Les structures (dict, deque, heap) sont choisies selon l'opération dominante.",
   """state = {}
for event in events:
    kind, key, value = parse(event)
    if kind == "set": state[key] = value
    elif kind == "get": out.append(state.get(key))""",
   "Écris d'abord les règles et l'ordre exact de traitement. Les égalités et les événements simultanés sont la source principale de bugs.",
   "O(n) à O(n log n) selon les structures", "O(état)",
   ["Mauvais ordre des événements simultanés.", "État partagé entre requêtes.", "Oublier une règle de priorité."],
   ["Aucun événement", "Événements simultanés", "Annulation"]),
_p("p_topological_sort", "Topological Sort", "python", "Graphs", 4,
   ["Dépendances entre tâches", "Ordre valide", "Détection de cycle"],
   "Kahn : on calcule le degré entrant, on met les nœuds à 0 dans une file, puis on retire leurs arêtes. Si l'ordre final a moins de nœuds, il y a un cycle.",
   """left = {u: len(deps[u]) for u in deps}
ready = [u for u in left if left[u] == 0]
while ready:
    u = ready.pop()
    order.append(u)
    for v in users[u]:
        left[v] -= 1
        if left[v] == 0: ready.append(v)""",
   "Un heap dans ready donne l'ordre lexicographique. La taille finale détecte le cycle.",
   "O(V + E)", "O(V + E)",
   ["Oublier la détection de cycle.", "Ne pas dédupliquer les arêtes.", "Mauvais sens de la dépendance."],
   ["Graphe vide", "Cycle", "Dépendance manquante"]),
_p("p_string_scan", "String Scan", "python", "Strings", 1,
   ["Parcourir des caractères", "Groupes consécutifs", "Motif simple"],
   "On avance deux indices : i marque le début d'un groupe, j avance tant que le caractère est identique. On traite ensuite le groupe.",
   """i = 0
while i < len(s):
    j = i
    while j < len(s) and s[j] == s[i]: j += 1
    process(s[i], j - i)
    i = j""",
   "Le double pointeur sur une chaîne donne O(n) : chaque caractère est lu une fois. Attention aux chaînes vides.",
   "O(n)", "O(1) ou O(n) pour la sortie",
   ["Index hors bornes.", "Oublier le dernier groupe.", "Comparer des caractères Unicode complexes."],
   ["Chaîne vide", "Un seul caractère", "Groupes de taille 1"]),
_p("p_array_scan", "Array Scan", "python", "Arrays", 1,
   ["Parcours linéaire", "Comparer des voisins", "Calculer une tendance"],
   "On parcourt le tableau une fois en gardant un petit état (précédent, meilleur, compteur). C'est souvent la solution la plus simple et la plus rapide.",
   """for i in range(1, len(nums)):
    if nums[i] > nums[i - 1]:
        ...""",
   "N'utilise pas de structure lourde quand un compteur suffit. Vérifie les cas de tableau vide ou d'un seul élément.",
   "O(n)", "O(1)",
   ["Indice i-1 au début.", "Oublier le dernier élément.", "Comparaisons strictes vs non strictes."],
   ["Tableau vide", "Un élément", "Ex aequo"]),
_p("p_parsing", "Parsing", "python", "Data Engineering", 2,
   ["JSON / NDJSON / CSV", "Valider et normaliser", "Erreurs par ligne"],
   "On lit une entrée non fiable ligne par ligne, on isole les erreurs, on normalise les champs et on renvoie une structure propre. Le parsing ne doit jamais planter sur une ligne invalide.",
   """records, errors = [], []
for line_no, line in enumerate(text.splitlines(), 1):
    try:
        obj = json.loads(line)
    except ValueError:
        errors.append({"line": line_no, "reason": "invalid_json"})
        continue
    records.append(normalize(obj))""",
   "Sépare les erreurs des enregistrements valides. Une ligne invalide ne doit pas faire perdre tout le lot.",
   "O(n)", "O(n)",
   ["Laisser une exception interrompre tout le fichier.", "Confondre null et absent.", "Oublier le numéro de ligne."],
   ["Fichier vide", "Ligne vide", "Champ manquant"]),
_p("p_design", "Design (Data Structure)", "python", "Design", 3,
   ["Plusieurs opérations sur un état", "Cache, store, rate limiter", "Complexité par opération"],
   "On choisit les structures pour que chaque opération soit efficace. Un dict pour l'accès, une deque pour l'ordre, un heap pour la priorité, un journal pour l'annulation.",
   """class Store:
    def __init__(self):
        self.data = {}
        self.history = []
    def set(self, k, v):
        self.history.append((k, self.data.get(k)))
        self.data[k] = v""",
   "Écris le contrat de chaque opération et sa complexité cible. Les transactions et annulations demandent un journal ou des copies.",
   "O(1) à O(log n) par opération", "O(état)",
   ["État partagé entre transactions.", "Copie superficielle au lieu de profonde.", "Complexité cachée dans une boucle."],
   ["Opération sur clé absente", "Annulation vide", "Capacité nulle"]),
_p("p_queue", "Queue", "python", "Data Structures", 1,
   ["Premier entré, premier sorti", "File d'attente", "BFS"],
   "Une deque ajoute à droite et retire à gauche en O(1). Une liste avec pop(0) est O(n).",
   """from collections import deque
q = deque()
q.append(x)
y = q.popleft()""",
   "La file préserve l'ordre d'arrivée. C'est la structure du BFS et des simulations d'attente.",
   "O(1) par opération", "O(n)",
   ["pop(0) sur une liste.", "Oublier de vider la file.", "Confondre file et pile."],
   ["File vide", "Annulation", "Priorité"]),
_p("p_math", "Math", "python", "Math", 1,
   ["Division entière", "Arrondi", "Modulo"],
   "Les calculs entiers évitent les erreurs de flottants. En Python, // arrondit vers le bas ; pour un arrondi métier, calcule en centimes ou utilise divmod.",
   """q, r = divmod(total, n)
rounded_up = (x + d - 1) // d""",
   "Travaille en unités entières (centimes) quand la précision compte. Attention aux négatifs avec //.",
   "O(1)", "O(1)",
   ["Division entière involontaire.", "Arrondi bancaire.", "Débordement dans un autre langage."],
   ["Zéro", "Négatifs", "Très grands nombres"]),

# ---------------------------------------------------------------------------
# Autres approches (révélées après la soumission, jamais pendant l'examen)
# ---------------------------------------------------------------------------

_ALTERNATIVES = {
    "sql_joins": ["LEFT JOIN + filtre sur la table de droite transformé en NOT EXISTS pour ne garder que les absents.", "Sous-requête scalaire quand une seule valeur est attendue par ligne."],
    "sql_self_join": ["Window function LAG/LEAD quand on compare des lignes voisines.", "Sous-requête corrélée sur la même table."],
    "sql_anti_join": ["LEFT JOIN ... WHERE right.key IS NULL.", "NOT IN (en vérifiant l'absence de NULL).", "EXCEPT quand les colonnes comparées sont identiques."],
    "sql_aggregation": ["Sous-requête agrégée jointe à la table de détail.", "Agrégat en window function si les lignes doivent être conservées."],
    "sql_conditional_aggregation": ["COUNT(*) FILTER (WHERE ...) au lieu de SUM(CASE ...).", "Plusieurs sous-requêtes agrégées jointes."],
    "sql_pivot": ["Extension tablefunc / crosstab.", "MAX(CASE WHEN ...) pour construire les colonnes."],
    "sql_window_functions": ["Sous-requête corrélée ou auto-jointure.", "CTE avec agrégat puis jointure."],
    "sql_window_rank": ["DISTINCT ON (PostgreSQL) pour le premier par groupe.", "Sous-requête avec COUNT(DISTINCT ...) pour un rang sans window."],
    "sql_window_offset": ["Auto-jointure sur la ligne précédente via un id ou une date.", "Sous-requête corrélée MAX(...) < date courante."],
    "sql_running_total": ["Auto-jointure sur toutes les lignes précédentes (O(n²)).", "CTE récursive pour un cumul explicite."],
    "sql_gaps_islands": ["ROW_NUMBER() - ROW_NUMBER() pour former les groupes.", "LAG + SUM(CASE WHEN écart > 1 THEN 1 ELSE 0 END) OVER (...)."],
    "sql_calendar_series": ["generate_series + LEFT JOIN.", "Table de dates matérialisée puis jointure."],
    "sql_recursive_cte": ["generate_series quand la récursion est régulière.", "Table de nombres ou calendrier précalculé."],
    "sql_cte": ["Sous-requête dérivée dans le FROM.", "Vue temporaire quand la requête est réutilisée."],
    "sql_subquery": ["JOIN ou EXISTS selon que l'on veut des colonnes ou un simple filtre.", "CTE pour nommer et réutiliser le calcul."],
    "sql_dedup": ["DISTINCT ON (clé) ORDER BY ...", "ROW_NUMBER() OVER (PARTITION BY clé ORDER BY ...) = 1."],
    "sql_cohort_analysis": ["Agrégation conditionnelle par mois.", "Pivot avec FILTER."],
    "sql_funnel": ["Agrégation conditionnelle avec MIN(date) par étape.", "Auto-jointures successives sur les événements."],
    "sql_interval_join": ["Jointure par inégalités de dates.", "LATERAL ou sous-requête corrélée."],
    "sql_set_ops": ["UNION ALL + dédoublonnage explicite.", "Jointure FULL quand il faut identifier l'origine des lignes."],
    "sql_case_when": ["CASE simple quand la comparaison porte sur une seule expression.", "FILTER (WHERE ...) pour des agrégats conditionnels."],
    "sql_null_handling": ["COALESCE / NULLIF.", "CASE WHEN col IS NULL pour un libellé métier."],
    "sql_date_functions": ["date_trunc + interval.", "EXTRACT et arithmétique de dates."],
    "sql_percentile": ["percentile_cont / percentile_disc.", "NTILE(100) puis agrégation."],
    "spark_file_reading": ["spark.read.csv/json avec inferSchema si les données sont propres.", "Spark SQL CREATE TABLE ... USING CSV/JSON."],
    "spark_schema": ["StructType explicite avec spark.read.schema.", "Inférence puis cast contrôlé colonne par colonne."],
    "spark_dataframe_transformations": ["selectExpr / expr SQL.", "Spark SQL équivalent."],
    "spark_filtering": ["filter / where avec une expression SQL.", "when + otherwise pour conserver les lignes."],
    "spark_data_cleaning": ["selectExpr / expr SQL.", "Spark SQL équivalent."],
    "spark_cleaning_try_cast": ["cast simple si les données sont garanties propres.", "regexp_replace + cast après validation."],
    "spark_null_handling": ["fillna / dropna.", "when(col.isNull(), value).otherwise(col)."],
    "spark_type_casting": ["try_cast via expr pour les données sales.", "cast après nettoyage des chaînes."],
    "spark_groupby": ["groupBy + agg.", "Spark SQL GROUP BY."],
    "spark_aggregations": ["groupBy + agg avec alias.", "Window function si le détail doit être conservé."],
    "spark_conditional_aggregation": ["sum(when(...)) / count(when(...)).", "Spark SQL COUNT(*) FILTER (WHERE ...)."],
    "spark_joins": ["broadcast si une table est petite.", "left_semi / left_anti selon le besoin."],
    "spark_self_join": ["Window function LAG/LEAD pour comparer des lignes voisines.", "Deux alias de la même DataFrame."],
    "spark_broadcast_join": ["broadcast() hint.", "join classique si la table n'est pas petite."],
    "spark_joins_anti": ["left_anti join.", "left join + filter(col(right).isNull())."],
    "spark_left_semi_join": ["join(...).distinct() puis inner join.", "WHERE EXISTS en Spark SQL."],
    "spark_dedup": ["dropDuplicates sur les colonnes clés.", "row_number() OVER (PARTITION BY ... ORDER BY ...) = 1."],
    "spark_window_functions": ["groupBy + join pour les agrégats de groupe.", "Spark SQL window."],
    "spark_window_dedup_lag": ["dropDuplicates si l'ordre n'importe pas.", "row_number puis lag dans deux étapes."],
    "spark_window_rank": ["sortWithinPartitions + row_number.", "dense_rank selon la sémantique des ex æquo."],
    "spark_window_offset": ["lag/lead avec Window.", "auto-jointure sur la ligne précédente."],
    "spark_explode": ["explode_outer pour garder les tableaux vides ou null.", "posexplode pour conserver l'index."],
    "spark_pivot": ["groupBy + pivot.", "Agrégation conditionnelle avec when."],
    "spark_union": ["unionByName(allowMissingColumns=True).", "unionByName + select pour aligner les colonnes."],
    "spark_sorting": ["orderBy avec plusieurs clés.", "sortWithinPartitions si le tri est local."],
    "spark_date_functions": ["to_date / date_format.", "expr SQL avec INTERVAL."],
    "spark_string_functions": ["regexp_replace / regexp_extract.", "expr SQL équivalent."],
    "spark_array_functions": ["collect_list/set + array_sort.", "explode puis agrégation."],
    "spark_partitioning": ["repartition / coalesce.", "partitionBy à l'écriture."],
    "spark_performance_optimization": ["broadcast join si une table est petite.", "cache/persist si la DataFrame est réutilisée."],
    "spark_calendar_grid": ["sequence + explode.", "Table de dates générée puis jointure."],
    "p_hash_map": ["Trier puis deux pointeurs si l'ordre suffit.", "Tableau de comptage si l'alphabet est borné."],
    "p_two_sum": ["Hash map en un passage.", "Deux pointeurs après tri."],
    "p_two_pointers": ["Hash map pour retrouver le complément.", "Recherche binaire après tri."],
    "p_sliding_window": ["Préfix sums + recherche binaire.", "Hash map des préfixes pour les sous-tableaux à somme cible."],
    "p_prefix_sum": ["Fenêtre glissante si les valeurs sont positives.", "Arbre de Fenwick pour les mises à jour."],
    "p_binary_search": ["Recherche linéaire si n est petit.", "bisect de la bibliothèque standard."],
    "p_bfs": ["DFS si seul l'accessibilité compte.", "Union-Find pour les composantes connexes."],
    "p_dfs": ["BFS pour le plus court chemin.", "Union-Find pour les composantes."],
    "p_tree_traversal": ["Traversée itérative avec pile.", "Morris traversal pour O(1) d'espace."],
    "p_stack": ["Récursion.", "Deque si les deux extrémités sont utilisées."],
    "p_monotonic_stack": ["Balayage O(n²) pour les petites entrées.", "Segment tree / sparse table pour les requêtes de plage."],
    "p_heap": ["Tri puis parcours si tout doit être ordonné.", "Quickselect pour le k-ième."],
    "p_sorting": ["sorted() avec key.", "Tri par comptage si les valeurs sont bornées."],
    "p_greedy": ["Programmation dynamique si le choix local ne suffit pas.", "Tri préalable puis parcours."],
    "p_backtracking": ["Programmation dynamique / mémoïsation.", "Génération itérative par bits."],
    "p_dynamic_programming": ["Mémoïsation top-down.", "Optimisation d'espace en 1D."],
    "p_intervals": ["Sweep line avec événements triés.", "Diff array si les bornes sont petites."],
    "p_linked_list": ["Deque ou liste Python si le type importe peu.", "Deux pointeurs pour le milieu et le retournement."],
    "p_trie": ["Hash map de préfixes.", "sorted + bisect sur les mots."],
    "p_union_find": ["BFS/DFS pour les composantes.", "Étiquetage itératif."],
    "p_matrix": ["Aplatir en 1D.", "Coordonnées (ligne, colonne) avec directions."],
    "p_simulation": ["File ou priority queue selon l'ordre des événements.", "Événements triés puis balayage."],
    "p_topological_sort": ["DFS post-ordre.", "Kahn avec file ou heap."],
    "p_string_scan": ["Regex.", "Découpage avec split."],
    "p_array_scan": ["Compréhension de liste.", "reduce / accumulate."],
    "p_parsing": ["Regex si la grammaire est régulière.", "Machine à états explicite."],
    "p_design": ["Dict + compteurs.", "Classes avec méthodes dédiées."],
    "p_queue": ["collections.deque.", "Deux piles."],
    "p_math": ["Simulation pas à pas.", "Formule fermée."],
}

_DEFAULT_ALTERNATIVES = {
    "sql": ["CTE pour clarifier une sous-requête.", "Window function ou agrégation équivalente selon la sémantique."],
    "pyspark": ["Spark SQL équivalent.", "DataFrame API avec les mêmes transformations."],
    "python": ["Version naïve en O(n²) acceptable sur petites entrées.", "Structure de données alternative selon les contraintes."],
}

for _pid, _fiche in PATTERNS.items():
    _fiche["alternatives"] = list(_ALTERNATIVES.get(_pid) or _DEFAULT_ALTERNATIVES[_fiche["lang"]])

# ---------------------------------------------------------------------------
# Rattachement exercice -> pattern
#
# Chaque entrée est (pattern principal, [patterns secondaires]). Le principal
# décrit la compétence dominante de la solution de référence ; les secondaires
# ne sont déclarés que lorsque la solution les utilise réellement.
# ---------------------------------------------------------------------------

TASK_PATTERNS = {
    # ------------------------------- SQL ----------------------------------
    "bs01": ("sql_joins", ["sql_case_when", "sql_null_handling"]),
    "bs02": ("sql_joins", ["sql_aggregation", "sql_null_handling"]),
    "bs03": ("sql_aggregation", ["sql_joins", "sql_date_functions"]),
    "bs04": ("sql_pivot", ["sql_conditional_aggregation", "sql_null_handling"]),
    "bs05": ("sql_case_when", ["sql_joins", "sql_null_handling"]),
    "bs06": ("sql_gaps_islands", ["sql_window_rank", "sql_date_functions"]),
    "bs07": ("sql_conditional_aggregation", ["sql_null_handling"]),
    "bs08": ("sql_anti_join", ["sql_date_functions", "sql_joins"]),
    "bs09": ("sql_joins", ["sql_conditional_aggregation", "sql_null_handling"]),
    "bs10": ("sql_gaps_islands", ["sql_window_functions"]),
    "e00t2": ("sql_cohort_analysis", ["sql_window_offset"]),
    "e01t3": ("sql_window_offset", ["sql_null_handling"]),
    "e02t3": ("sql_gaps_islands", ["sql_window_rank"]),
    "e03t3": ("sql_window_rank", ["sql_joins", "sql_null_handling"]),
    "e04t3": ("sql_cohort_analysis", ["sql_conditional_aggregation", "sql_date_functions"]),
    "e05t3": ("sql_running_total", ["sql_window_rank"]),
    "e06t3": ("sql_percentile", ["sql_conditional_aggregation", "sql_aggregation"]),
    "e07t3": ("sql_interval_join", ["sql_case_when", "sql_joins"]),
    "e08t3": ("sql_self_join", ["sql_aggregation", "sql_dedup"]),
    "e09t3": ("sql_window_rank", ["sql_conditional_aggregation", "sql_aggregation"]),
    "e10t3": ("sql_joins", ["sql_aggregation", "sql_null_handling"]),
    "e11t3": ("sql_gaps_islands", ["sql_window_rank"]),
    "e12t3": ("sql_running_total", ["sql_calendar_series", "sql_window_offset"]),
    "e13t3": ("sql_anti_join", ["sql_aggregation", "sql_date_functions"]),
    "e14t3": ("sql_calendar_series", ["sql_joins", "sql_aggregation"]),
    "e15t3": ("sql_cohort_analysis", ["sql_conditional_aggregation", "sql_date_functions"]),
    "e16t3": ("sql_window_offset", ["sql_percentile"]),
    "e17t3": ("sql_running_total", ["sql_gaps_islands"]),
    "e18t3": ("sql_calendar_series", ["sql_window_offset", "sql_running_total"]),
    "h04t3": ("sql_running_total", ["sql_gaps_islands"]),
    "h05t3": ("sql_running_total", ["sql_window_offset"]),
    "h06t3": ("sql_calendar_series", ["sql_percentile", "sql_window_offset"]),
    "h07t3": ("sql_window_offset", ["sql_running_total"]),
    "h08t3": ("sql_window_offset", ["sql_dedup"]),
    "h09t3": ("sql_gaps_islands", ["sql_window_offset", "sql_aggregation"]),
    "h10t3": ("sql_calendar_series", ["sql_running_total", "sql_window_offset"]),
    "h11t3": ("sql_interval_join", ["sql_dedup", "sql_joins"]),
    "h12t3": ("sql_self_join", ["sql_window_rank", "sql_aggregation"]),
    "h13t3": ("sql_conditional_aggregation", ["sql_aggregation", "sql_null_handling"]),
    "h14t3": ("sql_window_rank", ["sql_joins", "sql_dedup"]),
    "h15t3": ("sql_cohort_analysis", ["sql_pivot", "sql_conditional_aggregation"]),
    "h16t3": ("sql_gaps_islands", ["sql_calendar_series", "sql_window_functions"]),
    "h17t3": ("sql_running_total", ["sql_set_ops"]),
    "h18t3": ("sql_calendar_series", ["sql_window_offset", "sql_window_functions"]),
    "h19t3": ("sql_funnel", ["sql_window_offset", "sql_joins"]),
    "h20t3": ("sql_percentile", ["sql_window_offset", "sql_aggregation"]),
    "h21t3": ("sql_recursive_cte", ["sql_aggregation"]),
    "h22t3": ("sql_window_rank", ["sql_window_offset", "sql_case_when"]),
    "p1m6": ("sql_conditional_aggregation", ["sql_aggregation", "sql_null_handling"]),
    "p1x6": ("sql_window_functions", ["sql_joins", "sql_null_handling"]),

    # ----------------------------- PySpark --------------------------------
    "e00t1": ("spark_conditional_aggregation", ["spark_groupby", "spark_date_functions", "spark_null_handling"]),
    "e01t1": ("spark_file_reading", ["spark_dedup", "spark_cleaning_try_cast", "spark_window_functions"]),
    "e01t2": ("spark_joins", ["spark_conditional_aggregation", "spark_null_handling"]),
    "e02t1": ("spark_union", ["spark_file_reading", "spark_cleaning_try_cast", "spark_joins"]),
    "e02t2": ("spark_array_functions", ["spark_explode"]),
    "e03t1": ("spark_window_dedup_lag", ["spark_schema", "spark_conditional_aggregation"]),
    "e03t2": ("spark_window_offset", ["spark_window_functions", "spark_groupby"]),
    "e04t1": ("spark_data_cleaning", ["spark_pivot", "spark_string_functions"]),
    "e04t2": ("spark_window_rank", ["spark_aggregations"]),
    "e05t1": ("spark_data_cleaning", ["spark_file_reading", "spark_type_casting", "spark_string_functions"]),
    "e05t2": ("spark_joins", ["spark_string_functions", "spark_null_handling"]),
    "e06t1": ("spark_string_functions", ["spark_file_reading", "spark_date_functions", "spark_aggregations"]),
    "e06t2": ("spark_aggregations", ["spark_joins", "spark_conditional_aggregation"]),
    "e07t1": ("spark_data_cleaning", ["spark_file_reading", "spark_string_functions"]),
    "e07t2": ("spark_window_offset", ["spark_window_functions", "spark_dedup"]),
    "e08t1": ("spark_explode", ["spark_schema", "spark_null_handling"]),
    "e08t2": ("spark_window_offset", ["spark_window_functions"]),
    "e09t1": ("spark_data_cleaning", ["spark_string_functions", "spark_date_functions", "spark_conditional_aggregation"]),
    "e09t2": ("spark_self_join", ["spark_joins"]),
    "e10t1": ("spark_joins", ["spark_window_dedup_lag", "spark_dedup", "spark_aggregations"]),
    "e10t2": ("spark_explode", ["spark_schema", "spark_aggregations"]),
    "e11t1": ("spark_window_dedup_lag", ["spark_window_offset", "spark_conditional_aggregation"]),
    "e11t2": ("spark_conditional_aggregation", ["spark_aggregations"]),
    "e12t1": ("spark_window_functions", []),
    "e12t2": ("spark_data_cleaning", ["spark_groupby", "spark_null_handling"]),
    "e13t1": ("spark_union", ["spark_window_dedup_lag", "spark_data_cleaning"]),
    "e13t2": ("spark_window_rank", ["spark_aggregations"]),
    "e14t1": ("spark_type_casting", ["spark_data_cleaning", "spark_cleaning_try_cast"]),
    "e14t2": ("spark_array_functions", ["spark_aggregations"]),
    "e15t1": ("spark_broadcast_join", ["spark_data_cleaning", "spark_aggregations"]),
    "e15t2": ("spark_joins", ["spark_null_handling", "spark_dataframe_transformations"]),
    "e16t1": ("spark_partitioning", ["spark_cleaning_try_cast", "spark_file_reading", "spark_union"]),
    "e16t2": ("spark_window_functions", ["spark_window_rank"]),
    "e17t1": ("spark_file_reading", ["spark_schema", "spark_explode", "spark_aggregations"]),
    "e17t2": ("spark_window_offset", ["spark_window_functions"]),
    "e18t1": ("spark_file_reading", ["spark_cleaning_try_cast", "spark_dedup", "spark_data_cleaning"]),
    "e18t2": ("spark_window_functions", ["spark_window_dedup_lag"]),
    "f10t1": ("spark_dataframe_transformations", ["spark_aggregations", "spark_dedup"]),
    "f10t2": ("spark_date_functions", ["spark_aggregations"]),
    "f11t1": ("spark_file_reading", ["spark_cleaning_try_cast", "spark_window_dedup_lag", "spark_conditional_aggregation"]),
    "f11t2": ("spark_window_functions", ["spark_joins", "spark_window_rank"]),
    "f12t1": ("spark_data_cleaning", ["spark_file_reading", "spark_aggregations"]),
    "f12t2": ("spark_self_join", ["spark_window_rank", "spark_aggregations"]),
    "f13t1": ("spark_union", ["spark_data_cleaning", "spark_aggregations"]),
    "f13t2": ("spark_joins_anti", ["spark_window_dedup_lag", "spark_aggregations", "spark_dedup"]),
    "f14t1": ("spark_data_cleaning", ["spark_dedup", "spark_union"]),
    "f14t2": ("spark_calendar_grid", ["spark_window_offset", "spark_window_dedup_lag", "spark_conditional_aggregation"]),
    "f15t1": ("spark_string_functions", ["spark_data_cleaning", "spark_file_reading"]),
    "f15t2": ("spark_window_offset", ["spark_window_functions", "spark_date_functions"]),
    "f16t1": ("spark_partitioning", ["spark_file_reading", "spark_dedup", "spark_aggregations"]),
    "f16t2": ("spark_window_functions", ["spark_calendar_grid", "spark_window_rank"]),
    "f17t1": ("spark_window_offset", ["spark_window_dedup_lag", "spark_file_reading", "spark_aggregations"]),
    "f17t2": ("spark_window_functions", ["spark_union", "spark_window_rank"]),
    "f18t1": ("spark_file_reading", ["spark_data_cleaning", "spark_conditional_aggregation"]),
    "f18t2": ("spark_calendar_grid", ["spark_joins_anti", "spark_date_functions", "spark_aggregations"]),
    "g05": ("spark_union", ["spark_aggregations", "spark_conditional_aggregation"]),
    "g06": ("spark_joins", ["spark_conditional_aggregation", "spark_union"]),
    "g07": ("spark_dataframe_transformations", ["spark_aggregations", "spark_null_handling", "spark_union"]),
    "h19t1": ("spark_file_reading", ["spark_data_cleaning", "spark_dedup"]),
    "h19t2": ("spark_schema", ["spark_explode", "spark_dedup"]),
    "h20t1": ("spark_data_cleaning", ["spark_file_reading", "spark_string_functions", "spark_aggregations"]),
    "h20t2": ("spark_window_offset", ["spark_dedup", "spark_window_functions"]),
    "h21t1": ("spark_dedup", ["spark_dataframe_transformations"]),
    "h21t2": ("spark_joins", ["spark_window_rank", "spark_window_functions"]),
    "h22t1": ("spark_string_functions", ["spark_date_functions", "spark_data_cleaning"]),
    "h22t2": ("spark_pivot", ["spark_calendar_grid", "spark_data_cleaning"]),
    "k02": ("spark_dataframe_transformations", []),
    "k03": ("spark_filtering", []),
    "k04": ("spark_filtering", []),
    "k05": ("spark_dataframe_transformations", []),
    "k06": ("spark_dataframe_transformations", []),
    "k07": ("spark_dedup", []),
    "k08": ("spark_filtering", []),
    "k09": ("spark_dataframe_transformations", []),
    "k10": ("spark_dataframe_transformations", []),
    "k11": ("spark_filtering", []),
    "k12": ("spark_filtering", []),
    "k13": ("spark_filtering", []),
    "k14": ("spark_sorting", ["spark_dataframe_transformations"]),
    "k15": ("spark_sorting", ["spark_dataframe_transformations"]),
    "k16": ("spark_filtering", ["spark_string_functions"]),
    "k17": ("spark_filtering", ["spark_string_functions"]),
    "k18": ("spark_filtering", []),
    "k19": ("spark_null_handling", []),
    "k20": ("spark_dataframe_transformations", []),
    "k21": ("spark_groupby", []),
    "k22": ("spark_aggregations", []),
    "k23": ("spark_aggregations", []),
    "k24": ("spark_aggregations", []),
    "k25": ("spark_groupby", []),
    "k26": ("spark_aggregations", ["spark_filtering"]),
    "k27": ("spark_aggregations", []),
    "k28": ("spark_aggregations", []),
    "k29": ("spark_conditional_aggregation", []),
    "k31": ("spark_joins", []),
    "k32": ("spark_joins", ["spark_aggregations"]),
    "k33": ("spark_joins", []),
    "k34": ("spark_joins", []),
    "k35": ("spark_joins", ["spark_aggregations"]),
    "k36": ("spark_joins_anti", []),
    "k37": ("spark_joins_anti", []),
    "k39": ("spark_left_semi_join", ["spark_joins", "spark_dedup"]),
    "k40": ("spark_joins", []),
    "k41": ("spark_window_dedup_lag", []),
    "k42": ("spark_window_functions", []),
    "k43": ("spark_window_offset", []),
    "k44": ("spark_window_offset", []),
    "k45": ("spark_window_rank", []),
    "k46": ("spark_window_rank", ["spark_joins", "spark_aggregations"]),
    "k47": ("spark_window_functions", []),
    "k48": ("spark_window_functions", []),
    "k49": ("spark_window_dedup_lag", []),
    "k50": ("spark_window_offset", ["spark_date_functions"]),
    "k51": ("spark_date_functions", []),
    "k52": ("spark_date_functions", ["spark_aggregations"]),
    "k53": ("spark_date_functions", ["spark_groupby"]),
    "k54": ("spark_aggregations", ["spark_date_functions"]),
    "k55": ("spark_aggregations", ["spark_date_functions"]),
    "k56": ("spark_filtering", ["spark_date_functions"]),
    "k57": ("spark_date_functions", []),
    "k58": ("spark_groupby", []),
    "k59": ("spark_aggregations", ["spark_filtering"]),
    "k60": ("spark_window_functions", ["spark_date_functions"]),
    "k61": ("spark_string_functions", []),
    "k62": ("spark_filtering", ["spark_string_functions"]),
    "k63": ("spark_filtering", []),
    "k64": ("spark_dedup", ["spark_joins"]),
    "k65": ("spark_window_dedup_lag", []),
    "k67": ("spark_joins", ["spark_aggregations", "spark_null_handling"]),
    "k68": ("spark_filtering", ["spark_aggregations"]),
    "k69": ("spark_schema", []),
    "k71": ("spark_union", ["spark_dedup"]),
    "k77": ("spark_conditional_aggregation", []),
    "k78": ("spark_dataframe_transformations", []),
    "k79": ("spark_conditional_aggregation", ["spark_aggregations"]),
    "p1m1": ("spark_dataframe_transformations", ["spark_null_handling"]),
    "p1m2": ("spark_data_cleaning", []),
    "p1m3": ("spark_aggregations", ["spark_groupby"]),
    "p1m4": ("spark_window_dedup_lag", []),
    "p1m5": ("spark_file_reading", ["spark_aggregations"]),
    "p1m7": ("spark_explode", []),
    "p1x1": ("spark_dataframe_transformations", ["spark_null_handling"]),
    "p1x2": ("spark_cleaning_try_cast", ["spark_data_cleaning"]),
    "p1x3": ("spark_conditional_aggregation", ["spark_aggregations"]),
    "p1x4": ("spark_window_dedup_lag", ["spark_window_offset"]),
    "p1x5": ("spark_file_reading", ["spark_data_cleaning", "spark_aggregations"]),
    "p1x7": ("spark_array_functions", ["spark_explode"]),
    "p2x1": ("spark_file_reading", ["spark_data_cleaning"]),
    "p2x2": ("spark_union", ["spark_schema", "spark_cleaning_try_cast"]),
    "p2x3": ("spark_window_dedup_lag", ["spark_file_reading"]),
    "p2x4": ("spark_explode", ["spark_schema", "spark_aggregations"]),
    "p2x5": ("spark_joins", ["spark_window_rank"]),
    "p2x6": ("spark_pivot", ["spark_date_functions"]),

    # ------------------------------ Python --------------------------------
    "bp01": ("p_stack", ["p_hash_map"]),
    "bp02": ("p_string_scan", []),
    "bp03": ("p_matrix", []),
    "bp04": ("p_matrix", ["p_string_scan"]),
    "bp05": ("p_matrix", []),
    "bp06": ("p_matrix", ["p_simulation"]),
    "bp07": ("p_sorting", ["p_hash_map"]),
    "bp08": ("p_hash_map", []),
    "bp09": ("p_parsing", ["p_array_scan", "p_string_scan"]),
    "bp10": ("p_sorting", ["p_matrix"]),
    "d01": ("p_hash_map", []),
    "d02": ("p_hash_map", ["p_two_sum"]),
    "d03": ("p_two_pointers", ["p_array_scan"]),
    "d04": ("p_two_pointers", ["p_string_scan"]),
    "d05": ("p_sliding_window", []),
    "d06": ("p_sliding_window", ["p_hash_map"]),
    "d07": ("p_monotonic_stack", ["p_stack", "p_array_scan"]),
    "d08": ("p_stack", []),
    "d09": ("p_binary_search", []),
    "d10": ("p_binary_search", ["p_greedy"]),
    "d11": ("p_intervals", ["p_sorting"]),
    "d12": ("p_heap", ["p_hash_map", "p_sorting"]),
    "d13": ("p_backtracking", ["p_array_scan", "p_dfs"]),
    "d14": ("p_backtracking", ["p_sorting", "p_array_scan"]),
    "d15": ("p_linked_list", ["p_two_pointers"]),
    "d16": ("p_linked_list", ["p_two_pointers"]),
    "d17": ("p_tree_traversal", ["p_dfs"]),
    "d18": ("p_tree_traversal", []),
    "d19": ("p_heap", []),
    "d20": ("p_heap", ["p_greedy"]),
    "d21": ("p_bfs", ["p_matrix"]),
    "d22": ("p_union_find", []),
    "d23": ("p_dynamic_programming", []),
    "d24": ("p_dynamic_programming", []),
    "d25": ("p_greedy", []),
    "d26": ("p_trie", ["p_hash_map", "p_design"]),
    "e01t4": ("p_hash_map", ["p_math"]),
    "e02t4": ("p_simulation", ["p_queue"]),
    "e03t4": ("p_heap", ["p_simulation"]),
    "e04t4": ("p_intervals", ["p_sorting"]),
    "e05t4": ("p_sliding_window", ["p_hash_map"]),
    "e06t4": ("p_design", ["p_hash_map"]),
    "e07t4": ("p_matrix", ["p_hash_map"]),
    "e08t4": ("p_topological_sort", ["p_heap"]),
    "e09t4": ("p_bfs", []),
    "e10t4": ("p_parsing", ["p_design"]),
    "e11t4": ("p_design", ["p_hash_map"]),
    "e12t4": ("p_parsing", []),
    "e13t4": ("p_design", ["p_hash_map"]),
    "e14t4": ("p_parsing", ["p_hash_map"]),
    "e15t4": ("p_parsing", []),
    "e16t4": ("p_heap", []),
    "e17t4": ("p_sliding_window", ["p_queue", "p_design"]),
    "e18t4": ("p_intervals", ["p_heap"]),
    "g01": ("p_string_scan", []),
    "g02": ("p_array_scan", []),
    "g03": ("p_hash_map", ["p_two_sum"]),
    "g04": ("p_matrix", ["p_hash_map"]),
    "h04t4": ("p_simulation", ["p_heap"]),
    "h05t4": ("p_sliding_window", ["p_hash_map", "p_simulation"]),
    "h06t4": ("p_design", ["p_hash_map"]),
    "h07t4": ("p_math", ["p_simulation", "p_hash_map"]),
    "h08t4": ("p_design", ["p_heap"]),
    "h09t4": ("p_simulation", ["p_hash_map"]),
    "h10t4": ("p_math", ["p_simulation"]),
    "h11t4": ("p_greedy", ["p_queue", "p_hash_map"]),
    "h12t4": ("p_binary_search", ["p_sorting"]),
    "h13t4": ("p_union_find", ["p_hash_map"]),
    "h14t4": ("p_greedy", ["p_hash_map", "p_sorting"]),
    "h15t4": ("p_design", []),
    "h16t4": ("p_simulation", ["p_array_scan"]),
    "h17t4": ("p_sliding_window", ["p_queue", "p_heap"]),
    "h18t4": ("p_topological_sort", ["p_simulation", "p_heap"]),
    "h19t4": ("p_simulation", ["p_design", "p_sorting"]),
    "h20t4": ("p_design", ["p_math"]),
    "h21t4": ("p_design", ["p_simulation"]),
    "h22t4": ("p_design", ["p_hash_map"]),
    "p1m8": ("p_heap", ["p_hash_map", "p_sorting"]),
    "p1x8": ("p_array_scan", ["p_hash_map"]),
}


REQUIRED_SECONDARIES = {
    "e12t3": "sql_calendar_series",
    "h19t3": "sql_window_offset",
    "e10t1": "spark_window_dedup_lag",
    "f13t2": "spark_window_dedup_lag",
    "f14t2": "spark_window_dedup_lag",
    "f17t1": "spark_window_dedup_lag",
    "f18t2": "spark_joins_anti",
    "e02t1": "spark_cleaning_try_cast",
    "e16t1": "spark_cleaning_try_cast",
    "e18t1": "spark_cleaning_try_cast",
    "f11t1": "spark_cleaning_try_cast",
}


def validate(task_ids=None):
    """Vérifie la cohérence du catalogue de patterns.

    Renvoie la liste des erreurs. Une liste vide signifie que le catalogue est
    complet et cohérent.
    """
    errors = []
    if task_ids is None:
        return errors
    task_ids = list(task_ids)
    seen = set()
    for tid in task_ids:
        if tid in seen:
            errors.append(f"identifiant dupliqué dans le catalogue : {tid}")
        seen.add(tid)
        if tid not in TASK_PATTERNS:
            errors.append(f"exercice sans pattern : {tid}")
    for tid in TASK_PATTERNS:
        if tid not in set(task_ids):
            errors.append(f"pattern pour un exercice inconnu : {tid}")
    for tid, (primary, secondary) in TASK_PATTERNS.items():
        if primary not in PATTERNS:
            errors.append(f"{tid} : pattern principal inconnu {primary}")
        for pid in secondary:
            if pid not in PATTERNS:
                errors.append(f"{tid} : pattern secondaire inconnu {pid}")
            if pid == primary:
                errors.append(f"{tid} : {pid} est à la fois principal et secondaire")
        if len(set(secondary)) != len(secondary):
            errors.append(f"{tid} : patterns secondaires dupliqués")
    for tid, pid in REQUIRED_SECONDARIES.items():
        if tid not in TASK_PATTERNS:
            errors.append(f"association obligatoire manquante : {tid}")
        elif pid not in TASK_PATTERNS[tid][1]:
            errors.append(f"{tid} : le pattern secondaire obligatoire {pid} est absent")
    for pid, p in PATTERNS.items():
        for key in ("name", "lang", "signals", "principle", "template", "explanation",
                    "complexity", "pitfalls", "edge_cases", "alternatives"):
            if not p.get(key):
                errors.append(f"{pid} : fiche incomplète ({key})")
    return errors


def task_patterns_json():
    """Forme sérialisable pour le catalogue : id -> {primary, secondary}."""
    return {tid: {"primary": p, "secondary": list(s)} for tid, (p, s) in TASK_PATTERNS.items()}


def patterns_json():
    """Fiches complètes, dans l'ordre de déclaration."""
    return {pid: dict(p) for pid, p in PATTERNS.items()}
