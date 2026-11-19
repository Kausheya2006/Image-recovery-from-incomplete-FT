"""Writes report/results.md: every experiment with its hyperparameters, the result tables and the
reconstructed images of ALL the images (also the ones that failed), so the results can be checked by eye.
Every number comes from the tables in results/tables/. The comments are in report/notes.md.

    python src/make_report.py
"""
import os
import hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")

from config import (IMAGES, CATEGORIES, CATEGORY_OF, DEFAULTS, SIZE, SEEDS, FEW_SEEDS,
                    SUCCESS_SSIM, SRC_DIR, N_JOBS)
import experiments as ex
from runner import run_all, run_key, get_image
from metrics import condition_status
from plots import plot_sheet

ROOT = os.path.abspath(os.path.join(SRC_DIR, ".."))
REPORT = os.path.join(ROOT, "report")
SHEETS = os.path.join(REPORT, "sheets")
FIGURES = os.path.join(ROOT, "results", "figures")
CACHE = os.path.join(ROOT, "results", "arrays", "recons.npz")
STATUSES = ["success", "ambiguous", "degraded", "fail"]

CONSTRAINTS = {(False, False): "none", (True, False): "NN", (False, True): "S", (True, True): "NN+S"}


# ---------- small helpers ----------

def fmt(v):
    return f"{v:.2f}" if isinstance(v, (float, np.floating)) else str(v)


def md_table(df):
    """DataFrame -> markdown table (the index is the first column)"""
    df = df.reset_index()
    lines = ["| " + " | ".join(str(c) for c in df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def pct(k):
    return f"{int(round(k * 100))}%"


def read_notes():
    """report/notes.md: sections that start with '## <id>' (e1, e1b, e2, ...)"""
    path = os.path.join(REPORT, "notes.md")
    notes, current = {}, None
    if os.path.exists(path):
        for line in open(path).read().split("\n"):
            if line.startswith("## "):
                current = line[3:].strip()
                notes[current] = []
            elif current:
                notes[current].append(line)
    return {k: "\n".join(v).strip() for k, v in notes.items()}


# ---------- reconstructions ----------

def setting_of(row):
    s = {}
    for k in DEFAULTS:
        v = row[k]
        if isinstance(v, (float, np.floating)) and np.isnan(v):
            v = None
        elif isinstance(v, np.generic):
            v = v.item()
        s[k] = v
    return s


def reconstructions(chosen):
    """The reconstruction (aligned to the original) of every chosen run, as uint8 images.
    The runs are deterministic, so we just run them again (the tables only keep the numbers)."""
    cache = dict(np.load(CACHE)) if os.path.exists(CACHE) else {}
    settings = [setting_of(r) for _, r in chosen.iterrows()]
    keys = [hashlib.md5(str(run_key(s)).encode()).hexdigest() for s in settings]
    todo = {k: s for k, s in zip(keys, settings) if k not in cache}
    if todo:
        print(f"  re-running {len(todo)} runs to get the images")
        rows = run_all([{**s, "keep_recon": True} for s in todo.values()], N_JOBS)
        old = chosen.set_index(pd.Index(keys))
        for k, rec, ssim in zip(todo, rows.recon, rows.ssim):
            expected = old.loc[k].ssim if not isinstance(old.loc[k], pd.DataFrame) else old.loc[k].ssim.iloc[0]
            assert abs(ssim - expected) < 1e-6, "a run did not give the same result the second time"
            cache[k] = (np.clip(rec, 0, 1) * 255).round().astype(np.uint8)
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        np.savez_compressed(CACHE, **cache)
    return [cache[k].astype(float) / 255 for k in keys]


def best_by_fourier(df):
    """for every image and condition: the run with the lowest fourier error (what we could pick
    without knowing the original)"""
    return df.loc[df.groupby(["image", "label"]).fourier_err.idxmin()]


def first_group(df):
    """E2: the first group of seeds of every image and strategy"""
    return df[df.group == 0]


# ---------- one experiment section ----------

def section(spec, notes):
    df = spec["df"].copy().reset_index(drop=True)
    df["success"] = (df.ssim >= SUCCESS_SSIM).astype(float)
    df["category"] = df.image.map(CATEGORY_OF)
    order = spec["order"]
    exp = spec["id"]

    out = [f"## {spec['title']}", "", spec["purpose"], "", "**Hyperparameters**", "", md_table(spec["hyper"]), ""]
    if spec.get("extra"):
        out += [spec["extra"], ""]

    overall = df.groupby("label").agg(runs=("ssim", "size"), success=("success", "mean"), ssim=("ssim", "mean"),
                                      psnr=("psnr", "mean"), iters=("iters", "mean")).loc[order]
    shown = pd.DataFrame({"runs": overall.runs,
                          "success rate (SSIM >= 0.9)": [f"{v * 100:.1f}%" for v in overall.success],
                          "mean SSIM": [f"{v:.3f}" for v in overall.ssim],
                          "mean PSNR (dB)": [f"{v:.1f}" for v in overall.psnr],
                          "mean iterations": [f"{v:.0f}" for v in overall.iters]})
    shown.index.name = "condition"
    out += ["**Results over all images**", "", md_table(shown), "",
            "*runs = images x seeds. The success rate is the share of runs with SSIM >= 0.9. Mean SSIM, PSNR and iterations are "
            "averages over all the runs, the failed ones included (they are quality scores, not success rates).*", ""]

    bycat = df.pivot_table(index="category", columns="label", values="success")[order].loc[list(CATEGORIES)]
    bycat = bycat.apply(lambda col: [f"{v * 100:.0f}%" for v in col])
    out += ["**Success rate by image category**", "", md_table(bycat), ""]

    status = df.groupby(["label", "image"]).ssim.apply(condition_status).unstack(0)
    counts = pd.DataFrame({lab: status[lab].value_counts() for lab in order}).reindex(STATUSES).fillna(0).astype(int).T
    counts.index.name = "condition"
    out += ["**Number of images in each status** (over the seeds of each image: success = at least 80% of the runs succeed, "
            "ambiguous = 20-80%, degraded = fewer but the median SSIM is still >= 0.6, fail = otherwise)", "", md_table(counts), ""]

    for png, caption in spec.get("figures", []):
        if os.path.exists(os.path.join(FIGURES, png)):
            out += [f"![{caption}](../results/figures/{png})", f"*{caption}*", ""]

    if notes.get(exp):
        out += ["**Observations**", "", notes[exp], ""]

    per_image = df.groupby(["image", "label"]).agg(s=("success", "mean"), q=("ssim", "mean")).reset_index()
    per_image["cell"] = [f"{s * 100:.0f}% ({q:.2f})" for s, q in zip(per_image.s, per_image.q)]
    table = per_image.pivot(index="image", columns="label", values="cell")[order].loc[list(IMAGES)]
    table.insert(0, "category", [CATEGORY_OF[i] for i in table.index])
    out += ["<details><summary>Per image: success rate (mean SSIM) for every condition</summary>", "", md_table(table), "", "</details>", ""]

    chosen = spec["pick"](df) if "pick" in spec else best_by_fourier(df)
    chosen = chosen.reset_index(drop=True)
    recs = reconstructions(chosen)
    lookup = {(r.image, r.label): (rec, r.ssim) for (_, r), rec in zip(chosen.iterrows(), recs)}
    out += ["**Reconstructed images** (every image, failures included). Each picture is the run with the lowest Fourier error "
            "among the seeds; the number above it is the aligned SSIM, green = success (>= 0.9), red = failed. "
            "Columns: " + ", ".join(order) + ".", ""]
    os.makedirs(SHEETS, exist_ok=True)
    for cat, names in CATEGORIES.items():
        path = os.path.join(SHEETS, f"{exp}_{cat}.png")
        plot_sheet({n: get_image(n, SIZE) for n in names}, lookup, order, path)
        out += [f"*{cat}: {', '.join(names)}*", "", f"![{exp} {cat}](sheets/{exp}_{cat}.png)", ""]
    return "\n".join(out)


# ---------- the experiments ----------

def fixed_settings(varied):
    """the default settings, with the ones that this experiment varies marked"""
    rows = {}
    for k, v in DEFAULTS.items():
        rows[k] = {"value": "varied (see below)" if k in varied else str(v)}
    return pd.DataFrame(rows).T.rename_axis("setting")


def hyper_table(varied, extra_rows=None):
    rows = [(k, str(v)) for k, v in extra_rows or []]
    return pd.DataFrame(rows, columns=["hyperparameter", "value"]).set_index("hyperparameter")


def restart_table(df, n):
    """split the seeds in groups of n, keep in each group the run with the lowest fourier error"""
    rows = []
    for (img, algo), g in df.groupby(["image", "algorithm"]):
        g = g.sort_values("seed")
        for k, start in enumerate(range(0, len(g) - n + 1, n)):
            group = g.iloc[start:start + n]
            rows.append(group.loc[group.fourier_err.idxmin()].to_dict() | {"group": k})
    return pd.DataFrame(rows)


def build_specs():
    base_hyper = [("image size", f"{SIZE}x{SIZE}"), ("algorithm", "HIO, beta = 0.9 (ER: stops after 100 iterations without improvement)"),
                  ("max iterations", DEFAULTS["n_iter"]), ("stop when Fourier error <", DEFAULTS["tol"]),
                  ("initial phase", "random"), ("zero padding", "2x"), ("constraints", "known support + non-negativity")]
    specs = []

    e1 = ex.baseline()
    e1["label"] = e1.algorithm.map({"er": "ER", "hio": "HIO"})
    specs.append(dict(id="e1", title="E1. ER vs HIO", df=e1, order=["ER", "HIO"],
                      purpose="Both algorithms with the same settings on every image.",
                      hyper=hyper_table(None, base_hyper + [("algorithms", "ER, HIO"), ("seeds", f"{len(SEEDS)} random starts ({SEEDS[0]}-{SEEDS[-1]})")]),
                      figures=[("e1_ssim.png", "mean SSIM per image (error bars: std over the seeds)"), ("e1_convergence.png", "Fourier error against the iteration (house)")]))

    e1b = ex.beta_sweep()
    e1b["label"] = e1b.beta.map(lambda b: f"beta={b}")
    specs.append(dict(id="e1b", title="E1b. The HIO feedback parameter beta", df=e1b, order=[f"beta={b}" for b in ex.BETAS],
                      purpose="HIO with different beta.",
                      hyper=hyper_table(None, base_hyper + [("beta", ex.BETAS), ("seeds", f"{len(FEW_SEEDS)} random starts")]),
                      figures=[("e1_beta.png", "success rate against beta")]))

    e2 = ex.initialization()
    parts = []
    for algo, name in [("hio", "HIO"), ("er", "ER")]:
        d = e2[e2.algorithm == algo]
        zero = d[d.init == "zero"].assign(group=0, label=f"{name} zero")
        rand = d[d.init == "random"].assign(label=f"{name} 1 random")
        rand["group"] = rand.seed
        parts += [zero, rand] + [restart_table(d[d.init == "random"], n).assign(label=f"{name} best of {n}") for n in [5, 10]]
    e2t = pd.concat(parts, ignore_index=True)
    order2 = [f"{a} {s}" for a in ["HIO", "ER"] for s in ["zero", "1 random", "best of 5", "best of 10"]]
    specs.append(dict(id="e2", title="E2. Phase initialization", df=e2t, order=order2, pick=first_group,
                      purpose="Zero phase, one random phase, and several random restarts (the run with the lowest Fourier error of N random starts is kept). "
                              "Each random result is one seed; 'best of N' splits the seeds into groups of N. The pictures show the first seed / the first group.",
                      hyper=hyper_table(None, base_hyper + [("initial phase", "zero, random"), ("restarts N", "1, 5, 10 (chosen by the lowest Fourier error)"),
                                                           ("seeds", f"{len(SEEDS)} random starts")]),
                      figures=[("e2_restarts.png", "success rate with N restarts, per image"), ("e2_restarts_mean.png", "mean success rate against N")]))

    e3 = ex.constraints()
    e3["label"] = [f"{CONSTRAINTS[(n, s)]} {p}x" for n, s, p in zip(e3.nonneg, e3.use_support, e3.pad_factor)]
    order3 = [f"{c} {p}x" for c in CONSTRAINTS.values() for p in ex.PAD_FACTORS]
    specs.append(dict(id="e3", title="E3. Spatial constraints and oversampling", df=e3, order=order3,
                      purpose="Constraints: none, NN = non-negativity only, S = known support only, NN+S = both. Oversampling = zero padding ratio "
                              "(1.0 = no padding, then the support is the whole array and constrains nothing). HIO.",
                      hyper=hyper_table(None, [r for r in base_hyper if r[0] not in ("zero padding", "constraints")]
                                        + [("constraints", "none / NN / S / NN+S"), ("zero padding", ex.PAD_FACTORS), ("seeds", f"{len(FEW_SEEDS)} random starts")]),
                      figures=[("e3_success.png", "success rate against padding"), ("e3_ssim.png", "mean SSIM against padding"),
                               ("e3_heatmap.png", "success rate, constraints x padding"), ("e3_convergence.png", "Fourier error against the iteration (house)")]))

    e3b = ex.loose_support()
    e3b["label"] = e3b.margin.map(lambda m: f"+{m}px")
    specs.append(dict(id="e3b", title="E3b. Looser support", df=e3b, order=[f"+{m}px" for m in ex.MARGINS],
                      purpose="The support is grown by a margin of pixels in every direction (the canvas is 128x128 and the image 64x64, so +32px means no support at all). HIO.",
                      hyper=hyper_table(None, [r for r in base_hyper if r[0] != "constraints"] + [("constraints", "support grown by the margin + non-negativity"),
                                                                                                  ("margin (pixels)", ex.MARGINS), ("seeds", f"{len(FEW_SEEDS)} random starts")]),
                      figures=[("e3b_success.png", "success rate against margin"), ("e3b_heatmap.png", "success rate per image against margin")]))

    full = e1[(e1.algorithm == "hio") & (e1.seed < len(FEW_SEEDS))].assign(mask_kind="full", keep=1.0, label="full 100%")
    for algo, name, fn, seeds_txt in [("hio", "E4. Incomplete Fourier measurements (HIO)", ex.masks, FEW_SEEDS), ("er", "E4b. Incomplete Fourier measurements (ER)", ex.masks_er, FEW_SEEDS)]:
        m = fn()
        m["label"] = [f"{k} {pct(f)}" for k, f in zip(m.mask_kind, m.keep)]
        if algo == "hio":
            m = pd.concat([full, m], ignore_index=True)
        order4 = (["full 100%"] if algo == "hio" else []) + [f"{k} {pct(f)}" for k in ex.MASK_KINDS for f in ex.KEEP_LEVELS]
        figs = ([("e4_masks.png", "the masks (40% kept)"), ("e4_success.png", "success rate against the fraction measured"), ("e4_ssim.png", "mean SSIM"),
                 ("e4_psnr.png", "mean PSNR"), ("e4_convergence.png", "Fourier error against the iteration (house, 40%)")] if algo == "hio" else
                [("e4_er_vs_hio.png", "ER compared with HIO")])
        specs.append(dict(id="e4" if algo == "hio" else "e4b", title=name, df=m, order=order4,
                          purpose="Only a fraction of the Fourier magnitudes (of the padded 128x128 spectrum) is measured: the lowest frequencies (lowpass), "
                                  "the highest (highpass) or random symmetric coefficients (random). The Fourier error is computed on the measured coefficients only.",
                          hyper=hyper_table(None, [r for r in base_hyper if r[0] != "algorithm"] + [("algorithm", "HIO, beta = 0.9" if algo == "hio" else "ER (stops after 100 iterations without improvement)"),
                                                                                                    ("mask", ex.MASK_KINDS), ("fraction measured", ex.KEEP_LEVELS), ("seeds", f"{len(seeds_txt)} random starts (the random mask changes with the seed)")]),
                          figures=figs))

    tune = ex.tv_tuning()
    tuned = ex.tuned_parameters(tune)
    tune_table = tune.groupby(["algorithm", "lam", "rho1"]).ssim.mean().unstack().round(3)
    tune_md = ("**Tuning of lam and rho** (mean SSIM, 40% random coefficients, images " + ", ".join(ex.TUNING_IMAGES) + f", {len(FEW_SEEDS)} seeds; rho1 = rho2 = rho3):\n\n"
               + md_table(tune_table) + "\n\nChosen: " + "; ".join(f"{a}: lam = {t['lam']}, rho = {t['rho1']}" for a, t in tuned.items()))
    e5 = ex.tv_comparison(tuned=tuned)
    e5["label"] = [f"{k} {pct(f)} {a}" for k, f, a in zip(e5.mask_kind, e5.keep, e5.algorithm)]
    order5 = [f"{k} {pct(f)} {a}" for k, f in ex.TV_CONDITIONS for a in ex.TV_METHODS]
    specs.append(dict(id="e5", title="E5. Total variation regularisation", df=e5, order=order5, extra=tune_md,
                      purpose="HIO, ADMM without the TV term, and ADMM with TV (Chang, Lou, Ng, Zeng 2016, with one measurement) on severely incomplete measurements.",
                      hyper=hyper_table(None, [("methods", "hio (beta = 0.9), admm (no TV), tv (ADMM + TV)"), ("conditions (mask, fraction measured)", ex.TV_CONDITIONS),
                                               ("lam / rho (admm)", f"{tuned['admm']['lam']} / {tuned['admm']['rho1']}"), ("lam / rho (tv)", f"{tuned['tv']['lam']} / {tuned['tv']['rho1']}"),
                                               ("max iterations", DEFAULTS["n_iter"]), ("seeds", f"{len(FEW_SEEDS)} random starts"), ("TV", "isotropic, periodic boundary"),
                                               ("constraints", "box [0, 1] + known support, 2x padding")]),
                      figures=[("e5_ssim.png", "mean SSIM against the fraction measured"), ("e5_heatmap_random_40.png", "per image, 40% random"),
                               ("e5_heatmap_lowpass_20.png", "per image, 20% lowpass"), ("e5_convergence.png", "Fourier error against the iteration (house)")]))

    e5f = ex.tv_full_data(tuned=tuned)
    e5f["label"] = e5f.algorithm.map({"admm": "ADMM", "tv": "TV"})
    hio_full = full.assign(label="HIO")
    specs.append(dict(id="e5f", title="E5b. Does TV hurt when nothing is missing?", df=pd.concat([hio_full, e5f], ignore_index=True), order=["HIO", "ADMM", "TV"],
                      purpose="The complete magnitude is measured (100%), same parameters as in E5.",
                      hyper=hyper_table(None, [("methods", "hio, admm (no TV), tv"), ("fraction measured", "100%"), ("seeds", f"{len(FEW_SEEDS)} random starts")]),
                      figures=[]))
    return specs


# ---------- the setup part ----------

def setup_section():
    img_rows = [(n, CATEGORY_OF[n], IMAGES[n] or "made in code") for n in IMAGES]
    images = pd.DataFrame(img_rows, columns=["image", "category", "file in images/"]).set_index("image")
    meaning = {
        "image": "which image", "size": "images are resized to size x size (not square images are squeezed)", "algorithm": "hio / er / admm / tv",
        "beta": "HIO feedback parameter", "seed": "seed of the random initial phase (and of the random mask)", "init": "initial phase: zero or random",
        "pad_factor": "zero padding: canvas = pad_factor x image size", "nonneg": "non-negativity constraint on / off",
        "use_support": "known support (the image region) on / off", "margin": "pixels the support is grown by", "mask_kind": "which Fourier coefficients are measured",
        "keep": "fraction of the coefficients measured", "n_iter": "maximum number of iterations", "tol": "stop when the Fourier error is below this",
        "patience": "stop when the error did not improve by 1% in this many iterations (ER uses 100, the others none)",
        "lam": "ADMM: weight of the data term", "rho1": "ADMM penalty for z = Fu", "rho2": "ADMM penalty for v = u", "rho3": "ADMM penalty for p = grad u",
    }
    defaults = pd.DataFrame([(k, str(v), meaning[k]) for k, v in DEFAULTS.items()], columns=["setting", "default", "meaning"]).set_index("setting")
    lines = [
        "# Results: phase retrieval from incomplete Fourier magnitude", "",
        "Every experiment of the project with its hyperparameters, the result tables, and the reconstructed images of **all** the images, "
        "also the ones where the reconstruction failed. Generated by `src/make_report.py` from the tables in `results/tables/` "
        "(one row per run, every seed), the figures are in `results/figures/`.", "",
        "## 0. How to read this", "",
        "- Only the **magnitude** of the Fourier transform of a known image is given to the algorithm. It has to recover the image (and the phase).",
        "- Each reconstruction is first **aligned** to the original (best circular shift, and the 180 degree rotation if closer, because a shifted or rotated "
        "image has the same Fourier magnitude), then scored against the original with **MSE, PSNR and SSIM**.",
        f"- A run is a **success** if the aligned **SSIM >= {SUCCESS_SSIM}** (a threshold chosen by us; the SSIMs are mostly either close to 1 or low, "
        "see E1). PSNR is in dB, computed with the image range [0, 1], capped at 100 dB.",
        "- The **Fourier error** is ||  |F(estimate)| - M || / || M || on the measured coefficients. It needs no original, so it is what a real "
        "experiment could use to choose between runs.",
        "- In the picture sheets every image is shown with its SSIM (green = success, red = failed).", "",
        "## 1. Setup", "", f"### 1.1 Images ({len(IMAGES)})", "",
        "Originals from the USC-SIPI database and scikit-image sample data (sources and licenses: `images/SOURCES.md`), plus two shapes made in code "
        f"(`letter_F` asymmetric, `disc` symmetric). Converted to grayscale, resized to {SIZE}x{SIZE}, values scaled to [0, 1].", "", md_table(images), "",
        "### 1.2 Settings of one run", "", md_table(defaults), "",
        "### 1.3 Algorithms", "",
        "- **ER** (error reduction): inverse FFT, set pixels outside the support / negative pixels to 0, FFT, put the measured magnitude back and keep the phase.",
        "- **HIO** (hybrid input-output): same, but pixels that break the constraints become `g_old - beta * g'` instead of 0.",
        "- **ADMM / TV**: ADMM for `min TV(u) + lam/2 || |Fu| - b ||^2` with `0 <= u <= 1` inside the support; `admm` is the same solver without the TV term.",
        f"- Seeds: {len(SEEDS)} random starts where restarts are compared (E1, E2), {len(FEW_SEEDS)} for the other experiments.", ""]
    return "\n".join(lines)


def main():
    notes = read_notes()
    parts = [setup_section()]
    if notes.get("summary"):
        parts.append("## 1b. Summary of the findings\n\n" + notes["summary"] + "\n")
    parts.append("## 2. Experiments\n")
    for spec in build_specs():
        print(spec["title"])
        parts.append(section(spec, notes).replace("## ", "### ", 1))
    if notes.get("limitations"):
        parts.append("## 3. Limitations\n\n" + notes["limitations"] + "\n")
    parts.append("## 4. Reproduce\n\n```\npython src/experiments.py      # run / load all the experiments\npython src/make_report.py      # rebuild this file\n```\n")
    with open(os.path.join(REPORT, "results.md"), "w") as f:
        f.write("\n".join(parts))
    print("written report/results.md")


if __name__ == "__main__":
    main()
