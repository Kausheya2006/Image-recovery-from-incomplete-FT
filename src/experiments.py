"""One function per experiment. Each one builds its list of runs, runs them in parallel and returns
the results as a table (one row per run). The table is saved in results/tables/ and loaded from there
the next time (delete the csv to rerun).

    python experiments.py                  run (or load) all the experiments
    python experiments.py baseline masks   only these

In a notebook:      import experiments as ex;  df = ex.baseline()
Try one on a few images first, without saving:   ex.baseline(images=["house"], seeds=[0, 1], cache=False)

The images and seeds to use are in config.py. (10 seeds are used where restarts are compared, 5 elsewhere.)"""
import os
import sys

from config import IMAGES, TABLES, SEEDS, FEW_SEEDS, TUNING_IMAGES
from runner import grid, run_all, run_cached

MASK_KINDS = ["lowpass", "highpass", "random"]
KEEP_LEVELS = [0.8, 0.6, 0.4, 0.2]                      # fraction of the fourier coefficients measured
PAD_FACTORS = [1.0, 1.5, 2.0, 3.0]
MARGINS = [0, 2, 4, 8, 16, 32]                          # pixels the support is made looser by
BETAS = [0.1, 0.3, 0.5, 0.7, 0.9, 1.0]

# TV experiment
TV_METHODS = ["hio", "admm", "tv"]
TV_CONDITIONS = [("random", 0.6), ("random", 0.4), ("random", 0.2),
                 ("lowpass", 0.4), ("lowpass", 0.2), ("lowpass", 0.1)]
TV_LAMBDAS = [30, 300, 3000]
TV_RHOS = [1.0, 10.0, 100.0]


def _run(name, settings, cache):
    """run the settings, or load the saved table of this experiment"""
    if not cache:
        return run_all(settings)
    os.makedirs(TABLES, exist_ok=True)
    return run_cached(os.path.join(TABLES, name + ".csv"), settings)


def _names(images):
    return list(IMAGES) if images is None else list(images)


# ---------- 1. baseline: ER vs HIO ----------

def baseline(images=None, seeds=None, cache=True):
    """ER and HIO with the default settings (support + non-negativity, 2x padding, random start)"""
    settings = grid(image=_names(images), algorithm=["er", "hio"], seed=seeds or SEEDS)
    return _run("e1_algorithms", settings, cache)


def beta_sweep(images=None, seeds=None, cache=True):
    """the feedback parameter of HIO"""
    settings = grid(image=_names(images), beta=BETAS, seed=seeds or FEW_SEEDS)
    return _run("e1_beta", settings, cache)


# ---------- 2. phase initialization ----------

def initialization(images=None, seeds=None, cache=True):
    """zero phase (deterministic, so only one run) and random phase (one run per seed,
    the multiple restarts are chosen from these in the analysis), for ER and HIO"""
    seeds = seeds or SEEDS
    settings = grid(image=_names(images), algorithm=["er", "hio"], init=["zero"], seed=[seeds[0]])
    settings += grid(image=_names(images), algorithm=["er", "hio"], init=["random"], seed=seeds)
    return _run("e2_init", settings, cache)


# ---------- 3. spatial constraints and oversampling ----------

def constraints(images=None, seeds=None, cache=True):
    """non-negativity and known support on / off, for different zero padding ratios (HIO)"""
    settings = grid(image=_names(images), nonneg=[False, True], use_support=[False, True],
                    pad_factor=PAD_FACTORS, seed=seeds or FEW_SEEDS)
    return _run("e3_constraints", settings, cache)


def loose_support(images=None, seeds=None, cache=True):
    """the support is grown by `margin` pixels, so it is not exactly the image region any more (HIO)"""
    settings = grid(image=_names(images), margin=MARGINS, seed=seeds or FEW_SEEDS)
    return _run("e3b_margin", settings, cache)


# ---------- 4. incomplete fourier measurements ----------

def masks(images=None, seeds=None, cache=True):
    """low-pass, high-pass and random masks at different fractions measured (HIO)"""
    settings = grid(image=_names(images), mask_kind=MASK_KINDS, keep=KEEP_LEVELS, seed=seeds or FEW_SEEDS)
    return _run("e4_masks", settings, cache)


def masks_er(images=None, seeds=None, cache=True):
    """the same masks with ER, to compare with HIO"""
    settings = grid(image=_names(images), algorithm=["er"], mask_kind=MASK_KINDS, keep=KEEP_LEVELS,
                    seed=seeds or FEW_SEEDS)
    return _run("e4_masks_er", settings, cache)


# ---------- 5. total variation regularisation ----------

def tv_tuning(images=None, seeds=None, cache=True):
    """lam and rho of ADMM (without and with TV), 40% random coefficients measured"""
    settings = []
    for algo in ["admm", "tv"]:
        for img in (images or TUNING_IMAGES):
            for lam in TV_LAMBDAS:
                for rho in TV_RHOS:
                    for seed in (seeds or FEW_SEEDS):
                        settings.append(dict(image=img, algorithm=algo, mask_kind="random", keep=0.4,
                                             lam=lam, rho1=rho, rho2=rho, rho3=rho, seed=seed))
    return _run("e5_tuning", settings, cache)


def tuned_parameters(tuning):
    """the lam / rho with the highest mean SSIM, for admm and for tv"""
    tuned = {}
    for algo in ["admm", "tv"]:
        lam, rho = tuning[tuning.algorithm == algo].groupby(["lam", "rho1"]).ssim.mean().idxmax()
        tuned[algo] = dict(lam=lam, rho1=rho, rho2=rho, rho3=rho)
    return tuned


def tv_settings(conditions, images, seeds, tuned, keep_recon=False):
    """HIO, ADMM and TV on the same incomplete measurements"""
    settings = []
    for algo in TV_METHODS:
        extra = {} if algo == "hio" else tuned[algo]
        for mask_kind, keep in conditions:
            for img in images:
                for seed in seeds:
                    settings.append(dict(image=img, algorithm=algo, mask_kind=mask_kind, keep=keep,
                                         seed=seed, keep_recon=keep_recon, **extra))
    return settings


def tv_comparison(images=None, seeds=None, tuned=None, cache=True):
    """HIO vs ADMM vs TV for severely incomplete measurements"""
    tuned = tuned or tuned_parameters(tv_tuning())
    settings = tv_settings(TV_CONDITIONS, _names(images), seeds or FEW_SEEDS, tuned)
    return _run("e5_tv", settings, cache)


def tv_full_data(images=None, seeds=None, tuned=None, cache=True):
    """does TV hurt when the whole magnitude is measured?"""
    tuned = tuned or tuned_parameters(tv_tuning())
    settings = [dict(image=img, algorithm=algo, seed=seed, **tuned[algo])
                for algo in ["admm", "tv"] for img in _names(images) for seed in (seeds or FEW_SEEDS)]
    return _run("e5_full_data", settings, cache)


# ---------- run them from the terminal ----------

ALL = {"baseline": baseline, "beta_sweep": beta_sweep, "initialization": initialization,
       "constraints": constraints, "loose_support": loose_support, "masks": masks, "masks_er": masks_er,
       "tv_tuning": tv_tuning, "tv_comparison": tv_comparison, "tv_full_data": tv_full_data}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(ALL)
    for name in wanted:
        if name not in ALL:
            sys.exit(f"unknown experiment '{name}', choose from: {', '.join(ALL)}")
        df = ALL[name]()
        print(f"{name}: {len(df)} runs, success rate {(df.ssim >= 0.9).mean():.2f}")
