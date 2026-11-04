"""Which Fourier coefficients are measured (True = measured).
The masks are in the same layout as np.fft.fft2 output (zero frequency at [0, 0])."""
import numpy as np


def radius(shape):
    """distance of every fft2 coefficient from the zero frequency"""
    fy = np.fft.fftfreq(shape[0])[:, None]
    fx = np.fft.fftfreq(shape[1])[None, :]
    return np.sqrt(fy ** 2 + fx ** 2)


def lowpass_mask(shape, keep):
    """keep the fraction `keep` of coefficients closest to the zero frequency"""
    r = radius(shape)
    cutoff = np.quantile(r, keep)
    return r <= cutoff


def highpass_mask(shape, keep):
    """keep the fraction `keep` of coefficients farthest from the zero frequency"""
    r = radius(shape)
    cutoff = np.quantile(r, 1 - keep)
    return r >= cutoff


def random_mask(shape, keep, seed=0):
    """random coefficients. F(-u,-v) is the conjugate of F(u,v) for a real image, so
    the mask has to be symmetric, otherwise we would measure only half of a pair"""
    rng = np.random.default_rng(seed)
    m = rng.random(shape) < keep
    iy = (-np.arange(shape[0])) % shape[0]
    ix = (-np.arange(shape[1])) % shape[1]
    m_flipped = m[iy][:, ix]                       # the mask value of the partner coefficient
    first = np.arange(m.size).reshape(shape) <= np.arange(m.size).reshape(shape)[iy][:, ix]
    return np.where(first, m, m_flipped)


def get_mask(kind, shape, keep=1.0, seed=0):
    """kind: full / lowpass / highpass / random.  returns None when everything is measured"""
    if kind == "full" or keep >= 1.0:
        return None
    if kind == "lowpass":
        return lowpass_mask(shape, keep)
    if kind == "highpass":
        return highpass_mask(shape, keep)
    return random_mask(shape, keep, seed)
