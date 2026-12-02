"""Plot helpers. They only read what ER / HIO saved (history, errors, recon)."""
import numpy as np
import matplotlib.pyplot as plt
from metrics import mse


def plot_history(er, n_show=6):
    """original + the reconstruction at a few iterations"""
    iters = sorted(er.history)
    pick = np.linspace(0, len(iters) - 1, min(n_show, len(iters))).astype(int)
    iters = [iters[i] for i in pick]

    fig, axes = plt.subplots(1, len(iters) + 1, figsize=(2.5 * (len(iters) + 1), 3))
    axes[0].imshow(er.image, cmap="gray")
    axes[0].set_title("original")
    for ax, k in zip(axes[1:], iters):
        ax.imshow(er.history[k], cmap="gray")
        ax.set_title(f"iter {k}")
    for ax in axes:
        ax.axis("off")
    plt.show()


def plot_error(er):
    plt.semilogy(er.errors)
    plt.axhline(er.tol, color="r", linestyle="--", label=f"tol = {er.tol}")   # stopping threshold
    plt.xlabel("iteration")
    plt.ylabel("fourier error")
    plt.legend()
    plt.grid(True)
    plt.show()


def plot_comparison(er):
    """original and final reconstruction side by side"""
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    axes[0].imshow(er.image, cmap="gray", vmin=0, vmax=1)
    axes[0].set_title("original")
    axes[1].imshow(er.recon, cmap="gray", vmin=0, vmax=1)
    axes[1].set_title(f"reconstructed (iter {er.n_done}), MSE = {mse(er.recon, er.image):.4f}")
    for ax in axes:
        ax.axis("off")
    plt.show()


def plot_bars(df, value, group="image", hue="algorithm", save=None):
    """mean of `value` per group, one bar per hue, error bar = std over the runs"""
    stats = df.groupby([group, hue])[value].agg(["mean", "std"]).unstack()
    ax = stats["mean"].plot.bar(yerr=stats["std"], capsize=2, figsize=(10, 4))
    ax.set_ylabel(value)
    ax.grid(axis="y")
    plt.tight_layout()
    if save:
        plt.savefig(save, dpi=150)
    plt.show()


def plot_lines(df, x, value, hue=None, save=None):
    """mean of `value` against x (one line per hue), averaged over images and seeds"""
    fig, ax = plt.subplots(figsize=(6, 4))
    groups = [(None, df)] if hue is None else df.groupby(hue)
    for name, d in groups:
        m = d.groupby(x)[value].mean()
        ax.plot(m.index, m.values, marker="o", label=name)
    ax.set_xlabel(x)
    ax.set_ylabel(value)
    ax.grid(True)
    if hue is not None:
        ax.legend(title=hue)
    plt.tight_layout()
    if save:
        plt.savefig(save, dpi=150)
    plt.show()


def plot_heatmap(table, title="", save=None, vmin=0, vmax=1):
    """table: DataFrame (rows x columns) of numbers"""
    fig, ax = plt.subplots(figsize=(1 + 0.9 * table.shape[1], 1 + 0.45 * table.shape[0]))
    im = ax.imshow(table.values, cmap="viridis", vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(table.shape[1]))
    ax.set_xticklabels(table.columns)
    ax.set_yticks(range(table.shape[0]))
    ax.set_yticklabels(table.index)
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            ax.text(j, i, f"{table.values[i, j]:.2f}", ha="center", va="center", color="w", fontsize=8)
    ax.set_title(title)
    plt.colorbar(im)
    plt.tight_layout()
    if save:
        plt.savefig(save, dpi=150)
    plt.show()


def plot_recon_grid(runs, rows, cols, originals=None, save=None, size=1.7):
    """One panel for every (row, col) value, showing the reconstruction. If there are several
    seeds, the run with the lowest fourier error is shown (we cannot pick by SSIM in a real problem).
    runs      : result of run_all(..., keep_recon=True)
    originals : dict row value -> original image, shown as an extra first column"""
    runs = runs.reset_index(drop=True)
    best = runs.loc[runs.groupby([rows, cols]).fourier_err.idxmin()].set_index([rows, cols])
    row_vals = list(dict.fromkeys(runs[rows]))
    col_vals = list(dict.fromkeys(runs[cols]))
    offset = 1 if originals is not None else 0

    fig, axes = plt.subplots(len(row_vals), len(col_vals) + offset,
                             figsize=(size * (len(col_vals) + offset), size * 1.25 * len(row_vals)), squeeze=False)
    for i, r in enumerate(row_vals):
        if originals is not None:
            axes[i, 0].imshow(originals[r], cmap="gray", vmin=0, vmax=1)
            axes[i, 0].set_title("original" if i == 0 else "", fontsize=8)
        for j, c in enumerate(col_vals):
            run = best.loc[(r, c)]
            axes[i, j + offset].imshow(run.recon, cmap="gray", vmin=0, vmax=1)
            title = f"{c}\n" if i == 0 else ""
            axes[i, j + offset].set_title(f"{title}SSIM {run.ssim:.2f}", fontsize=8)
        axes[i, 0].set_ylabel(str(r), fontsize=8)
    for ax in axes.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
    plt.tight_layout()
    if save:
        plt.savefig(save, dpi=150)
    plt.show()


def plot_sheet(originals, results, columns, save, tile=1.15, font=6, dpi=110, transpose=False):
    """One row per image: the original, then the reconstruction for every column.
    The SSIM is written above each picture, red = failed (below the success threshold).
    originals : dict image name -> original image
    results   : dict (image name, column) -> (reconstruction, ssim)"""
    from config import SUCCESS_SSIM
    names = list(originals)
    if transpose:                       # rows = conditions, columns = images
        import textwrap
        fig, axes = plt.subplots(len(columns) + 1, len(names), figsize=(tile * len(names) + 0.6, tile * 1.3 * (len(columns) + 1)), squeeze=False)
        for j, name in enumerate(names):
            axes[0, j].imshow(originals[name], cmap="gray", vmin=0, vmax=1)
            axes[0, j].set_title(name, fontsize=font)
            for i, col in enumerate(columns):
                rec, ssim = results[(name, col)]
                axes[i + 1, j].imshow(rec, cmap="gray", vmin=0, vmax=1)
                axes[i + 1, j].set_xlabel(f"{ssim:.2f}", fontsize=font, labelpad=2, color="green" if ssim >= SUCCESS_SSIM else "red")
        axes[0, 0].set_ylabel("original", fontsize=font + 1)
        for i, col in enumerate(columns):
            axes[i + 1, 0].set_ylabel(textwrap.fill(col, 8), fontsize=font + 1)
        for ax in axes.ravel():
            ax.set_xticks([])
            ax.set_yticks([])
        plt.tight_layout(pad=0.3, h_pad=0.6)
        plt.savefig(save, dpi=dpi)
        plt.close()
        return
    fig, axes = plt.subplots(len(names), len(columns) + 1,
                             figsize=(tile * (len(columns) + 1), tile * 1.25 * len(names)), squeeze=False)
    for i, name in enumerate(names):
        axes[i, 0].imshow(originals[name], cmap="gray", vmin=0, vmax=1)
        axes[i, 0].set_ylabel(name, fontsize=font + 1)
        if i == 0:
            axes[i, 0].set_title("original\n(numbers = SSIM)", fontsize=font)
        for j, col in enumerate(columns):
            rec, ssim = results[(name, col)]
            ax = axes[i, j + 1]
            ax.imshow(rec, cmap="gray", vmin=0, vmax=1)
            title = f"{ssim:.2f}"
            if i == 0:
                title = col.replace(" ", "\n", 1) + "\n" + title
            ax.set_title(title, fontsize=font, color="green" if ssim >= SUCCESS_SSIM else "red")
    for ax in axes.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
    plt.tight_layout(pad=0.3, h_pad=1.0)
    plt.savefig(save, dpi=dpi)
    plt.close()
