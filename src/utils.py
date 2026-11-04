"""Loading images and zero padding."""
import numpy as np
from PIL import Image


def load_image(path, size=128):
    """grayscale, resize, scale to [0, 1]"""
    im = Image.open(path).convert("L").resize((size, size))
    return np.array(im) / 255.0


def pad_image(image, factor=2):
    """put the image in the centre of a black canvas, also return the support mask"""
    h, w = image.shape
    r, c = (h * factor - h) // 2, (w * factor - w) // 2
    padded = np.zeros((h * factor, w * factor))
    support = np.zeros(padded.shape, dtype=bool)
    padded[r:r+h, c:c+w] = image
    support[r:r+h, c:c+w] = True
    return padded, support
