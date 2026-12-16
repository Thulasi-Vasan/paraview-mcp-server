"""LS-DYNA contour renderer time-stepping behavior."""

import importlib.util
import sys
import types
from pathlib import Path


def _renderer_module(monkeypatch):
    simple = types.ModuleType("paraview.simple")
    for name in ("ColorBy", "GetActiveViewOrCreate", "OpenDataFile", "Render", "SaveScreenshot", "Show", "WarpByVector"):
        setattr(simple, name, lambda *args, **kwargs: None)
    paraview = types.ModuleType("paraview")
    monkeypatch.setitem(sys.modules, "paraview", paraview)
    monkeypatch.setitem(sys.modules, "paraview.simple", simple)
    path = Path(__file__).parents[1] / "workflows" / "lsdyna" / "render_contour_animation.py"
    spec = importlib.util.spec_from_file_location("lsdyna_contour_renderer", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_render_frame_updates_reader_deformation_and_view_time_before_saving(monkeypatch, tmp_path):
    renderer = _renderer_module(monkeypatch)

    class Pipeline:
        def __init__(self):
            self.times = []

        def UpdatePipeline(self, time):
            self.times.append(time)

    class View:
        ViewTime = None

    saved = []
    monkeypatch.setattr(renderer, "Render", lambda view: None)
    monkeypatch.setattr(renderer, "SaveScreenshot", lambda path, view, **kwargs: saved.append(path))
    reader, deformation, view = Pipeline(), Pipeline(), View()

    renderer.render_frame(reader, deformation, view, 0.0125, tmp_path / "frame_0001.png")

    assert reader.times == [0.0125]
    assert deformation.times == [0.0125]
    assert view.ViewTime == 0.0125
    assert saved == [str(tmp_path / "frame_0001.png")]
