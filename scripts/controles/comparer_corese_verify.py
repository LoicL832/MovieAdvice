# Usage : python3 scripts/controles/comparer_corese_verify.py .   (depuis la racine du projet)
"""Compare les résultats Corese (queries/resultats_corese/*.csv) aux valeurs des scripts
verify_*.py (queries/resultats_verify/*.txt, identiques à qN_resultats_attendus.txt)."""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
RES = ROOT / "queries" / "resultats_corese"
VER = {i: (ROOT / "queries" / "resultats_verify" / f"verify_q{i}.txt").read_text(encoding="utf-8") for i in (1, 2, 3)}


def rows(name):
    p = RES / f"{name}.csv"
    if not p.exists() or p.stat().st_size == 0:
        return None
    return [r for r in csv.DictReader(open(p, encoding="utf-8"))]


def close(a, b, tol):
    return abs(float(a) - float(b)) <= tol


checks = []


def check(name, label, corese, verify, tol=0.0):
    ok = corese is not None and close(corese, verify, tol)
    checks.append((name, label, corese, verify, ok))


def vnum(i, pattern, group=1):
    m = re.search(pattern, VER[i])
    return m.group(group).replace(",", "") if m else None


# Q1
r = rows("q1_1_budget_connu")
if r:
    check("q1_1", "films avec budget", r[0]["filmsAvecBudget"], 6426)
    check("q1_1", "notes au budget connu", r[0]["notesBudgetConnu"], 93110)
    check("q1_1", "% films exclus", r[0]["pctFilmsExclus"], 33.2, 0.05)
    check("q1_1", "% notes exclues", r[0]["pctNotesExclues"], 7.7, 0.05)
r = rows("q1_2_seuils_terciles")
if r:
    check("q1_2", "seuil1", r[0]["budget"], 7500000)
    check("q1_2", "seuil2", r[1]["budget"], 26000000)
r = rows("q1_3_parts_globales")
if r:
    for row, (nf, nn, pc) in zip(r, [(2163, 18884, 20.28), (2141, 27794, 29.85), (2122, 46432, 49.87)]):
        check("q1_3", f"{row['categorie']} films", row["nbFilms"], nf)
        check("q1_3", f"{row['categorie']} notes", row["nbNotes"], nn)
        check("q1_3", f"{row['categorie']} %", row["pctNotes"], pc, 0.005)
r = rows("q1_4_profils")
if r:
    for row, (u, n, m) in zip(r, [(57, 4299, 3.7748), (512, 85786, 3.4788), (28, 2794, 3.8930)]):
        check("q1_4", f"{row['profil']} utilisateurs", row["nbUtilisateurs"], u)
        check("q1_4", f"{row['profil']} notes", row["nbNotes"], n)
        check("q1_4", f"{row['profil']} moyenne", row["noteMoyenne"], m, 0.00005)
# Q2
r = rows("q2_1_paires")
if r:
    check("q2_1", "paires avant", r[0]["pairesAvant"], 501902)
    check("q2_1", "paires après", r[0]["pairesApres"], 455166)
r = rows("q2_2_taux_global")
if r:
    check("q2_2", "paires A aimé", r[0]["pairesAAime"], 137178)
    check("q2_2", "taux observé", r[0]["tauxObserve"], 37.27, 0.005)
    check("q2_2", "taux attendu", r[0]["tauxAttendu"], 34.00, 0.005)
    check("q2_2", "écart", r[0]["ecartPoints"], 3.27, 0.005)
for q, sec in (("q2_3_acteurs_plus_grand_ecart", "10 plus grands"), ("q2_4_acteurs_plus_petit_ecart", "10 plus petits")):
    r = rows(q)
    if r:
        block = VER[2].split(sec)[1].split("\n")[1:11]
        for row, line in zip(r, block):
            m = re.match(r"\s+(.+?)\s+paires\s+(\d+)\s+utilisateurs\s+(\d+).*écart\s+([+-][\d.]+)", line)
            same = row["acteur"] == m.group(1) and row["paires"] == m.group(2) and row["nbUtilisateurs"] == m.group(3)
            checks.append((q[:4], f"{row['acteur']}", f"{row['paires']} / {float(row['ecartPoints']):.2f}",
                           f"{m.group(1)} {m.group(2)} / {m.group(4)}", same and close(row["ecartPoints"], m.group(4), 0.005)))
r = rows("q2_5_taux_par_utilisateur")
if r:
    check("q2_5", "utilisateurs", r[0]["nbUtilisateurs"], 567)
    check("q2_5", "observé moyen", r[0]["tauxObserveMoyen"], 33.24, 0.005)
    check("q2_5", "attendu moyen", r[0]["tauxAttenduMoyen"], 32.48, 0.005)
    check("q2_5", "écart", r[0]["ecartPoints"], 0.76, 0.005)
r = rows("q2_6_concentration")
if r:
    check("q2_6", "total paires", r[0]["totalPaires"], 455166)
    check("q2_6", "paires top 5", r[0]["pairesTop"], 134210)
    check("q2_6", "% top 5", r[0]["pctTop"], 29.5, 0.05)
# Q3
r = rows("q3_1_films_retenus")
if r:
    check("q3_1", "films retenus", r[0]["filmsRetenus"], 689)
for q, sec in (("q3_2_top_clivants", "plus clivants"), ("q3_3_top_consensuels", "plus consensuels")):
    r = rows(q)
    if r:
        block = VER[3].split(sec)[1].split("\n")[2:12]
        for row, line in zip(r, block):
            m = re.match(r"(.+?)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", line.strip())
            same = row["titre"] == m.group(1).strip() and row["nbNotes"] == m.group(2)
            checks.append((q[:4], row["titre"], f"{row['nbNotes']} / {float(row['variance']):.4f}",
                           f"{m.group(2)} / {m.group(4)}", same and close(row["variance"], m.group(4), 0.00005)))
r = rows("q3_4_comparaison")
if r:
    ref = {"clivant": (50, 117.56, 2.0, 1994.76), "consensuel": (50, 118.56, 2.0, 1996.50), "tous": (689, 116.34, 1.9, 1995.66)}
    for row in r:
        f, d, ne, a = ref[row["groupe"]]
        check("q3_4", f"{row['groupe']} films", row["nbFilms"], f)
        check("q3_4", f"{row['groupe']} durée moy.", row["dureeMoyenne"], d, 0.005)
        check("q3_4", f"{row['groupe']} % non-en", row["pctNonAnglais"], ne, 0.05)
        check("q3_4", f"{row['groupe']} année moy.", row["anneeMoyenne"], a, 0.005)
r = rows("q3_5_genres")
if r:
    gl = {}
    for line in VER[3].split("Part de chaque genre")[1].split("\n")[2:]:
        m = re.match(r"(\D+?)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", line.strip())
        if m:
            gl[m.group(1).strip()] = dict(zip(("clivant", "consensuel", "tous"), map(float, m.group(2, 3, 4))))
    for row in r:
        g = row["nomGenre"]
        if g in gl:
            check("q3_5", f"{g} {row['groupe']}", row["pct"], gl[g][row["groupe"]], 0.05)
        elif float(row["pct"]) != 0:
            checks.append(("q3_5", f"{g} {row['groupe']}", row["pct"], "absent de verify", False))
r = rows("q3_6_realisateurs")
if r:
    for grp in ("clivant", "consensuel"):
        c = sorted(x["realisateur"] for x in r if x["groupe"] == grp)
        line = re.search(rf"{grp}\s*: (.*)", VER[3].split("Réalisateurs")[1]).group(1)
        v = sorted(re.sub(r" \(\d+\)", "", s) for s in line.split(", "))
        checks.append(("q3_6", grp, ", ".join(c), ", ".join(v), c == v))
for q, col in (("q3_7_mediane_duree", 3), ("q3_8_mediane_annee", 6)):
    r = rows(q)
    if r:
        for row in r:
            line = re.search(rf"^{row['groupe']}\s+.*$", VER[3].split("Comparaison des groupes")[1], re.M).group(0).split()
            check(q[:4], f"{row['groupe']} médiane", row["mediane"], line[col].rstrip("%"), 0.005)

bad = [c for c in checks if not c[4]]
for c in checks:
    print(("OK   " if c[4] else "ÉCART"), c[0], "|", c[1], "| Corese", c[2], "| verify", c[3])
print(f"\n{len(checks)} valeurs comparées, {len(bad)} écart(s)")
