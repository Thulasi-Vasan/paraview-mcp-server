"""Convert selected ERFH5 result states into legacy VTK mesh files.

This is a focused proof-of-concept converter for the supplied AL crash-box
result.  It keeps the original mesh coordinates, exports nodal displacement as
point data, and exports maximum plastic strain as shell-cell data.  ParaView
can then warp the mesh using ``Displacement`` and colour it using
``MaxPlasticStrain``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import h5py
import numpy as np


NODE_COORDINATES = "CSMEXPL/constant/entityresults/NODE/COORDINATE/ZONE1_set0/erfblock"
SHELL_CONNECTIVITY = "CSMEXPL/constant/connectivities/SHELL/erfblock"
SINGLE_STATES = "CSMEXPL/singlestate"


def selected_states(state_names: list[str], state_count: int) -> list[str]:
    """Return evenly spaced states, always including the first and last."""
    if state_count < 1:
        raise ValueError("state_count must be at least 1")
    if not state_names:
        raise ValueError("The ERFH5 file contains no singlestate results")
    if state_count >= len(state_names):
        return state_names
    if state_count == 1:
        return [state_names[-1]]
    indices = np.linspace(0, len(state_names) - 1, state_count, dtype=int)
    return [state_names[index] for index in np.unique(indices)]


def write_vtk(
    output_path: Path,
    points: np.ndarray,
    shell_cells: np.ndarray,
    displacement: np.ndarray,
    max_plastic_strain: np.ndarray,
) -> None:
    """Write an ASCII VTK unstructured grid containing shells and result fields."""
    total_cell_values = len(shell_cells) * 5
    with output_path.open("w", encoding="utf-8", newline="\n") as vtk_file:
        vtk_file.write("# vtk DataFile Version 3.0\n")
        vtk_file.write("ERFH5 crash-box result converted for ParaView\n")
        vtk_file.write("ASCII\n")
        vtk_file.write("DATASET UNSTRUCTURED_GRID\n")
        vtk_file.write(f"POINTS {len(points)} float\n")
        for x, y, z in points:
            vtk_file.write(f"{x:.9g} {y:.9g} {z:.9g}\n")

        vtk_file.write(f"CELLS {len(shell_cells)} {total_cell_values}\n")
        for cell in shell_cells:
            vtk_file.write(f"4 {cell[0]} {cell[1]} {cell[2]} {cell[3]}\n")
        vtk_file.write(f"CELL_TYPES {len(shell_cells)}\n")
        vtk_file.write("9\n" * len(shell_cells))  # VTK_QUAD

        vtk_file.write(f"POINT_DATA {len(points)}\n")
        vtk_file.write("VECTORS Displacement float\n")
        for dx, dy, dz in displacement:
            vtk_file.write(f"{dx:.9g} {dy:.9g} {dz:.9g}\n")

        vtk_file.write(f"CELL_DATA {len(shell_cells)}\n")
        vtk_file.write("SCALARS MaxPlasticStrain float 1\n")
        vtk_file.write("LOOKUP_TABLE default\n")
        for value in max_plastic_strain:
            vtk_file.write(f"{value:.9g}\n")


def result_block(result_group: h5py.Group, entity: str, result_name: str) -> h5py.Group:
    return result_group[f"{entity}/{result_name}/ZONE1_set1/erfblock"]


def convert(input_path: Path, output_directory: Path, state_count: int) -> list[Path]:
    """Convert selected ERFH5 states and return their VTK file paths."""
    output_directory.mkdir(parents=True, exist_ok=True)
    with h5py.File(input_path, "r") as erf_file:
        coordinate_block = erf_file[NODE_COORDINATES]
        node_ids = coordinate_block["entid"][:]
        points = coordinate_block["res"][:]
        node_index = {int(node_id): index for index, node_id in enumerate(node_ids)}

        connectivity_ids = erf_file[SHELL_CONNECTIVITY]["ic"][:]
        if not np.isin(connectivity_ids, node_ids).all():
            raise ValueError("Shell connectivity does not refer to the exported node identifiers")
        shell_cells = np.array(
            [[node_index[int(node_id)] for node_id in cell] for cell in connectivity_ids], dtype=np.int64
        )
        shell_ids = erf_file[SHELL_CONNECTIVITY]["idele"][:]

        all_state_names = sorted(erf_file[SINGLE_STATES].keys())
        state_names = selected_states(all_state_names, state_count)
        output_paths: list[Path] = []

        for frame_index, state_name in enumerate(state_names):
            results = erf_file[f"{SINGLE_STATES}/{state_name}/entityresults"]
            displacement_block = result_block(results, "NODE", "Translational_Displacement")
            displacement_ids = displacement_block["entid"][:]
            displacement_by_id = {
                int(entity_id): values for entity_id, values in zip(displacement_ids, displacement_block["res"][:])
            }
            if set(map(int, node_ids)) != set(displacement_by_id):
                raise ValueError(f"Node displacement identifiers do not match mesh nodes in {state_name}")
            displacement = np.array([displacement_by_id[int(node_id)] for node_id in node_ids])

            strain_block = result_block(results, "SHELL", "Max_Plastic_Strain")
            strain_by_id = {
                int(entity_id): float(values[0]) for entity_id, values in zip(strain_block["entid"][:], strain_block["res"][:])
            }
            # Legacy ASCII VTK does not accept the text token ``nan``.  A
            # negative value is outside this strain field's physical range and
            # remains visibly separate when ParaView uses the 0.0–1.3 scale.
            max_plastic_strain = np.array([strain_by_id.get(int(shell_id), -1.0) for shell_id in shell_ids])

            output_path = output_directory / f"frame_{frame_index:04d}.vtk"
            write_vtk(output_path, points, shell_cells, displacement, max_plastic_strain)
            output_paths.append(output_path)

    pvd_path = output_directory / "series.pvd"
    with pvd_path.open("w", encoding="utf-8", newline="\n") as pvd_file:
        pvd_file.write('<?xml version="1.0"?>\n')
        pvd_file.write('<VTKFile type="Collection" version="0.1" byte_order="LittleEndian">\n')
        pvd_file.write("  <Collection>\n")
        for frame_index, output_path in enumerate(output_paths):
            pvd_file.write(
                f'    <DataSet timestep="{frame_index}" group="" part="0" file="{output_path.name}"/>\n'
            )
        pvd_file.write("  </Collection>\n</VTKFile>\n")
    return output_paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert ERFH5 displacement and plastic strain results to VTK.")
    parser.add_argument("input", type=Path, help="Path to the ERFH5 result file")
    parser.add_argument("output_directory", type=Path, help="Folder to write VTK frames and series.pvd")
    parser.add_argument("--state-count", type=int, default=2, help="Number of evenly spaced states to export")
    arguments = parser.parse_args()
    output_paths = convert(arguments.input, arguments.output_directory, arguments.state_count)
    print(f"Converted {len(output_paths)} ERFH5 states to {arguments.output_directory}")


if __name__ == "__main__":
    main()
