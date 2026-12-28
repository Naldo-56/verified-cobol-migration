# Migration COBOL vérifiée

*[English version](README.md)*

**Une IA peut-elle moderniser un vieux programme sans changer ses résultats, et comment le prouver ?**

<!-- generated:summary -->
**300 prêts sur 300 identiques au centime près** : dès son premier essai, le grand modèle de langage `claude-opus-5-5` a traduit un calculateur de prêts COBOL en Python qui donne les mêmes 42 283 lignes de sortie que l'original, et les mêmes résultats sur 5 000 des 5 000 prêts aléatoires d'un test de charge supplémentaire.
<!-- /generated:summary -->

[![La page de résultats](docs/screenshot.png)](https://naldo-56.github.io/verified-cobol-migration/)

**Voir la page :** https://naldo-56.github.io/verified-cobol-migration/

Le programme COBOL de ce dépôt a été écrit pour ce projet. Il ne vient pas d'une vraie banque, et tous les prêts sont fictifs.

## Tout lancer

Une commande construit le conteneur, compile les deux programmes, lance tous les tests et génère la page, sans accès réseau :

```bash
docker build -t verified-cobol-migration . && docker run --rm --network none verified-cobol-migration
```

Pour parcourir la page ensuite :

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD":/app -w /app \
  verified-cobol-migration make build site
python3 -m http.server --directory site 8000   # puis ouvrir http://localhost:8000
```

## Méthode

1. **Le programme COBOL fait référence.** [`cobol/LOANCALC.cbl`](cobol/LOANCALC.cbl) est un petit calculateur de prêts en traitement par lots, compilé avec GnuCOBOL 3.1.2. Quand les deux programmes divergent, c'est le Python qui a tort. Le COBOL n'est jamais modifié pour faire passer un test.
2. **Un premier essai à l'aveugle.** [`tools/translate.py`](tools/translate.py) envoie à un grand modèle de langage une consigne de cinq lignes suivie du source COBOL, et rien d'autre. L'appel se fait sans outils, depuis un dossier temporaire vide : le modèle ne voit aucun fichier du projet. La consigne, la réponse brute et le code extrait sont conservés dans [`attempts/01/`](attempts/01/), sans jamais être modifiés.
3. **Des prêts de test conçus pour piéger.** [`tools/generate_loans.py`](tools/generate_loans.py) génère les prêts à partir d'une graine fixe, en sept catégories : prêts ordinaires, arrondis au demi-centime, taux nuls ou minuscules, différé d'amortissement, dates de fin de mois et années bissextiles, limites, et enregistrements refusés. Un tiers de chaque catégorie est **caché** : les tours de correction ne peuvent montrer au modèle que des écarts sur des prêts visibles, donc le score caché indique s'il a compris le programme ou seulement corrigé des exemples.
4. **Comparer chaque ligne.** [`tools/compare.py`](tools/compare.py) lance les deux programmes sur la même entrée et compare chaque ligne de sortie, octet par octet. Il mesure les prêts et lignes identiques, le plus grand écart en centimes, les scores par catégorie et par partie visible ou cachée. Un plantage ou un dépassement de délai est enregistré comme un résultat.
5. **Des tours de correction, si besoin.** Jusqu'à cinq tours, chacun montrant au plus dix écarts visibles.
6. **Test de charge.** [`tools/stress.py`](tools/stress.py) compare la version finale sur des milliers de prêts aléatoires supplémentaires, issus d'une seconde graine, jamais montrés au modèle.

## Résultats

<!-- generated:results -->
| Catégorie | Prêts | Premier essai | Version finale | Plus grand écart |
| --- | ---: | ---: | ---: | ---: |
| Ordinaires | 120 | 120 / 120 | 120 / 120 | 0 ct |
| Arrondis | 40 | 40 / 40 | 40 / 40 | 0 ct |
| Taux nul ou minuscule | 25 | 25 / 25 | 25 / 25 | 0 ct |
| Différé | 35 | 35 / 35 | 35 / 35 | 0 ct |
| Dates | 35 | 35 / 35 | 35 / 35 | 0 ct |
| Limites | 20 | 20 / 20 | 20 / 20 | 0 ct |
| Refusés | 25 | 25 / 25 | 25 / 25 | 0 ct |
| Prêts visibles | 200 | 200 / 200 | 200 / 200 | 0 ct |
| Prêts cachés (jamais montrés au modèle) | 100 | 100 / 100 | 100 / 100 | 0 ct |
| **Total** | **300** | **300 / 300** | **300 / 300** | **0 ct** |

Lignes de sortie identiques : 42 283 sur 42 283 (fichier identique octet par octet : oui).

Tours au total : 1. Version finale identique au premier essai : oui.

Test de charge (graine 19590528) : 5 000 / 5 000 prêts, 770 817 / 770 817 lignes identiques (3 506 aléatoires, 767 aux limites, 727 corrompus).

Taux BCE le plus récent (2026-10) : 3,71 %, les deux programmes concordent sur 12 des 12 prêts types.
<!-- /generated:results -->

La page explique les pièges que les prêts de test devaient détecter, avec la ligne COBOL, la ligne Python et un prêt où chacun se voit, et permet de comparer les deux échéanciers pour n'importe quel prêt de test.

## Automatisation

| Workflow | Quand | Ce qu'il fait |
| --- | --- | --- |
| [`ci.yml`](.github/workflows/ci.yml) | À chaque push et pull request | Construit le conteneur, compile le COBOL, lance tous les tests, génère la page |
| [`pages.yml`](.github/workflows/pages.yml) | Après la réussite de la CI sur `main` | Publie la page |
| [`rates.yml`](.github/workflows/rates.yml) | Chaque mois, et à la main | Récupère le dernier taux immobilier de la zone euro auprès de la BCE, lance les deux programmes sur des prêts types à ce taux, et ne commite les données que si elles ont changé et que les deux concordent |
| Dependabot | Chaque semaine | Mises à jour des GitHub Actions et des outils Python (Ubuntu reste en 24.04 pour GnuCOBOL 3.1.2) ; les mises à jour mineures et correctives sont fusionnées quand les tests passent |

Aucun workflow n'appelle de modèle, et le dépôt ne contient aucune clé d'API.

## Organisation du dépôt

```
cobol/LOANCALC.cbl      programme de référence
python/loancalc.py      traduction finale
attempts/NN/            chaque essai : consigne, réponse brute, code, métadonnées, rapport
data/                   prêts de test et dernier taux BCE
results/stress.json     résumé du test de charge
tools/                  générateur, comparateur, lanceur de traduction, générateur de page
site/                   page statique (HTML, CSS et JavaScript, sans framework)
tests/                  suite pytest
docs/                   cahier des charges d'origine et notes
```

## Limites

- Un seul petit programme, écrit pour ce projet. Les vrais systèmes ont des fichiers, des bases de données, des écrans, des ordonnanceurs et des décennies de modifications.
- Un seul modèle et un seul essai. Un autre essai pourrait donner une autre traduction.
- Des résultats égaux sur ces entrées, pas une preuve de résultats égaux sur toutes les entrées possibles.
- Cela ne prouve pas qu'une IA peut migrer tout un système bancaire.

## Licence

[MIT](LICENSE). La traduction a été faite par un grand modèle de langage ; le banc de test, les données et la page font partie de ce dépôt.
