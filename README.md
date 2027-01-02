<!-- banner: assets/banner.png (made at release) -->
# <Title>

**<One-sentence answer to the research question.>**

<Author>, CANLABS · Paper: <preprint DOI> · Code and data: <Zenodo DOI> · Validation level: <simulation only | bench | field>

## What this is
<Three sentences: question, method, main measured result.>

## Reproduce
```bash
make all        # runs validation, experiments, analysis, figures and builds paper/main.pdf
```
Preregistration: `PROTOCOL.md` frozen at commit 8a4c5c1 (G1, 2026-12-25) before any results were produced.

## Cite
See `CITATION.cff`.

## Licence
Code: MIT (`LICENSE`). Paper text: CC BY 4.0. Figures and tables that plot or tabulate results derived from the Renewvia data: CC BY-SA 4.0 (share-alike), like the derived data.
Data: the raw Renewvia telemetry is not redistributed here; it is available from the source under CC BY-SA 4.0. Every data file in this repository derived from it (for example `analysis/derived/`, `results/`) is shared under **CC BY-SA 4.0** (share-alike), with attribution to Renewvia Energy; see `paper/refs.bib` entry `selby2026highfrequency`.
