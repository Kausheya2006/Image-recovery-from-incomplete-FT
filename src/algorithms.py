"""Phase retrieval: Error Reduction (ER) and Hybrid Input-Output (HIO)."""
import numpy as np
from scipy.ndimage import binary_dilation
from utils import pad_image


# ---------- the individual steps ----------

def initial_estimate(M, init="random", rng=None, mask=None):
    """F0 = M * exp(j * phase0), the phase is zero or random.
    Coefficients that were not measured (mask False) start at 0."""
    if init == "zero":
        phase = np.zeros(M.shape)
    else:
        phase = rng.uniform(-np.pi, np.pi, M.shape)
    F = M * np.exp(1j * phase)
    if mask is not None:
        F = np.where(mask, F, 0)
    return F


def fourier_projection(G, M, mask=None):
    """keep the phase of G, put the measured magnitude M back (eq. 3).
    Where nothing was measured (mask False) G is left as it is."""
    new = M * G / (np.abs(G) + 1e-12)
    if mask is None:
        return new
    return np.where(mask, new, G)


def valid_pixels(g, support, nonneg=True):
    """pixels that satisfy the spatial constraints: inside the support (and >= 0)"""
    if nonneg:
        return support & (g >= 0)
    return support


def spatial_projection(g, support, nonneg=True):
    """keep the valid pixels, everything else becomes 0"""
    g = g.real
    return np.where(valid_pixels(g, support, nonneg), g, 0)


def fourier_error(G, M, mask=None):
    """how far is |G| from the measured magnitude (relative, only where measured)"""
    diff = np.abs(G) - M
    if mask is not None:
        diff, M = diff[mask], M[mask]
    return np.linalg.norm(diff) / np.linalg.norm(M)


# ---------- the algorithms ----------

class ER:
    """Error Reduction: only |F| is known, the phase is guessed and refined.

    n_iter      : maximum number of iterations
    tol         : stop early when the fourier error goes below this
    patience    : (optional) stop early if the error did not improve by at least
                  min_gain (relative) during the last `patience` iterations
    nonneg      : use the non-negativity constraint
    use_support : use the known support (the original image region), otherwise the
                  whole padded canvas is allowed
    margin      : make the support looser, it is grown by this many pixels in every direction
    mask        : which fourier coefficients were measured (None = all)
    """

    def __init__(self, image, pad_factor=2, n_iter=200, init="random", seed=0,
                 tol=1e-3, patience=None, min_gain=0.01,
                 nonneg=True, use_support=True, margin=0, mask=None):
        self.image = image
        self.n_iter = n_iter
        self.init = init
        self.rng = np.random.default_rng(seed)
        self.tol = tol
        self.patience = patience
        self.min_gain = min_gain
        self.nonneg = nonneg
        self.mask = mask

        padded, self.region = pad_image(image, pad_factor)
        self.support = self.region if use_support else np.ones_like(self.region)
        if use_support and margin > 0:
            self.support = binary_dilation(self.region, structure=np.ones((3, 3)), iterations=margin)
        self.M = np.abs(np.fft.fft2(padded))      # the measurement (magnitude only)

    def crop(self, g):
        """take the original-size region out of the padded canvas"""
        return g[self.region].reshape(self.image.shape)

    def should_stop(self):
        """True if the error is small enough, or it stopped improving"""
        if self.errors[-1] < self.tol:
            return True
        if self.patience is not None and len(self.errors) > self.patience:
            old = self.errors[-self.patience - 1]
            best_recent = min(self.errors[-self.patience:])
            if old - best_recent < self.min_gain * old:
                return True
        return False

    def run(self, save_every=25):
        F = initial_estimate(self.M, self.init, self.rng, self.mask)
        self.errors = []
        self.history = {0: self.crop(np.fft.ifft2(F).real)}   # iteration -> image

        for k in range(1, self.n_iter + 1):
            g = spatial_projection(np.fft.ifft2(F), self.support, self.nonneg)
            G = np.fft.fft2(g)

            self.errors.append(fourier_error(G, self.M, self.mask))
            if k % save_every == 0:
                self.history[k] = self.crop(g)
            if self.should_stop():
                break
            F = fourier_projection(G, self.M, self.mask)

        self.n_done = k                              # iterations actually run
        self.history[k] = self.crop(g)               # make sure the last one is saved
        self.recon = self.crop(g)
        return self.recon


class HIO(ER):
    """Hybrid Input-Output: same loop as ER, but pixels that break the constraints
    are not just zeroed, they are pushed down using feedback from the previous estimate.
    (tol / patience / min_gain / nonneg / use_support / mask work the same as in ER)"""

    def __init__(self, image, beta=0.9, **kwargs):
        super().__init__(image, **kwargs)
        self.beta = beta

    def run(self, save_every=25):
        F = initial_estimate(self.M, self.init, self.rng, self.mask)
        g = np.fft.ifft2(F).real                     # current spatial estimate
        self.errors = []
        self.history = {0: self.crop(g)}

        for k in range(1, self.n_iter + 1):
            g_prime = np.fft.ifft2(F).real           # result of the fourier constraint
            ok = valid_pixels(g_prime, self.support, self.nonneg)
            g = np.where(ok, g_prime, g - self.beta * g_prime)    # eq. 4
            F = fourier_projection(np.fft.fft2(g), self.M, self.mask)

            # measure the error on the constrained image so it is comparable with ER
            g_c = spatial_projection(g, self.support, self.nonneg)
            self.errors.append(fourier_error(np.fft.fft2(g_c), self.M, self.mask))

            if k % save_every == 0:
                self.history[k] = self.crop(g_c)
            if self.should_stop():
                break

        self.n_done = k
        self.history[k] = self.crop(g_c)
        self.recon = self.crop(g_c)
        return self.recon
