# Recovering Images from Incomplete Fourier Information
DIP course project (ER / HIO phase retrieval, Fourier masks, TV extension). See PLAN.md.

```
src/         algorithms.py (ER, HIO), tv.py (TV-ADMM), masks.py, metrics.py, utils.py,
             experiments.py (sweep runner), plots.py
notebooks/   ER-HIO-baseline (one image, step by step)
             03_experiments (E1-E4 + Fourier-domain view, with observations)
             04_tv (E5, TV regularisation)
images/      original test images, unmodified (see images/SOURCES.md for citations)
results/     tables/ (csv of every run), figures/
report/      final report
```
Notebooks use the code with `sys.path.append("../src")`. The sweeps are cached in `results/tables/`, delete a csv to rerun it.
