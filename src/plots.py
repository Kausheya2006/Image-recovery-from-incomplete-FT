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
