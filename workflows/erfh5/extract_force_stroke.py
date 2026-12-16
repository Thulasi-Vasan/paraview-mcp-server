"""Extract a provisional axial force-versus-stroke curve from an ERFH5 crash-box result."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


RESULTS_ROOT = "CSMEXPL/multistate/TIMESERIES1/multientityresults/SECTION"


def compute_force_stroke(times, positions, forces, section_index):
    """Return positive stroke and resisting-force magnitudes from X components."""
    initial_x = float(positions[0][section_index][0])
    return [
        (
            float(time),
            abs(float(position[section_index][0]) - initial_x),
            abs(float(force[section_index][0])),
        )
        for time, position, force in zip(times, positions, forces, strict=True)
    ]


def read_section_results(input_path: Path):
    import h5py

    with h5py.File(input_path, "r") as result_file:
        position_group = result_file[
            f"{RESULTS_ROOT}/Section_Centre_Position/ZONE1_set1/erfblock"
        ]
        force_group = result_file[
            f"{RESULTS_ROOT}/Section_Force/ZONE1_set1/erfblock"
        ]
        return (
            position_group["indexval"][..., 0],
            position_group["res"][...],
            force_group["res"][...],
            position_group["entid"][...],
        )


def select_maximum_stroke_section(positions):
    """Choose the normal section with the greatest absolute X movement (first five)."""
    return max(range(min(5, len(positions[0]))), key=lambda index: abs(
        float(positions[-1][index][0]) - float(positions[0][index][0])
    ))


def write_csv(rows, section_id, output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["time", "stroke_magnitude_x", "force_magnitude_x", "section_id"])
        writer.writerows([*row, section_id] for row in rows)


def write_plot(rows, section_id, output_path: Path):
    import matplotlib.pyplot as plt

    stroke = [row[1] for row in rows]
    force = [row[2] for row in rows]
    figure, axis = plt.subplots(figsize=(9, 6), layout="constrained")
    axis.plot(stroke, force, color="#16697a", linewidth=2)
    axis.set_title(f"Crash-box axial force vs. stroke (section {section_id})")
    axis.set_xlabel("X stroke magnitude (result-file units)")
    axis.set_ylabel("X resisting-force magnitude (result-file units)")
    axis.grid(True, alpha=0.3)
    figure.savefig(output_path, dpi=180)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="ERFH5 result file")
    parser.add_argument("output_directory", type=Path, help="Directory for CSV and PNG")
    arguments = parser.parse_args()

    times, positions, forces, section_ids = read_section_results(arguments.input)
    section_index = select_maximum_stroke_section(positions)
    section_id = int(section_ids[section_index])
    rows = compute_force_stroke(times, positions, forces, section_index)
    write_csv(rows, section_id, arguments.output_directory / "force_vs_stroke.csv")
    write_plot(rows, section_id, arguments.output_directory / "force_vs_stroke.png")
    print(f"Selected section {section_id}: maximum observed X-stroke among normal sections")


if __name__ == "__main__":
    main()
