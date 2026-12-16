"""Extract plot-ready energy and force/stroke histories from LS-DYNA binout."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from lasso.dyna import Binout


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, float | int]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_metadata(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binout", type=Path, help="LS-DYNA binout file containing glstat, secforc, and nodout")
    parser.add_argument("output_directory", type=Path, help="Folder to write CSV files")
    parser.add_argument("--product", choices=["all", "energy", "force", "series"], default="all")
    parser.add_argument("--series", choices=["global-energy", "part-energy", "section-force", "node-displacement"])
    arguments = parser.parse_args()
    arguments.output_directory.mkdir(parents=True, exist_ok=True)

    binout = Binout(str(arguments.binout))
    needs_energy = arguments.product in {"all", "energy"} or arguments.series == "global-energy"
    needs_force = arguments.product in {"all", "force"} or arguments.series in {"section-force", "node-displacement"}
    section_id = node_id = None
    if needs_energy:
        energy_time = np.asarray(binout.read("glstat", "time"))
        energy_rows = [
            {
                "time": float(time), "kinetic_energy": float(kinetic), "internal_energy": float(internal),
                "total_energy": float(total), "external_work": float(work), "energy_ratio": float(ratio),
            }
            for time, kinetic, internal, total, work, ratio in zip(
                energy_time, binout.read("glstat", "kinetic_energy"), binout.read("glstat", "internal_energy"),
                binout.read("glstat", "total_energy"), binout.read("glstat", "external_work"),
                binout.read("glstat", "energy_ratio"), strict=True,
            )
        ]
        energy_name = "global-energy.csv" if arguments.product == "series" else "energy_balance.csv"
        write_csv(
            arguments.output_directory / energy_name,
            ["time", "kinetic_energy", "internal_energy", "total_energy", "external_work", "energy_ratio"],
            energy_rows,
        )

    if needs_force:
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
            {"time": float(time), "stroke_magnitude_x": float(stroke_value), "force_magnitude_x": float(abs(force_value)), "section_id": section_id, "node_id": node_id}
            for time, stroke_value, force_value in zip(force_time, stroke, x_force, strict=True)
        ]
    if arguments.product in {"all", "force"}:
        write_csv(
            arguments.output_directory / "force_vs_stroke.csv",
            ["time", "stroke_magnitude_x", "force_magnitude_x", "section_id", "node_id"],
            force_rows,
        )
        write_metadata(
            arguments.output_directory / "force_vs_stroke.metadata.json",
            {
                "source_branches": ["secforc", "nodout"],
                "section_id": section_id,
                "node_id": node_id,
                "sample_count": len(force_rows),
                "units": "unknown result-file units",
            },
        )
    if arguments.product == "series":
        if arguments.series == "section-force":
            write_csv(
                arguments.output_directory / "section-force.csv",
                ["time", "force_magnitude_x", "section_id"],
                [
                    {"time": float(time), "force_magnitude_x": float(abs(force)), "section_id": section_id}
                    for time, force in zip(force_time, x_force, strict=True)
                ],
            )
        elif arguments.series == "node-displacement":
            write_csv(
                arguments.output_directory / "node-displacement.csv",
                ["time", "x_displacement", "node_id"],
                [
                    {"time": float(time), "x_displacement": float(value), "node_id": node_id}
                    for time, value in zip(node_time, selected_displacement, strict=True)
                ],
            )
        elif arguments.series == "part-energy":
            part_time = np.asarray(binout.read("matsum", "time"))
            part_energy = np.asarray(binout.read("matsum", "internal_energy"))
            write_csv(
                arguments.output_directory / "part-energy.csv",
                ["time", "internal_energy"],
                [
                    {"time": float(time), "internal_energy": float(value)}
                    for time, value in zip(part_time, part_energy, strict=True)
                ],
            )
        elif arguments.series is None:
            raise ValueError("--series is required when --product is series")
    print(f"Extracted LS-DYNA histories to {arguments.output_directory}")


if __name__ == "__main__":
    main()
