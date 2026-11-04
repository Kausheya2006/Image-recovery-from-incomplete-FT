"""Metrics and comparison with the original image."""
import numpy as np


def mse(a, b):
    return np.mean((a - b) ** 2)


def align_flip(recon, image):
    """return recon or its 180-degree rotation, whichever is closer to the original
    (the rotated image has the same fourier magnitude, so both are valid solutions)"""
    rotated = recon[::-1, ::-1]
    if mse(rotated, image) < mse(recon, image):
        return rotated
    return recon
