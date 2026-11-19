"""What to test on: the images, the seeds and the default settings.
Change things here, the experiments only read from this file."""
import os

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(SRC_DIR, "..", "images")
TABLES = os.path.join(SRC_DIR, "..", "results", "tables")      # every experiment saves its table here

# all the images the experiments are run on: name -> path inside images/ (None = made in code)
IMAGES = {
    # scikit-image sample data
    "phantom":        "skimage/phantom.png",
    "cameraman":      "skimage/camera.png",
    "coins":          "skimage/coins.png",
    "horse":          "skimage/horse.png",
    "astronaut":      "skimage/astronaut.png",
    "brick":          "skimage/brick.png",
    "cell":           "skimage/cell.png",
    "cat":            "skimage/chelsea.png",
    "coffee":         "skimage/coffee.png",
    "grass":          "skimage/grass.png",
    "gravel":         "skimage/gravel.png",
    "hubble":         "skimage/hubble_deep_field.jpg",
    "ihc":            "skimage/ihc.png",
    "microaneurysms": "skimage/microaneurysms.png",
    "moon":           "skimage/moon.png",
    "page":           "skimage/page.png",
    "retina":         "skimage/retina.jpg",
    "rocket":         "skimage/rocket.jpg",
    "text":           "skimage/text.png",
    # USC-SIPI, misc
    "house":          "sipi/misc/4.1.05.tiff",
    "jelly_beans":    "sipi/misc/4.1.07.tiff",
    "splash":         "sipi/misc/4.2.01.tiff",
    "baboon":         "sipi/misc/4.2.03.tiff",
    "airplane":       "sipi/misc/4.2.05.tiff",
    "sailboat":       "sipi/misc/4.2.06.tiff",
    "peppers":        "sipi/misc/4.2.07.tiff",
    "moon_surface":   "sipi/misc/5.1.09.tiff",
    "clock":          "sipi/misc/5.1.12.tiff",
    "chemical_plant": "sipi/misc/5.1.13.tiff",
    "couple":         "sipi/misc/5.2.08.tiff",
    "stream_bridge":  "sipi/misc/5.2.10.tiff",
    # USC-SIPI, textures and aerials
    "texture_1_1_01": "sipi/textures/1.1.01.tiff",
    "texture_1_4_01": "sipi/textures/1.4.01.tiff",
    "texture_1_5_02": "sipi/textures/1.5.02.tiff",
    "aerial":         "sipi/aerials/2.1.01.tiff",
    "aerial_2_2_01":  "sipi/aerials/2.2.01.tiff",
    # made in code (an asymmetric and a symmetric shape)
    "letter_F":       None,
    "disc":           None,
}

# what kind of image it is, to see if the results depend on it
CATEGORIES = {
    "smooth":    ["phantom", "moon", "moon_surface"],
    "edges":     ["cameraman", "coins", "text", "page", "clock", "chemical_plant"],
    "texture":   ["brick", "grass", "gravel", "texture_1_1_01", "texture_1_4_01", "texture_1_5_02"],
    "natural":   ["astronaut", "cat", "coffee", "rocket", "house", "jelly_beans", "splash", "baboon",
                  "airplane", "sailboat", "peppers", "couple", "stream_bridge"],
    "aerial":    ["aerial", "aerial_2_2_01"],
    "medical":   ["cell", "ihc", "microaneurysms", "retina"],
    "sparse":    ["hubble"],
    "binary":    ["horse"],
    "synthetic": ["letter_F", "disc"],
}
CATEGORY_OF = {name: cat for cat, names in CATEGORIES.items() for name in names}
assert set(CATEGORY_OF) == set(IMAGES), set(IMAGES) ^ set(CATEGORY_OF)

# smaller sets for the parts that only need a few examples
SHOWCASE_IMAGES = ["phantom", "cameraman", "coins", "horse", "baboon", "aerial", "house", "letter_F", "disc"]   # for the galleries (pictures of all of them would be too many)
GALLERY_IMAGES = ["house", "cameraman", "letter_F"]       # reconstruction pictures with many settings
TUNING_IMAGES = ["house", "cameraman", "letter_F"]        # tuning of the TV parameters

SIZE = 64                          # every image is resized to SIZE x SIZE (not square images are squeezed)
SEEDS = list(range(10))            # random starts per condition
FEW_SEEDS = list(range(5))         # for the experiments that are more expensive
N_JOBS = int(os.environ.get("N_JOBS", 3))      # parallel processes (fewer = cooler laptop), e.g. N_JOBS=2 python ...

SUCCESS_SSIM = 0.9                 # a run counts as success if the aligned SSIM is at least this

# settings of one run, every experiment changes only some of them
DEFAULTS = dict(
    image="house", size=SIZE, algorithm="hio", beta=0.9, seed=0, init="random",
    pad_factor=2, nonneg=True, use_support=True, margin=0, mask_kind="full", keep=1.0,
    n_iter=1000, tol=1e-3, patience=None,
    lam=10.0, rho1=1.0, rho2=1.0, rho3=1.0,       # only used by admm / tv
)
