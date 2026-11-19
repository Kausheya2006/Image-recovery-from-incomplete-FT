"""How to run reconstructions: one run (settings -> one table row), or many runs in parallel."""
import os
import numpy as np
import pandas as pd
from concurrent.futures import ProcessPoolExecutor

from config import IMAGES, IMAGE_DIR, DEFAULTS, N_JOBS
from utils import load_image, make_synthetic, pad_image
from algorithms import ER, HIO
from tv import TVADMM
from masks import get_mask
from metrics import evaluate, align


def get_image(name, size):
    if IMAGES[name] is None:
        return make_synthetic(name.split("_")[-1], size)
    return load_image(os.path.join(IMAGE_DIR, IMAGES[name]), size)


def make_model(s, img):
    """build ER / HIO / ADMM / TV from a settings dict"""
    padded, _ = pad_image(img, s["pad_factor"])
    mask = get_mask(s["mask_kind"], padded.shape, s["keep"], seed=s["seed"])
    kwargs = dict(pad_factor=s["pad_factor"], n_iter=s["n_iter"], init=s["init"], seed=s["seed"],
                  tol=s["tol"], patience=s["patience"], nonneg=s["nonneg"],
                  use_support=s["use_support"], margin=s["margin"], mask=mask)
    if s["algorithm"] == "er":
        if kwargs["patience"] is None:
            kwargs["patience"] = 100          # ER stalls, no need to run it for the full n_iter
        return ER(img, **kwargs)
    if s["algorithm"] in ("admm", "tv"):          # admm = no TV term, tv = with TV term
        return TVADMM(img, lam=s["lam"], rho1=s["rho1"], rho2=s["rho2"], rho3=s["rho3"],
                      use_tv=(s["algorithm"] == "tv"), **kwargs)
    return HIO(img, beta=s["beta"], **kwargs)


def run_once(setting):
    """one reconstruction -> one row of the results table"""
    s = {**DEFAULTS, **setting}
    img = get_image(s["image"], s["size"])
    model = make_model(s, img)
    recon = model.run()

    row = {**s, **evaluate(recon, img), "iters": model.n_done, "fourier_err": model.errors[-1]}
    if setting.get("keep_recon"):
        row["recon"] = align(recon, img)
    return row


def run_all(settings, n_jobs=N_JOBS):
    """run many settings in parallel, returns a DataFrame"""
    with ProcessPoolExecutor(n_jobs) as pool:
        rows = list(pool.map(run_once, settings, chunksize=4))
    return pd.DataFrame(rows)


def run_key(setting):
    """what identifies a run: all its settings (the defaults filled in), as a tuple"""
    s = {**DEFAULTS, **setting}
    key = []
    for name in DEFAULTS:
        v = s[name]
        is_number = isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, (bool, np.bool_))
        if v is None or (is_number and np.isnan(v)):
            key.append("none")                       # None is saved as an empty cell, read back as NaN
        else:
            key.append(round(float(v), 9) if is_number else str(v))
    return tuple(key)


def load_table(csv_path):
    """the saved table (empty if there is none). Settings that were added to DEFAULTS after the table
    was made get their default value, which is what those runs used."""
    if not os.path.exists(csv_path):
        return pd.DataFrame()
    table = pd.read_csv(csv_path)
    for name, value in DEFAULTS.items():
        if name not in table:
            table[name] = value
    return table


def run_cached(csv_path, settings, n_jobs=N_JOBS):
    """Run only the settings that are not in the saved table yet, save everything, and return the
    rows that were asked for. So adding an image or a seed only runs the new ones."""
    old = load_table(csv_path)
    done = set(old[list(DEFAULTS)].apply(lambda row: run_key(row.to_dict()), axis=1)) if len(old) else set()

    missing = [s for s in settings if run_key(s) not in done]
    if missing:
        print(f"{os.path.basename(csv_path)}: running {len(missing)} new runs ({len(settings) - len(missing)} already saved)")
        new = run_all(missing, n_jobs)
        old = pd.concat([old, new], ignore_index=True)
        old.to_csv(csv_path, index=False)

    asked = set(run_key(s) for s in settings)
    keys = old[list(DEFAULTS)].apply(lambda row: run_key(row.to_dict()), axis=1)
    return old[keys.isin(asked)].reset_index(drop=True)


def grid(**options):
    """all combinations, e.g. grid(image=[...], seed=[0, 1]) -> list of settings dicts"""
    settings = [{}]
    for key, values in options.items():
        settings = [{**s, key: v} for s in settings for v in values]
    return settings
