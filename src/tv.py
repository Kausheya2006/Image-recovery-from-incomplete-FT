"""Total variation regularised phase retrieval, solved with ADMM.
Follows Chang, Lou, Ng, Zeng (SIAM J. Sci. Comput. 2016), Algorithm 2, with one measurement (A = I):

    min_u  TV(u) + lam/2 * || |F u| - b ||^2_(measured)     s.t.  u in [0, 1] and inside the support

Splitting:  v = u (box + support),  p = grad(u) (for the TV term),  z = F u (for the data term).
With use_tv=False the p-part is dropped, this is the plain least squares + box model (LSB) of the paper,
so comparing the two shows what the TV term adds."""
import numpy as np
from algorithms import ER, initial_estimate, fourier_error


def gradient(u):
    """forward differences and periodic boundary"""
    return np.roll(u, -1, axis=1) - u, np.roll(u, -1, axis=0) - u


def divergence(px, py):
    """minus the adjoint of the gradient (backward differences)"""
    return (px - np.roll(px, 1, axis=1)) + (py - np.roll(py, 1, axis=0))


def laplacian_eigenvalues(shape):
    """-laplacian (5 point, periodic) is diagonal in the fourier domain"""
    fy = np.fft.fftfreq(shape[0])[:, None]
    fx = np.fft.fftfreq(shape[1])[None, :]
    return 4 - 2 * np.cos(2 * np.pi * fy) - 2 * np.cos(2 * np.pi * fx)


def fft(u):
    return np.fft.fft2(u, norm="ortho")


def ifft(F):
    return np.fft.ifft2(F, norm="ortho")


class TVADMM(ER):
    """Same interface as ER / HIO (padding, support, mask, run(), recon, errors, history).

    lam            : weight of the data term (bigger = trust the measurement more, TV less)
    rho1, rho2, rho3 : ADMM penalty parameters for z = Fu, v = u, p = grad(u)
    use_tv         : False = no TV term (LSB model)
    """

    def __init__(self, image, lam=10.0, rho1=1.0, rho2=1.0, rho3=1.0, use_tv=True, **kwargs):
        super().__init__(image, **kwargs)
        self.lam, self.rho1, self.rho2, self.rho3 = lam, rho1, rho2, rho3
        self.use_tv = use_tv

    def box(self, x):
        """the box constraint [0, 1] and the support"""
        low = 0 if self.nonneg else -np.inf
        return np.where(self.support, np.clip(x, low, 1), 0)

    def run(self, save_every=25):
        lam, rho1, rho2, rho3 = self.lam, self.rho1, self.rho2, self.rho3
        b = self.M / np.sqrt(self.M.size)                    # magnitudes for the orthonormal fft
        lap = laplacian_eigenvalues(b.shape)

        z = initial_estimate(b, self.init, self.rng, self.mask)
        u = ifft(z).real
        v = self.box(u)
        px, py = gradient(u)
        w = np.zeros_like(u)
        d = np.zeros(b.shape, dtype=complex)
        qx, qy = np.zeros_like(u), np.zeros_like(u)

        self.errors = []
        self.history = {0: self.crop(u)}

        for k in range(1, self.n_iter + 1):
            #u: solve (rho1 + rho2 - rho3 * laplacian) u = rhs, diagonal in the fourier domain
            rhs = rho1 * ifft(z + d / rho1).real + rho2 * v - w
            if self.use_tv:
                rhs = rhs - rho3 * divergence(px, py) - divergence(qx, qy)
                u = np.fft.ifft2(np.fft.fft2(rhs) / (rho1 + rho2 + rho3 * lap)).real
            else:
                u = rhs / (rho1 + rho2)

            #v: box constraint + support
            v = self.box(u + w / rho2)

            # p: soft thresholding of the gradient (isotropic TV)
            gx, gy = gradient(u)
            if self.use_tv:
                ax, ay = gx - qx / rho3, gy - qy / rho3
                mag = np.sqrt(ax ** 2 + ay ** 2)
                shrink = np.maximum(1 - (1 / rho3) / (mag + 1e-12), 0)
                px, py = shrink * ax, shrink * ay

            # z: fit the measured magnitude where it is known, else just follow Fu
            Fu = fft(u)
            g = Fu - d / rho1
            z_fit = (lam * b + rho1 * np.abs(g)) / (lam + rho1) * g / (np.abs(g) + 1e-12)
            z = z_fit if self.mask is None else np.where(self.mask, z_fit, g)

            # dual variables
            d = d + rho1 * (z - Fu)
            w = w + rho2 * (u - v)
            if self.use_tv:
                qx, qy = qx + rho3 * (px - gx), qy + rho3 * (py - gy)

            self.errors.append(fourier_error(fft(v), b, self.mask))
            if k % save_every == 0:
                self.history[k] = self.crop(v)
            if self.should_stop():
                break

        self.n_done = k
        self.history[k] = self.crop(v)
        self.recon = self.crop(v)
        return self.recon
