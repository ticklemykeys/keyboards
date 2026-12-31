"""Exact arithmetic cost controls, not a BRep acceptance path."""

from fractions import Fraction as F
import itertools, time


def shell(r, eps):
    # Upper bound per direction for two solids between concentric balls.
    return F(4, 3) * F(22, 7) * ((r + eps) ** 3 - (r - eps) ** 3)


def unresolved(depth):
    # Independent unit sphere occupancy intervals on [-1,1]^3 by octant symmetry.
    # Integer bounds scaled by 2^depth. A touching cell has zero ambiguous volume.
    r = 2**depth
    stack = [(0, 0, 0, r)]
    unknown = visited = 0
    while stack:
        x, y, z, h = stack.pop()
        visited += 1
        if (
            x * x + y * y + z * z >= r * r
            or (x + h) ** 2 + (y + h) ** 2 + (z + h) ** 2 <= r * r
        ):
            continue
        if h == 1:
            unknown += 1
        else:
            m = h // 2
            stack.extend(
                (i, j, k, m)
                for i, j, k in itertools.product((x, x + m), (y, y + m), (z, z + m))
            )
    return visited, 8 * unknown, F(8 * unknown, r**3)


if __name__ == "__main__":
    for depth in range(4, 10):
        start = time.perf_counter()
        v, n, u = unresolved(depth)
        print(depth, v, n, u, float(u), time.perf_counter() - start)
    for p in (7, 8, 9):
        eps = F(1, 10**p)
        print(
            "R=10",
            eps,
            shell(10, eps),
            float(shell(10, eps)),
            "minimum facets for inscribed convex approximation",
            20 / eps,
        )
