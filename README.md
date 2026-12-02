# Recovering Images from Incomplete Fourier Information

DIP course project by Kausheya Roy (2024101085) and Mohammed Raza (2024111015).

If you only have the Fourier magnitude of an image, you have lost the phase, and an inverse FFT of the magnitude alone gives garbage. This project tries to get the image back anyway with two classic iterative algorithms, Error Reduction (ER) and Hybrid Input-Output (HIO), and then asks how much the result depends on the starting phase, the constraints, missing coefficients and, finally, a Total Variation prior (ADMM, after Chang, Lou, Ng and Zeng 2016).

Everything is written from scratch with NumPy. We ran it on 38 images at 64 x 64, with 5 or 10 random starts each.

## Links

- [Slides](slides/slides.pdf)

- [Report](report.pdf)

- Github repository: [Code](https://github.com/Kausheya2006/Image-recovery-from-incomplete-FT.git)

- AI-usage : 
  - Used chatGPT to understand theory : [Chat-link](https://chatgpt.com/share/6b106792-9330-83ee-9712-9d5e6e9c2a18)
  - Used Claude-code (Sonnet-5.5-Medium) to generate code for the project.

## Individual contributions

**Kausheya Roy** (2024101085)
- the base codebase
- comparison of the reconstruction algorithms, Error Reduction (ER) and Hybrid Input-Output (HIO)
- the effect of the phase initialization
- the role of the spatial-domain constraints (non-negativity, known support, oversampling by zero padding)
- the report

**Mohammed Raza** (2024111015)
- reconstruction under incomplete Fourier measurements (low-pass, high-pass and random masks)
- the Total Variation regularized extension (ADMM with and without the TV term)
- the presentation slides

## What we found

- ER almost never recovers the image (0.8% of runs), HIO does in 61.6%.
- HIO needs the known support and at least 2x zero padding. A support that is only 4 pixels too big already drops success from 59% to 15%.
- Beta around 0.5 to 0.7 works best, not the usual 0.9.
- Several random restarts raise the success rate from 62% to 84%, and picking the run with the lowest Fourier error works well when the data is complete.
- Missing coefficients hurt a lot. Low-pass degrades gradually, random coefficients faster, and high-pass fails.
- TV helps when much of the data is missing and the image is smooth, and hurts on textures and on complete data.

The report is `report.pdf`: a short theory section followed by the full content of `report/results.md` (source: `report/report.tex`). All the numbers, hyperparameters and every reconstructed image (the failures too) are in `report/results.md`. The slides are in `slides/slides.pdf`.

## Setup

```
pip install -r requirements.txt
```

Python 3 with numpy, scipy, pandas, matplotlib, pillow and scikit-image. You also need Jupyter if you want to open the notebooks.

## Running things

```
python src/experiments.py                    # every experiment, results go to results/tables/
python src/experiments.py baseline masks     # only some of them
```

To rebuild the report PDF: `cd report && pdflatex report.tex` (run it twice so that the table of contents is up to date), then copy `report/report.pdf` to the project root.

A full run takes a long time, so every sweep is cached as a csv in `results/tables/`. Delete a csv to rerun just that sweep. By default 3 processes are used, set `N_JOBS=2` (or whatever you like) if your laptop gets hot.

To try something quickly from a notebook or a shell, run it on a few images and skip the cache:

```python
import sys; sys.path.append("src")
import experiments as ex
df = ex.baseline(images=["house"], seeds=[0, 1], cache=False)
```

Which images, seeds and default settings are used is all in `src/config.py`.

## What is where

```
src/
  algorithms.py    ER and HIO
  tv.py            ADMM, with and without the TV term
  masks.py         low-pass, high-pass and random Fourier masks
  metrics.py       MSE, PSNR, SSIM, alignment (shift and 180 degree rotation)
  utils.py         loading, padding, synthetic images
  plots.py         the plotting helpers
  config.py        images, seeds, default settings
  runner.py        runs one reconstruction, or many in parallel, with caching
  experiments.py   one function per experiment (see below)

notebooks/
  ER-HIO-baseline.ipynb   ER and HIO on one image, step by step (start here)
  03_experiments.ipynb    studies 1 to 4 with the plots and observations
  04_tv.ipynb             study 5, Total Variation
images/            the test images, untouched (sources in images/SOURCES.md)
results/           tables/ (one csv per sweep), figures/, arrays/
report/            report.tex (source of ../report.pdf: short theory + everything in results.md), results.md (all results, hyperparameters
                   and every reconstruction), notes.md (our observations), figures/sheets/ (reconstruction sheets used by the PDF)
slides/slides.pdf  the presentation
```

The five studies map to functions in `src/experiments.py`: ER vs HIO and beta (`baseline`, `beta_sweep`), initialization (`initialization`), constraints and support (`constraints`, `loose_support`), incomplete data (`masks`, `masks_er`) and TV (`tv_tuning`, `tv_comparison`, `tv_full_data`).

## Things to know

- A run counts as a success when its SSIM against the original is at least 0.9, after aligning the result (shift and 180 degree rotation, because the magnitude cannot tell those apart). That threshold is our choice, not a standard.
- The data is noise free and the support is exact. Real measurements are neither, so the numbers are the favourable case.
- The TV parameters were tuned on three of the images that are also evaluated, so the TV numbers are a little optimistic.
- Images come from scikit-image and the USC-SIPI database, plus two synthetic shapes.
