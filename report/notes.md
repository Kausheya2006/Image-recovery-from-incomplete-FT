## summary
- **HIO works, ER (almost) never does.** Over all 38 images, HIO recovers the image (SSIM >= 0.9) in 62% of the runs, ER in 0.8% (3 of 380 runs).
- **It depends strongly on the image.** 13 images succeed for all 10 seeds (aerial, cameraman, coffee, couple, disc, grass, gravel, horse, hubble, ihc, letter F, microaneurysms, peppers). 6 never succeed in any seed (chemical plant, clock, jelly beans, phantom, rocket, texture 1.4.01). The rest depend on the random start.
- **Random restarts help and the Fourier error can choose between them.** The success rate goes from 62% with one start to 72%, 79% and 84% with the best of 2, 5 and 10 starts. For every image where at least one of the 10 seeds works, the run with the lowest Fourier error was a successful one.
- **The constraints must be right.** Known support and non-negativity are both needed, with at least 2x zero padding (success 59% at 2x, 79% at 3x). A support that is only 4 pixels too large (6% of the image width) already cuts the success rate from 59% to 15%.
- **Incomplete magnitudes.** Low-pass data degrades gradually (blurry results), random coefficients degrade sharply, high-pass data fails completely. With 80% of the low-pass coefficients the success rate is 47%, with 20% it is 2%.
- **TV regularisation** raises the mean SSIM for severely incomplete data (for example 0.25 for HIO and 0.39 for TV with 40% random coefficients), mainly for smooth and medical images. It hurts textured images, and it hurts when the data is complete. The success rate stays low in all of these conditions (at most 12%).

## e1
- ER stalls: its mean SSIM is 0.37 and its mean PSNR 18.5 dB, its best run in the whole experiment reaches SSIM 0.94. HIO has a mean SSIM of 0.85 and a mean PSNR of 41.6 dB. ER stops after 429 iterations on average (stalled), HIO runs that succeed need 492 iterations, the ones that fail use all 1000.
- HIO results are mostly either perfect or bad: 57% of the runs have SSIM >= 0.99 and 17% are below 0.6, but 27% are in between. Those in-between runs are often partly correct, look at the pictures below (red numbers).
- Success rate of HIO by image type: binary 100% (1 image), sparse 100% (1), synthetic 100% (2), medical 72%, texture 68%, natural 57%, aerial 55%, smooth 47%, edges 42%. The first three groups have very few images.
- 13 images succeed for all 10 seeds, 6 images never succeed, and 19 images succeed for some seeds only (for example astronaut 80%, house 70%, coins 20%, baboon 10%).

## e1b
- The best beta is about 0.5 to 0.7, not the usual 0.9: success rate 58% (beta 0.1), 70% (0.3), 74% (0.5), 73% (0.7), 59% (0.9), 52% (1.0). It falls on both sides: a very small beta gives too little feedback (beta 0.1 needs 914 iterations on average, close to the 1000 limit), a large beta is less stable.
- Only 5 seeds per image are used here, so the difference between 0.5 and 0.7 is within the noise.

## e2
- Zero phase and one random phase are equivalent for HIO (60.5% for zero phase, which is a single deterministic run per image, and 61.6% averaged over the random seeds). ER fails with both (0% and 0.8%).
- Restarts: the success rate is 61.6% with one start, 71.6% with the best of 2, 78.9% with the best of 5 and 84.2% with the best of 10.
- 32 of the 38 images have at least one successful seed among the 10. For all 32, the run with the lowest Fourier error was a successful run, so the restarts can be chosen without knowing the original (the measurements here are noise free). The other 6 images never succeed, whatever the seed.

## e3
- Both constraints are needed. Without constraints, or with non-negativity only, the success rate is 0-1% for every padding ratio. Support alone gives 19% at 2x and 12% at 3x. Both together: 0% (1x), 6% (1.5x), 59% (2x), 79% (3x). The mean SSIM with both constraints is 0.20, 0.45, 0.84, 0.92.
- Without padding (1x) the support is the whole array, so nothing is constrained, and nothing works even with both constraints switched on.
- With both constraints at 2x, binary, sparse and synthetic images succeed 100%, medical 75%, texture 67%, natural 55%, aerial 50%, smooth 40%, edges 33%. At 3x every image type reaches at least 67%.

## e3b
- The exact support is a strong assumption. Success rate: 59% (exact), 41% (+2 pixels), 15% (+4), 1% (+8), 0% (+16 and no support). The image is 64 pixels wide, so +4 pixels is 6%.
- The synthetic images tolerate the most (80% at +4 pixels, 20% at +8), natural images and textures drop faster (natural: 55%, 37%, 15%, 0%).

## e4
- Low-pass (the lowest frequencies are measured): the mean SSIM falls gradually, 0.79 (80% measured), 0.65, 0.59, 0.49 (20%), the success rate from 47% to 2%. The images become blurry with ringing (see the sheets).
- Random coefficients: the mean SSIM falls faster, 0.66, 0.40, 0.25, 0.15, the success rate from 24% to 0%. Below 60% the results are mostly noise.
- High-pass: fails at every level (mean SSIM 0.13 down to 0.04, 0% success). The low frequencies hold most of the image energy and the overall shape.
- For comparison, with all coefficients measured the success rate is 62% (mean SSIM 0.85), so even 80% of the low-pass coefficients costs a lot (47%).
- With 80% low-pass coefficients: binary 100%, synthetic 90%, medical 65%, natural 54%, aerial 50%, smooth 40%, texture 27%, edges 20%.

## e4b
- ER is poor everywhere: mean SSIM about 0.31-0.35 for low-pass at every level (it does not get worse because it never recovers much to begin with), 0.34 down to 0.13 for random, 0.08 down to 0.03 for high-pass. Only 3 of 2280 runs reach SSIM 0.9.
- With 20% random coefficients ER and HIO are about the same (0.13 and 0.15): the advantage of HIO disappears when the data is very incomplete.

## e5
- Tuning (40% random coefficients, 3 images): ADMM without TV works best with lam = 300, rho = 1 (mean SSIM 0.39), ADMM with TV with lam = 3000, rho = 10 (0.61). A larger rho is much better for TV, for plain ADMM a small one.
- Mean SSIM (HIO, ADMM, TV): random 60%: 0.40, 0.45, 0.48; random 40%: 0.25, 0.31, 0.39; random 20%: 0.15, 0.17, 0.18; low-pass 40%: 0.59, 0.59, 0.61; low-pass 20%: 0.49, 0.53, 0.60; low-pass 10%: 0.40, 0.46, 0.57.
- The success rate (SSIM >= 0.9) stays low for all three methods, at most 12% in every condition (ADMM 1-12%, TV 2-8%, HIO 0-5%). The TV term improves the average image, it does not make the hard images succeed.
- Keeping the best of 5 runs by Fourier error: TV wins at the severe settings (random 40%: HIO 0.28, ADMM 0.34, TV 0.45; random 20%: 0.15, 0.18, 0.32; low-pass 10%: 0.50, 0.55, 0.59), but with mild data loss TV is worse (low-pass 40%: HIO 0.68, ADMM 0.71, TV 0.64).
- Part of the gain comes from the ADMM solver alone, not from TV: for the binary image (horse) HIO reaches 0.16 and ADMM 0.74 at 40% random; for the synthetic images 0.53 and 0.86.
- TV helps images with large smooth regions and medical images: at 40% random, smooth 0.24 (ADMM) to 0.48 (TV), medical 0.30 to 0.62, natural 0.21 to 0.32. It is worse for textures (0.33 to 0.23) and for fine detail. Per image, TV is better than plain ADMM for 25 of 38 images and worse for 9 (brick, cat, chemical plant, coins, grass, gravel, hubble, texture 1.1.01, texture 1.5.02). Largest gains: cell, retina, jelly beans, moon, cameraman.
- Caveats: lam and rho were tuned for one setting on three images that are also evaluated, so the TV numbers are a bit optimistic; 5 seeds per condition; ADMM is not guaranteed to converge for this non-convex problem, results change with the seed; the paper uses three shifted measurements per image, here there is one masked magnitude.

## e5f
- With the complete magnitude TV hurts: mean SSIM 0.84 for HIO, 0.79 for ADMM without TV and 0.61 for TV, success rate 59%, 45% and 8%. The smoothness prior pays off only when a lot of the data is missing. ADMM without TV is also worse than HIO when everything is measured.

## limitations
- Images are 64x64 and padded to 128x128; not square images are squeezed to a square.
- The support is known exactly (the image region) except in E3b, and the measurements have no noise.
- The success threshold (SSIM >= 0.9) is our choice. 27% of the HIO runs in E1 have an SSIM between 0.6 and 0.99, those are neither clear successes nor failures, so look at the pictures.
- Most experiments use 5 random seeds per image and condition, E1 and E2 use 10. Images in the same category are few for some categories (binary 1, sparse 1, aerial 2, synthetic 2), so their percentages are rough.
- The reconstructions are scored against the original, which is known because the measurement is simulated from it. In a real experiment only the Fourier error would be available.
- The TV parameters were tuned on three of the evaluated images.
