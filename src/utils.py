"""Loading images and zero padding."""
import numpy as np
from PIL import Image


def load_image(path, size=128):
    """grayscale, resize, scale to [0, 1]"""
    im = Image.open(path).convert("L").resize((size, size))
    return np.array(im) / 255.0


def make_synthetic(kind, size=128):
    """simple images made in code: an asymmetric letter F and a (symmetric) disc"""
    img = np.zeros((size, size))
    s = size // 8
    if kind == "F":
        img[1*s:7*s, 2*s:3*s] = 1          # vertical bar
        img[1*s:2*s, 2*s:6*s] = 1          # top bar
        img[3*s:4*s, 2*s:5*s] = 1          # middle bar
    elif kind == "disc":
        y, x = np.mgrid[:size, :size]
        img[(y - size / 2) ** 2 + (x - size / 2) ** 2 < (3 * s) ** 2] = 1
    return img


def pad_image(image, factor=2):
    """put the image in the centre of a black canvas, also return the mask of where the image is"""
    h, w = image.shape
    H, W = int(round(h * factor)), int(round(w * factor))
    r, c = (H - h) // 2, (W - w) // 2
    padded = np.zeros((H, W))
    region = np.zeros((H, W), dtype=bool)
    padded[r:r+h, c:c+w] = image
    region[r:r+h, c:c+w] = True
    return padded, region
