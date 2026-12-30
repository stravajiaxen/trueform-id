"""Shared MPFB head controls from the body-first proportions study."""
import gzip
import numpy as np

SPECS = (
    ("Skull width", "head", "head-scale-horiz", "incr", "decr"),
    ("Skull height", "head", "head-scale-vert", "incr", "decr"),
    ("Skull depth", "head", "head-scale-depth", "incr", "decr"),
    ("Back of skull depth", "head", "head-back-scale-depth", "incr", "decr"),
    ("Forehead height", "forehead", "forehead-scale-vert", "incr", "decr"),
    ("Skull shape", "head", "head", "square", "round"),
)

def build_controls(body, basis, mask, TARGETS, specs=SPECS):
    definitions, target_files = [], []
    for label, category, stem, positive, negative in specs:
        bindings = {"positive": [f"{stem}-{positive}"], "negative": [f"{stem}-{negative}"]}
        for name in [*bindings["positive"], *bindings["negative"]]:
            path = TARGETS / category / f"{name}.target.gz"
            target_files.append(path)
            new_key = body.shape_key_add(name=f"Head study · {name}", from_mix=False)
            assert new_key.name == f"Head study · {name}"
            morphed = basis.copy()
            with gzip.open(path, "rt") as stream:
                for row in stream:
                    if not row.strip() or row.startswith("#"):
                        continue
                    index, x, z, depth = row.split()
                    index = int(index)
                    morphed[index] += .1 * mask[index] * np.array([float(x), -float(depth), float(z)])
            assert np.any(morphed != basis), name
            new_key.data.foreach_set("co", morphed.ravel())
        definitions.append(dict(id=label, name=label, active=True, initial=0.,
                                lower=-.8, upper=.8, unit="shape key weight",
                                relationship="signed_exclusive",
                                bindings={sign: [f"Head study · {n}" for n in names]
                                          for sign, names in bindings.items()}))
    return definitions, target_files


def search(values, initial, evaluate, crown_framing):
    best = initial
    for iteration, step in enumerate((.4, .2, .1, .05, .025), 1):
        for _ in range(3):
            changed = False
            for i in range(len(values)):
                for sign in (-1, 1):
                    candidate = values.copy()
                    candidate[i] = np.clip(candidate[i] + sign * step, -.8, .8)
                    if candidate[i] == values[i]:
                        continue
                    row, _, body_y = evaluate(candidate, "search", iteration)
                    if row["value"] < best["value"] and crown_framing(body_y):
                        values, best, changed = candidate, row, True
            if not changed:
                break
    return values, best
