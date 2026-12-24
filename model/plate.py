"""Shelf deflection: a thin plate (Kirchhoff) from rectangular 12-DOF ACM elements, with strips as beams.

Pure Python, no third-party packages. Units: N, mm, MPa. check.py tests it against two textbook cases.
Axes: x along the shelf (0 = left end), y from the FRONT edge to the rear.
DOF per node: w (down is positive), dw/dy, -dw/dx.
"""
GP = [(-0.8611363115940526, 0.3478548451374538), (-0.3399810435848563, 0.6521451548625461),
      (0.3399810435848563, 0.6521451548625461), (0.8611363115940526, 0.3478548451374538)]


def _solve_dense(A, B):
    n = len(A)
    M = [A[i][:] + B[i][:] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        pv = M[c][c]
        M[c] = [v / pv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


# Monomials x^i y^j of the ACM element
MONO = [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2), (3, 0), (2, 1), (1, 2), (0, 3), (3, 1), (1, 3)]


def _d(i, j, di, dj, x, y):
    c = 1.0
    for k in range(di):
        c *= i - k
    for k in range(dj):
        c *= j - k
    if c == 0:
        return 0.0
    return c * x ** (i - di) * y ** (j - dj)


def _element(a, b, D, nu, cache={}):
    key = (round(a, 6), round(b, 6), D, nu)
    if key in cache:
        return cache[key]
    corners = [(0, 0), (a, 0), (a, b), (0, b)]
    C = []
    for x, y in corners:
        C.append([_d(i, j, 0, 0, x, y) for i, j in MONO])
        C.append([_d(i, j, 0, 1, x, y) for i, j in MONO])
        C.append([-_d(i, j, 1, 0, x, y) for i, j in MONO])
    Ci = _solve_dense(C, [[1.0 if r == c else 0.0 for c in range(12)] for r in range(12)])
    K = [[0.0] * 12 for _ in range(12)]
    f = [0.0] * 12
    for gx, wx in GP:
        for gy, wy in GP:
            x, y, w = a * (gx + 1) / 2, b * (gy + 1) / 2, wx * wy * a * b / 4
            kx = [_d(i, j, 2, 0, x, y) for i, j in MONO]
            ky = [_d(i, j, 0, 2, x, y) for i, j in MONO]
            kxy = [2 * _d(i, j, 1, 1, x, y) for i, j in MONO]
            Bx = [sum(kx[m] * Ci[m][c] for m in range(12)) for c in range(12)]
            By = [sum(ky[m] * Ci[m][c] for m in range(12)) for c in range(12)]
            Bt = [sum(kxy[m] * Ci[m][c] for m in range(12)) for c in range(12)]
            N = [sum(_d(MONO[m][0], MONO[m][1], 0, 0, x, y) * Ci[m][c] for m in range(12)) for c in range(12)]
            for r in range(12):
                f[r] += N[r] * w
                sx, sy, st = D * (Bx[r] + nu * By[r]), D * (By[r] + nu * Bx[r]), D * (1 - nu) / 2 * Bt[r]
                for c in range(12):
                    K[r][c] += w * (sx * Bx[c] + sy * By[c] + st * Bt[c])
    cache[key] = (K, f)
    return K, f


def _grid(length, must, step):
    pts = sorted({0.0, float(length), *[float(p) for p in must if 0 <= p <= length]})
    out = [pts[0]]
    for p in pts[1:]:
        gap = p - out[-1]
        n = max(1, int(gap / step + 0.999))
        s = out[-1]
        out += [s + gap * k / n for k in range(1, n + 1)]
    return out


class Shelf:
    """supports: [(x, y)] points held in height; beams: [(y, x0, x1, EI)];
    points: [(x, y, N)], given here only so that the grid has a node under each; line_x: lines x held over the full depth."""

    def __init__(self, L, B, t, E, nu, supports, beams=(), points=(), line_x=(), step=36):
        self.L, self.B = L, B
        self.xs = _grid(L, [s[0] for s in supports] + [p[0] for p in points] + [v for b in beams for v in b[1:3]]
                        + list(line_x) + [L / 2], step)
        self.ys = _grid(B, [s[1] for s in supports] + [p[1] for p in points] + [b[0] for b in beams], step)
        self.D = E * t ** 3 / (12 * (1 - nu ** 2))
        self.nu = nu
        ny = len(self.ys)
        self.ny = ny
        n = len(self.xs) * ny * 3
        bw = (ny + 1) * 3 + 3
        self.n, self.bw = n, bw
        K = [[0.0] * (bw + 1) for _ in range(n)]      # K[i][j-i], j >= i
        self.fq = [0.0] * n
        for ix in range(len(self.xs) - 1):
            for iy in range(ny - 1):
                a, b = self.xs[ix + 1] - self.xs[ix], self.ys[iy + 1] - self.ys[iy]
                Ke, fe = _element(a, b, self.D, nu)
                nd = [self._id(ix, iy), self._id(ix + 1, iy), self._id(ix + 1, iy + 1), self._id(ix, iy + 1)]
                dof = [3 * k + s for k in nd for s in range(3)]
                for r in range(12):
                    self.fq[dof[r]] += fe[r]
                    for c in range(12):
                        if dof[c] >= dof[r]:
                            K[dof[r]][dof[c] - dof[r]] += Ke[r][c]
        for y, x0, x1, EI in beams:
            iy = self._near(self.ys, y)
            for ix in range(len(self.xs) - 1):
                if self.xs[ix] >= x0 - 1e-6 and self.xs[ix + 1] <= x1 + 1e-6:
                    h = self.xs[ix + 1] - self.xs[ix]
                    i, j = self._id(ix, iy), self._id(ix + 1, iy)
                    # beam DOF: w, dw/dx = -(third node DOF)
                    dof = [3 * i, 3 * i + 2, 3 * j, 3 * j + 2]
                    sg = [1, -1, 1, -1]
                    c = EI / h ** 3
                    Kb = [[12, 6 * h, -12, 6 * h], [6 * h, 4 * h * h, -6 * h, 2 * h * h],
                          [-12, -6 * h, 12, -6 * h], [6 * h, 2 * h * h, -6 * h, 4 * h * h]]
                    for r in range(4):
                        for s in range(4):
                            if dof[s] >= dof[r]:
                                K[dof[r]][dof[s] - dof[r]] += c * Kb[r][s] * sg[r] * sg[s]
        self.pen = self.D * 1e5
        self.sup = [3 * self._id(self._near(self.xs, x), self._near(self.ys, y)) for x, y in supports]
        self.sup += [3 * self._id(self._near(self.xs, x), iy) for x in line_x for iy in range(ny)]
        for d in self.sup:
            K[d][0] += self.pen
        self._factor(K)

    def _id(self, ix, iy):
        return ix * self.ny + iy

    @staticmethod
    def _near(arr, v):
        return min(range(len(arr)), key=lambda i: abs(arr[i] - v))

    def _factor(self, K):
        n, bw = self.n, self.bw                      # LDL^T, upper band
        for k in range(n):
            row = K[k]
            d = row[0]
            for m in range(1, min(bw, n - 1 - k) + 1):
                v = row[m]
                if v:
                    f = v / d
                    tgt = K[k + m]
                    for p in range(m, min(bw, n - 1 - k) + 1):
                        if row[p]:
                            tgt[p - m] -= f * row[p]
        self.K = K

    def solve(self, q=0.0, points=()):
        n, bw, K = self.n, self.bw, self.K
        f = [q * v for v in self.fq]
        for x, y, P in points:
            f[3 * self._id(self._near(self.xs, x), self._near(self.ys, y))] += P
        for k in range(n):
            if f[k]:
                g = f[k] / K[k][0]
                for m in range(1, min(bw, n - 1 - k) + 1):
                    if K[k][m]:
                        f[k + m] -= g * K[k][m]
        u = [0.0] * n
        for k in range(n - 1, -1, -1):
            s = f[k]
            for m in range(1, min(bw, n - 1 - k) + 1):
                if K[k][m]:
                    s -= K[k][m] * u[k + m]
            u[k] = s / K[k][0]
        self.u = u
        return self

    def w(self, x, y):
        return self.u[3 * self._id(self._near(self.xs, x), self._near(self.ys, y))]

    def wmax(self):
        return max(self.u[0::3])

    def reactions(self):
        return [self.pen * self.u[d] for d in self.sup]
