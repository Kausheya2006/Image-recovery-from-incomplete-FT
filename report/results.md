# Results: phase retrieval from incomplete Fourier magnitude

Every experiment of the project with its hyperparameters, the result tables, and the reconstructed images of **all** the images, also the ones where the reconstruction failed. Every number comes from the tables in `results/tables/` (one row per run, every seed), the figures are in `results/figures/`.

## 0. How to read this

- Only the **magnitude** of the Fourier transform of a known image is given to the algorithm. It has to recover the image (and the phase).
- Each reconstruction is first **aligned** to the original (best circular shift, and the 180 degree rotation if closer, because a shifted or rotated image has the same Fourier magnitude), then scored against the original with **MSE, PSNR and SSIM**.
- A run is a **success** if the aligned **SSIM >= 0.9** (a threshold chosen by us; the SSIMs are mostly either close to 1 or low, see E1). PSNR is in dB, computed with the image range [0, 1], capped at 100 dB.
- The **Fourier error** is ||  |F(estimate)| - M || / || M || on the measured coefficients. It needs no original, so it is what a real experiment could use to choose between runs.
- In the picture sheets every image is shown with its SSIM (green = success, red = failed).

## 1. Setup

### 1.1 Images (38)

Originals from the USC-SIPI database and scikit-image sample data (sources and licenses: `images/SOURCES.md`), plus two shapes made in code (`letter_F` asymmetric, `disc` symmetric). Converted to grayscale, resized to 64x64, values scaled to [0, 1].

| image | category | file in images/ |
|---|---|---|
| phantom | smooth | skimage/phantom.png |
| cameraman | edges | skimage/camera.png |
| coins | edges | skimage/coins.png |
| horse | binary | skimage/horse.png |
| astronaut | natural | skimage/astronaut.png |
| brick | texture | skimage/brick.png |
| cell | medical | skimage/cell.png |
| cat | natural | skimage/chelsea.png |
| coffee | natural | skimage/coffee.png |
| grass | texture | skimage/grass.png |
| gravel | texture | skimage/gravel.png |
| hubble | sparse | skimage/hubble_deep_field.jpg |
| ihc | medical | skimage/ihc.png |
| microaneurysms | medical | skimage/microaneurysms.png |
| moon | smooth | skimage/moon.png |
| page | edges | skimage/page.png |
| retina | medical | skimage/retina.jpg |
| rocket | natural | skimage/rocket.jpg |
| text | edges | skimage/text.png |
| house | natural | sipi/misc/4.1.05.tiff |
| jelly_beans | natural | sipi/misc/4.1.07.tiff |
| splash | natural | sipi/misc/4.2.01.tiff |
| baboon | natural | sipi/misc/4.2.03.tiff |
| airplane | natural | sipi/misc/4.2.05.tiff |
| sailboat | natural | sipi/misc/4.2.06.tiff |
| peppers | natural | sipi/misc/4.2.07.tiff |
| moon_surface | smooth | sipi/misc/5.1.09.tiff |
| clock | edges | sipi/misc/5.1.12.tiff |
| chemical_plant | edges | sipi/misc/5.1.13.tiff |
| couple | natural | sipi/misc/5.2.08.tiff |
| stream_bridge | natural | sipi/misc/5.2.10.tiff |
| texture_1_1_01 | texture | sipi/textures/1.1.01.tiff |
| texture_1_4_01 | texture | sipi/textures/1.4.01.tiff |
| texture_1_5_02 | texture | sipi/textures/1.5.02.tiff |
| aerial | aerial | sipi/aerials/2.1.01.tiff |
| aerial_2_2_01 | aerial | sipi/aerials/2.2.01.tiff |
| letter_F | synthetic | made in code |
| disc | synthetic | made in code |

### 1.2 Settings of one run

| setting | default | meaning |
|---|---|---|
| image | house | which image |
| size | 64 | images are resized to size x size (not square images are squeezed) |
| algorithm | hio | hio / er / admm / tv |
| beta | 0.9 | HIO feedback parameter |
| seed | 0 | seed of the random initial phase (and of the random mask) |
| init | random | initial phase: zero or random |
| pad_factor | 2 | zero padding: canvas = pad_factor x image size |
| nonneg | True | non-negativity constraint on / off |
| use_support | True | known support (the image region) on / off |
| margin | 0 | pixels the support is grown by |
| mask_kind | full | which Fourier coefficients are measured |
| keep | 1.0 | fraction of the coefficients measured |
| n_iter | 1000 | maximum number of iterations |
| tol | 0.001 | stop when the Fourier error is below this |
| patience | None | stop when the error did not improve by 1% in this many iterations (ER uses 100, the others none) |
| lam | 10.0 | ADMM: weight of the data term |
| rho1 | 1.0 | ADMM penalty for z = Fu |
| rho2 | 1.0 | ADMM penalty for v = u |
| rho3 | 1.0 | ADMM penalty for p = grad u |

### 1.3 Algorithms

- **ER** (error reduction): inverse FFT, set pixels outside the support / negative pixels to 0, FFT, put the measured magnitude back and keep the phase.
- **HIO** (hybrid input-output): same, but pixels that break the constraints become `g_old - beta * g'` instead of 0.
- **ADMM / TV**: ADMM for `min TV(u) + lam/2 || |Fu| - b ||^2` with `0 <= u <= 1` inside the support; `admm` is the same solver without the TV term.
- Seeds: 10 random starts where restarts are compared (E1, E2), 5 for the other experiments.

## 1b. Summary of the findings

- **HIO works, ER (almost) never does.** Over all 38 images, HIO recovers the image (SSIM >= 0.9) in 62% of the runs, ER in 0.8% (3 of 380 runs).
- **It depends strongly on the image.** 13 images succeed for all 10 seeds (aerial, cameraman, coffee, couple, disc, grass, gravel, horse, hubble, ihc, letter F, microaneurysms, peppers). 6 never succeed in any seed (chemical plant, clock, jelly beans, phantom, rocket, texture 1.4.01). The rest depend on the random start.
- **Random restarts help and the Fourier error can choose between them.** The success rate goes from 62% with one start to 72%, 79% and 84% with the best of 2, 5 and 10 starts. For every image where at least one of the 10 seeds works, the run with the lowest Fourier error was a successful one.
- **The constraints must be right.** Known support and non-negativity are both needed, with at least 2x zero padding (success 59% at 2x, 79% at 3x). A support that is only 4 pixels too large (6% of the image width) already cuts the success rate from 59% to 15%.
- **Incomplete magnitudes.** Low-pass data degrades gradually (blurry results), random coefficients degrade sharply, high-pass data fails completely. With 80% of the low-pass coefficients the success rate is 47%, with 20% it is 2%.
- **TV regularisation** raises the mean SSIM for severely incomplete data (for example 0.25 for HIO and 0.39 for TV with 40% random coefficients), mainly for smooth and medical images. It hurts textured images, and it hurts when the data is complete. The success rate stays low in all of these conditions (at most 12%).

## 2. Experiments

### E1. ER vs HIO

Both algorithms with the same settings on every image.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| algorithm | HIO, beta = 0.9 (ER: stops after 100 iterations without improvement) |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| zero padding | 2x |
| constraints | known support + non-negativity |
| algorithms | ER, HIO |
| seeds | 10 random starts (0-9) |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| ER | 380 | 0.8% | 0.375 | 18.5 | 429 |
| HIO | 380 | 61.6% | 0.848 | 41.6 | 687 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | ER | HIO |
|---|---|---|
| smooth | 0% | 47% |
| edges | 0% | 42% |
| texture | 5% | 68% |
| natural | 0% | 57% |
| aerial | 0% | 55% |
| medical | 0% | 72% |
| sparse | 0% | 100% |
| binary | 0% | 100% |
| synthetic | 0% | 100% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| ER | 0 | 1 | 2 | 35 |
| HIO | 20 | 8 | 5 | 5 |

![mean SSIM per image (error bars: std over the seeds)](../results/figures/e1_ssim.png)
*mean SSIM per image (error bars: std over the seeds)*

![Fourier error against the iteration (house)](../results/figures/e1_convergence.png)
*Fourier error against the iteration (house)*

**Observations**

- ER stalls: its mean SSIM is 0.37 and its mean PSNR 18.5 dB, its best run in the whole experiment reaches SSIM 0.94. HIO has a mean SSIM of 0.85 and a mean PSNR of 41.6 dB. ER stops after 429 iterations on average (stalled), HIO runs that succeed need 492 iterations, the ones that fail use all 1000.
- HIO results are mostly either perfect or bad: 57% of the runs have SSIM >= 0.99 and 17% are below 0.6, but 27% are in between. Those in-between runs are often partly correct, look at the pictures below (red numbers).
- Success rate of HIO by image type: binary 100% (1 image), sparse 100% (1), synthetic 100% (2), medical 72%, texture 68%, natural 57%, aerial 55%, smooth 47%, edges 42%. The first three groups have very few images.
- 13 images succeed for all 10 seeds, 6 images never succeed, and 19 images succeed for some seeds only (for example astronaut 80%, house 70%, coins 20%, baboon 10%).

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | ER | HIO |
|---|---|---|---|
| phantom | smooth | 0% (0.23) | 0% (0.61) |
| cameraman | edges | 0% (0.26) | 100% (1.00) |
| coins | edges | 0% (0.39) | 20% (0.77) |
| horse | binary | 0% (0.27) | 100% (1.00) |
| astronaut | natural | 0% (0.18) | 80% (0.85) |
| brick | texture | 0% (0.44) | 40% (0.84) |
| cell | medical | 0% (0.33) | 30% (0.79) |
| cat | natural | 0% (0.38) | 90% (0.98) |
| coffee | natural | 0% (0.22) | 100% (1.00) |
| grass | texture | 0% (0.35) | 100% (1.00) |
| gravel | texture | 0% (0.28) | 100% (1.00) |
| hubble | sparse | 0% (0.27) | 100% (1.00) |
| ihc | medical | 0% (0.42) | 100% (1.00) |
| microaneurysms | medical | 0% (0.76) | 100% (0.99) |
| moon | smooth | 0% (0.59) | 50% (0.84) |
| page | edges | 0% (0.37) | 40% (0.81) |
| retina | medical | 0% (0.62) | 60% (0.88) |
| rocket | natural | 0% (0.37) | 0% (0.55) |
| text | edges | 0% (0.37) | 90% (0.96) |
| house | natural | 0% (0.32) | 70% (0.81) |
| jelly_beans | natural | 0% (0.38) | 0% (0.67) |
| splash | natural | 0% (0.30) | 10% (0.54) |
| baboon | natural | 0% (0.44) | 10% (0.43) |
| airplane | natural | 0% (0.29) | 50% (0.89) |
| sailboat | natural | 0% (0.30) | 50% (0.79) |
| peppers | natural | 0% (0.39) | 100% (1.00) |
| moon_surface | smooth | 0% (0.41) | 90% (0.94) |
| clock | edges | 0% (0.24) | 0% (0.76) |
| chemical_plant | edges | 0% (0.33) | 0% (0.54) |
| couple | natural | 0% (0.48) | 100% (1.00) |
| stream_bridge | natural | 0% (0.22) | 80% (0.90) |
| texture_1_1_01 | texture | 0% (0.31) | 90% (0.94) |
| texture_1_4_01 | texture | 0% (0.52) | 0% (0.56) |
| texture_1_5_02 | texture | 30% (0.85) | 80% (0.96) |
| aerial | aerial | 0% (0.32) | 100% (1.00) |
| aerial_2_2_01 | aerial | 0% (0.30) | 10% (0.66) |
| letter_F | synthetic | 0% (0.36) | 100% (1.00) |
| disc | synthetic | 0% (0.38) | 100% (1.00) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: ER, HIO.

*smooth: phantom, moon, moon_surface*

![e1 smooth](sheets/e1_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e1 edges](sheets/e1_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e1 texture](sheets/e1_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e1 natural](sheets/e1_natural.png)

*aerial: aerial, aerial_2_2_01*

![e1 aerial](sheets/e1_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e1 medical](sheets/e1_medical.png)

*sparse: hubble*

![e1 sparse](sheets/e1_sparse.png)

*binary: horse*

![e1 binary](sheets/e1_binary.png)

*synthetic: letter_F, disc*

![e1 synthetic](sheets/e1_synthetic.png)

### E1b. The HIO feedback parameter beta

HIO with different beta.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| algorithm | HIO, beta = 0.9 (ER: stops after 100 iterations without improvement) |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| zero padding | 2x |
| constraints | known support + non-negativity |
| beta | [0.1, 0.3, 0.5, 0.7, 0.9, 1.0] |
| seeds | 5 random starts |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| beta=0.1 | 190 | 57.9% | 0.838 | 36.9 | 914 |
| beta=0.3 | 190 | 69.5% | 0.902 | 43.3 | 713 |
| beta=0.5 | 190 | 73.7% | 0.913 | 45.2 | 622 |
| beta=0.7 | 190 | 73.2% | 0.898 | 44.8 | 634 |
| beta=0.9 | 190 | 58.9% | 0.842 | 40.8 | 702 |
| beta=1.0 | 190 | 52.1% | 0.817 | 38.8 | 728 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | beta=0.1 | beta=0.3 | beta=0.5 | beta=0.7 | beta=0.9 | beta=1.0 |
|---|---|---|---|---|---|---|
| smooth | 47% | 67% | 67% | 67% | 40% | 27% |
| edges | 37% | 50% | 47% | 43% | 33% | 27% |
| texture | 73% | 80% | 83% | 77% | 67% | 63% |
| natural | 57% | 72% | 75% | 77% | 55% | 48% |
| aerial | 50% | 60% | 70% | 60% | 50% | 50% |
| medical | 40% | 50% | 75% | 85% | 75% | 70% |
| sparse | 100% | 100% | 100% | 100% | 100% | 100% |
| binary | 100% | 100% | 100% | 100% | 100% | 100% |
| synthetic | 100% | 100% | 100% | 100% | 100% | 80% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| beta=0.1 | 19 | 6 | 9 | 4 |
| beta=0.3 | 23 | 6 | 7 | 2 |
| beta=0.5 | 25 | 6 | 5 | 2 |
| beta=0.7 | 25 | 4 | 7 | 2 |
| beta=0.9 | 19 | 8 | 7 | 4 |
| beta=1.0 | 16 | 6 | 10 | 6 |

![success rate against beta](../results/figures/e1_beta.png)
*success rate against beta*

**Observations**

- The best beta is about 0.5 to 0.7, not the usual 0.9: success rate 58% (beta 0.1), 70% (0.3), 74% (0.5), 73% (0.7), 59% (0.9), 52% (1.0). It falls on both sides: a very small beta gives too little feedback (beta 0.1 needs 914 iterations on average, close to the 1000 limit), a large beta is less stable.
- Only 5 seeds per image are used here, so the difference between 0.5 and 0.7 is within the noise.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | beta=0.1 | beta=0.3 | beta=0.5 | beta=0.7 | beta=0.9 | beta=1.0 |
|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.65) | 0% (0.66) | 0% (0.66) | 0% (0.58) | 0% (0.62) | 0% (0.60) |
| cameraman | edges | 100% (0.99) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| coins | edges | 20% (0.73) | 60% (0.88) | 40% (0.83) | 40% (0.83) | 0% (0.73) | 0% (0.67) |
| horse | binary | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| astronaut | natural | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 60% (0.70) | 100% (1.00) |
| brick | texture | 100% (0.96) | 100% (0.98) | 100% (0.99) | 60% (0.87) | 40% (0.84) | 20% (0.82) |
| cell | medical | 0% (0.64) | 20% (0.86) | 60% (0.91) | 60% (0.87) | 40% (0.75) | 20% (0.66) |
| cat | natural | 100% (0.96) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 80% (0.97) | 40% (0.88) |
| coffee | natural | 100% (0.95) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (0.99) |
| grass | texture | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| gravel | texture | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 80% (0.93) |
| hubble | sparse | 100% (0.99) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| ihc | medical | 60% (0.82) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| microaneurysms | medical | 80% (0.95) | 60% (0.95) | 100% (0.97) | 100% (0.97) | 100% (0.99) | 100% (0.99) |
| moon | smooth | 60% (0.92) | 100% (0.99) | 100% (1.00) | 100% (1.00) | 40% (0.80) | 20% (0.73) |
| page | edges | 0% (0.41) | 40% (0.84) | 20% (0.86) | 20% (0.82) | 20% (0.78) | 0% (0.70) |
| retina | medical | 20% (0.77) | 20% (0.79) | 40% (0.83) | 80% (0.93) | 60% (0.88) | 60% (0.88) |
| rocket | natural | 0% (0.47) | 0% (0.54) | 0% (0.66) | 20% (0.74) | 0% (0.60) | 0% (0.62) |
| text | edges | 100% (0.96) | 100% (0.99) | 100% (1.00) | 100% (1.00) | 80% (0.93) | 60% (0.87) |
| house | natural | 80% (0.88) | 100% (0.99) | 100% (1.00) | 100% (0.98) | 80% (0.89) | 80% (0.87) |
| jelly_beans | natural | 0% (0.58) | 0% (0.67) | 0% (0.57) | 20% (0.70) | 0% (0.67) | 0% (0.68) |
| splash | natural | 0% (0.66) | 60% (0.79) | 40% (0.73) | 60% (0.80) | 20% (0.62) | 0% (0.58) |
| baboon | natural | 40% (0.65) | 60% (0.78) | 60% (0.75) | 20% (0.49) | 20% (0.49) | 40% (0.61) |
| airplane | natural | 20% (0.78) | 80% (0.94) | 100% (0.99) | 80% (0.95) | 60% (0.91) | 20% (0.87) |
| sailboat | natural | 40% (0.91) | 40% (0.92) | 80% (0.97) | 100% (1.00) | 40% (0.84) | 20% (0.62) |
| peppers | natural | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| moon_surface | smooth | 80% (0.96) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 80% (0.88) | 60% (0.80) |
| clock | edges | 0% (0.78) | 0% (0.76) | 20% (0.81) | 0% (0.75) | 0% (0.74) | 0% (0.71) |
| chemical_plant | edges | 0% (0.46) | 0% (0.56) | 0% (0.60) | 0% (0.48) | 0% (0.56) | 0% (0.52) |
| couple | natural | 100% (0.99) | 100% (0.99) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| stream_bridge | natural | 60% (0.94) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 60% (0.79) | 20% (0.60) |
| texture_1_1_01 | texture | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 80% (0.89) | 100% (1.00) |
| texture_1_4_01 | texture | 0% (0.61) | 0% (0.70) | 20% (0.80) | 0% (0.69) | 0% (0.56) | 0% (0.59) |
| texture_1_5_02 | texture | 40% (0.86) | 80% (0.95) | 80% (0.95) | 100% (1.00) | 80% (0.96) | 80% (0.95) |
| aerial | aerial | 100% (0.99) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| aerial_2_2_01 | aerial | 0% (0.64) | 20% (0.77) | 40% (0.83) | 20% (0.70) | 0% (0.63) | 0% (0.65) |
| letter_F | synthetic | 100% (0.99) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 60% (0.67) |
| disc | synthetic | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: beta=0.1, beta=0.3, beta=0.5, beta=0.7, beta=0.9, beta=1.0.

*smooth: phantom, moon, moon_surface*

![e1b smooth](sheets/e1b_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e1b edges](sheets/e1b_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e1b texture](sheets/e1b_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e1b natural](sheets/e1b_natural.png)

*aerial: aerial, aerial_2_2_01*

![e1b aerial](sheets/e1b_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e1b medical](sheets/e1b_medical.png)

*sparse: hubble*

![e1b sparse](sheets/e1b_sparse.png)

*binary: horse*

![e1b binary](sheets/e1b_binary.png)

*synthetic: letter_F, disc*

![e1b synthetic](sheets/e1b_synthetic.png)


### E2. Phase initialization

Zero phase, one random phase, and several random restarts (the run with the lowest Fourier error of N random starts is kept). Each random result is one seed; 'best of N' splits the seeds into groups of N. The pictures show the first seed / the first group.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| algorithm | HIO, beta = 0.9 (ER: stops after 100 iterations without improvement) |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| zero padding | 2x |
| constraints | known support + non-negativity |
| initial phase | zero, random |
| restarts N | 1, 2, 5, 10 (chosen by the lowest Fourier error) |
| seeds | 10 random starts |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| HIO zero | 38 | 60.5% | 0.849 | 42.2 | 653 |
| HIO 1 random | 380 | 61.6% | 0.848 | 41.6 | 687 |
| HIO best of 5 | 76 | 78.9% | 0.924 | 47.4 | 645 |
| HIO best of 10 | 38 | 84.2% | 0.948 | 49.1 | 594 |
| ER zero | 38 | 0.0% | 0.388 | 18.5 | 422 |
| ER 1 random | 380 | 0.8% | 0.375 | 18.5 | 429 |
| ER best of 5 | 76 | 2.6% | 0.429 | 19.6 | 477 |
| ER best of 10 | 38 | 2.6% | 0.463 | 20.2 | 487 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | HIO zero | HIO 1 random | HIO best of 5 | HIO best of 10 | ER zero | ER 1 random | ER best of 5 | ER best of 10 |
|---|---|---|---|---|---|---|---|---|
| smooth | 33% | 47% | 67% | 67% | 0% | 0% | 0% | 0% |
| edges | 33% | 42% | 58% | 67% | 0% | 0% | 0% | 0% |
| texture | 67% | 68% | 83% | 83% | 0% | 5% | 17% | 17% |
| natural | 69% | 57% | 77% | 85% | 0% | 0% | 0% | 0% |
| aerial | 50% | 55% | 75% | 100% | 0% | 0% | 0% | 0% |
| medical | 50% | 72% | 100% | 100% | 0% | 0% | 0% | 0% |
| sparse | 100% | 100% | 100% | 100% | 0% | 0% | 0% | 0% |
| binary | 100% | 100% | 100% | 100% | 0% | 0% | 0% | 0% |
| synthetic | 100% | 100% | 100% | 100% | 0% | 0% | 0% | 0% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| HIO zero | 23 | 0 | 9 | 6 |
| HIO 1 random | 20 | 8 | 5 | 5 |
| HIO best of 5 | 28 | 4 | 5 | 1 |
| HIO best of 10 | 32 | 0 | 5 | 1 |
| ER zero | 0 | 0 | 3 | 35 |
| ER 1 random | 0 | 1 | 2 | 35 |
| ER best of 5 | 1 | 0 | 3 | 34 |
| ER best of 10 | 1 | 0 | 7 | 30 |

![success rate per image: zero phase, and N random restarts](../results/figures/e2_restarts.png)
*success rate per image: zero phase, and N random restarts*

![mean success rate: zero phase, and N random restarts](../results/figures/e2_restarts_mean.png)
*mean success rate: zero phase, and N random restarts*

**Observations**

- Zero phase and one random phase are equivalent for HIO (60.5% for zero phase, which is a single deterministic run per image, and 61.6% averaged over the random seeds). ER fails with both (0% and 0.8%).
- Restarts: the success rate is 61.6% with one start, 71.6% with the best of 2, 78.9% with the best of 5 and 84.2% with the best of 10.
- 32 of the 38 images have at least one successful seed among the 10. For all 32, the run with the lowest Fourier error was a successful run, so the restarts can be chosen without knowing the original (the measurements here are noise free). The other 6 images never succeed, whatever the seed.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | HIO zero | HIO 1 random | HIO best of 5 | HIO best of 10 | ER zero | ER 1 random | ER best of 5 | ER best of 10 |
|---|---|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.61) | 0% (0.61) | 0% (0.63) | 0% (0.60) | 0% (0.15) | 0% (0.23) | 0% (0.25) | 0% (0.28) |
| cameraman | edges | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.12) | 0% (0.26) | 0% (0.36) | 0% (0.41) |
| coins | edges | 0% (0.88) | 20% (0.77) | 50% (0.91) | 100% (0.92) | 0% (0.46) | 0% (0.39) | 0% (0.47) | 0% (0.47) |
| horse | binary | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.24) | 0% (0.27) | 0% (0.39) | 0% (0.40) |
| astronaut | natural | 100% (1.00) | 80% (0.85) | 100% (1.00) | 100% (1.00) | 0% (0.39) | 0% (0.18) | 0% (0.23) | 0% (0.25) |
| brick | texture | 100% (1.00) | 40% (0.84) | 100% (1.00) | 100% (1.00) | 0% (0.44) | 0% (0.44) | 0% (0.48) | 0% (0.52) |
| cell | medical | 0% (0.74) | 30% (0.79) | 100% (0.98) | 100% (1.00) | 0% (0.36) | 0% (0.33) | 0% (0.32) | 0% (0.33) |
| cat | natural | 100% (1.00) | 90% (0.98) | 100% (1.00) | 100% (1.00) | 0% (0.55) | 0% (0.38) | 0% (0.39) | 0% (0.41) |
| coffee | natural | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.39) | 0% (0.22) | 0% (0.32) | 0% (0.34) |
| grass | texture | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.36) | 0% (0.35) | 0% (0.37) | 0% (0.37) |
| gravel | texture | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.36) | 0% (0.28) | 0% (0.28) | 0% (0.29) |
| hubble | sparse | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.23) | 0% (0.27) | 0% (0.26) | 0% (0.25) |
| ihc | medical | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.36) | 0% (0.42) | 0% (0.44) | 0% (0.56) |
| microaneurysms | medical | 100% (1.00) | 100% (0.99) | 100% (1.00) | 100% (1.00) | 0% (0.77) | 0% (0.76) | 0% (0.76) | 0% (0.75) |
| moon | smooth | 0% (0.64) | 50% (0.84) | 100% (1.00) | 100% (1.00) | 0% (0.56) | 0% (0.59) | 0% (0.62) | 0% (0.63) |
| page | edges | 0% (0.70) | 40% (0.81) | 100% (1.00) | 100% (1.00) | 0% (0.28) | 0% (0.37) | 0% (0.50) | 0% (0.65) |
| retina | medical | 0% (0.74) | 60% (0.88) | 100% (1.00) | 100% (1.00) | 0% (0.67) | 0% (0.62) | 0% (0.66) | 0% (0.68) |
| rocket | natural | 0% (0.44) | 0% (0.55) | 0% (0.61) | 0% (0.71) | 0% (0.31) | 0% (0.37) | 0% (0.49) | 0% (0.59) |
| text | edges | 100% (1.00) | 90% (0.96) | 100% (1.00) | 100% (1.00) | 0% (0.34) | 0% (0.37) | 0% (0.40) | 0% (0.42) |
| house | natural | 100% (1.00) | 70% (0.81) | 100% (1.00) | 100% (1.00) | 0% (0.34) | 0% (0.32) | 0% (0.44) | 0% (0.49) |
| jelly_beans | natural | 0% (0.81) | 0% (0.67) | 0% (0.81) | 0% (0.87) | 0% (0.39) | 0% (0.38) | 0% (0.38) | 0% (0.41) |
| splash | natural | 0% (0.45) | 10% (0.54) | 50% (0.64) | 100% (0.99) | 0% (0.34) | 0% (0.30) | 0% (0.33) | 0% (0.36) |
| baboon | natural | 0% (0.34) | 10% (0.43) | 50% (0.68) | 100% (1.00) | 0% (0.42) | 0% (0.44) | 0% (0.38) | 0% (0.38) |
| airplane | natural | 100% (0.99) | 50% (0.89) | 100% (0.97) | 100% (0.98) | 0% (0.37) | 0% (0.29) | 0% (0.36) | 0% (0.39) |
| sailboat | natural | 100% (1.00) | 50% (0.79) | 100% (1.00) | 100% (1.00) | 0% (0.17) | 0% (0.30) | 0% (0.34) | 0% (0.37) |
| peppers | natural | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.38) | 0% (0.39) | 0% (0.46) | 0% (0.48) |
| moon_surface | smooth | 100% (1.00) | 90% (0.94) | 100% (1.00) | 100% (1.00) | 0% (0.42) | 0% (0.41) | 0% (0.41) | 0% (0.42) |
| clock | edges | 0% (0.72) | 0% (0.76) | 0% (0.79) | 0% (0.81) | 0% (0.44) | 0% (0.24) | 0% (0.35) | 0% (0.37) |
| chemical_plant | edges | 0% (0.38) | 0% (0.54) | 0% (0.64) | 0% (0.60) | 0% (0.35) | 0% (0.33) | 0% (0.37) | 0% (0.33) |
| couple | natural | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.37) | 0% (0.48) | 0% (0.55) | 0% (0.56) |
| stream_bridge | natural | 100% (1.00) | 80% (0.90) | 100% (1.00) | 100% (1.00) | 0% (0.47) | 0% (0.22) | 0% (0.26) | 0% (0.40) |
| texture_1_1_01 | texture | 100% (1.00) | 90% (0.94) | 100% (1.00) | 100% (1.00) | 0% (0.34) | 0% (0.31) | 0% (0.34) | 0% (0.34) |
| texture_1_4_01 | texture | 0% (0.49) | 0% (0.56) | 0% (0.58) | 0% (0.64) | 0% (0.48) | 0% (0.52) | 0% (0.56) | 0% (0.63) |
| texture_1_5_02 | texture | 0% (0.77) | 80% (0.96) | 100% (1.00) | 100% (1.00) | 0% (0.65) | 30% (0.85) | 100% (0.93) | 100% (0.94) |
| aerial | aerial | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.34) | 0% (0.32) | 0% (0.42) | 0% (0.43) |
| aerial_2_2_01 | aerial | 0% (0.59) | 10% (0.66) | 50% (0.88) | 100% (0.94) | 0% (0.34) | 0% (0.30) | 0% (0.40) | 0% (0.41) |
| letter_F | synthetic | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.58) | 0% (0.36) | 0% (0.49) | 0% (0.63) |
| disc | synthetic | 100% (1.00) | 100% (1.00) | 100% (1.00) | 100% (1.00) | 0% (0.20) | 0% (0.38) | 0% (0.56) | 0% (0.62) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: HIO zero, HIO 1 random, HIO best of 5, HIO best of 10, ER zero, ER 1 random, ER best of 5, ER best of 10.

*smooth: phantom, moon, moon_surface*

![e2 smooth](sheets/e2_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e2 edges](sheets/e2_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e2 texture](sheets/e2_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e2 natural](sheets/e2_natural.png)

*aerial: aerial, aerial_2_2_01*

![e2 aerial](sheets/e2_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e2 medical](sheets/e2_medical.png)

*sparse: hubble*

![e2 sparse](sheets/e2_sparse.png)

*binary: horse*

![e2 binary](sheets/e2_binary.png)

*synthetic: letter_F, disc*

![e2 synthetic](sheets/e2_synthetic.png)

### E3. Spatial constraints and oversampling

Constraints: none, NN = non-negativity only, S = known support only, NN+S = both. Oversampling = zero padding ratio (1.0 = no padding, then the support is the whole array and constrains nothing). HIO.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| algorithm | HIO, beta = 0.9 (ER: stops after 100 iterations without improvement) |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| constraints | none / NN / S / NN+S |
| zero padding | [1.0, 1.5, 2.0, 3.0] |
| seeds | 5 random starts |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| none 1.0x | 190 | 0.0% | 0.046 | 10.0 | 2 |
| none 1.5x | 190 | 0.0% | 0.005 | 6.1 | 2 |
| none 2.0x | 190 | 0.0% | 0.021 | 7.6 | 2 |
| none 3.0x | 190 | 0.0% | -0.038 | 5.5 | 2 |
| NN 1.0x | 190 | 0.0% | 0.204 | 16.1 | 41 |
| NN 1.5x | 190 | 0.5% | 0.099 | 9.3 | 169 |
| NN 2.0x | 190 | 0.0% | 0.087 | 8.0 | 981 |
| NN 3.0x | 190 | 0.0% | 0.051 | 6.9 | 978 |
| S 1.0x | 190 | 0.0% | 0.046 | 10.0 | 2 |
| S 1.5x | 190 | 0.0% | 0.040 | 8.1 | 1000 |
| S 2.0x | 190 | 19.5% | 0.183 | 15.0 | 779 |
| S 3.0x | 190 | 11.6% | -0.025 | 8.2 | 605 |
| NN+S 1.0x | 190 | 0.0% | 0.204 | 16.1 | 41 |
| NN+S 1.5x | 190 | 6.3% | 0.448 | 21.4 | 999 |
| NN+S 2.0x | 190 | 58.9% | 0.842 | 40.8 | 702 |
| NN+S 3.0x | 190 | 78.9% | 0.923 | 46.8 | 531 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | none 1.0x | none 1.5x | none 2.0x | none 3.0x | NN 1.0x | NN 1.5x | NN 2.0x | NN 3.0x | S 1.0x | S 1.5x | S 2.0x | S 3.0x | NN+S 1.0x | NN+S 1.5x | NN+S 2.0x | NN+S 3.0x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smooth | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 27% | 13% | 0% | 0% | 40% | 67% |
| edges | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 13% | 10% | 0% | 0% | 33% | 70% |
| texture | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 27% | 17% | 0% | 10% | 67% | 83% |
| natural | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 23% | 9% | 0% | 0% | 55% | 75% |
| aerial | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 20% | 20% | 0% | 0% | 50% | 80% |
| medical | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 20% | 15% | 0% | 0% | 75% | 85% |
| sparse | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 20% | 0% | 0% | 100% | 100% |
| binary | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 60% | 100% | 100% |
| synthetic | 0% | 0% | 0% | 0% | 0% | 10% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 60% | 100% | 100% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| none 1.0x | 0 | 0 | 1 | 37 |
| none 1.5x | 0 | 0 | 0 | 38 |
| none 2.0x | 0 | 0 | 0 | 38 |
| none 3.0x | 0 | 0 | 0 | 38 |
| NN 1.0x | 0 | 0 | 1 | 37 |
| NN 1.5x | 0 | 0 | 0 | 38 |
| NN 2.0x | 0 | 0 | 1 | 37 |
| NN 3.0x | 0 | 0 | 1 | 37 |
| S 1.0x | 0 | 0 | 1 | 37 |
| S 1.5x | 0 | 0 | 0 | 38 |
| S 2.0x | 0 | 15 | 0 | 23 |
| S 3.0x | 0 | 0 | 0 | 38 |
| NN+S 1.0x | 0 | 0 | 1 | 37 |
| NN+S 1.5x | 1 | 3 | 3 | 31 |
| NN+S 2.0x | 19 | 8 | 7 | 4 |
| NN+S 3.0x | 27 | 6 | 3 | 2 |

![success rate against padding](../results/figures/e3_success.png)
*success rate against padding*

![mean SSIM against padding](../results/figures/e3_ssim.png)
*mean SSIM against padding*

![success rate, constraints x padding](../results/figures/e3_heatmap.png)
*success rate, constraints x padding*

![Fourier error against the iteration (house)](../results/figures/e3_convergence.png)
*Fourier error against the iteration (house)*

**Observations**

- Both constraints are needed. Without constraints, or with non-negativity only, the success rate is 0-1% for every padding ratio. Support alone gives 19% at 2x and 12% at 3x. Both together: 0% (1x), 6% (1.5x), 59% (2x), 79% (3x). The mean SSIM with both constraints is 0.20, 0.45, 0.84, 0.92.
- Without padding (1x) the support is the whole array, so nothing is constrained, and nothing works even with both constraints switched on.
- With both constraints at 2x, binary, sparse and synthetic images succeed 100%, medical 75%, texture 67%, natural 55%, aerial 50%, smooth 40%, edges 33%. At 3x every image type reaches at least 67%.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | none 1.0x | none 1.5x | none 2.0x | none 3.0x | NN 1.0x | NN 1.5x | NN 2.0x | NN 3.0x | S 1.0x | S 1.5x | S 2.0x | S 3.0x | NN+S 1.0x | NN+S 1.5x | NN+S 2.0x | NN+S 3.0x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.02) | 0% (0.01) | 0% (0.03) | 0% (-0.00) | 0% (0.08) | 0% (0.10) | 0% (0.14) | 0% (0.17) | 0% (0.02) | 0% (0.04) | 0% (0.10) | 0% (0.04) | 0% (0.08) | 0% (0.48) | 0% (0.62) | 0% (0.67) |
| cameraman | edges | 0% (0.04) | 0% (0.00) | 0% (0.01) | 0% (-0.03) | 0% (0.10) | 0% (0.06) | 0% (0.07) | 0% (0.06) | 0% (0.04) | 0% (0.06) | 40% (0.31) | 20% (0.08) | 0% (0.10) | 0% (0.44) | 100% (1.00) | 100% (1.00) |
| coins | edges | 0% (0.09) | 0% (-0.00) | 0% (-0.00) | 0% (-0.05) | 0% (0.36) | 0% (0.14) | 0% (0.07) | 0% (0.03) | 0% (0.09) | 0% (-0.03) | 0% (0.12) | 0% (-0.10) | 0% (0.36) | 0% (0.41) | 0% (0.73) | 80% (0.92) |
| horse | binary | 0% (0.04) | 0% (-0.00) | 0% (0.00) | 0% (-0.02) | 0% (0.12) | 0% (0.09) | 0% (0.04) | 0% (0.04) | 0% (0.04) | 0% (0.10) | 0% (0.20) | 0% (-0.17) | 0% (0.12) | 60% (0.69) | 100% (1.00) | 100% (1.00) |
| astronaut | natural | 0% (0.02) | 0% (0.01) | 0% (0.01) | 0% (-0.01) | 0% (0.10) | 0% (0.07) | 0% (0.04) | 0% (0.02) | 0% (0.02) | 0% (0.08) | 40% (0.35) | 0% (-0.08) | 0% (0.10) | 0% (0.27) | 60% (0.70) | 100% (1.00) |
| brick | texture | 0% (0.06) | 0% (-0.01) | 0% (0.02) | 0% (-0.05) | 0% (0.30) | 0% (0.09) | 0% (0.08) | 0% (0.02) | 0% (0.06) | 0% (0.01) | 40% (0.13) | 20% (-0.16) | 0% (0.30) | 0% (0.48) | 40% (0.84) | 100% (0.98) |
| cell | medical | 0% (0.06) | 0% (0.01) | 0% (0.04) | 0% (-0.07) | 0% (0.26) | 0% (0.10) | 0% (0.10) | 0% (0.05) | 0% (0.06) | 0% (-0.03) | 0% (-0.10) | 20% (-0.25) | 0% (0.26) | 0% (0.32) | 40% (0.75) | 60% (0.81) |
| cat | natural | 0% (0.02) | 0% (0.00) | 0% (0.00) | 0% (-0.04) | 0% (0.17) | 0% (0.07) | 0% (0.09) | 0% (0.02) | 0% (0.02) | 0% (0.05) | 40% (0.27) | 20% (0.03) | 0% (0.17) | 0% (0.43) | 80% (0.97) | 100% (1.00) |
| coffee | natural | 0% (0.03) | 0% (0.01) | 0% (0.02) | 0% (-0.04) | 0% (0.13) | 0% (0.06) | 0% (0.05) | 0% (0.03) | 0% (0.03) | 0% (0.11) | 40% (0.34) | 20% (0.12) | 0% (0.13) | 0% (0.49) | 100% (1.00) | 100% (1.00) |
| grass | texture | 0% (0.03) | 0% (-0.01) | 0% (0.01) | 0% (-0.03) | 0% (0.16) | 0% (0.06) | 0% (0.07) | 0% (0.02) | 0% (0.03) | 0% (0.05) | 40% (0.31) | 20% (0.08) | 0% (0.16) | 0% (0.41) | 100% (1.00) | 100% (1.00) |
| gravel | texture | 0% (0.03) | 0% (0.00) | 0% (0.02) | 0% (-0.02) | 0% (0.14) | 0% (0.06) | 0% (0.06) | 0% (0.01) | 0% (0.03) | 0% (0.03) | 40% (0.32) | 20% (0.10) | 0% (0.14) | 0% (0.34) | 100% (1.00) | 100% (1.00) |
| hubble | sparse | 0% (0.04) | 0% (0.02) | 0% (0.04) | 0% (-0.05) | 0% (0.19) | 0% (0.13) | 0% (0.13) | 0% (0.07) | 0% (0.04) | 0% (-0.02) | 0% (0.09) | 20% (0.04) | 0% (0.19) | 0% (0.34) | 100% (1.00) | 100% (1.00) |
| ihc | medical | 0% (0.03) | 0% (-0.00) | 0% (0.00) | 0% (-0.03) | 0% (0.16) | 0% (0.07) | 0% (0.04) | 0% (0.01) | 0% (0.03) | 0% (0.16) | 40% (0.31) | 20% (0.09) | 0% (0.16) | 0% (0.53) | 100% (1.00) | 100% (1.00) |
| microaneurysms | medical | 0% (0.09) | 0% (0.01) | 0% (0.03) | 0% (-0.07) | 0% (0.51) | 0% (0.13) | 0% (0.10) | 0% (0.03) | 0% (0.09) | 0% (0.03) | 40% (0.09) | 20% (-0.19) | 0% (0.51) | 0% (0.75) | 100% (0.99) | 100% (1.00) |
| moon | smooth | 0% (0.08) | 0% (-0.01) | 0% (0.02) | 0% (-0.07) | 0% (0.41) | 0% (0.09) | 0% (0.09) | 0% (0.04) | 0% (0.08) | 0% (-0.01) | 40% (0.09) | 20% (-0.27) | 0% (0.41) | 0% (0.59) | 40% (0.80) | 100% (1.00) |
| page | edges | 0% (0.03) | 0% (0.02) | 0% (0.03) | 0% (-0.04) | 0% (0.24) | 0% (0.08) | 0% (0.03) | 0% (0.04) | 0% (0.03) | 0% (0.10) | 20% (0.18) | 20% (-0.02) | 0% (0.24) | 0% (0.41) | 20% (0.78) | 100% (1.00) |
| retina | medical | 0% (0.06) | 0% (0.02) | 0% (0.07) | 0% (-0.04) | 0% (0.21) | 0% (0.15) | 0% (0.19) | 0% (0.07) | 0% (0.06) | 0% (0.12) | 0% (0.19) | 0% (-0.02) | 0% (0.21) | 0% (0.70) | 60% (0.88) | 80% (0.95) |
| rocket | natural | 0% (0.07) | 0% (-0.00) | 0% (0.05) | 0% (-0.10) | 0% (0.23) | 0% (0.14) | 0% (0.10) | 0% (0.04) | 0% (0.07) | 0% (0.01) | 0% (0.01) | 0% (-0.14) | 0% (0.23) | 0% (0.30) | 0% (0.60) | 40% (0.83) |
| text | edges | 0% (0.04) | 0% (0.01) | 0% (0.02) | 0% (-0.03) | 0% (0.20) | 0% (0.07) | 0% (0.07) | 0% (0.01) | 0% (0.04) | 0% (0.01) | 20% (0.20) | 20% (0.05) | 0% (0.20) | 0% (0.39) | 80% (0.93) | 100% (1.00) |
| house | natural | 0% (0.03) | 0% (-0.00) | 0% (0.02) | 0% (-0.04) | 0% (0.13) | 0% (0.07) | 0% (0.04) | 0% (0.02) | 0% (0.03) | 0% (-0.02) | 40% (0.27) | 20% (0.02) | 0% (0.13) | 0% (0.30) | 80% (0.89) | 100% (1.00) |
| jelly_beans | natural | 0% (0.04) | 0% (-0.02) | 0% (-0.00) | 0% (-0.05) | 0% (0.17) | 0% (0.06) | 0% (0.03) | 0% (0.02) | 0% (0.04) | 0% (0.04) | 0% (0.09) | 0% (-0.13) | 0% (0.17) | 0% (0.39) | 0% (0.67) | 20% (0.82) |
| splash | natural | 0% (0.03) | 0% (0.01) | 0% (0.04) | 0% (-0.06) | 0% (0.14) | 0% (0.11) | 0% (0.06) | 0% (0.02) | 0% (0.03) | 0% (0.01) | 0% (0.10) | 0% (0.04) | 0% (0.14) | 0% (0.28) | 20% (0.62) | 0% (0.49) |
| baboon | natural | 0% (0.07) | 0% (0.02) | 0% (0.04) | 0% (-0.03) | 0% (0.22) | 0% (0.11) | 0% (0.06) | 0% (0.02) | 0% (0.07) | 0% (0.03) | 0% (-0.01) | 20% (0.04) | 0% (0.22) | 0% (0.42) | 20% (0.49) | 60% (0.75) |
| airplane | natural | 0% (0.03) | 0% (-0.01) | 0% (0.01) | 0% (-0.03) | 0% (0.14) | 0% (0.06) | 0% (0.04) | 0% (0.02) | 0% (0.03) | 0% (0.04) | 20% (0.29) | 0% (0.07) | 0% (0.14) | 0% (0.33) | 60% (0.91) | 60% (0.92) |
| sailboat | natural | 0% (0.03) | 0% (0.00) | 0% (0.02) | 0% (-0.03) | 0% (0.14) | 0% (0.08) | 0% (0.05) | 0% (0.02) | 0% (0.03) | 0% (0.03) | 20% (0.31) | 0% (-0.10) | 0% (0.14) | 0% (0.35) | 40% (0.84) | 100% (1.00) |
| peppers | natural | 0% (0.04) | 0% (-0.01) | 0% (0.02) | 0% (-0.03) | 0% (0.16) | 0% (0.06) | 0% (0.08) | 0% (0.03) | 0% (0.04) | 0% (0.06) | 40% (0.30) | 0% (-0.17) | 0% (0.16) | 0% (0.47) | 100% (1.00) | 100% (1.00) |
| moon_surface | smooth | 0% (0.05) | 0% (-0.02) | 0% (0.02) | 0% (-0.05) | 0% (0.22) | 0% (0.08) | 0% (0.05) | 0% (0.03) | 0% (0.05) | 0% (0.05) | 40% (0.24) | 20% (-0.02) | 0% (0.22) | 0% (0.46) | 80% (0.88) | 100% (1.00) |
| clock | edges | 0% (0.03) | 0% (-0.01) | 0% (0.02) | 0% (-0.06) | 0% (0.15) | 0% (0.06) | 0% (0.04) | 0% (0.02) | 0% (0.03) | 0% (0.06) | 0% (0.20) | 0% (0.01) | 0% (0.15) | 0% (0.40) | 0% (0.74) | 40% (0.84) |
| chemical_plant | edges | 0% (0.03) | 0% (0.00) | 0% (0.00) | 0% (-0.03) | 0% (0.13) | 0% (0.07) | 0% (0.03) | 0% (0.02) | 0% (0.03) | 0% (0.10) | 0% (0.16) | 0% (0.04) | 0% (0.13) | 0% (0.35) | 0% (0.56) | 0% (0.53) |
| couple | natural | 0% (0.05) | 0% (0.02) | 0% (0.02) | 0% (-0.04) | 0% (0.18) | 0% (0.08) | 0% (0.04) | 0% (0.02) | 0% (0.05) | 0% (0.11) | 40% (0.29) | 20% (0.05) | 0% (0.18) | 0% (0.56) | 100% (1.00) | 100% (1.00) |
| stream_bridge | natural | 0% (0.04) | 0% (0.01) | 0% (0.02) | 0% (-0.03) | 0% (0.16) | 0% (0.08) | 0% (0.04) | 0% (0.01) | 0% (0.04) | 0% (-0.00) | 20% (0.19) | 20% (0.06) | 0% (0.16) | 0% (0.23) | 60% (0.79) | 100% (1.00) |
| texture_1_1_01 | texture | 0% (0.02) | 0% (-0.00) | 0% (0.02) | 0% (-0.02) | 0% (0.12) | 0% (0.06) | 0% (0.03) | 0% (0.01) | 0% (0.02) | 0% (0.07) | 20% (0.21) | 20% (0.08) | 0% (0.12) | 0% (0.36) | 80% (0.89) | 100% (1.00) |
| texture_1_4_01 | texture | 0% (0.04) | 0% (0.01) | 0% (0.03) | 0% (-0.04) | 0% (0.21) | 0% (0.08) | 0% (0.06) | 0% (0.03) | 0% (0.04) | 0% (-0.01) | 0% (0.05) | 0% (-0.13) | 0% (0.21) | 0% (0.35) | 0% (0.56) | 0% (0.72) |
| texture_1_5_02 | texture | 0% (0.13) | 0% (0.03) | 0% (0.01) | 0% (-0.06) | 0% (0.69) | 0% (0.16) | 0% (0.12) | 0% (0.07) | 0% (0.13) | 0% (-0.13) | 20% (-0.08) | 20% (-0.34) | 0% (0.69) | 60% (0.89) | 80% (0.96) | 100% (1.00) |
| aerial | aerial | 0% (0.05) | 0% (0.02) | 0% (0.03) | 0% (-0.03) | 0% (0.17) | 0% (0.07) | 0% (0.08) | 0% (0.02) | 0% (0.05) | 0% (0.04) | 40% (0.32) | 20% (0.10) | 0% (0.17) | 0% (0.39) | 100% (1.00) | 100% (1.00) |
| aerial_2_2_01 | aerial | 0% (0.05) | 0% (0.01) | 0% (0.05) | 0% (-0.04) | 0% (0.17) | 0% (0.11) | 0% (0.07) | 0% (0.03) | 0% (0.05) | 0% (0.06) | 0% (0.26) | 20% (0.10) | 0% (0.17) | 0% (0.29) | 0% (0.63) | 60% (0.86) |
| letter_F | synthetic | 0% (0.06) | 0% (0.03) | 0% (0.02) | 0% (0.02) | 0% (0.21) | 0% (0.25) | 0% (0.57) | 0% (0.52) | 0% (0.06) | 0% (0.03) | 0% (0.10) | 0% (0.06) | 0% (0.21) | 40% (0.50) | 100% (1.00) | 100% (1.00) |
| disc | synthetic | 0% (0.02) | 0% (0.02) | 0% (0.02) | 0% (-0.00) | 0% (0.19) | 20% (0.34) | 0% (0.23) | 0% (0.25) | 0% (0.02) | 0% (0.06) | 0% (0.15) | 0% (0.04) | 0% (0.19) | 80% (0.94) | 100% (1.00) | 100% (1.00) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: none 1.0x, none 1.5x, none 2.0x, none 3.0x, NN 1.0x, NN 1.5x, NN 2.0x, NN 3.0x, S 1.0x, S 1.5x, S 2.0x, S 3.0x, NN+S 1.0x, NN+S 1.5x, NN+S 2.0x, NN+S 3.0x.

*smooth: phantom, moon, moon_surface*

![e3 smooth](sheets/e3_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e3 edges](sheets/e3_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e3 texture](sheets/e3_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e3 natural](sheets/e3_natural.png)

*aerial: aerial, aerial_2_2_01*

![e3 aerial](sheets/e3_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e3 medical](sheets/e3_medical.png)

*sparse: hubble*

![e3 sparse](sheets/e3_sparse.png)

*binary: horse*

![e3 binary](sheets/e3_binary.png)

*synthetic: letter_F, disc*

![e3 synthetic](sheets/e3_synthetic.png)

### E3b. Looser support

The support is grown by a margin of pixels in every direction (the canvas is 128x128 and the image 64x64, so +32px means no support at all). HIO.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| algorithm | HIO, beta = 0.9 (ER: stops after 100 iterations without improvement) |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| zero padding | 2x |
| constraints | support grown by the margin + non-negativity |
| margin (pixels) | [0, 2, 4, 8, 16, 32] |
| seeds | 5 random starts |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| +0px | 190 | 58.9% | 0.842 | 40.8 | 702 |
| +2px | 190 | 40.5% | 0.731 | 19.6 | 832 |
| +4px | 190 | 15.3% | 0.622 | 16.7 | 903 |
| +8px | 190 | 1.1% | 0.447 | 13.7 | 960 |
| +16px | 190 | 0.0% | 0.218 | 10.9 | 991 |
| +32px | 190 | 0.0% | 0.087 | 8.0 | 981 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | +0px | +2px | +4px | +8px | +16px | +32px |
|---|---|---|---|---|---|---|
| smooth | 40% | 20% | 0% | 0% | 0% | 0% |
| edges | 33% | 20% | 3% | 0% | 0% | 0% |
| texture | 67% | 47% | 7% | 0% | 0% | 0% |
| natural | 55% | 37% | 15% | 0% | 0% | 0% |
| aerial | 50% | 50% | 20% | 0% | 0% | 0% |
| medical | 75% | 25% | 5% | 0% | 0% | 0% |
| sparse | 100% | 100% | 60% | 0% | 0% | 0% |
| binary | 100% | 100% | 40% | 0% | 0% | 0% |
| synthetic | 100% | 100% | 80% | 20% | 0% | 0% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| +0px | 19 | 8 | 7 | 4 |
| +2px | 11 | 8 | 9 | 10 |
| +4px | 4 | 3 | 12 | 19 |
| +8px | 0 | 1 | 9 | 28 |
| +16px | 0 | 0 | 2 | 36 |
| +32px | 0 | 0 | 1 | 37 |

![success rate against margin](../results/figures/e3b_success.png)
*success rate against margin*

![success rate per image against margin](../results/figures/e3b_heatmap.png)
*success rate per image against margin*

**Observations**

- The exact support is a strong assumption. Success rate: 59% (exact), 41% (+2 pixels), 15% (+4), 1% (+8), 0% (+16 and no support). The image is 64 pixels wide, so +4 pixels is 6%.
- The synthetic images tolerate the most (80% at +4 pixels, 20% at +8), natural images and textures drop faster (natural: 55%, 37%, 15%, 0%).

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | +0px | +2px | +4px | +8px | +16px | +32px |
|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.62) | 0% (0.58) | 0% (0.56) | 0% (0.45) | 0% (0.29) | 0% (0.14) |
| cameraman | edges | 100% (1.00) | 100% (0.94) | 20% (0.84) | 0% (0.33) | 0% (0.10) | 0% (0.07) |
| coins | edges | 0% (0.73) | 0% (0.69) | 0% (0.66) | 0% (0.40) | 0% (0.26) | 0% (0.07) |
| horse | binary | 100% (1.00) | 100% (0.96) | 40% (0.90) | 0% (0.45) | 0% (0.11) | 0% (0.04) |
| astronaut | natural | 60% (0.70) | 60% (0.67) | 80% (0.78) | 0% (0.72) | 0% (0.15) | 0% (0.04) |
| brick | texture | 40% (0.84) | 40% (0.83) | 0% (0.56) | 0% (0.48) | 0% (0.22) | 0% (0.08) |
| cell | medical | 40% (0.75) | 0% (0.50) | 0% (0.46) | 0% (0.29) | 0% (0.19) | 0% (0.10) |
| cat | natural | 80% (0.97) | 100% (0.95) | 20% (0.70) | 0% (0.41) | 0% (0.12) | 0% (0.09) |
| coffee | natural | 100% (1.00) | 100% (0.95) | 20% (0.86) | 0% (0.58) | 0% (0.17) | 0% (0.05) |
| grass | texture | 100% (1.00) | 80% (0.89) | 0% (0.63) | 0% (0.56) | 0% (0.20) | 0% (0.07) |
| gravel | texture | 100% (1.00) | 100% (0.95) | 20% (0.74) | 0% (0.54) | 0% (0.25) | 0% (0.06) |
| hubble | sparse | 100% (1.00) | 100% (0.98) | 60% (0.91) | 0% (0.38) | 0% (0.25) | 0% (0.13) |
| ihc | medical | 100% (1.00) | 40% (0.63) | 0% (0.37) | 0% (0.37) | 0% (0.14) | 0% (0.04) |
| microaneurysms | medical | 100% (0.99) | 20% (0.78) | 0% (0.52) | 0% (0.57) | 0% (0.40) | 0% (0.10) |
| moon | smooth | 40% (0.80) | 0% (0.71) | 0% (0.48) | 0% (0.32) | 0% (0.21) | 0% (0.09) |
| page | edges | 20% (0.78) | 0% (0.31) | 0% (0.32) | 0% (0.16) | 0% (0.09) | 0% (0.03) |
| retina | medical | 60% (0.88) | 40% (0.81) | 20% (0.75) | 0% (0.64) | 0% (0.48) | 0% (0.19) |
| rocket | natural | 0% (0.60) | 0% (0.47) | 0% (0.40) | 0% (0.31) | 0% (0.21) | 0% (0.10) |
| text | edges | 80% (0.93) | 20% (0.77) | 0% (0.48) | 0% (0.47) | 0% (0.18) | 0% (0.07) |
| house | natural | 80% (0.89) | 0% (0.47) | 0% (0.33) | 0% (0.15) | 0% (0.12) | 0% (0.04) |
| jelly_beans | natural | 0% (0.67) | 0% (0.57) | 0% (0.53) | 0% (0.44) | 0% (0.10) | 0% (0.03) |
| splash | natural | 20% (0.62) | 0% (0.42) | 0% (0.39) | 0% (0.30) | 0% (0.20) | 0% (0.06) |
| baboon | natural | 20% (0.49) | 40% (0.54) | 0% (0.35) | 0% (0.34) | 0% (0.26) | 0% (0.06) |
| airplane | natural | 60% (0.91) | 0% (0.76) | 0% (0.60) | 0% (0.19) | 0% (0.09) | 0% (0.04) |
| sailboat | natural | 40% (0.84) | 20% (0.56) | 0% (0.77) | 0% (0.50) | 0% (0.11) | 0% (0.05) |
| peppers | natural | 100% (1.00) | 100% (0.96) | 80% (0.91) | 0% (0.69) | 0% (0.26) | 0% (0.08) |
| moon_surface | smooth | 80% (0.88) | 60% (0.82) | 0% (0.62) | 0% (0.42) | 0% (0.10) | 0% (0.05) |
| clock | edges | 0% (0.74) | 0% (0.70) | 0% (0.61) | 0% (0.23) | 0% (0.12) | 0% (0.04) |
| chemical_plant | edges | 0% (0.56) | 0% (0.52) | 0% (0.42) | 0% (0.18) | 0% (0.07) | 0% (0.03) |
| couple | natural | 100% (1.00) | 60% (0.92) | 0% (0.84) | 0% (0.63) | 0% (0.23) | 0% (0.04) |
| stream_bridge | natural | 60% (0.79) | 0% (0.65) | 0% (0.33) | 0% (0.34) | 0% (0.11) | 0% (0.04) |
| texture_1_1_01 | texture | 80% (0.89) | 60% (0.87) | 20% (0.85) | 0% (0.59) | 0% (0.05) | 0% (0.03) |
| texture_1_4_01 | texture | 0% (0.56) | 0% (0.38) | 0% (0.30) | 0% (0.25) | 0% (0.19) | 0% (0.06) |
| texture_1_5_02 | texture | 80% (0.96) | 0% (0.81) | 0% (0.73) | 0% (0.63) | 0% (0.46) | 0% (0.12) |
| aerial | aerial | 100% (1.00) | 100% (0.95) | 40% (0.85) | 0% (0.65) | 0% (0.27) | 0% (0.08) |
| aerial_2_2_01 | aerial | 0% (0.63) | 0% (0.55) | 0% (0.51) | 0% (0.34) | 0% (0.23) | 0% (0.07) |
| letter_F | synthetic | 100% (1.00) | 100% (1.00) | 80% (0.83) | 40% (0.84) | 0% (0.63) | 0% (0.57) |
| disc | synthetic | 100% (1.00) | 100% (0.98) | 80% (0.93) | 0% (0.84) | 0% (0.66) | 0% (0.23) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: +0px, +2px, +4px, +8px, +16px, +32px.

*smooth: phantom, moon, moon_surface*

![e3b smooth](sheets/e3b_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e3b edges](sheets/e3b_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e3b texture](sheets/e3b_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e3b natural](sheets/e3b_natural.png)

*aerial: aerial, aerial_2_2_01*

![e3b aerial](sheets/e3b_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e3b medical](sheets/e3b_medical.png)

*sparse: hubble*

![e3b sparse](sheets/e3b_sparse.png)

*binary: horse*

![e3b binary](sheets/e3b_binary.png)

*synthetic: letter_F, disc*

![e3b synthetic](sheets/e3b_synthetic.png)

### E4. Incomplete Fourier measurements (HIO)

Only a fraction of the Fourier magnitudes (of the padded 128x128 spectrum) is measured: the lowest frequencies (lowpass), the highest (highpass) or random symmetric coefficients (random). The Fourier error is computed on the measured coefficients only.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| zero padding | 2x |
| constraints | known support + non-negativity |
| algorithm | HIO, beta = 0.9 |
| mask | ['lowpass', 'highpass', 'random'] |
| fraction measured | [0.8, 0.6, 0.4, 0.2] |
| seeds | 5 random starts (the random mask changes with the seed) |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| full 100% | 190 | 58.9% | 0.842 | 40.8 | 702 |
| lowpass 80% | 190 | 47.4% | 0.790 | 30.2 | 849 |
| lowpass 60% | 190 | 12.1% | 0.646 | 24.6 | 955 |
| lowpass 40% | 190 | 4.7% | 0.587 | 22.4 | 982 |
| lowpass 20% | 190 | 1.6% | 0.489 | 20.1 | 990 |
| highpass 80% | 190 | 0.0% | 0.127 | 9.1 | 1000 |
| highpass 60% | 190 | 0.0% | 0.080 | 8.1 | 1000 |
| highpass 40% | 190 | 0.0% | 0.061 | 7.6 | 1000 |
| highpass 20% | 190 | 0.0% | 0.041 | 6.8 | 1000 |
| random 80% | 190 | 24.2% | 0.657 | 28.4 | 932 |
| random 60% | 190 | 4.7% | 0.396 | 20.6 | 982 |
| random 40% | 190 | 2.1% | 0.251 | 17.1 | 652 |
| random 20% | 190 | 0.0% | 0.150 | 13.5 | 213 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | full 100% | lowpass 80% | lowpass 60% | lowpass 40% | lowpass 20% | highpass 80% | highpass 60% | highpass 40% | highpass 20% | random 80% | random 60% | random 40% | random 20% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smooth | 40% | 40% | 13% | 0% | 0% | 0% | 0% | 0% | 0% | 13% | 0% | 0% | 0% |
| edges | 33% | 20% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 10% | 0% | 0% | 0% |
| texture | 67% | 27% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 20% | 0% | 0% | 0% |
| natural | 55% | 54% | 15% | 6% | 0% | 0% | 0% | 0% | 0% | 17% | 0% | 0% | 0% |
| aerial | 50% | 50% | 10% | 0% | 0% | 0% | 0% | 0% | 0% | 30% | 0% | 0% | 0% |
| medical | 75% | 65% | 25% | 5% | 0% | 0% | 0% | 0% | 0% | 20% | 0% | 0% | 0% |
| sparse | 100% | 60% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 40% | 0% | 0% | 0% |
| binary | 100% | 100% | 20% | 0% | 0% | 0% | 0% | 0% | 0% | 100% | 20% | 0% | 0% |
| synthetic | 100% | 90% | 40% | 40% | 30% | 0% | 0% | 0% | 0% | 100% | 80% | 40% | 0% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| full 100% | 19 | 8 | 7 | 4 |
| lowpass 80% | 14 | 8 | 9 | 7 |
| lowpass 60% | 2 | 4 | 17 | 15 |
| lowpass 40% | 1 | 1 | 13 | 23 |
| lowpass 20% | 0 | 1 | 7 | 30 |
| highpass 80% | 0 | 0 | 0 | 38 |
| highpass 60% | 0 | 0 | 0 | 38 |
| highpass 40% | 0 | 0 | 0 | 38 |
| highpass 20% | 0 | 0 | 0 | 38 |
| random 80% | 5 | 8 | 8 | 17 |
| random 60% | 1 | 1 | 3 | 33 |
| random 40% | 0 | 2 | 1 | 35 |
| random 20% | 0 | 0 | 0 | 38 |

![the masks (40% kept)](../results/figures/e4_masks.png)
*the masks (40% kept)*

![success rate against the fraction measured](../results/figures/e4_success.png)
*success rate against the fraction measured*

![mean SSIM](../results/figures/e4_ssim.png)
*mean SSIM*

![mean PSNR](../results/figures/e4_psnr.png)
*mean PSNR*

![Fourier error against the iteration (house, 40%)](../results/figures/e4_convergence.png)
*Fourier error against the iteration (house, 40%)*

**Observations**

- Low-pass (the lowest frequencies are measured): the mean SSIM falls gradually, 0.79 (80% measured), 0.65, 0.59, 0.49 (20%), the success rate from 47% to 2%. The images become blurry with ringing (see the sheets).
- Random coefficients: the mean SSIM falls faster, 0.66, 0.40, 0.25, 0.15, the success rate from 24% to 0%. Below 60% the results are mostly noise.
- High-pass: fails at every level (mean SSIM 0.13 down to 0.04, 0% success). The low frequencies hold most of the image energy and the overall shape.
- For comparison, with all coefficients measured the success rate is 62% (mean SSIM 0.85), so even 80% of the low-pass coefficients costs a lot (47%).
- With 80% low-pass coefficients: binary 100%, synthetic 90%, medical 65%, natural 54%, aerial 50%, smooth 40%, texture 27%, edges 20%.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | full 100% | lowpass 80% | lowpass 60% | lowpass 40% | lowpass 20% | highpass 80% | highpass 60% | highpass 40% | highpass 20% | random 80% | random 60% | random 40% | random 20% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.62) | 0% (0.61) | 0% (0.56) | 0% (0.57) | 0% (0.57) | 0% (0.13) | 0% (0.07) | 0% (0.07) | 0% (0.07) | 0% (0.46) | 0% (0.37) | 0% (0.15) | 0% (0.08) |
| cameraman | edges | 100% (1.00) | 100% (0.93) | 0% (0.76) | 0% (0.66) | 0% (0.49) | 0% (0.08) | 0% (0.07) | 0% (0.07) | 0% (0.06) | 60% (0.90) | 0% (0.35) | 0% (0.16) | 0% (0.10) |
| coins | edges | 0% (0.73) | 0% (0.69) | 0% (0.70) | 0% (0.54) | 0% (0.48) | 0% (0.08) | 0% (0.06) | 0% (0.04) | 0% (0.01) | 0% (0.62) | 0% (0.37) | 0% (0.35) | 0% (0.26) |
| horse | binary | 100% (1.00) | 100% (0.97) | 20% (0.87) | 0% (0.76) | 0% (0.64) | 0% (0.09) | 0% (0.04) | 0% (0.03) | 0% (0.03) | 100% (1.00) | 20% (0.40) | 0% (0.16) | 0% (0.10) |
| astronaut | natural | 60% (0.70) | 100% (0.98) | 40% (0.63) | 20% (0.72) | 0% (0.62) | 0% (0.10) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 40% (0.58) | 0% (0.18) | 0% (0.14) | 0% (0.10) |
| brick | texture | 40% (0.84) | 20% (0.76) | 0% (0.59) | 0% (0.50) | 0% (0.33) | 0% (0.23) | 0% (0.12) | 0% (0.07) | 0% (0.01) | 0% (0.62) | 0% (0.42) | 0% (0.32) | 0% (0.20) |
| cell | medical | 40% (0.75) | 0% (0.55) | 20% (0.62) | 0% (0.55) | 0% (0.40) | 0% (0.15) | 0% (0.11) | 0% (0.09) | 0% (0.04) | 0% (0.47) | 0% (0.28) | 0% (0.23) | 0% (0.21) |
| cat | natural | 80% (0.97) | 80% (0.89) | 40% (0.82) | 0% (0.64) | 0% (0.54) | 0% (0.09) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 20% (0.66) | 0% (0.39) | 0% (0.28) | 0% (0.14) |
| coffee | natural | 100% (1.00) | 100% (0.94) | 0% (0.87) | 0% (0.79) | 0% (0.64) | 0% (0.14) | 0% (0.07) | 0% (0.05) | 0% (0.03) | 0% (0.85) | 0% (0.27) | 0% (0.14) | 0% (0.11) |
| grass | texture | 100% (1.00) | 60% (0.88) | 0% (0.59) | 0% (0.51) | 0% (0.34) | 0% (0.28) | 0% (0.13) | 0% (0.07) | 0% (0.03) | 20% (0.69) | 0% (0.37) | 0% (0.19) | 0% (0.12) |
| gravel | texture | 100% (1.00) | 40% (0.90) | 0% (0.69) | 0% (0.53) | 0% (0.39) | 0% (0.38) | 0% (0.14) | 0% (0.06) | 0% (0.03) | 20% (0.63) | 0% (0.27) | 0% (0.15) | 0% (0.11) |
| hubble | sparse | 100% (1.00) | 60% (0.90) | 0% (0.51) | 0% (0.43) | 0% (0.37) | 0% (0.26) | 0% (0.28) | 0% (0.27) | 0% (0.20) | 40% (0.79) | 0% (0.30) | 0% (0.20) | 0% (0.22) |
| ihc | medical | 100% (1.00) | 100% (0.98) | 40% (0.85) | 0% (0.78) | 0% (0.55) | 0% (0.07) | 0% (0.06) | 0% (0.04) | 0% (0.02) | 40% (0.72) | 0% (0.33) | 0% (0.20) | 0% (0.12) |
| microaneurysms | medical | 100% (0.99) | 100% (0.98) | 40% (0.82) | 20% (0.80) | 0% (0.70) | 0% (0.10) | 0% (0.09) | 0% (0.07) | 0% (0.02) | 40% (0.88) | 0% (0.70) | 0% (0.55) | 0% (0.26) |
| moon | smooth | 40% (0.80) | 40% (0.83) | 20% (0.69) | 0% (0.62) | 0% (0.57) | 0% (0.09) | 0% (0.06) | 0% (0.07) | 0% (0.03) | 0% (0.67) | 0% (0.55) | 0% (0.37) | 0% (0.19) |
| page | edges | 20% (0.78) | 0% (0.67) | 0% (0.44) | 0% (0.37) | 0% (0.27) | 0% (0.08) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 0% (0.41) | 0% (0.38) | 0% (0.30) | 0% (0.17) |
| retina | medical | 60% (0.88) | 60% (0.90) | 0% (0.65) | 0% (0.64) | 0% (0.60) | 0% (0.07) | 0% (0.07) | 0% (0.06) | 0% (0.06) | 0% (0.82) | 0% (0.71) | 0% (0.27) | 0% (0.15) |
| rocket | natural | 0% (0.60) | 0% (0.66) | 0% (0.47) | 0% (0.38) | 0% (0.34) | 0% (0.21) | 0% (0.17) | 0% (0.13) | 0% (0.05) | 0% (0.37) | 0% (0.32) | 0% (0.27) | 0% (0.22) |
| text | edges | 80% (0.93) | 20% (0.82) | 0% (0.64) | 0% (0.48) | 0% (0.39) | 0% (0.08) | 0% (0.06) | 0% (0.04) | 0% (0.03) | 0% (0.55) | 0% (0.34) | 0% (0.21) | 0% (0.15) |
| house | natural | 80% (0.89) | 60% (0.79) | 0% (0.57) | 0% (0.58) | 0% (0.40) | 0% (0.06) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 0% (0.57) | 0% (0.29) | 0% (0.16) | 0% (0.10) |
| jelly_beans | natural | 0% (0.67) | 0% (0.60) | 0% (0.51) | 0% (0.49) | 0% (0.42) | 0% (0.07) | 0% (0.04) | 0% (0.03) | 0% (0.02) | 0% (0.55) | 0% (0.34) | 0% (0.20) | 0% (0.14) |
| splash | natural | 20% (0.62) | 0% (0.54) | 0% (0.44) | 0% (0.40) | 0% (0.34) | 0% (0.10) | 0% (0.08) | 0% (0.06) | 0% (0.03) | 0% (0.45) | 0% (0.37) | 0% (0.17) | 0% (0.16) |
| baboon | natural | 20% (0.49) | 20% (0.47) | 0% (0.43) | 0% (0.41) | 0% (0.40) | 0% (0.09) | 0% (0.06) | 0% (0.04) | 0% (0.02) | 0% (0.48) | 0% (0.37) | 0% (0.25) | 0% (0.19) |
| airplane | natural | 60% (0.91) | 0% (0.78) | 0% (0.63) | 0% (0.56) | 0% (0.47) | 0% (0.06) | 0% (0.03) | 0% (0.03) | 0% (0.02) | 0% (0.48) | 0% (0.28) | 0% (0.16) | 0% (0.11) |
| sailboat | natural | 40% (0.84) | 60% (0.91) | 0% (0.54) | 0% (0.48) | 0% (0.42) | 0% (0.07) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 20% (0.53) | 0% (0.31) | 0% (0.16) | 0% (0.12) |
| peppers | natural | 100% (1.00) | 100% (0.99) | 100% (0.92) | 40% (0.87) | 0% (0.70) | 0% (0.10) | 0% (0.05) | 0% (0.03) | 0% (0.01) | 80% (0.92) | 0% (0.41) | 0% (0.19) | 0% (0.12) |
| moon_surface | smooth | 80% (0.88) | 80% (0.86) | 20% (0.86) | 0% (0.81) | 0% (0.50) | 0% (0.08) | 0% (0.06) | 0% (0.05) | 0% (0.02) | 40% (0.70) | 0% (0.39) | 0% (0.19) | 0% (0.15) |
| clock | edges | 0% (0.74) | 0% (0.70) | 0% (0.58) | 0% (0.52) | 0% (0.53) | 0% (0.05) | 0% (0.04) | 0% (0.03) | 0% (0.02) | 0% (0.55) | 0% (0.30) | 0% (0.14) | 0% (0.11) |
| chemical_plant | edges | 0% (0.56) | 0% (0.48) | 0% (0.41) | 0% (0.42) | 0% (0.33) | 0% (0.12) | 0% (0.06) | 0% (0.03) | 0% (0.01) | 0% (0.46) | 0% (0.32) | 0% (0.21) | 0% (0.11) |
| couple | natural | 100% (1.00) | 100% (0.94) | 20% (0.89) | 20% (0.83) | 0% (0.72) | 0% (0.12) | 0% (0.08) | 0% (0.04) | 0% (0.02) | 60% (0.88) | 0% (0.38) | 0% (0.22) | 0% (0.14) |
| stream_bridge | natural | 60% (0.79) | 80% (0.85) | 0% (0.53) | 0% (0.53) | 0% (0.44) | 0% (0.10) | 0% (0.07) | 0% (0.04) | 0% (0.02) | 0% (0.35) | 0% (0.16) | 0% (0.19) | 0% (0.12) |
| texture_1_1_01 | texture | 80% (0.89) | 40% (0.90) | 0% (0.67) | 0% (0.57) | 0% (0.44) | 0% (0.28) | 0% (0.13) | 0% (0.04) | 0% (0.03) | 0% (0.61) | 0% (0.32) | 0% (0.15) | 0% (0.10) |
| texture_1_4_01 | texture | 0% (0.56) | 0% (0.47) | 0% (0.41) | 0% (0.43) | 0% (0.47) | 0% (0.14) | 0% (0.09) | 0% (0.07) | 0% (0.04) | 0% (0.52) | 0% (0.45) | 0% (0.34) | 0% (0.17) |
| texture_1_5_02 | texture | 80% (0.96) | 0% (0.46) | 0% (0.32) | 0% (0.26) | 0% (0.13) | 0% (0.38) | 0% (0.28) | 0% (0.27) | 0% (0.19) | 80% (0.94) | 0% (0.80) | 0% (0.65) | 0% (0.33) |
| aerial | aerial | 100% (1.00) | 100% (0.97) | 20% (0.87) | 0% (0.77) | 0% (0.57) | 0% (0.13) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 60% (0.86) | 0% (0.32) | 0% (0.21) | 0% (0.12) |
| aerial_2_2_01 | aerial | 0% (0.63) | 0% (0.70) | 0% (0.56) | 0% (0.50) | 0% (0.47) | 0% (0.08) | 0% (0.06) | 0% (0.06) | 0% (0.04) | 0% (0.44) | 0% (0.30) | 0% (0.22) | 0% (0.16) |
| letter_F | synthetic | 100% (1.00) | 80% (0.83) | 80% (0.81) | 80% (0.79) | 60% (0.77) | 0% (0.04) | 0% (0.03) | 0% (0.02) | 0% (0.22) | 100% (1.00) | 60% (0.68) | 40% (0.49) | 0% (0.13) |
| disc | synthetic | 100% (1.00) | 100% (0.95) | 0% (0.82) | 0% (0.81) | 0% (0.77) | 0% (0.02) | 0% (0.02) | 0% (0.02) | 0% (0.03) | 100% (1.00) | 100% (0.99) | 40% (0.57) | 0% (0.11) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: full 100%, lowpass 80%, lowpass 60%, lowpass 40%, lowpass 20%, highpass 80%, highpass 60%, highpass 40%, highpass 20%, random 80%, random 60%, random 40%, random 20%.

*smooth: phantom, moon, moon_surface*

![e4 smooth](sheets/e4_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e4 edges](sheets/e4_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e4 texture](sheets/e4_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e4 natural](sheets/e4_natural.png)

*aerial: aerial, aerial_2_2_01*

![e4 aerial](sheets/e4_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e4 medical](sheets/e4_medical.png)

*sparse: hubble*

![e4 sparse](sheets/e4_sparse.png)

*binary: horse*

![e4 binary](sheets/e4_binary.png)

*synthetic: letter_F, disc*

![e4 synthetic](sheets/e4_synthetic.png)

### E4b. Incomplete Fourier measurements (ER)

Only a fraction of the Fourier magnitudes (of the padded 128x128 spectrum) is measured: the lowest frequencies (lowpass), the highest (highpass) or random symmetric coefficients (random). The Fourier error is computed on the measured coefficients only.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| image size | 64x64 |
| max iterations | 1000 |
| stop when Fourier error < | 0.001 |
| initial phase | random |
| zero padding | 2x |
| constraints | known support + non-negativity |
| algorithm | ER (stops after 100 iterations without improvement) |
| mask | ['lowpass', 'highpass', 'random'] |
| fraction measured | [0.8, 0.6, 0.4, 0.2] |
| seeds | 5 random starts (the random mask changes with the seed) |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| lowpass 80% | 190 | 0.0% | 0.348 | 18.1 | 425 |
| lowpass 60% | 190 | 0.0% | 0.330 | 17.8 | 452 |
| lowpass 40% | 190 | 0.0% | 0.327 | 17.7 | 464 |
| lowpass 20% | 190 | 0.0% | 0.313 | 17.4 | 512 |
| highpass 80% | 190 | 0.0% | 0.076 | 8.4 | 816 |
| highpass 60% | 190 | 0.0% | 0.058 | 7.7 | 906 |
| highpass 40% | 190 | 0.0% | 0.048 | 7.2 | 941 |
| highpass 20% | 190 | 0.0% | 0.035 | 6.6 | 921 |
| random 80% | 190 | 1.6% | 0.343 | 18.3 | 526 |
| random 60% | 190 | 0.0% | 0.296 | 17.2 | 858 |
| random 40% | 190 | 0.0% | 0.205 | 15.3 | 980 |
| random 20% | 190 | 0.0% | 0.127 | 11.9 | 365 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | lowpass 80% | lowpass 60% | lowpass 40% | lowpass 20% | highpass 80% | highpass 60% | highpass 40% | highpass 20% | random 80% | random 60% | random 40% | random 20% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smooth | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| edges | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| texture | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 3% | 0% | 0% | 0% |
| natural | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| aerial | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| medical | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| sparse | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| binary | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| synthetic | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 20% | 0% | 0% | 0% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| lowpass 80% | 0 | 0 | 1 | 37 |
| lowpass 60% | 0 | 0 | 1 | 37 |
| lowpass 40% | 0 | 0 | 1 | 37 |
| lowpass 20% | 0 | 0 | 1 | 37 |
| highpass 80% | 0 | 0 | 0 | 38 |
| highpass 60% | 0 | 0 | 0 | 38 |
| highpass 40% | 0 | 0 | 0 | 38 |
| highpass 20% | 0 | 0 | 0 | 38 |
| random 80% | 0 | 1 | 2 | 35 |
| random 60% | 0 | 0 | 2 | 36 |
| random 40% | 0 | 0 | 1 | 37 |
| random 20% | 0 | 0 | 0 | 38 |

![ER compared with HIO](../results/figures/e4_er_vs_hio.png)
*ER compared with HIO*

**Observations**

- ER is poor everywhere: mean SSIM about 0.31-0.35 for low-pass at every level (it does not get worse because it never recovers much to begin with), 0.34 down to 0.13 for random, 0.08 down to 0.03 for high-pass. Only 3 of 2280 runs reach SSIM 0.9.
- With 20% random coefficients ER and HIO are about the same (0.13 and 0.15): the advantage of HIO disappears when the data is very incomplete.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | lowpass 80% | lowpass 60% | lowpass 40% | lowpass 20% | highpass 80% | highpass 60% | highpass 40% | highpass 20% | random 80% | random 60% | random 40% | random 20% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.22) | 0% (0.18) | 0% (0.20) | 0% (0.15) | 0% (0.07) | 0% (0.06) | 0% (0.05) | 0% (0.07) | 0% (0.18) | 0% (0.16) | 0% (0.11) | 0% (0.08) |
| cameraman | edges | 0% (0.30) | 0% (0.29) | 0% (0.29) | 0% (0.28) | 0% (0.06) | 0% (0.06) | 0% (0.06) | 0% (0.04) | 0% (0.21) | 0% (0.17) | 0% (0.10) | 0% (0.08) |
| coins | edges | 0% (0.36) | 0% (0.36) | 0% (0.35) | 0% (0.36) | 0% (0.06) | 0% (0.04) | 0% (0.02) | 0% (0.01) | 0% (0.39) | 0% (0.35) | 0% (0.31) | 0% (0.20) |
| horse | binary | 0% (0.26) | 0% (0.24) | 0% (0.23) | 0% (0.24) | 0% (0.05) | 0% (0.03) | 0% (0.02) | 0% (0.03) | 0% (0.21) | 0% (0.17) | 0% (0.12) | 0% (0.11) |
| astronaut | natural | 0% (0.20) | 0% (0.19) | 0% (0.21) | 0% (0.18) | 0% (0.05) | 0% (0.03) | 0% (0.02) | 0% (0.01) | 0% (0.23) | 0% (0.17) | 0% (0.13) | 0% (0.11) |
| brick | texture | 0% (0.43) | 0% (0.43) | 0% (0.40) | 0% (0.32) | 0% (0.11) | 0% (0.07) | 0% (0.06) | 0% (0.01) | 0% (0.42) | 0% (0.36) | 0% (0.25) | 0% (0.11) |
| cell | medical | 0% (0.34) | 0% (0.31) | 0% (0.29) | 0% (0.28) | 0% (0.12) | 0% (0.10) | 0% (0.08) | 0% (0.03) | 0% (0.30) | 0% (0.26) | 0% (0.21) | 0% (0.21) |
| cat | natural | 0% (0.38) | 0% (0.35) | 0% (0.36) | 0% (0.34) | 0% (0.05) | 0% (0.03) | 0% (0.02) | 0% (0.01) | 0% (0.40) | 0% (0.32) | 0% (0.16) | 0% (0.12) |
| coffee | natural | 0% (0.22) | 0% (0.21) | 0% (0.19) | 0% (0.21) | 0% (0.06) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 0% (0.15) | 0% (0.15) | 0% (0.12) | 0% (0.10) |
| grass | texture | 0% (0.34) | 0% (0.31) | 0% (0.31) | 0% (0.25) | 0% (0.09) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 0% (0.33) | 0% (0.26) | 0% (0.16) | 0% (0.10) |
| gravel | texture | 0% (0.30) | 0% (0.25) | 0% (0.25) | 0% (0.23) | 0% (0.07) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 0% (0.27) | 0% (0.22) | 0% (0.14) | 0% (0.08) |
| hubble | sparse | 0% (0.22) | 0% (0.22) | 0% (0.24) | 0% (0.23) | 0% (0.21) | 0% (0.22) | 0% (0.21) | 0% (0.15) | 0% (0.22) | 0% (0.22) | 0% (0.21) | 0% (0.20) |
| ihc | medical | 0% (0.39) | 0% (0.38) | 0% (0.37) | 0% (0.35) | 0% (0.06) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.38) | 0% (0.27) | 0% (0.17) | 0% (0.09) |
| microaneurysms | medical | 0% (0.75) | 0% (0.74) | 0% (0.72) | 0% (0.70) | 0% (0.08) | 0% (0.07) | 0% (0.06) | 0% (0.01) | 0% (0.74) | 0% (0.66) | 0% (0.43) | 0% (0.13) |
| moon | smooth | 0% (0.57) | 0% (0.53) | 0% (0.52) | 0% (0.51) | 0% (0.07) | 0% (0.07) | 0% (0.07) | 0% (0.02) | 0% (0.53) | 0% (0.42) | 0% (0.28) | 0% (0.15) |
| page | edges | 0% (0.31) | 0% (0.28) | 0% (0.30) | 0% (0.31) | 0% (0.05) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.33) | 0% (0.36) | 0% (0.25) | 0% (0.10) |
| retina | medical | 0% (0.57) | 0% (0.51) | 0% (0.53) | 0% (0.48) | 0% (0.07) | 0% (0.06) | 0% (0.05) | 0% (0.05) | 0% (0.47) | 0% (0.39) | 0% (0.19) | 0% (0.14) |
| rocket | natural | 0% (0.37) | 0% (0.37) | 0% (0.37) | 0% (0.34) | 0% (0.17) | 0% (0.14) | 0% (0.11) | 0% (0.03) | 0% (0.37) | 0% (0.32) | 0% (0.28) | 0% (0.20) |
| text | edges | 0% (0.38) | 0% (0.37) | 0% (0.37) | 0% (0.38) | 0% (0.05) | 0% (0.04) | 0% (0.03) | 0% (0.02) | 0% (0.34) | 0% (0.25) | 0% (0.16) | 0% (0.11) |
| house | natural | 0% (0.37) | 0% (0.34) | 0% (0.33) | 0% (0.31) | 0% (0.06) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.25) | 0% (0.26) | 0% (0.15) | 0% (0.10) |
| jelly_beans | natural | 0% (0.38) | 0% (0.35) | 0% (0.34) | 0% (0.35) | 0% (0.05) | 0% (0.03) | 0% (0.03) | 0% (0.02) | 0% (0.32) | 0% (0.27) | 0% (0.15) | 0% (0.10) |
| splash | natural | 0% (0.31) | 0% (0.27) | 0% (0.28) | 0% (0.28) | 0% (0.07) | 0% (0.06) | 0% (0.04) | 0% (0.02) | 0% (0.25) | 0% (0.24) | 0% (0.19) | 0% (0.12) |
| baboon | natural | 0% (0.41) | 0% (0.40) | 0% (0.40) | 0% (0.41) | 0% (0.06) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.41) | 0% (0.33) | 0% (0.21) | 0% (0.17) |
| airplane | natural | 0% (0.29) | 0% (0.27) | 0% (0.26) | 0% (0.23) | 0% (0.05) | 0% (0.03) | 0% (0.02) | 0% (0.01) | 0% (0.21) | 0% (0.21) | 0% (0.11) | 0% (0.09) |
| sailboat | natural | 0% (0.26) | 0% (0.24) | 0% (0.22) | 0% (0.23) | 0% (0.06) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.24) | 0% (0.22) | 0% (0.16) | 0% (0.11) |
| peppers | natural | 0% (0.38) | 0% (0.39) | 0% (0.39) | 0% (0.37) | 0% (0.05) | 0% (0.03) | 0% (0.02) | 0% (0.01) | 0% (0.33) | 0% (0.27) | 0% (0.16) | 0% (0.11) |
| moon_surface | smooth | 0% (0.41) | 0% (0.39) | 0% (0.37) | 0% (0.34) | 0% (0.06) | 0% (0.05) | 0% (0.04) | 0% (0.02) | 0% (0.39) | 0% (0.30) | 0% (0.17) | 0% (0.13) |
| clock | edges | 0% (0.22) | 0% (0.20) | 0% (0.20) | 0% (0.19) | 0% (0.05) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.24) | 0% (0.19) | 0% (0.15) | 0% (0.09) |
| chemical_plant | edges | 0% (0.31) | 0% (0.30) | 0% (0.28) | 0% (0.27) | 0% (0.09) | 0% (0.04) | 0% (0.02) | 0% (0.01) | 0% (0.31) | 0% (0.27) | 0% (0.15) | 0% (0.09) |
| couple | natural | 0% (0.48) | 0% (0.45) | 0% (0.43) | 0% (0.43) | 0% (0.08) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.41) | 0% (0.33) | 0% (0.19) | 0% (0.11) |
| stream_bridge | natural | 0% (0.13) | 0% (0.13) | 0% (0.12) | 0% (0.15) | 0% (0.07) | 0% (0.05) | 0% (0.03) | 0% (0.01) | 0% (0.15) | 0% (0.21) | 0% (0.17) | 0% (0.12) |
| texture_1_1_01 | texture | 0% (0.30) | 0% (0.29) | 0% (0.30) | 0% (0.28) | 0% (0.07) | 0% (0.05) | 0% (0.03) | 0% (0.02) | 0% (0.28) | 0% (0.22) | 0% (0.13) | 0% (0.08) |
| texture_1_4_01 | texture | 0% (0.53) | 0% (0.49) | 0% (0.57) | 0% (0.54) | 0% (0.08) | 0% (0.07) | 0% (0.06) | 0% (0.03) | 0% (0.48) | 0% (0.43) | 0% (0.33) | 0% (0.10) |
| texture_1_5_02 | texture | 0% (0.32) | 0% (0.30) | 0% (0.27) | 0% (0.15) | 0% (0.26) | 0% (0.20) | 0% (0.18) | 0% (0.17) | 20% (0.80) | 0% (0.80) | 0% (0.64) | 0% (0.29) |
| aerial | aerial | 0% (0.32) | 0% (0.31) | 0% (0.29) | 0% (0.30) | 0% (0.06) | 0% (0.04) | 0% (0.03) | 0% (0.01) | 0% (0.32) | 0% (0.25) | 0% (0.19) | 0% (0.11) |
| aerial_2_2_01 | aerial | 0% (0.31) | 0% (0.30) | 0% (0.29) | 0% (0.32) | 0% (0.07) | 0% (0.06) | 0% (0.05) | 0% (0.03) | 0% (0.29) | 0% (0.27) | 0% (0.20) | 0% (0.14) |
| letter_F | synthetic | 0% (0.28) | 0% (0.28) | 0% (0.29) | 0% (0.29) | 0% (0.03) | 0% (0.03) | 0% (0.03) | 0% (0.33) | 40% (0.60) | 0% (0.35) | 0% (0.32) | 0% (0.19) |
| disc | synthetic | 0% (0.32) | 0% (0.32) | 0% (0.33) | 0% (0.27) | 0% (0.02) | 0% (0.02) | 0% (0.02) | 0% (0.02) | 0% (0.26) | 0% (0.33) | 0% (0.23) | 0% (0.14) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: lowpass 80%, lowpass 60%, lowpass 40%, lowpass 20%, highpass 80%, highpass 60%, highpass 40%, highpass 20%, random 80%, random 60%, random 40%, random 20%.

*smooth: phantom, moon, moon_surface*

![e4b smooth](sheets/e4b_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e4b edges](sheets/e4b_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e4b texture](sheets/e4b_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e4b natural](sheets/e4b_natural.png)

*aerial: aerial, aerial_2_2_01*

![e4b aerial](sheets/e4b_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e4b medical](sheets/e4b_medical.png)

*sparse: hubble*

![e4b sparse](sheets/e4b_sparse.png)

*binary: horse*

![e4b binary](sheets/e4b_binary.png)

*synthetic: letter_F, disc*

![e4b synthetic](sheets/e4b_synthetic.png)

### E5. Total variation regularisation

HIO, ADMM without the TV term, and ADMM with TV (Chang, Lou, Ng, Zeng 2016, with one measurement) on severely incomplete measurements.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| methods | hio (beta = 0.9), admm (no TV), tv (ADMM + TV) |
| conditions (mask, fraction measured) | [('random', 0.6), ('random', 0.4), ('random', 0.2), ('lowpass', 0.4), ('lowpass', 0.2), ('lowpass', 0.1)] |
| lam / rho (admm) | 300 / 1.0 |
| lam / rho (tv) | 3000 / 10.0 |
| max iterations | 1000 |
| seeds | 5 random starts |
| TV | isotropic, periodic boundary |
| constraints | box [0, 1] + known support, 2x padding |

**Tuning of lam and rho** (mean SSIM, 40% random coefficients, images house, cameraman, letter_F, 5 seeds; rho1 = rho2 = rho3):

| algorithm | lam | 1.0 | 10.0 | 100.0 |
|---|---|---|---|---|
| admm | 30 | 0.34 | 0.30 | 0.19 |
| admm | 300 | 0.39 | 0.34 | 0.30 |
| admm | 3000 | 0.34 | 0.35 | 0.34 |
| tv | 30 | 0.21 | 0.55 | 0.43 |
| tv | 300 | 0.23 | 0.55 | 0.41 |
| tv | 3000 | 0.21 | 0.60 | 0.42 |

Chosen: admm: lam = 300, rho = 1.0; tv: lam = 3000, rho = 10.0

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| random 60% hio | 190 | 4.7% | 0.396 | 20.6 | 982 |
| random 60% admm | 190 | 10.5% | 0.452 | 23.5 | 910 |
| random 60% tv | 190 | 7.9% | 0.483 | 24.2 | 954 |
| random 40% hio | 190 | 2.1% | 0.251 | 17.1 | 652 |
| random 40% admm | 190 | 6.8% | 0.309 | 19.9 | 821 |
| random 40% tv | 190 | 5.8% | 0.394 | 21.8 | 964 |
| random 20% hio | 190 | 0.0% | 0.150 | 13.5 | 213 |
| random 20% admm | 190 | 0.5% | 0.168 | 13.9 | 470 |
| random 20% tv | 190 | 1.6% | 0.177 | 12.7 | 1000 |
| lowpass 40% hio | 190 | 4.7% | 0.587 | 22.4 | 982 |
| lowpass 40% admm | 190 | 12.1% | 0.594 | 24.5 | 906 |
| lowpass 40% tv | 190 | 7.9% | 0.613 | 25.5 | 955 |
| lowpass 20% hio | 190 | 1.6% | 0.489 | 20.1 | 990 |
| lowpass 20% admm | 190 | 7.9% | 0.526 | 22.7 | 915 |
| lowpass 20% tv | 190 | 7.9% | 0.598 | 24.4 | 976 |
| lowpass 10% hio | 190 | 0.5% | 0.404 | 18.9 | 989 |
| lowpass 10% admm | 190 | 7.9% | 0.462 | 21.5 | 918 |
| lowpass 10% tv | 190 | 7.9% | 0.566 | 23.4 | 978 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | random 60% hio | random 60% admm | random 60% tv | random 40% hio | random 40% admm | random 40% tv | random 20% hio | random 20% admm | random 20% tv | lowpass 40% hio | lowpass 40% admm | lowpass 40% tv | lowpass 20% hio | lowpass 20% admm | lowpass 20% tv | lowpass 10% hio | lowpass 10% admm | lowpass 10% tv |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smooth | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| edges | 0% | 17% | 0% | 0% | 7% | 0% | 0% | 0% | 0% | 0% | 17% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| texture | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| natural | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 6% | 3% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| aerial | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| medical | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 5% | 5% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| sparse | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| binary | 20% | 100% | 100% | 0% | 60% | 40% | 0% | 0% | 0% | 0% | 100% | 100% | 0% | 100% | 100% | 0% | 100% | 100% |
| synthetic | 80% | 100% | 100% | 40% | 80% | 90% | 0% | 10% | 30% | 40% | 100% | 100% | 30% | 100% | 100% | 10% | 100% | 100% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| random 60% hio | 1 | 1 | 3 | 33 |
| random 60% admm | 4 | 0 | 3 | 31 |
| random 60% tv | 3 | 0 | 9 | 26 |
| random 40% hio | 0 | 2 | 1 | 35 |
| random 40% admm | 2 | 2 | 1 | 33 |
| random 40% tv | 2 | 1 | 6 | 29 |
| random 20% hio | 0 | 0 | 0 | 38 |
| random 20% admm | 0 | 0 | 0 | 38 |
| random 20% tv | 0 | 1 | 1 | 36 |
| lowpass 40% hio | 1 | 1 | 13 | 23 |
| lowpass 40% admm | 4 | 0 | 12 | 22 |
| lowpass 40% tv | 3 | 0 | 22 | 13 |
| lowpass 20% hio | 0 | 1 | 7 | 30 |
| lowpass 20% admm | 3 | 0 | 9 | 26 |
| lowpass 20% tv | 3 | 0 | 20 | 15 |
| lowpass 10% hio | 0 | 0 | 4 | 34 |
| lowpass 10% admm | 3 | 0 | 5 | 30 |
| lowpass 10% tv | 3 | 0 | 15 | 20 |

![mean SSIM against the fraction measured](../results/figures/e5_ssim.png)
*mean SSIM against the fraction measured*

![per image, 40% random](../results/figures/e5_heatmap_random_40.png)
*per image, 40% random*

![per image, 20% lowpass](../results/figures/e5_heatmap_lowpass_20.png)
*per image, 20% lowpass*

![Fourier error against the iteration (house)](../results/figures/e5_convergence.png)
*Fourier error against the iteration (house)*

**Observations**

- Tuning (40% random coefficients, 3 images): ADMM without TV works best with lam = 300, rho = 1 (mean SSIM 0.39), ADMM with TV with lam = 3000, rho = 10 (0.61). A larger rho is much better for TV, for plain ADMM a small one.
- Mean SSIM (HIO, ADMM, TV): random 60%: 0.40, 0.45, 0.48; random 40%: 0.25, 0.31, 0.39; random 20%: 0.15, 0.17, 0.18; low-pass 40%: 0.59, 0.59, 0.61; low-pass 20%: 0.49, 0.53, 0.60; low-pass 10%: 0.40, 0.46, 0.57.
- The success rate (SSIM >= 0.9) stays low for all three methods, at most 12% in every condition (ADMM 1-12%, TV 2-8%, HIO 0-5%). The TV term improves the average image, it does not make the hard images succeed.
- Keeping the best of 5 runs by Fourier error: TV wins at the severe settings (random 40%: HIO 0.28, ADMM 0.34, TV 0.45; random 20%: 0.15, 0.18, 0.32; low-pass 10%: 0.50, 0.55, 0.59), but with mild data loss TV is worse (low-pass 40%: HIO 0.68, ADMM 0.71, TV 0.64).
- Part of the gain comes from the ADMM solver alone, not from TV: for the binary image (horse) HIO reaches 0.16 and ADMM 0.74 at 40% random; for the synthetic images 0.53 and 0.86.
- TV helps images with large smooth regions and medical images: at 40% random, smooth 0.24 (ADMM) to 0.48 (TV), medical 0.30 to 0.62, natural 0.21 to 0.32. It is worse for textures (0.33 to 0.23) and for fine detail. Per image, TV is better than plain ADMM for 25 of 38 images and worse for 9 (brick, cat, chemical plant, coins, grass, gravel, hubble, texture 1.1.01, texture 1.5.02). Largest gains: cell, retina, jelly beans, moon, cameraman.
- Caveats: lam and rho were tuned for one setting on three images that are also evaluated, so the TV numbers are a bit optimistic; 5 seeds per condition; ADMM is not guaranteed to converge for this non-convex problem, results change with the seed; the paper uses three shifted measurements per image, here there is one masked magnitude.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | random 60% hio | random 60% admm | random 60% tv | random 40% hio | random 40% admm | random 40% tv | random 20% hio | random 20% admm | random 20% tv | lowpass 40% hio | lowpass 40% admm | lowpass 40% tv | lowpass 20% hio | lowpass 20% admm | lowpass 20% tv | lowpass 10% hio | lowpass 10% admm | lowpass 10% tv |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phantom | smooth | 0% (0.37) | 0% (0.48) | 0% (0.36) | 0% (0.15) | 0% (0.14) | 0% (0.30) | 0% (0.08) | 0% (0.08) | 0% (0.23) | 0% (0.57) | 0% (0.65) | 0% (0.64) | 0% (0.57) | 0% (0.65) | 0% (0.67) | 0% (0.56) | 0% (0.60) | 0% (0.58) |
| cameraman | edges | 0% (0.35) | 0% (0.38) | 0% (0.74) | 0% (0.16) | 0% (0.18) | 0% (0.53) | 0% (0.10) | 0% (0.11) | 0% (0.20) | 0% (0.66) | 0% (0.63) | 0% (0.86) | 0% (0.49) | 0% (0.49) | 0% (0.83) | 0% (0.37) | 0% (0.34) | 0% (0.81) |
| coins | edges | 0% (0.37) | 0% (0.39) | 0% (0.33) | 0% (0.35) | 0% (0.32) | 0% (0.19) | 0% (0.26) | 0% (0.21) | 0% (0.05) | 0% (0.54) | 0% (0.42) | 0% (0.42) | 0% (0.48) | 0% (0.36) | 0% (0.42) | 0% (0.32) | 0% (0.36) | 0% (0.40) |
| horse | binary | 20% (0.40) | 100% (1.00) | 100% (1.00) | 0% (0.16) | 60% (0.74) | 40% (0.73) | 0% (0.10) | 0% (0.24) | 0% (0.23) | 0% (0.76) | 100% (1.00) | 100% (1.00) | 0% (0.64) | 100% (0.99) | 100% (0.98) | 0% (0.56) | 100% (0.98) | 100% (0.96) |
| astronaut | natural | 0% (0.18) | 0% (0.27) | 0% (0.23) | 0% (0.14) | 0% (0.15) | 0% (0.16) | 0% (0.10) | 0% (0.11) | 0% (0.08) | 20% (0.72) | 20% (0.87) | 0% (0.81) | 0% (0.62) | 0% (0.77) | 0% (0.70) | 0% (0.24) | 0% (0.33) | 0% (0.51) |
| brick | texture | 0% (0.42) | 0% (0.40) | 0% (0.28) | 0% (0.32) | 0% (0.32) | 0% (0.23) | 0% (0.20) | 0% (0.19) | 0% (0.09) | 0% (0.50) | 0% (0.52) | 0% (0.32) | 0% (0.33) | 0% (0.40) | 0% (0.29) | 0% (0.24) | 0% (0.25) | 0% (0.20) |
| cell | medical | 0% (0.28) | 0% (0.27) | 0% (0.85) | 0% (0.23) | 0% (0.25) | 0% (0.75) | 0% (0.21) | 0% (0.22) | 0% (0.25) | 0% (0.55) | 0% (0.40) | 0% (0.87) | 0% (0.40) | 0% (0.38) | 0% (0.87) | 0% (0.36) | 0% (0.46) | 0% (0.87) |
| cat | natural | 0% (0.39) | 0% (0.38) | 0% (0.29) | 0% (0.28) | 0% (0.26) | 0% (0.23) | 0% (0.14) | 0% (0.14) | 0% (0.11) | 0% (0.64) | 0% (0.57) | 0% (0.44) | 0% (0.54) | 0% (0.42) | 0% (0.44) | 0% (0.42) | 0% (0.43) | 0% (0.39) |
| coffee | natural | 0% (0.27) | 0% (0.27) | 0% (0.37) | 0% (0.14) | 0% (0.15) | 0% (0.24) | 0% (0.11) | 0% (0.12) | 0% (0.10) | 0% (0.79) | 0% (0.66) | 0% (0.62) | 0% (0.64) | 0% (0.59) | 0% (0.61) | 0% (0.45) | 0% (0.48) | 0% (0.55) |
| grass | texture | 0% (0.37) | 0% (0.35) | 0% (0.19) | 0% (0.19) | 0% (0.20) | 0% (0.17) | 0% (0.12) | 0% (0.13) | 0% (0.07) | 0% (0.51) | 0% (0.43) | 0% (0.23) | 0% (0.34) | 0% (0.33) | 0% (0.23) | 0% (0.27) | 0% (0.28) | 0% (0.21) |
| gravel | texture | 0% (0.27) | 0% (0.26) | 0% (0.16) | 0% (0.15) | 0% (0.18) | 0% (0.13) | 0% (0.11) | 0% (0.10) | 0% (0.05) | 0% (0.53) | 0% (0.52) | 0% (0.20) | 0% (0.39) | 0% (0.33) | 0% (0.18) | 0% (0.24) | 0% (0.24) | 0% (0.16) |
| hubble | sparse | 0% (0.30) | 0% (0.24) | 0% (0.27) | 0% (0.20) | 0% (0.20) | 0% (0.18) | 0% (0.22) | 0% (0.22) | 0% (0.03) | 0% (0.43) | 0% (0.40) | 0% (0.28) | 0% (0.37) | 0% (0.32) | 0% (0.29) | 0% (0.27) | 0% (0.32) | 0% (0.30) |
| ihc | medical | 0% (0.33) | 0% (0.39) | 0% (0.41) | 0% (0.20) | 0% (0.15) | 0% (0.30) | 0% (0.12) | 0% (0.12) | 0% (0.13) | 0% (0.78) | 0% (0.68) | 0% (0.63) | 0% (0.55) | 0% (0.61) | 0% (0.57) | 0% (0.43) | 0% (0.57) | 0% (0.44) |
| microaneurysms | medical | 0% (0.70) | 0% (0.72) | 0% (0.75) | 0% (0.55) | 0% (0.51) | 0% (0.66) | 0% (0.26) | 0% (0.28) | 0% (0.25) | 20% (0.80) | 20% (0.77) | 0% (0.82) | 0% (0.70) | 0% (0.72) | 0% (0.82) | 0% (0.62) | 0% (0.68) | 0% (0.80) |
| moon | smooth | 0% (0.55) | 0% (0.55) | 0% (0.77) | 0% (0.37) | 0% (0.35) | 0% (0.72) | 0% (0.19) | 0% (0.21) | 0% (0.42) | 0% (0.62) | 0% (0.61) | 0% (0.83) | 0% (0.57) | 0% (0.57) | 0% (0.87) | 0% (0.47) | 0% (0.53) | 0% (0.83) |
| page | edges | 0% (0.38) | 0% (0.48) | 0% (0.52) | 0% (0.30) | 0% (0.33) | 0% (0.43) | 0% (0.17) | 0% (0.15) | 0% (0.20) | 0% (0.37) | 0% (0.43) | 0% (0.63) | 0% (0.27) | 0% (0.38) | 0% (0.62) | 0% (0.26) | 0% (0.33) | 0% (0.58) |
| retina | medical | 0% (0.71) | 0% (0.70) | 0% (0.84) | 0% (0.27) | 0% (0.29) | 0% (0.77) | 0% (0.15) | 0% (0.15) | 0% (0.17) | 0% (0.64) | 0% (0.60) | 0% (0.86) | 0% (0.60) | 0% (0.61) | 0% (0.85) | 0% (0.59) | 0% (0.60) | 0% (0.86) |
| rocket | natural | 0% (0.32) | 0% (0.31) | 0% (0.63) | 0% (0.27) | 0% (0.26) | 0% (0.59) | 0% (0.22) | 0% (0.22) | 0% (0.23) | 0% (0.38) | 0% (0.38) | 0% (0.76) | 0% (0.34) | 0% (0.38) | 0% (0.75) | 0% (0.30) | 0% (0.37) | 0% (0.74) |
| text | edges | 0% (0.34) | 0% (0.35) | 0% (0.34) | 0% (0.21) | 0% (0.23) | 0% (0.31) | 0% (0.15) | 0% (0.14) | 0% (0.17) | 0% (0.48) | 0% (0.51) | 0% (0.39) | 0% (0.39) | 0% (0.52) | 0% (0.39) | 0% (0.31) | 0% (0.42) | 0% (0.38) |
| house | natural | 0% (0.29) | 0% (0.23) | 0% (0.53) | 0% (0.16) | 0% (0.18) | 0% (0.38) | 0% (0.10) | 0% (0.12) | 0% (0.17) | 0% (0.58) | 0% (0.51) | 0% (0.55) | 0% (0.40) | 0% (0.41) | 0% (0.56) | 0% (0.34) | 0% (0.30) | 0% (0.52) |
| jelly_beans | natural | 0% (0.34) | 0% (0.34) | 0% (0.80) | 0% (0.20) | 0% (0.25) | 0% (0.67) | 0% (0.14) | 0% (0.14) | 0% (0.33) | 0% (0.49) | 0% (0.51) | 0% (0.81) | 0% (0.42) | 0% (0.40) | 0% (0.82) | 0% (0.34) | 0% (0.39) | 0% (0.81) |
| splash | natural | 0% (0.37) | 0% (0.32) | 0% (0.60) | 0% (0.17) | 0% (0.21) | 0% (0.42) | 0% (0.16) | 0% (0.16) | 0% (0.15) | 0% (0.40) | 0% (0.38) | 0% (0.66) | 0% (0.34) | 0% (0.38) | 0% (0.66) | 0% (0.40) | 0% (0.43) | 0% (0.65) |
| baboon | natural | 0% (0.37) | 0% (0.40) | 0% (0.41) | 0% (0.25) | 0% (0.27) | 0% (0.32) | 0% (0.19) | 0% (0.17) | 0% (0.13) | 0% (0.41) | 0% (0.45) | 0% (0.63) | 0% (0.40) | 0% (0.44) | 0% (0.52) | 0% (0.36) | 0% (0.46) | 0% (0.55) |
| airplane | natural | 0% (0.28) | 0% (0.32) | 0% (0.35) | 0% (0.16) | 0% (0.19) | 0% (0.30) | 0% (0.11) | 0% (0.14) | 0% (0.17) | 0% (0.56) | 0% (0.53) | 0% (0.70) | 0% (0.47) | 0% (0.44) | 0% (0.67) | 0% (0.37) | 0% (0.32) | 0% (0.62) |
| sailboat | natural | 0% (0.31) | 0% (0.30) | 0% (0.25) | 0% (0.16) | 0% (0.17) | 0% (0.19) | 0% (0.12) | 0% (0.13) | 0% (0.06) | 0% (0.48) | 0% (0.36) | 0% (0.59) | 0% (0.42) | 0% (0.46) | 0% (0.52) | 0% (0.37) | 0% (0.27) | 0% (0.50) |
| peppers | natural | 0% (0.41) | 0% (0.47) | 0% (0.29) | 0% (0.19) | 0% (0.20) | 0% (0.21) | 0% (0.12) | 0% (0.13) | 0% (0.09) | 40% (0.87) | 20% (0.82) | 0% (0.68) | 0% (0.70) | 0% (0.74) | 0% (0.66) | 0% (0.60) | 0% (0.54) | 0% (0.61) |
| moon_surface | smooth | 0% (0.39) | 0% (0.41) | 0% (0.51) | 0% (0.19) | 0% (0.23) | 0% (0.43) | 0% (0.15) | 0% (0.15) | 0% (0.23) | 0% (0.81) | 0% (0.64) | 0% (0.63) | 0% (0.50) | 0% (0.48) | 0% (0.65) | 0% (0.44) | 0% (0.48) | 0% (0.64) |
| clock | edges | 0% (0.30) | 0% (0.41) | 0% (0.64) | 0% (0.14) | 0% (0.24) | 0% (0.39) | 0% (0.11) | 0% (0.14) | 0% (0.22) | 0% (0.52) | 0% (0.62) | 0% (0.85) | 0% (0.53) | 0% (0.56) | 0% (0.84) | 0% (0.36) | 0% (0.47) | 0% (0.81) |
| chemical_plant | edges | 0% (0.32) | 100% (1.00) | 0% (0.45) | 0% (0.21) | 40% (0.79) | 0% (0.32) | 0% (0.11) | 0% (0.15) | 0% (0.12) | 0% (0.42) | 100% (0.96) | 0% (0.77) | 0% (0.33) | 0% (0.83) | 0% (0.66) | 0% (0.27) | 0% (0.64) | 0% (0.59) |
| couple | natural | 0% (0.38) | 0% (0.41) | 0% (0.39) | 0% (0.22) | 0% (0.24) | 0% (0.27) | 0% (0.14) | 0% (0.15) | 0% (0.13) | 20% (0.83) | 0% (0.84) | 0% (0.60) | 0% (0.72) | 0% (0.66) | 0% (0.58) | 0% (0.57) | 0% (0.53) | 0% (0.52) |
| stream_bridge | natural | 0% (0.16) | 0% (0.18) | 0% (0.28) | 0% (0.19) | 0% (0.16) | 0% (0.20) | 0% (0.12) | 0% (0.12) | 0% (0.06) | 0% (0.53) | 0% (0.39) | 0% (0.41) | 0% (0.44) | 0% (0.37) | 0% (0.42) | 0% (0.32) | 0% (0.26) | 0% (0.39) |
| texture_1_1_01 | texture | 0% (0.32) | 0% (0.30) | 0% (0.15) | 0% (0.15) | 0% (0.18) | 0% (0.14) | 0% (0.10) | 0% (0.10) | 0% (0.07) | 0% (0.57) | 0% (0.54) | 0% (0.22) | 0% (0.44) | 0% (0.36) | 0% (0.21) | 0% (0.31) | 0% (0.33) | 0% (0.20) |
| texture_1_4_01 | texture | 0% (0.45) | 0% (0.42) | 0% (0.57) | 0% (0.34) | 0% (0.34) | 0% (0.57) | 0% (0.17) | 0% (0.18) | 0% (0.23) | 0% (0.43) | 0% (0.45) | 0% (0.58) | 0% (0.47) | 0% (0.46) | 0% (0.58) | 0% (0.48) | 0% (0.47) | 0% (0.58) |
| texture_1_5_02 | texture | 0% (0.80) | 0% (0.80) | 0% (0.13) | 0% (0.65) | 0% (0.74) | 0% (0.12) | 0% (0.33) | 0% (0.40) | 0% (0.07) | 0% (0.26) | 0% (0.26) | 0% (0.14) | 0% (0.13) | 0% (0.14) | 0% (0.13) | 0% (0.13) | 0% (0.14) | 0% (0.13) |
| aerial | aerial | 0% (0.32) | 0% (0.32) | 0% (0.22) | 0% (0.21) | 0% (0.21) | 0% (0.19) | 0% (0.12) | 0% (0.16) | 0% (0.10) | 0% (0.77) | 0% (0.75) | 0% (0.34) | 0% (0.57) | 0% (0.57) | 0% (0.33) | 0% (0.50) | 0% (0.51) | 0% (0.33) |
| aerial_2_2_01 | aerial | 0% (0.30) | 0% (0.34) | 0% (0.43) | 0% (0.22) | 0% (0.22) | 0% (0.36) | 0% (0.16) | 0% (0.12) | 0% (0.18) | 0% (0.50) | 0% (0.48) | 0% (0.53) | 0% (0.47) | 0% (0.49) | 0% (0.54) | 0% (0.39) | 0% (0.42) | 0% (0.53) |
| letter_F | synthetic | 60% (0.68) | 100% (1.00) | 100% (1.00) | 40% (0.49) | 80% (0.82) | 80% (0.90) | 0% (0.13) | 0% (0.16) | 0% (0.46) | 80% (0.79) | 100% (1.00) | 100% (1.00) | 60% (0.77) | 100% (1.00) | 100% (1.00) | 20% (0.81) | 100% (1.00) | 100% (1.00) |
| disc | synthetic | 100% (0.99) | 100% (1.00) | 100% (1.00) | 40% (0.57) | 80% (0.89) | 100% (1.00) | 0% (0.11) | 20% (0.38) | 60% (0.71) | 0% (0.81) | 100% (1.00) | 100% (1.00) | 0% (0.77) | 100% (1.00) | 100% (0.99) | 0% (0.71) | 100% (1.00) | 100% (0.98) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: random 60% hio, random 60% admm, random 60% tv, random 40% hio, random 40% admm, random 40% tv, random 20% hio, random 20% admm, random 20% tv, lowpass 40% hio, lowpass 40% admm, lowpass 40% tv, lowpass 20% hio, lowpass 20% admm, lowpass 20% tv, lowpass 10% hio, lowpass 10% admm, lowpass 10% tv.

*smooth: phantom, moon, moon_surface*

![e5 smooth](sheets/e5_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e5 edges](sheets/e5_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e5 texture](sheets/e5_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e5 natural](sheets/e5_natural.png)

*aerial: aerial, aerial_2_2_01*

![e5 aerial](sheets/e5_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e5 medical](sheets/e5_medical.png)

*sparse: hubble*

![e5 sparse](sheets/e5_sparse.png)

*binary: horse*

![e5 binary](sheets/e5_binary.png)

*synthetic: letter_F, disc*

![e5 synthetic](sheets/e5_synthetic.png)

### E5b. Does TV hurt when nothing is missing?

The complete magnitude is measured (100%), same parameters as in E5.

**Hyperparameters**

| hyperparameter | value |
|---|---|
| methods | hio, admm (no TV), tv |
| fraction measured | 100% |
| seeds | 5 random starts |

**Results over all images**

| condition | runs | success rate (SSIM >= 0.9) | mean SSIM | mean PSNR (dB) | mean iterations |
|---|---|---|---|---|---|
| HIO | 190 | 58.9% | 0.842 | 40.8 | 702 |
| ADMM | 190 | 44.7% | 0.789 | 35.4 | 818 |
| TV | 190 | 7.9% | 0.613 | 26.5 | 928 |

*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are averages over all the runs, the failed ones included (they are quality scores, not success rates).*

**Success rate by image category**

| category | HIO | ADMM | TV |
|---|---|---|---|
| smooth | 40% | 20% | 0% |
| edges | 33% | 43% | 0% |
| texture | 67% | 40% | 0% |
| natural | 55% | 42% | 0% |
| aerial | 50% | 40% | 0% |
| medical | 75% | 40% | 0% |
| sparse | 100% | 60% | 0% |
| binary | 100% | 100% | 100% |
| synthetic | 100% | 100% | 100% |

**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)

| condition | success | ambiguous | degraded | fail |
|---|---|---|---|---|
| HIO | 19 | 8 | 7 | 4 |
| ADMM | 12 | 10 | 8 | 8 |
| TV | 3 | 0 | 22 | 13 |

**Observations**

- With the complete magnitude TV hurts: mean SSIM 0.84 for HIO, 0.79 for ADMM without TV and 0.61 for TV, success rate 59%, 45% and 8%. The smoothness prior pays off only when a lot of the data is missing. ADMM without TV is also worse than HIO when everything is measured.

<details><summary>Per image: success rate (mean SSIM) for every condition</summary>

| image | category | HIO | ADMM | TV |
|---|---|---|---|---|
| phantom | smooth | 0% (0.62) | 0% (0.75) | 0% (0.64) |
| cameraman | edges | 100% (1.00) | 100% (0.99) | 0% (0.86) |
| coins | edges | 0% (0.73) | 0% (0.60) | 0% (0.39) |
| horse | binary | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| astronaut | natural | 60% (0.70) | 100% (1.00) | 0% (0.81) |
| brick | texture | 40% (0.84) | 0% (0.64) | 0% (0.35) |
| cell | medical | 40% (0.75) | 0% (0.57) | 0% (0.87) |
| cat | natural | 80% (0.97) | 40% (0.71) | 0% (0.47) |
| coffee | natural | 100% (1.00) | 80% (0.93) | 0% (0.60) |
| grass | texture | 100% (1.00) | 80% (0.93) | 0% (0.24) |
| gravel | texture | 100% (1.00) | 60% (0.84) | 0% (0.21) |
| hubble | sparse | 100% (1.00) | 60% (0.87) | 0% (0.23) |
| ihc | medical | 100% (1.00) | 100% (1.00) | 0% (0.62) |
| microaneurysms | medical | 100% (0.99) | 60% (0.92) | 0% (0.81) |
| moon | smooth | 40% (0.80) | 20% (0.79) | 0% (0.80) |
| page | edges | 20% (0.78) | 20% (0.64) | 0% (0.59) |
| retina | medical | 60% (0.88) | 0% (0.73) | 0% (0.83) |
| rocket | natural | 0% (0.60) | 0% (0.51) | 0% (0.77) |
| text | edges | 80% (0.93) | 40% (0.83) | 0% (0.40) |
| house | natural | 80% (0.89) | 40% (0.65) | 0% (0.62) |
| jelly_beans | natural | 0% (0.67) | 0% (0.58) | 0% (0.85) |
| splash | natural | 20% (0.62) | 0% (0.49) | 0% (0.64) |
| baboon | natural | 20% (0.49) | 20% (0.51) | 0% (0.60) |
| airplane | natural | 60% (0.91) | 20% (0.80) | 0% (0.71) |
| sailboat | natural | 40% (0.84) | 0% (0.67) | 0% (0.59) |
| peppers | natural | 100% (1.00) | 100% (1.00) | 0% (0.69) |
| moon_surface | smooth | 80% (0.88) | 40% (0.78) | 0% (0.66) |
| clock | edges | 0% (0.74) | 0% (0.83) | 0% (0.86) |
| chemical_plant | edges | 0% (0.56) | 100% (1.00) | 0% (0.76) |
| couple | natural | 100% (1.00) | 100% (1.00) | 0% (0.63) |
| stream_bridge | natural | 60% (0.79) | 40% (0.66) | 0% (0.40) |
| texture_1_1_01 | texture | 80% (0.89) | 40% (0.80) | 0% (0.23) |
| texture_1_4_01 | texture | 0% (0.56) | 0% (0.57) | 0% (0.58) |
| texture_1_5_02 | texture | 80% (0.96) | 60% (0.90) | 0% (0.14) |
| aerial | aerial | 100% (1.00) | 80% (0.96) | 0% (0.36) |
| aerial_2_2_01 | aerial | 0% (0.63) | 0% (0.57) | 0% (0.52) |
| letter_F | synthetic | 100% (1.00) | 100% (1.00) | 100% (1.00) |
| disc | synthetic | 100% (1.00) | 100% (1.00) | 100% (1.00) |

</details>

**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. Columns: HIO, ADMM, TV.

*smooth: phantom, moon, moon_surface*

![e5f smooth](sheets/e5f_smooth.png)

*edges: cameraman, coins, text, page, clock, chemical_plant*

![e5f edges](sheets/e5f_edges.png)

*texture: brick, grass, gravel, texture_1_1_01, texture_1_4_01, texture_1_5_02*

![e5f texture](sheets/e5f_texture.png)

*natural: astronaut, cat, coffee, rocket, house, jelly_beans, splash, baboon, airplane, sailboat, peppers, couple, stream_bridge*

![e5f natural](sheets/e5f_natural.png)

*aerial: aerial, aerial_2_2_01*

![e5f aerial](sheets/e5f_aerial.png)

*medical: cell, ihc, microaneurysms, retina*

![e5f medical](sheets/e5f_medical.png)

*sparse: hubble*

![e5f sparse](sheets/e5f_sparse.png)

*binary: horse*

![e5f binary](sheets/e5f_binary.png)

*synthetic: letter_F, disc*

![e5f synthetic](sheets/e5f_synthetic.png)

## 3. Limitations

- Images are 64x64 and padded to 128x128; not square images are squeezed to a square.
- The support is known exactly (the image region) except in E3b, and the measurements have no noise.
- The success threshold (SSIM >= 0.9) is our choice. 27% of the HIO runs in E1 have an SSIM between 0.6 and 0.99, those are neither clear successes nor failures, so look at the pictures.
- Most experiments use 5 random seeds per image and condition, E1 and E2 use 10. Images in the same category are few for some categories (binary 1, sparse 1, aerial 2, synthetic 2), so their percentages are rough.
- The reconstructions are scored against the original, which is known because the measurement is simulated from it. In a real experiment only the Fourier error would be available.
- The TV parameters were tuned on three of the evaluated images.

## 4. Reproduce

```
python src/experiments.py      # run / load all the experiments (results go to results/tables/)
```
