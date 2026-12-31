import itertools, unittest
from fractions import Fraction as F
from bench import box, plate, cq
from certificate import compare, occupied, extract
from bounds import shell, unresolved


def result(a, b):
    return compare(a.wrapped, b.wrapped, "mm", "mm")


class Controls(unittest.TestCase):
    def test_exact_mutations(self):
        # Oracle uses only recipe coordinates. Hole pairs have identical aggregate properties.
        def make(h):
            return box(12, 8, 4).cut(*(box(1, 2, 4, (x, 2, 0)) for x in h)).Solids()[0]

        for k, h in enumerate(itertools.combinations(range(1, 11, 2), 2)):
            for g in [h[::-1], (h[0], h[1] + F(1, 1024))]:
                a, b = make(h), make(tuple(map(float, g)))
                row = result(a, b)
                if set(g) == set(h):
                    self.assertEqual(row["status"], "CERTIFIED")
                else:
                    self.assertEqual(row["status"], "DIFFERENT")
                    x, y, z = [(F(l) + F(r)) / 2 for l, r in row["open_mm"]]
                    self.assertTrue(0 < x < 12 and 2 < y < 4 and 0 < z < 4)
                    self.assertEqual(
                        row["inside"],
                        [
                            int(not any(i < x < i + 1 for i in holes))
                            for holes in (h, g)
                        ],
                    )
                    self.assertNotEqual(*row["inside"])

    def test_subthreshold(self):
        a = box(10, 8, 4)
        b = a.cut(box(1 / 16, 1 / 16, 1 / 1024, (1, 1, 4 - 1 / 1024))).Solids()[0]
        self.assertLess(F(1, 16 * 16 * 1024), F(1, 100000))
        self.assertEqual(result(a, b)["status"], "DIFFERENT")

    def test_ulp(self):
        self.assertEqual(
            result(box(1, 1, 1), box(1 + 2**-52, 1, 1))["status"], "DIFFERENT"
        )

    def test_unsupported(self):
        a = box(1, 1, 1)
        for b in (
            a,
            cq.Shape.cast(a.wrapped.Reversed()),
            cq.Solid.makeCylinder(1, 1),
            a.moved(cq.Location((1, 2, 3))),
            cq.Compound.makeCompound([a, box(1, 1, 1, (3, 0, 0))]),
        ):
            self.assertEqual(result(a, b)["status"], "HOLD")
        self.assertEqual(
            compare(a.wrapped, a.copy().wrapped, "mm", None)["status"], "HOLD"
        )

    def test_bad_boundary(self):
        patches, pts = extract(plate().wrapped)
        grid = [sorted(set(d)) for d in zip(*pts)]
        idx = [{v: i for i, v in enumerate(d)} for d in grid]
        for bad in (
            patches[:-1],
            patches + patches,
            [(k, x, -n, r) for k, x, n, r in patches],
        ):
            with self.assertRaises(ValueError):
                occupied(bad, idx, tuple(map(len, grid)))

    def test_cost(self):
        self.assertEqual(unresolved(4)[2], F(595, 512))
        self.assertLess(shell(10, F(1, 10**9)), F(1, 100000))


if __name__ == "__main__":
    unittest.main()
