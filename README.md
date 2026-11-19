# Recovering Images from Incomplete Fourier Information
DIP course project (ER / HIO phase retrieval, Fourier masks, TV extension). See PLAN.md.

```
src/         algorithms.py (ER, HIO), tv.py (TV-ADMM), masks.py, metrics.py, utils.py, plots.py
             config.py       what to test on: the images, seeds, default settings
             runner.py       how to run one reconstruction / many in parallel
             experiments.py  one function per experiment (baseline, initialization, constraints, masks, tv, ...)
notebooks/   ER-HIO-baseline (one image, step by step)
             03_experiments (E1-E4 + Fourier-domain view, with observations)
             04_tv (E5, TV regularisation)
images/      original test images, unmodified (see images/SOURCES.md for citations)
results/     tables/ (csv of every run), figures/
report/      final report
```
Notebooks use the code with `sys.path.append("../src")`. The sweeps are cached in `results/tables/`, delete a csv to rerun it.

## Running the experiments
```
python src/experiments.py                    # all of them (results are saved in results/tables/)
python src/experiments.py baseline masks     # only some
```
Or from a notebook: `import experiments as ex; df = ex.baseline()`. To try one quickly on a few images without saving:
`ex.baseline(images=["house"], seeds=[0, 1], cache=False)`. Which images to use is set in `src/config.py`.
