"""Extract plot-ready energy and force/stroke histories from LS-DYNA binout."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
from lasso.dyna import Binout


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, float | int]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binout", type=Path, help="LS-DYNA binout file containing glstat, secforc, and nodout")
    parser.add_argument("output_directory", type=Path, help="Folder to write CSV files")
    arguments = parser.parse_args()
    arguments.output_directory.mkdir(parents=True, exist_ok=True)

    binout = Binout(str(arguments.binout))
    energy_time = np.asarray(binout.read("glstat", "time"))
    energy_rows = [
        {
            "time": float(time),
            "kinetic_energy": float(kinetic),
            "internal_energy": float(internal),
            "total_energy": float(total),
            "external_work": float(work),
            "energy_ratio": float(ratio),
        }
        for time, kinetic, internal, total, work, ratio in zip(
            energy_time,
            binout.read("glstat", "kinetic_energy"),
            binout.read("glstat", "internal_energy"),
            binout.read("glstat", "total_energy"),
            binout.read("glstat", "external_work"),
            binout.read("glstat", "energy_ratio"),
            strict=True,
        )
    ]
    write_csv(
        arguments.output_directory / "energy_balance.csv",
        ["time", "kinetic_energy", "internal_energy", "total_energy", "external_work", "energy_ratio"],
        energy_rows,
    )

    force_time = np.asarray(binout.read("secforc", "time"))
    x_force = np.asarray(binout.read("secforc", "x_force"))
    section_id = int(np.asarray(binout.read("secforc", "ids"))[0])
    node_time = np.asarray(binout.read("nodout", "time"))
    node_ids = np.asarray(binout.read("nodout", "ids"))
    x_displacement = np.asarray(binout.read("nodout", "x_displacement"))
    node_index = int(np.argmax(np.abs(x_displacement[-1] - x_displacement[0])))
    node_id = int(node_ids[node_index])
    selected_displacement = x_displacement[:, node_index]
    stroke = np.abs(np.interp(force_time, node_time, selected_displacement) - selected_displacement[0])
    force_rows = [
        {
            "time": float(time),
            "stroke_magnitude_x": float(stroke_value),
            "force_magnitude_x": float(abs(force_value)),
            "section_id": section_id,
            "node_id": node_id,
        }
        for time, stroke_value, force_value in zip(force_time, stroke, x_force, strict=True)
    ]
    write_csv(
        arguments.output_directory / "force_vs_stroke.csv",
        ["time", "stroke_magnitude_x", "force_magnitude_x", "section_id", "node_id"],
        force_rows,
    )
    print(f"Extracted LS-DYNA histories to {arguments.output_directory} (section {section_id}, node {node_id})")


if __name__ == "__main__":
    main()
