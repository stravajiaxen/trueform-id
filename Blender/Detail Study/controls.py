"""Signed MPFB controls for the detail study. Execute directly to test without saving."""
import json
from pathlib import Path

import bpy
import numpy as np


class Control:
    def __init__(self, keys, pair):
        self.negative = [keys[n] for n in pair.get("negative", [])]
        self.positive = [keys[n] for n in pair["positive"]]
        self.maximum = min(k.slider_max for k in self.positive) if self.positive[0].name == "Mouth_corner_wrap" else 1.
        self.minimum = -1. if self.negative else 0.

    @property
    def value(self):
        return self.positive[0].value - (self.negative[0].value if self.negative else 0.)

    @value.setter
    def value(self, x):
        if not self.minimum <= x <= self.maximum:
            raise ValueError(x)
        for key in self.negative:
            key.value = max(0., -x)
        for key in self.positive:
            key.value = max(0., x)


def controls():
    keys = bpy.context.scene.objects["Zoth MPFB"].data.shape_keys.key_blocks
    mapping = json.loads(bpy.data.texts["Detail controls.json"].as_string())
    return {name: Control(keys, pair) for name, pair in mapping.items()}


def verify():
    obj = bpy.context.scene.objects["Zoth MPFB"]
    path = Path(__file__).resolve().parents[1] / "Orbit Study/landmarks.json"
    marks = json.loads(path.read_text())

    def sample():
        bpy.context.view_layer.update()
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        return np.array([mesh.vertices[row[2]].co[:] for row in marks])

    base = sample()
    for name, slider in controls().items():
        keys = slider.negative + slider.positive
        old = [k.value for k in keys]
        try:
            slider.value = 0.
            neutral = sample()
            for x in ([-.25, .25] if slider.negative else [.25]):
                slider.value = x
                delta = np.linalg.norm(sample() - neutral, axis=1)
                print(name, x, marks[delta.argmax()][1], round(delta.max(), 7))
                assert delta.max() > 1e-7, name
        finally:
            for k, value in zip(keys, old):
                k.value = value
    assert np.array_equal(base, sample())
    print("Verified all directions and restored the starting shape")


if __name__ == "__main__":
    verify()
