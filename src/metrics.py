"""Metrics and comparison with the original image."""
import numpy as np
from scipy.ndimage import uniform_filter


def mse(a, b):
    return np.mean((a - b) ** 2)


def psnr(a, b, data_range=1.0):
    m = mse(a, b)
    if m < 1e-10:
        return 100.0                  # cap, so that perfect results do not give inf
    return 10 * np.log10(data_range ** 2 / m)


def ssim(a, b, data_range=1.0, win=7):
    """structural similarity, uniform win x win window (same settings as skimage's default)"""
    c1, c2 = (0.01 * data_range) ** 2, (0.03 * data_range) ** 2  # stability constants
    n = win * win   # sliding box filter
    cov_norm = n / (n - 1)            # sample covariance

    mu_a, mu_b = uniform_filter(a, win), uniform_filter(b, win)  # sliding avg; same shape as image
    var_a = cov_norm * (uniform_filter(a * a, win) - mu_a ** 2)  # Var(X) = E(X^2) - E(X)^2
    var_b = cov_norm * (uniform_filter(b * b, win) - mu_b ** 2)
    cov = cov_norm * (uniform_filter(a * b, win) - mu_a * mu_b)  # Cov(X, Y) = E(XY) - E(X)E(Y)

    s = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2))
    pad = (win - 1) // 2
    return s[pad:-pad, pad:-pad].mean()     # ignore the border where the window sticks out


def best_shift(cand, image):
    """circular shift that moves cand onto image (peak of the cross-correlation)"""
    corr = np.fft.ifft2(np.fft.fft2(image) * np.conj(np.fft.fft2(cand))).real
    dy, dx = np.unravel_index(np.argmax(corr), corr.shape)
    return np.roll(cand, (dy, dx), axis=(0, 1))


def align(recon, image):
    """Fix the trivial ambiguities of phase retrieval: a shifted or 180-degree rotated
    image has the same fourier magnitude. Try both (with the best shift), keep the closest."""
    candidates = [recon, recon[::-1, ::-1]]
    candidates += [best_shift(c, image) for c in candidates]
    return min(candidates, key=lambda c: mse(c, image))


def align_flip(recon, image):
    """only the 180-degree rotation (no shift)"""
    rotated = recon[::-1, ::-1]
    return rotated if mse(rotated, image) < mse(recon, image) else recon


def evaluate(recon, image):
    """align first, then compute the quality metrics"""
    rec = align(recon, image)
    return {"mse": mse(rec, image), "psnr": psnr(rec, image), "ssim": ssim(rec, image)}


def condition_status(ssims, threshold=0.9):
    """one word for a group of runs (e.g. the 10 seeds of one condition)"""
    ssims = np.array(ssims)
    rate = np.mean(ssims >= threshold)
    if rate >= 0.8:
        return "success"
    if rate > 0.2:
        return "ambiguous"          # works for some random starts, not for others
    if np.median(ssims) >= 0.6:
        return "degraded"
    return "fail"
