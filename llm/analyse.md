# Analyse du prototype NL → SPARQL

Données : 42 essais (`llm/resultats.md`, traces complètes dans `llm/runs/`), Claude Opus 5.5 et Claude Haiku 5.5 appelés via Claude Code en mode non interactif, isolés (aucun outil, dossier vide, prompt système fixe), effort `high`, requêtes exécutées dans Corese avec une limite de 5 minutes.

## 1. Résultats

### Formulations précises (vérification automatique contre les requêtes de référence)

| modèle | niveau | Q1 budget | Q2 acteurs | Q3 films clivants |
|---|---|---|---|---|
| Opus | N0 question seule | ∅ résultat nul | ∅ résultat nul | ⛔ syntaxe |
| Opus | N1 + schéma | ⏱️ > 5 min | ✅ | ✅ |
| Opus | N2 + exemples | ⏱️ > 5 min | ⏱️ > 5 min | ✅ |
| Opus | N3 + contraintes Corese | ✅ | ✅ | ✅ |
| Opus | N4 + boucle de correction | 🟡 (voir 3.2) | ✅ | ✅ |
| Haiku | N4 | 🟡 (2 tentatives) | ✅ (2 tentatives) | ✅ |

Variabilité (Opus N4, 3 exécutions) : Q3 ✅ ✅ ✅ ; Q2 ✅ ✅ ✅ (la 2e a d'abord dépassé 5 min, corrigée à la 2e tentative) ; Q1 🟡 🟡 🟡 (résultat identique aux trois exécutions).

### Formulations vagues (exécution)

| modèle | niveau | Q1 | Q2 | Q3 |
|---|---|---|---|---|
| Opus | N0 | ∅ | ∅ | ⛔ syntaxe |
| Opus | N1 | ▶️ | ⏱️ | ⛔ syntaxe |
| Opus | N2 | ▶️ | ⏱️ | ⛔ syntaxe |
| Opus | N3 | ▶️ | ▶️ | ▶️ |
| Opus | N4 | ▶️ | ▶️ | ▶️ |
| Haiku | N4 | ▶️ | ▶️ (3 tentatives) | ▶️ |

▶️ = la requête s'exécute et renvoie un résultat non trivial ; son contenu est analysé en section 4.

## 2. Ce que chaque niveau apporte

| Passage | Effet observé | Cause |
|---|---|---|
| N0 → N1 (schéma) | de 0 réussite à 2 questions précises sur 3 | sans schéma, le modèle invente le vocabulaire (`ex:budget`, `mv:user`, `ml:rating`, préfixes `http://example.org/movies/`). Les requêtes s'exécutent mais leurs agrégats portent sur zéro donnée (une ligne de 0) |
| N1 → N2 (exemples) | aucun gain mesurable ; Q2 précise passe de ✅ à ⏱️ | les exemples ne couvrent ni les terciles ni les paires ; la variabilité d'une exécution à l'autre pèse plus que leur apport |
| N2 → N3 (contraintes du moteur) | **le gain principal** : toutes les requêtes s'exécutent, 3/3 questions précises correctes | les échecs de N0–N2 sont des problèmes de moteur, pas de compréhension (section 3.1) |
| N3 → N4 (boucle de correction) | rattrape les dépassements de temps : Haiku Q1/Q2 (2e tentative), Haiku Q2 vague (3e), Opus Q2 rép. 2 (2e) | le diagnostic « plus de 5 minutes, jointure trop coûteuse » suffit au modèle pour réécrire la requête |

Le schéma rend la question compréhensible ; les contraintes du moteur la rendent exécutable. Les exemples n'ont pas eu d'effet visible ici.

## 3. Ce qui ne marche pas, et pourquoi

### 3.1 Classement des échecs (toutes tentatives)

| Cause | Occurrences | Détail |
|---|---|---|
| Vocabulaire inventé | 4 (N0, Q1 et Q2 dans les deux formulations) | propriétés et IRI plausibles mais absentes du graphe ; résultat « une ligne de 0 » |
| `HAVING` suivi de `ORDER BY` refusé par Corese | 4 (Q3, N0 à N2) | syntaxe valide en SPARQL 1.1 mais refusée par Corese ; le modèle ne peut pas le deviner. Disparaît dès N3, où la contrainte est écrite |
| Jointure trop coûteuse (> 5 min) | 10 (6 Opus, 4 Haiku) | ex. Q1 en N1/N2 : rang de chaque film calculé en le comparant à tous les autres (6 426 × 6 426 = 41 millions de comparaisons) ; en N3 le modèle compare des valeurs de budget distinctes (quelques centaines) et la requête passe en 30 s. Q2 en N2 : toutes les paires de films partageant un acteur, sans les restreindre d'abord aux films de l'utilisateur. Un seul cas utilise des chemins de propriétés |

Aucun échec n'est dû à une mauvaise compréhension de la jointure : dès N1, toutes les requêtes traversent correctement `owl:sameAs` dans le bon sens.

### 3.2 Les deux écarts avec la référence ne sont pas des erreurs du LLM

- **Q2, nombre de paires (137 154 au lieu de 137 178)** : les 6 requêtes générées qui s'exécutent donnent exactement le même résultat. L'écart vient de notre référence : elle compte des paires de *notes*, et l'utilisateur 111 a noté les deux entrées MovieLens d'un même film TMDB (*Confessions of a Dangerous Mind*), d'où 24 paires comptées deux fois. Le LLM compte des paires de *films*, ce que dit littéralement la question. Les taux sont identiques. Le prototype a donc révélé un défaut de la référence ; la vérification accepte maintenant les deux valeurs.
- **Q1 en N4 (2 valeurs sur 6)** : le LLM calcule les terciles **en une seule requête**, par comptage cumulé (pour chaque budget, nombre de films de budget inférieur ou égal), ce qui contourne l'absence d'`OFFSET` calculé que notre référence avait résolue en deux requêtes. L'écart vient du traitement des budgets égaux à la frontière d'un tercile : en N3 le modèle classe un film selon le nombre de films strictement moins chers (notre règle, d'où 6/6) ; en N4 et chez Haiku, selon le rang moyen des ex æquo (53 utilisateurs « gros budgets » au lieu de 57). La question (« trois catégories de même effectif ») ne précise pas le cas des égalités : les deux conventions sont défendables. C'est une ambiguïté de l'énoncé, stable d'une exécution à l'autre.

## 4. Formulations vagues : ce que le modèle décide seul

Le modèle annonce ses hypothèses après la requête (consigne du prompt système), ce qui permet de les comparer à nos choix :

- **Q1** (Opus N3) : seuils fixes (petit < 10 M$, gros ≥ 100 M$), profil si ≥ 40 % des notes, ≥ 10 films. Résultat : 22 « gros budgets » (note moyenne 4,17), 62 « petits budgets » (3,79), 526 mixtes (3,62). Méthode différente, **même conclusion** que notre Q1 : les profils marqués notent plus haut que les mixtes.
- **Q2** (Opus N4) : « aimé » = note ≥ 4 (sans note centrée), 10 premiers rôles, **aucune exclusion de saga ni de réalisateur**. Résultat : 54,0 % des autres films de l'acteur aimés si le premier l'est, contre 41,6 % en moyenne, soit un effet d'environ +12 points, **près de quatre fois l'effet mesuré avec notre méthode** (+3,3 points). Les choix méthodologiques de notre question (note centrée, exclusions) changent la conclusion ; une question vague donne une réponse plausible mais surestimée.
- **Q3** (Opus N4) : variance des notes, ≥ 30 notes, top 20, avec en colonnes l'année, la langue, la durée, les genres, les réalisateurs, les acteurs et la saga, pour répondre aussi à « qu'ont-ils en commun » en une requête. Sans filtre sur la moyenne, des films mal notés entrent dans le classement (*The Blair Witch Project*, moyenne 2,80 ; *Home Alone 2*, 2,52) : c'est précisément le biais que notre filtre « moyenne entre 3 et 4 » contrôle.
- **Haiku, Q2** : choisit une autre mesure (note moyenne des autres films de l'acteur) et écrit lui-même « je ne l'ai pas exécutée dans Corese : le respect de la limite de 5 minutes reste à vérifier ».

## 5. Comparaison Opus / Haiku (N4)

Haiku obtient les mêmes résultats qu'Opus sur les formulations précises (Q2 et Q3 corrects, Q1 avec la même convention d'égalités), mais a besoin de la boucle de correction pour Q1 et Q2 (premières requêtes trop lentes) et de 3 tentatives pour Q2 vague. Avec un contexte complet, le plus petit modèle rattrape l'écart grâce au retour d'exécution.

## 6. Pistes d'amélioration

- **Lever les ambiguïtés avant de générer** : faire reformuler la question par le LLM avec ses hypothèses (seuils, traitement des égalités) et les faire valider, plutôt que de les découvrir après coup (Q1, toutes les questions vagues).
- **Contraintes du moteur systématiques** : c'est le levier le plus efficace mesuré ici. Les tenir à jour à partir des erreurs rencontrées (l'erreur de syntaxe et le dépassement de temps sont des diagnostics exploitables).
- **Exemples choisis selon la question** : les exemples fixes n'ont rien apporté ; en sélectionner automatiquement de proches de la question (même type d'agrégat, même structure de jointure) serait plus utile.
- **Découper les questions complexes** : Q1 et Q2 enchaînent plusieurs étapes (seuils, profils ; note centrée, paires, taux). Les générer et vérifier étape par étape rendrait les erreurs plus faciles à localiser.
- **Vérification automatique du sens** : la boucle de correction ne détecte que les erreurs d'exécution et les résultats vides. Un contrôle de cohérence (ordres de grandeur, comparaison à une requête simple) attraperait des requêtes qui s'exécutent mais répondent à côté.

## 7. Limites de l'expérience

- Une seule exécution par configuration, sauf Opus N4 (3 exécutions) : les écarts entre niveaux proches (N1 / N2) sont dans la marge de variabilité.
- Les exemples (N2) sont écrits dans le style accepté par Corese, et les contraintes (N3) donnent la formule de la variance : N3 aide directement Q3.
- Le modèle est appelé via Claude Code, qui utilise aussi Haiku en interne pour des tâches annexes ; la requête est produite par le modèle choisi.
- Les formulations vagues sont analysées à la main, sur un essai par configuration.
