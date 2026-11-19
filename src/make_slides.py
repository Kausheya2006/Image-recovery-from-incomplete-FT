"""Builds report/slides.pptx (a plain 16:9 deck: white background, dark text, no decoration).
Graphs come from results/figures/, the tables from results/tables/, the reconstructions from the cached runs.
Upload the file to Google Drive to get Google Slides.

    python src/make_slides.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import re
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

import make_report as mr
import experiments as ex
from config import SIZE, IMAGE_DIR
from plots import plot_sheet
from runner import get_image
from utils import load_image

SLIDE_DIR = os.path.join(mr.REPORT, "slides")
FIG = mr.FIGURES
SHOW = ["cameraman", "house", "baboon", "phantom"]          # images shown in the reconstruction slides

FONT = "Arial"
TEXT = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x59, 0x59, 0x59)
NAVY = RGBColor(0x1F, 0x38, 0x64)                          # header band, table headers
ACCENT = RGBColor(0x2E, 0x75, 0xB6)                        # thin lines, bullets
LIGHT = RGBColor(0xBD, 0xD7, 0xEE)                         # small text on the navy band
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BAND = RGBColor(0xF2, 0xF2, 0xF2)                          # every second table row
TITLE = NAVY
FOOTER = "Recovering Images from Incomplete Fourier Information  |  Digital Image Processing project"


# ---------- figures made for the slides ----------

def phase_vs_magnitude():
    """swap the Fourier phase and magnitude of two images"""
    a = load_image(os.path.join(IMAGE_DIR, "skimage/camera.png"), 128)
    b = load_image(os.path.join(IMAGE_DIR, "sipi/misc/4.1.05.tiff"), 128)
    Fa, Fb = np.fft.fft2(a), np.fft.fft2(b)
    mix1 = np.fft.ifft2(np.abs(Fa) * np.exp(1j * np.angle(Fb))).real          # magnitude of a, phase of b
    mix2 = np.fft.ifft2(np.abs(Fb) * np.exp(1j * np.angle(Fa))).real          # magnitude of b, phase of a
    panels = [(a, "image A"), (b, "image B"), (mix1, "magnitude of A\nphase of B"), (mix2, "magnitude of B\nphase of A")]
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2))
    for ax, (img, title) in zip(axes, panels):
        ax.imshow(np.clip(img, 0, 1) if img is not mix1 and img is not mix2 else (img - img.min()) / (img.max() - img.min()), cmap="gray")
        ax.set_title(title, fontsize=12)
        ax.axis("off")
    path = os.path.join(SLIDE_DIR, "phase_vs_magnitude.png")
    plt.tight_layout()
    plt.savefig(path, dpi=170)
    plt.close()
    return path


def recon_sheet(specs, spec_id, columns, name):
    """a few images x a few conditions, the SSIM above each picture"""
    spec = specs[spec_id]
    df = spec["df"].reset_index(drop=True)
    chosen = (spec["pick"](df) if "pick" in spec else mr.best_by_fourier(df)).reset_index(drop=True)
    chosen = chosen[chosen.image.isin(SHOW) & chosen.label.isin(columns)].reset_index(drop=True)
    recs = mr.reconstructions(chosen)
    lookup = {(r.image, r.label): (rec, r.ssim) for (_, r), rec in zip(chosen.iterrows(), recs)}
    path = os.path.join(SLIDE_DIR, name)
    tile = 1.0 if len(columns) > 4 else 1.35
    plot_sheet({n: get_image(n, SIZE) for n in SHOW}, lookup, columns, path, tile=tile, font=8, dpi=170)
    return path


# ---------- slide helpers ----------

def rect(slide, left, top, width, height, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.n = 0
        self.section = ""

    def cover(self):
        """title slide: navy background"""
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.n += 1
        rect(s, 0, 0, 13.333, 7.5, NAVY)
        rect(s, 0.8, 3.95, 3.2, 0.06, ACCENT)
        return s

    def slide(self, title):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])        # blank
        self.n += 1
        rect(s, 0, 0, 13.333, 1.15, NAVY)                               # header band
        rect(s, 0, 1.15, 13.333, 0.06, ACCENT)
        text(s, title, 0.6, 0.22, 9.6, 0.8, size=24, bold=True, color=WHITE)
        text(s, self.section, 9.9, 0.42, 2.85, 0.4, size=13, color=LIGHT, align=PP_ALIGN.RIGHT)
        text(s, FOOTER, 0.6, 7.05, 10.5, 0.3, size=10, color=GRAY)
        text(s, str(self.n), 12.0, 7.05, 0.73, 0.3, size=10, color=GRAY, align=PP_ALIGN.RIGHT)
        return s

    def save(self, path):
        self.prs.save(path)


def add_runs(paragraph, string, size, bold=False, italic=False, color=TEXT):
    """text with _{subscript} and ^{superscript} parts"""
    for part in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", string):
        if not part:
            continue
        shift = 0
        if part.startswith("_{"):
            part, shift = part[2:-1], -25000
        elif part.startswith("^{"):
            part, shift = part[2:-1], 30000
        r = paragraph.add_run()
        r.text = part
        r.font.name, r.font.size, r.font.bold, r.font.italic = FONT, Pt(size), bold, italic
        r.font.color.rgb = color
        if shift:
            r._r.get_or_add_rPr().set("baseline", str(shift))


def text(slide, string, left, top, width, height, size=18, bold=False, color=TEXT, align=PP_ALIGN.LEFT, italic=False):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, line in enumerate(string.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        add_runs(p, line, size, bold, italic, color)
    return box


def bullets(slide, items, left, top, width, height, size=18, space=6):
    """items: strings, or (string, 1) for a sub bullet"""
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        string, level = item if isinstance(item, tuple) else (item, 0)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space)
        add_runs(p, string, size - 2 * level)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(285750 + 285750 * level))
        pPr.set("indent", "-285750")
        clr = etree.SubElement(pPr, qn("a:buClr"))
        etree.SubElement(clr, qn("a:srgbClr")).set("val", "2E75B6")
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•" if level == 0 else "–")
    return box


def picture(slide, path, left, top, max_w, max_h, align="center"):
    w, h = Image.open(path).size
    scale = min(max_w / w, max_h / h)
    pw, ph = w * scale, h * scale
    x = left + (max_w - pw) / 2 if align == "center" else left
    slide.shapes.add_picture(path, Inches(x), Inches(top), Inches(pw), Inches(ph))
    return pw, ph


def table(slide, data, left, top, width, row_h=0.4, size=14, col_widths=None):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(left), Inches(top), Inches(width), Inches(row_h * rows))
    t = shape.table
    t.horz_banding = False
    t.first_row = False
    if col_widths:
        for j, w in enumerate(col_widths):
            t.columns[j].width = Inches(w)
    for i, row in enumerate(data):
        t.rows[i].height = Inches(row_h)
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.text = str(value)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (BAND if i % 2 == 0 else WHITE)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.name, r.font.size, r.font.bold = FONT, Pt(size), (i == 0 or j == 0)
                    r.font.color.rgb = WHITE if i == 0 else TEXT
            tcPr = cell._tc.get_or_add_tcPr()
            for side in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                ln = etree.SubElement(tcPr, qn(side))
                ln.set("w", "6350")
                fill = etree.SubElement(ln, qn("a:solidFill"))
                etree.SubElement(fill, qn("a:srgbClr")).set("val", "808080")
            # the borders have to come before the fill in the xml
            for child in list(tcPr):
                if child.tag == qn("a:solidFill"):
                    tcPr.remove(child)
                    tcPr.append(child)
    return shape


def caption(slide, string, top=6.55):
    text(slide, string, 0.6, top, 12.1, 0.5, size=12, color=GRAY, italic=True)


def pct(v, d=0):
    return f"{v * 100:.{d}f}%"


# ---------- the numbers on the slides (from the saved tables) ----------

def numbers():
    n = {}
    e1 = ex.baseline()
    g = e1.groupby("algorithm")
    n["e1"] = [["", "ER", "HIO"],
               ["success rate (SSIM >= 0.9)", pct(g.apply(lambda d: (d.ssim >= .9).mean(), include_groups=False)["er"], 1), pct(g.apply(lambda d: (d.ssim >= .9).mean(), include_groups=False)["hio"], 1)],
               ["mean SSIM", f"{g.ssim.mean()['er']:.2f}", f"{g.ssim.mean()['hio']:.2f}"],
               ["mean PSNR (dB)", f"{g.psnr.mean()['er']:.1f}", f"{g.psnr.mean()['hio']:.1f}"],
               ["mean iterations", f"{g.iters.mean()['er']:.0f}", f"{g.iters.mean()['hio']:.0f}"]]
    b = ex.beta_sweep()
    n["beta"] = b.groupby("beta").apply(lambda d: (d.ssim >= .9).mean(), include_groups=False)

    e2 = ex.initialization()
    hio_r = e2[(e2.algorithm == "hio") & (e2.init == "random")]
    n["restarts"] = {k: (mr.restart_table(hio_r, k).ssim >= .9).mean() for k in [1, 2, 5, 10]}
    zero = e2[(e2.init == "zero")].groupby("algorithm").apply(lambda d: (d.ssim >= .9).mean(), include_groups=False)
    n["zero"] = zero

    e3 = ex.constraints()
    e3["c"] = [mr.CONSTRAINTS[(a, s)] for a, s in zip(e3.nonneg, e3.use_support)]
    t = e3.pivot_table(index="c", columns="pad_factor", values="ssim", aggfunc=lambda s: (s >= .9).mean()).loc[["none", "NN", "S", "NN+S"]]
    n["e3"] = [["constraints", "1.0x", "1.5x", "2.0x", "3.0x"]] + [[c] + [pct(v) for v in t.loc[c]] for c in t.index]
    e3b = ex.loose_support()
    n["e3b"] = e3b.groupby("margin").apply(lambda d: (d.ssim >= .9).mean(), include_groups=False)

    m = ex.masks()
    t = m.pivot_table(index="mask_kind", columns="keep", values="ssim", aggfunc=lambda s: (s >= .9).mean())
    q = m.pivot_table(index="mask_kind", columns="keep", values="ssim")
    n["e4"] = [["mask", "80%", "60%", "40%", "20%"]] + [[k] + [f"{pct(t.loc[k, f])} / {q.loc[k, f]:.2f}" for f in [0.8, 0.6, 0.4, 0.2]] for k in ["lowpass", "random", "highpass"]]

    tune = ex.tv_tuning()
    tuned = ex.tuned_parameters(tune)
    e5 = ex.tv_comparison(tuned=tuned)
    cond = [("random", .6), ("random", .4), ("random", .2), ("lowpass", .4), ("lowpass", .2), ("lowpass", .1)]
    mean = e5.pivot_table(index=["mask_kind", "keep"], columns="algorithm", values="ssim")
    n["e5"] = [["measured", "HIO", "ADMM (no TV)", "ADMM + TV"]] + [[f"{k} {pct(f)}", f"{mean.loc[(k, f), 'hio']:.2f}", f"{mean.loc[(k, f), 'admm']:.2f}", f"{mean.loc[(k, f), 'tv']:.2f}"] for k, f in cond]
    n["tuned"] = tuned
    return n


# ---------- the deck ----------

def build():
    os.makedirs(SLIDE_DIR, exist_ok=True)
    specs = {s["id"]: s for s in mr.build_specs()}
    n = numbers()
    pm = phase_vs_magnitude()
    d = Deck()

    # 1. title
    s = d.cover()
    text(s, "Recovering Images from Incomplete Fourier Information", 0.8, 1.5, 11.7, 1.6, size=38, bold=True, color=WHITE)
    text(s, "Investigating Classical and Regularized Phase Retrieval Methods", 0.8, 3.15, 11.7, 0.6, size=22, color=LIGHT)
    text(s, "Digital Image Processing – Course Project", 0.8, 4.25, 11.7, 0.5, size=20, color=WHITE)
    text(s, "Kausheya Roy  –  2024101085\nMohammed Raza  –  2024111015", 0.8, 5.0, 11.7, 1.0, size=20, color=WHITE)

    # outline
    d.section = "Outline"
    s = d.slide("Outline")
    bullets(s, ["Problem and background: phase retrieval, objectives, pipeline, data",
                "Methods: Error Reduction (ER), Hybrid Input-Output (HIO), constraints, evaluation",
                "Study 1: ER vs HIO",
                "Study 2: phase initialization and random restarts",
                "Study 3: spatial constraints and oversampling",
                "Study 4: incomplete Fourier measurements (low-pass, high-pass, random)",
                "Study 5: Total Variation regularisation",
                "Conclusion"], 0.6, 1.6, 12.1, 5.2, size=22, space=14)

    d.section = "Background"
    # 2. problem
    s = d.slide("Problem statement")
    bullets(s, ["The Fourier transform of an image has a magnitude and a phase:  F(u,v) = |F(u,v)| · e^{jφ(u,v)}",
                ("magnitude: strength of each spatial frequency", 1), ("phase: how these frequencies are arranged in space", 1),
                "In many imaging systems only the magnitude (intensity) can be measured: X-ray crystallography, diffraction imaging, microscopy, astronomy",
                "Phase retrieval: recover the missing phase, and with it the image, from M(u,v) = |F(u,v)|",
                "An inverse FFT of the magnitude alone does not work, the problem needs an iterative method that alternates between the known Fourier magnitude and constraints in the image domain",
                "Ambiguities: a shifted or 180° rotated image has the same magnitude, this has to be handled when the result is scored"],
            0.6, 1.4, 12.1, 5.4, size=20, space=10)

    # 3. why phase matters
    s = d.slide("Why the phase matters")
    picture(s, pm, 0.6, 1.5, 12.1, 3.7)
    bullets(s, ["Magnitude of one image combined with the phase of another: the result looks like the image that supplied the phase",
                "The phase carries the spatial structure, so the missing phase has to be estimated"], 0.6, 5.4, 12.1, 1.5, size=18)

    # 4. objectives
    s = d.slide("Objectives")
    bullets(s, ["Compare Error Reduction (ER) and Hybrid Input-Output (HIO)",
                "Study the phase initialization: zero phase, random phase, multiple random restarts",
                "Analyse the spatial constraints: non-negativity, known support, oversampling by zero padding",
                "Reconstruct from incomplete Fourier magnitudes: low-pass, high-pass and random masks",
                "Evaluate quantitatively: PSNR, SSIM, MSE, Fourier error, convergence curves",
                "Extension: Total Variation regularisation (Chang, Lou, Ng, Zeng 2016) for severely incomplete data"],
            0.6, 1.5, 12.1, 5.2, size=22, space=14)

    # 5. pipeline
    s = d.slide("Experimental pipeline")
    bullets(s, ["Input image  →  zero padding (oversampling)  →  FFT",
                "Magnitude measurement  M = |F|",
                "Optional Fourier mask: only some coefficients are measured (low-pass, high-pass, random)",
                "Phase initialization: zero or random",
                "Iterate  ER / HIO  ⇄  spatial constraints (known support, non-negativity)",
                "Align the result (shift, 180° rotation) and evaluate against the original: PSNR, SSIM, MSE, Fourier error"],
            0.6, 1.5, 12.1, 4.2, size=22, space=14)
    text(s, "ER and HIO are implemented from scratch with NumPy (np.fft). The TV extension is a separate ADMM solver.", 0.6, 6.1, 12.1, 0.6, size=16, color=GRAY)

    # 6. data
    s = d.slide("Data and settings")
    bullets(s, ["38 images: 19 scikit-image sample images, 17 USC-SIPI images, 2 synthetic shapes (letter F, disc)",
                "Categories: smooth, edges, texture, natural, aerial, medical, sparse, binary, synthetic",
                "Grayscale, resized to 64 x 64, values in [0, 1]; zero padded to 128 x 128 (2x)",
                "10 random seeds for E1 and E2, 5 seeds for the other experiments",
                "Maximum 1000 iterations"], 0.6, 1.4, 12.1, 2.4, size=18, space=6)
    picture(s, os.path.join(FIG, "images.png"), 0.6, 3.8, 12.1, 3.1)

    # 7. ER
    d.section = "Methods"
    s = d.slide("Algorithm 1: Error Reduction (ER)")
    bullets(s, ["Start from the measured magnitude M with an initial phase (zero or random)",
                "Repeat:",
                ("inverse FFT to the image domain", 1),
                ("spatial constraints: pixels outside the support or negative are set to 0", 1),
                ("FFT back; replace the magnitude by the measured M and keep the phase", 1),
                "The Fourier error never increases, but ER gets stuck in local minima (stagnation)",
                "Stopping: Fourier error < 0.001, no 1% improvement in 100 iterations, or 1000 iterations"],
            0.6, 1.4, 12.1, 4.2, size=20, space=8)
    text(s, "F_{k+1}(u,v) = M(u,v) · F̃_{k}(u,v) / |F̃_{k}(u,v)|", 0.6, 5.8, 12.1, 0.7, size=22, italic=True, align=PP_ALIGN.CENTER)

    # 8. HIO
    s = d.slide("Algorithm 2: Hybrid Input-Output (HIO)")
    bullets(s, ["Same Fourier step as ER, different image-domain update",
                "Pixels that satisfy the constraints keep the new value; pixels that violate them are not zeroed but pushed down using feedback from the previous estimate",
                "The feedback keeps the estimate moving and helps it escape the stagnation of ER",
                "β = 0.9 by default (β is studied in E1)",
                "The error is not monotone; stopping when the Fourier error < 0.001 or after 1000 iterations"],
            0.6, 1.4, 12.1, 3.6, size=20, space=10)
    text(s, "g_{k+1}(x,y) = g'_{k}(x,y)   if (x,y) ∈ S and g'_{k}(x,y) ≥ 0\ng_{k+1}(x,y) = g_{k}(x,y) − β g'_{k}(x,y)   otherwise", 0.6, 5.3, 12.1, 1.1, size=22, italic=True, align=PP_ALIGN.CENTER)

    # 9. constraints
    s = d.slide("Constraints and oversampling")
    bullets(s, ["Known support: the original image frame, centred in the padded canvas; everything outside is zero (75% of the pixels at 2x padding)",
                "Non-negativity: pixel values are >= 0",
                "Zero padding gives oversampling: the magnitude is sampled more finely; without padding the support is the whole array and constrains nothing",
                "These baseline settings give the algorithm the exact support, which is the favourable case (studied in E3)"],
            0.6, 1.5, 12.1, 4.8, size=22, space=14)

    # 10. metrics
    s = d.slide("Evaluation")
    bullets(s, ["Each result is first aligned to the original (best shift, and the 180° rotation if closer), then compared with it",
                "MSE, PSNR (dB) and SSIM (7 x 7 window, same result as scikit-image)",
                "Fourier error: || |F(estimate)| − M || / || M ||, on the measured coefficients; needs no original image",
                "Success: aligned SSIM >= 0.9 (our threshold)",
                "Most results are either close to 1 or low: 57% of the HIO runs have SSIM >= 0.99 and 17% are below 0.6"],
            0.6, 1.5, 12.1, 4.8, size=22, space=14)

    # ---- E1
    d.section = "ER vs HIO"
    s = d.slide("Study 1: ER vs HIO (38 images, 10 seeds each)")
    table(s, n["e1"], 0.6, 1.4, 7.5, row_h=0.42, size=14, col_widths=[3.9, 1.8, 1.8])
    picture(s, os.path.join(FIG, "e1_ssim.png"), 0.6, 3.35, 12.1, 3.2)
    caption(s, "Mean SSIM per image over 10 random starts (error bars: standard deviation).")

    s = d.slide("Study 1: convergence and the HIO parameter β")
    picture(s, os.path.join(FIG, "e1_convergence.png"), 0.6, 1.4, 6.4, 3.6, align="left")
    picture(s, os.path.join(FIG, "e1_beta.png"), 7.1, 1.4, 5.6, 3.8, align="left")
    beta = n["beta"]
    bullets(s, ["Convergence (house): when HIO works, the Fourier error falls below the tolerance; in the stuck run it stays flat. ER stalls.",
                f"Success rate against β: {pct(beta[0.5])} (0.5), {pct(beta[0.7])} (0.7), {pct(beta[0.9])} (0.9), {pct(beta[1.0])} (1.0): a smaller β worked better here"],
            0.6, 5.3, 12.1, 1.6, size=16)

    s = d.slide("Study 1: reconstructions")
    picture(s, recon_sheet(specs, "e1", ["ER", "HIO"], "recon_e1.png"), 0.6, 1.4, 12.1, 5.1)
    caption(s, "Best run (lowest Fourier error) of 10 seeds. Number above each image = SSIM, green = success, red = failed. Failures are shown too (phantom).")

    s = d.slide("Study 1: conclusion")
    bullets(s, ["ER almost never recovers the image (0.8% of the runs), HIO does in 61.6%",
                "ER stalls after about 430 iterations; HIO either converges (about 490 iterations) or does not converge at all (all 1000 used)",
                "13 of the 38 images succeed for all seeds, 6 never succeed (chemical plant, clock, jelly beans, phantom, rocket, texture 1.4.01)",
                "Binary, sparse and synthetic images are easy, smooth and edge-dominated images are harder",
                "β = 0.5 to 0.7 works better than 0.9 for these images"], 0.6, 1.5, 12.1, 5.0, size=22, space=14)

    # ---- E2
    d.section = "Initialization"
    s = d.slide("Study 2: phase initialization")
    r = n["restarts"]
    table(s, [["", "1 random start", "best of 2", "best of 5", "best of 10"],
              ["HIO success rate", pct(r[1], 1), pct(r[2], 1), pct(r[5], 1), pct(r[10], 1)]], 0.6, 1.4, 12.1, row_h=0.45, size=14, col_widths=[3.3, 2.2, 2.2, 2.2, 2.2])
    picture(s, os.path.join(FIG, "e2_restarts_mean.png"), 0.6, 2.6, 6.0, 4.0, align="left")
    bullets(s, [f"Zero phase: HIO {pct(n['zero']['hio'], 1)}, ER {pct(n['zero']['er'], 1)} (one deterministic run per image)",
                "Random phase (10 seeds): HIO 61.6%, ER 0.8%",
                "Restarts: keep the run with the lowest Fourier error among N random starts"], 6.9, 2.8, 5.8, 3.4, size=18, space=10)

    s = d.slide("Study 2: reconstructions")
    picture(s, recon_sheet(specs, "e2", ["HIO zero", "HIO 1 random", "HIO best of 5", "HIO best of 10"], "recon_e2.png"), 0.6, 1.4, 12.1, 5.1)
    caption(s, "HIO. One random start = seed 0; best of N = lowest Fourier error among the first N seeds. Number above each image = SSIM.")

    s = d.slide("Study 2: conclusion")
    bullets(s, ["Zero phase and one random phase are equivalent for HIO (about 61%); ER fails with both",
                "Random restarts help: 62% with one start, 72% with 2, 79% with 5, 84% with 10",
                "For all 32 images where at least one of the 10 seeds works, the run with the lowest Fourier error was a successful one: restarts can be chosen without knowing the original (noise-free data)",
                "6 images never succeed, whatever the seed"], 0.6, 1.5, 12.1, 5.0, size=22, space=14)

    # ---- E3
    d.section = "Constraints"
    s = d.slide("Study 3: constraints and oversampling (HIO)")
    table(s, n["e3"], 0.6, 1.4, 6.2, row_h=0.45, size=14, col_widths=[1.9, 1.075, 1.075, 1.075, 1.075])
    picture(s, os.path.join(FIG, "e3_success.png"), 7.0, 1.3, 5.7, 3.8, align="left")
    bullets(s, ["Success rate (SSIM >= 0.9). NN = non-negativity, S = known support, padding ratio = canvas size / image size",
                "With no constraint, or non-negativity alone, nothing works; support alone gives 19% at 2x",
                "Both constraints and at least 2x padding are needed: 59% at 2x, 79% at 3x"], 0.6, 3.7, 6.2, 3.0, size=16, space=8)

    s = d.slide("Study 3: how exact must the support be?")
    picture(s, os.path.join(FIG, "e3b_success.png"), 0.6, 1.4, 6.0, 4.0, align="left")
    mg = n["e3b"]
    bullets(s, ["The support is grown by N pixels in every direction (the image is 64 pixels wide)",
                f"Success rate: {pct(mg[0])} exact, {pct(mg[2])} (+2 px), {pct(mg[4])} (+4 px), {pct(mg[8])} (+8 px), 0% (+16 px or no support)",
                "Four pixels of slack (6% of the width) already removes most successes",
                "Synthetic shapes tolerate the most, natural images and textures the least"], 6.9, 1.6, 5.8, 4.5, size=18, space=10)

    s = d.slide("Study 3: reconstructions")
    picture(s, recon_sheet(specs, "e3", ["none 2.0x", "NN 2.0x", "S 2.0x", "NN+S 1.0x", "NN+S 1.5x", "NN+S 2.0x", "NN+S 3.0x"], "recon_e3.png"), 0.6, 1.4, 12.1, 5.1)
    caption(s, "HIO, 5 seeds, lowest Fourier error shown. Columns: constraints and padding ratio (NN = non-negativity, S = support). Number above each image = SSIM.")

    s = d.slide("Study 3: conclusion")
    bullets(s, ["Known support and non-negativity together, with at least 2x zero padding, are what makes the reconstruction work",
                "Non-negativity alone is too weak, the support alone gives only part of the effect",
                "More padding helps: 6% (1.5x), 59% (2x), 79% (3x)",
                "The exact support is a strong assumption: it breaks down with a few pixels of slack, so the baseline results are the favourable case"], 0.6, 1.5, 12.1, 5.0, size=22, space=14)

    # ---- E4
    d.section = "Incomplete data"
    s = d.slide("Study 4: incomplete Fourier measurements (HIO)")
    picture(s, os.path.join(FIG, "e4_masks.png"), 0.6, 1.3, 7.0, 2.4, align="left")
    text(s, "Masks (40% of the coefficients measured)", 0.6, 3.7, 7.0, 0.4, size=12, color=GRAY, italic=True)
    table(s, n["e4"], 0.6, 4.2, 7.0, row_h=0.45, size=13, col_widths=[1.4, 1.4, 1.4, 1.4, 1.4])
    text(s, "cells: success rate / mean SSIM", 0.6, 6.1, 7.0, 0.4, size=12, color=GRAY, italic=True)
    picture(s, os.path.join(FIG, "e4_ssim.png"), 7.8, 1.3, 4.9, 3.5, align="left")
    bullets(s, ["Low-pass: gradual loss, blurry results", "Random: sharper loss", "High-pass: always fails"], 7.8, 5.0, 4.9, 1.8, size=16, space=6)

    s = d.slide("Study 4: ER vs HIO with missing data")
    picture(s, os.path.join(FIG, "e4_er_vs_hio.png"), 0.6, 1.4, 12.1, 3.8)
    bullets(s, ["Mean SSIM, 5 seeds. ER is poor for every mask, HIO is clearly better except at 20% random coefficients, where both are at about 0.13 to 0.15"],
            0.6, 5.4, 12.1, 1.2, size=18)

    s = d.slide("Study 4: reconstructions")
    picture(s, recon_sheet(specs, "e4", ["full 100%", "lowpass 80%", "lowpass 40%", "lowpass 20%", "random 80%", "random 40%", "highpass 80%"], "recon_e4.png"), 0.6, 1.4, 12.1, 5.1)
    caption(s, "HIO, 5 seeds, lowest Fourier error shown. Columns: mask and fraction of coefficients measured. Number above each image = SSIM.")

    s = d.slide("Study 4: conclusion")
    bullets(s, ["Low-pass data degrades gradually: mean SSIM 0.79 (80% measured) to 0.49 (20%), success 47% to 2%; the images become blurry with ringing",
                "Random coefficients degrade faster: mean SSIM 0.66 to 0.15, success 24% to 0%",
                "High-pass data fails at every level: the low frequencies carry most of the image energy and shape",
                "Even with 80% of the low-pass coefficients the success rate falls from 62% (all coefficients) to 47%"], 0.6, 1.5, 12.1, 5.0, size=22, space=14)

    # ---- E5
    d.section = "TV regularisation"
    s = d.slide("Study 5: Total Variation regularisation")
    bullets(s, ["Model (Chang, Lou, Ng, Zeng 2016), one masked magnitude:  min  TV(u) + (λ/2) · || |Fu| − b ||²  on the measured coefficients, with 0 <= u <= 1 and u = 0 outside the support",
                "Solved with ADMM: variables v = u (box and support), p = ∇u (TV), z = Fu (data)",
                "Three methods are compared on the same incomplete data: HIO, ADMM without the TV term, ADMM with TV",
                f"λ and ρ were tuned on 3 images (40% random coefficients): ADMM  λ = {n['tuned']['admm']['lam']}, ρ = {n['tuned']['admm']['rho1']:g};  TV  λ = {n['tuned']['tv']['lam']}, ρ = {n['tuned']['tv']['rho1']:g}",
                "Conditions: 60%, 40%, 20% random coefficients; 40%, 20%, 10% lowest frequencies; 5 seeds"],
            0.6, 1.4, 12.1, 5.2, size=20, space=12)

    s = d.slide("Study 5: results")
    table(s, n["e5"], 0.6, 1.4, 6.2, row_h=0.45, size=14, col_widths=[1.9, 1.1, 1.6, 1.6])
    text(s, "mean SSIM over 38 images and 5 seeds", 0.6, 4.65, 6.2, 0.4, size=12, color=GRAY, italic=True)
    picture(s, os.path.join(FIG, "e5_ssim.png"), 7.0, 1.3, 5.7, 3.4, align="left")
    bullets(s, ["TV gives the highest mean SSIM in every condition, mostly for smooth and medical images (at 40% random: smooth 0.24 to 0.48, medical 0.30 to 0.62)",
                "It is worse than plain ADMM for 9 of 38 images, mostly textures",
                "The success rate (SSIM >= 0.9) stays at 12% or less for every method"], 0.6, 5.1, 12.1, 1.8, size=16, space=6)

    s = d.slide("Study 5: reconstructions")
    picture(s, recon_sheet(specs, "e5", ["random 40% hio", "random 40% admm", "random 40% tv", "lowpass 20% hio", "lowpass 20% admm", "lowpass 20% tv"], "recon_e5.png"), 0.6, 1.4, 12.1, 5.1)
    caption(s, "5 seeds, lowest Fourier error shown. admm = ADMM without TV, tv = ADMM with TV. Number above each image = SSIM.")

    s = d.slide("Study 5: conclusion")
    bullets(s, ["TV raises the mean SSIM for severely incomplete data (40% random: HIO 0.25, ADMM 0.31, TV 0.39; 10% low-pass: 0.40, 0.46, 0.57)",
                "Part of the gain comes from the ADMM solver itself (for example the horse: HIO 0.16, ADMM 0.74)",
                "The TV results look like cartoons: large regions and edges come back, fine texture does not",
                "With complete data TV hurts: mean SSIM 0.84 (HIO), 0.79 (ADMM), 0.61 (TV)",
                "The prior helps only when much of the data is missing and the image has smooth regions"], 0.6, 1.5, 12.1, 5.0, size=22, space=12)

    # ---- overall
    d.section = "Conclusion"
    s = d.slide("Overall conclusion")
    bullets(s, ["HIO works where ER stalls: 62% against 0.8% success over 38 images",
                "Success depends on the image and on the random start; random restarts raise it to 84%, and the Fourier error identifies the good run",
                "The constraints must be right: known support and non-negativity with at least 2x padding; the support must be exact",
                "Incomplete data: low-pass degrades gradually, random coefficients faster, high-pass fails",
                "TV regularisation improves the average result for severely incomplete data, not for textured images or complete data"],
            0.6, 1.5, 12.1, 3.7, size=20, space=10)
    text(s, "Limitations: 64 x 64 images, exact support, noise-free measurements, TV parameters tuned on 3 of the evaluated images, 5 seeds in most experiments.", 0.6, 5.5, 12.1, 1.0, size=16, color=GRAY)

    s = d.slide("References")
    bullets(s, ["R. W. Gerchberg and W. O. Saxton, “A Practical Algorithm for the Determination of Phase from Image and Diffraction Plane Pictures,” Optik, vol. 35, pp. 237–246, 1972.",
                "J. R. Fienup, “Reconstruction of an Object from the Modulus of Its Fourier Transform,” Optics Letters, vol. 3, no. 1, pp. 27–29, 1978.",
                "J. R. Fienup, “Phase Retrieval Algorithms: A Comparison,” Applied Optics, vol. 21, no. 15, pp. 2758–2769, 1982.",
                "H. Chang, Y. Lou, M. K. Ng, T. Zeng, “Phase Retrieval from Incomplete Magnitude Information via Total Variation Regularization,” SIAM J. Sci. Comput., vol. 38, no. 6, pp. A3672–A3695, 2016.",
                "Images: USC-SIPI Image Database; scikit-image sample data (sources in images/SOURCES.md)"],
            0.6, 1.5, 12.1, 5.2, size=16, space=12)

    path = os.path.join(mr.REPORT, "slides.pptx")
    d.save(path)
    print("written", path, "-", d.n, "slides")


if __name__ == "__main__":
    build()
