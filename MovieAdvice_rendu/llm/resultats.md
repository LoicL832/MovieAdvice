# Résultats du prototype NL → SPARQL

Généré par `llm/evaluer.py`. Légende : ✅ correct · 🟡 partiel · ❌ faux (s'exécute, mauvais résultat) · ▶️ s'exécute (formulation vague, analyse manuelle) · ∅ résultat vide · ⛔ erreur (syntaxe, exécution, fonction inconnue) · ⏱️ plus de 5 min · (k t.) = k tentatives (N4).

## Formulations précises (vérification automatique)

| modèle | niveau | Q1 | Q2 | Q3 |
|---|---|---|---|---|
| opus | N0 | ∅ | ∅ | ⛔ syntaxe |
| opus | N1 | ⏱️ | ✅ | ✅ |
| opus | N2 | ⏱️ | ⏱️ | ✅ |
| opus | N3 | ✅ | ✅ | ✅ |
| opus | N4 | 🟡 | ✅ | ✅ |
| haiku | N4 | 🟡 (2 t.) | ✅ (2 t.) | ✅ |

## Formulations vagues (exécution ; analyse qualitative à part)

| modèle | niveau | Q1 | Q2 | Q3 |
|---|---|---|---|---|
| opus | N0 | ∅ | ∅ | ⛔ syntaxe |
| opus | N1 | ▶️ | ⏱️ | ⛔ syntaxe |
| opus | N2 | ▶️ | ⏱️ | ⛔ syntaxe |
| opus | N3 | ▶️ | ▶️ | ▶️ |
| opus | N4 | ▶️ | ▶️ | ▶️ |
| haiku | N4 | ▶️ | ▶️ (3 t.) | ▶️ |

## Variabilité (Opus, N4, formulations précises, 3 exécutions)

| question | exécution 1 | exécution 2 | exécution 3 |
|---|---|---|---|
| Q1 | 🟡 | 🟡 | 🟡 |
| Q2 | ✅ | ✅ (2 t.) | ✅ |
| Q3 | ✅ | ✅ | ✅ |

## Détail des essais

| modèle | niveau | question | forme | rép. | verdict | détail | statuts des tentatives | owl:sameAs | LLM (s) | Corese (s) | traces |
|---|---|---|---|---|---|---|---|---|---|---|---|
| opus | N0 | Q1 | precise | rep1 | vide | uniquement des 0 ou des valeurs vides | ok | non | 31 | 26 | `llm/runs/opus/N0/Q1_precise/tentative_1` |
| opus | N0 | Q1 | vague | rep1 | vide | uniquement des 0 ou des valeurs vides | ok | non | 18 | 27 | `llm/runs/opus/N0/Q1_vague/tentative_1` |
| opus | N0 | Q2 | precise | rep1 | vide | uniquement des 0 ou des valeurs vides | ok | non | 29 | 28 | `llm/runs/opus/N0/Q2_precise/tentative_1` |
| opus | N0 | Q2 | vague | rep1 | vide | uniquement des 0 ou des valeurs vides | ok | non | 19 | 29 | `llm/runs/opus/N0/Q2_vague/tentative_1` |
| opus | N0 | Q3 | precise | rep1 | erreur_syntaxe |  | erreur_syntaxe | non | 17 | 27 | `llm/runs/opus/N0/Q3_precise/tentative_1` |
| opus | N0 | Q3 | vague | rep1 | erreur_syntaxe |  | erreur_syntaxe | non | 25 | 27 | `llm/runs/opus/N0/Q3_vague/tentative_1` |
| opus | N1 | Q1 | precise | rep1 | temps_depasse |  | temps_depasse | oui | 38 | 360 | `llm/runs/opus/N1/Q1_precise/tentative_1` |
| opus | N1 | Q1 | vague | rep1 | s'exécute | 3 lignes | ok | oui | 19 | 31 | `llm/runs/opus/N1/Q1_vague/tentative_1` |
| opus | N1 | Q2 | precise | rep1 | correct | 4/4 valeurs | ok | oui | 31 | 220 | `llm/runs/opus/N1/Q2_precise/tentative_1` |
| opus | N1 | Q2 | vague | rep1 | temps_depasse |  | temps_depasse | oui | 24 | 360 | `llm/runs/opus/N1/Q2_vague/tentative_1` |
| opus | N1 | Q3 | precise | rep1 | correct | 10/10 titres | ok | oui | 10 | 29 | `llm/runs/opus/N1/Q3_precise/tentative_1` |
| opus | N1 | Q3 | vague | rep1 | erreur_syntaxe |  | erreur_syntaxe | oui | 23 | 27 | `llm/runs/opus/N1/Q3_vague/tentative_1` |
| opus | N2 | Q1 | precise | rep1 | temps_depasse |  | temps_depasse | oui | 35 | 360 | `llm/runs/opus/N2/Q1_precise/tentative_1` |
| opus | N2 | Q1 | vague | rep1 | s'exécute | 3 lignes | ok | oui | 19 | 47 | `llm/runs/opus/N2/Q1_vague/tentative_1` |
| opus | N2 | Q2 | precise | rep1 | temps_depasse |  | temps_depasse | oui | 29 | 360 | `llm/runs/opus/N2/Q2_precise/tentative_1` |
| opus | N2 | Q2 | vague | rep1 | temps_depasse |  | temps_depasse | oui | 29 | 360 | `llm/runs/opus/N2/Q2_vague/tentative_1` |
| opus | N2 | Q3 | precise | rep1 | correct | 10/10 titres | ok | oui | 10 | 29 | `llm/runs/opus/N2/Q3_precise/tentative_1` |
| opus | N2 | Q3 | vague | rep1 | erreur_syntaxe |  | erreur_syntaxe | oui | 23 | 26 | `llm/runs/opus/N2/Q3_vague/tentative_1` |
| opus | N3 | Q1 | precise | rep1 | correct | 6/6 valeurs | ok | oui | 46 | 32 | `llm/runs/opus/N3/Q1_precise/tentative_1` |
| opus | N3 | Q1 | vague | rep1 | s'exécute | 3 lignes | ok | oui | 24 | 28 | `llm/runs/opus/N3/Q1_vague/tentative_1` |
| opus | N3 | Q2 | precise | rep1 | correct | 4/4 valeurs | ok | oui | 93 | 42 | `llm/runs/opus/N3/Q2_precise/tentative_1` |
| opus | N3 | Q2 | vague | rep1 | s'exécute | 1 lignes | ok | oui | 27 | 42 | `llm/runs/opus/N3/Q2_vague/tentative_1` |
| opus | N3 | Q3 | precise | rep1 | correct | 10/10 titres | ok | oui | 12 | 28 | `llm/runs/opus/N3/Q3_precise/tentative_1` |
| opus | N3 | Q3 | vague | rep1 | s'exécute | 20 lignes | ok | oui | 21 | 27 | `llm/runs/opus/N3/Q3_vague/tentative_1` |
| opus | N4 | Q1 | precise | rep1 | partiel | 2/6 valeurs (manque : utilisateurs gros budgets, utilisateurs mixte, note moyenne gros budgets, note moyenne petits budgets) | ok | oui | 43 | 31 | `llm/runs/opus/N4/Q1_precise/tentative_1` |
| opus | N4 | Q1 | vague | rep1 | s'exécute | 3 lignes | ok | oui | 19 | 27 | `llm/runs/opus/N4/Q1_vague/tentative_1` |
| opus | N4 | Q2 | precise | rep1 | correct | 4/4 valeurs | ok | oui | 57 | 43 | `llm/runs/opus/N4/Q2_precise/tentative_1` |
| opus | N4 | Q2 | vague | rep1 | s'exécute | 1 lignes | ok | oui | 29 | 43 | `llm/runs/opus/N4/Q2_vague/tentative_1` |
| opus | N4 | Q3 | precise | rep1 | correct | 10/10 titres | ok | oui | 9 | 28 | `llm/runs/opus/N4/Q3_precise/tentative_1` |
| opus | N4 | Q3 | vague | rep1 | s'exécute | 20 lignes | ok | oui | 24 | 27 | `llm/runs/opus/N4/Q3_vague/tentative_1` |
| haiku | N4 | Q1 | precise | rep1 | partiel | 2/6 valeurs (manque : utilisateurs gros budgets, utilisateurs mixte, note moyenne gros budgets, note moyenne petits budgets) | temps_depasse → ok | oui | 137 | 390 | `llm/runs/haiku/N4/Q1_precise/tentative_2` |
| haiku | N4 | Q1 | vague | rep1 | s'exécute | 3 lignes | ok | oui | 17 | 28 | `llm/runs/haiku/N4/Q1_vague/tentative_1` |
| haiku | N4 | Q2 | precise | rep1 | correct | 4/4 valeurs | temps_depasse → ok | oui | 182 | 441 | `llm/runs/haiku/N4/Q2_precise/tentative_2` |
| haiku | N4 | Q2 | vague | rep1 | s'exécute | 50 lignes | temps_depasse → temps_depasse → ok | oui | 151 | 770 | `llm/runs/haiku/N4/Q2_vague/tentative_3` |
| haiku | N4 | Q3 | precise | rep1 | correct | 10/10 titres | ok | oui | 11 | 28 | `llm/runs/haiku/N4/Q3_precise/tentative_1` |
| haiku | N4 | Q3 | vague | rep1 | s'exécute | 20 lignes | ok | non | 11 | 28 | `llm/runs/haiku/N4/Q3_vague/tentative_1` |
| opus | N4 | Q1 | precise | rep2 | partiel | 2/6 valeurs (manque : utilisateurs gros budgets, utilisateurs mixte, note moyenne gros budgets, note moyenne petits budgets) | ok | oui | 53 | 35 | `llm/runs/opus/N4/Q1_precise_rep2/tentative_1` |
| opus | N4 | Q2 | precise | rep2 | correct | 4/4 valeurs | temps_depasse → ok | oui | 107 | 402 | `llm/runs/opus/N4/Q2_precise_rep2/tentative_2` |
| opus | N4 | Q3 | precise | rep2 | correct | 10/10 titres | ok | oui | 18 | 28 | `llm/runs/opus/N4/Q3_precise_rep2/tentative_1` |
| opus | N4 | Q1 | precise | rep3 | partiel | 2/6 valeurs (manque : utilisateurs gros budgets, utilisateurs mixte, note moyenne gros budgets, note moyenne petits budgets) | ok | oui | 58 | 59 | `llm/runs/opus/N4/Q1_precise_rep3/tentative_1` |
| opus | N4 | Q2 | precise | rep3 | correct | 4/4 valeurs | ok | oui | 57 | 265 | `llm/runs/opus/N4/Q2_precise_rep3/tentative_1` |
| opus | N4 | Q3 | precise | rep3 | correct | 10/10 titres | ok | oui | 9 | 29 | `llm/runs/opus/N4/Q3_precise_rep3/tentative_1` |
