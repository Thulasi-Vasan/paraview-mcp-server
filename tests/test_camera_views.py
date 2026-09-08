"""Regression coverage for model-relative ParaView camera poses."""

import importlib.util
import math
import sys
import types
from pathlib import Path

import pytest


def _renderer_module(monkeypatch, relative_path: str):
    simple = types.ModuleType("paraview.simple")
    for name in (
        "ColorBy", "GetActiveViewOrCreate", "GetColorTransferFunction", "GetOpacityTransferFunction", "GetScalarBar",
        "Hide", "OpenDataFile", "Render", "ResetCamera", "SaveScreenshot", "Show", "WarpByVector",
    ):
        setattr(simple, name, lambda *args, **kwargs: None)
    paraview = types.ModuleType("paraview")
    monkeypatch.setitem(sys.modules, "paraview", paraview)
    monkeypatch.setitem(sys.modules, "paraview.simple", simple)
    path = Path(__file__).parents[1] / relative_path
    spec = importlib.util.spec_from_file_location(relative_path.replace("/", "_"), path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("camera", "axis", "up"),
    [
        ("isometric", (1.0 / math.sqrt(3), 1.0 / math.sqrt(3), 1.0 / math.sqrt(3)), [0.0, 0.0, 1.0]),
        ("front", (1.0, 0.0, 0.0), [0.0, 0.0, 1.0]),
        ("side", (0.0, 1.0, 0.0), [0.0, 0.0, 1.0]),
        ("top", (0.0, 0.0, 1.0), [0.0, 1.0, 0.0]),
    ],
)
@pytest.mark.parametrize(
    "relative_path",
    [
        "workflows/lsdyna/render_contour_animation.py",
        "workflows/erfh5/render_contour_animation.py",
        "workflows/lsdyna/render_result_preview.py",
        "workflows/erfh5/render_converted_erfh5_preview.py",
    ],
)
def test_requested_camera_looks_at_the_model_centre(monkeypatch, relative_path, camera, axis, up):
    renderer = _renderer_module(monkeypatch, relative_path)

    class View:
        CameraFocalPoint = [10.0, 20.0, 30.0]
        CameraPosition = [16.0, 28.0, 42.0]
        CameraViewUp = None
        CameraParallelProjection = 0

    view = View()
    distance = math.dist(view.CameraPosition, view.CameraFocalPoint)

    renderer.apply_camera(view, camera)

    assert view.CameraFocalPoint == [10.0, 20.0, 30.0]
    assert view.CameraPosition == [10.0 + axis[0] * distance, 20.0 + axis[1] * distance, 30.0 + axis[2] * distance]
    assert view.CameraViewUp == up
    assert view.CameraParallelProjection == 1


@pytest.mark.parametrize("camera, expected", [("top", 1.0), ("isometric", 1.0), ("front", 0.35), ("side", 0.35)])
@pytest.mark.parametrize(
    "relative_path",
    [
        "workflows/erfh5/render_contour_animation.py",
        "workflows/erfh5/render_converted_erfh5_preview.py",
    ],
)
def test_erfh5_edge_on_views_use_translucent_surfaces(monkeypatch, relative_path, camera, expected):
    renderer = _renderer_module(monkeypatch, relative_path)

    assert renderer.surface_opacity(camera) == expected
