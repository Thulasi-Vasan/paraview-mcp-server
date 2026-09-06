"""Print a read-only ParaView inventory for an LS-DYNA d3plot result file.

Run in Ubuntu WSL with ParaView's pvpython:
    pvpython inspect_d3plot.py /path/to/d3plot
"""

import sys

from paraview.simple import OpenDataFile


def array_names(data_information):
    return [
        data_information.GetArray(index).GetName()
        for index in range(data_information.GetNumberOfArrays())
    ]


def inspect(filename):
    reader = OpenDataFile(filename)
    if reader is None:
        raise RuntimeError(f"ParaView could not select a reader for: {filename}")

    reader.UpdatePipeline()
    data = reader.GetDataInformation()
    point_arrays = array_names(reader.GetPointDataInformation())
    cell_arrays = array_names(reader.GetCellDataInformation())
    timesteps = list(reader.TimestepValues) if hasattr(reader, "TimestepValues") else []

    print(f"Input: {filename}")
    print(f"Reader: {reader.GetXMLName()}")
    print(f"Points: {data.GetNumberOfPoints()}")
    print(f"Cells: {data.GetNumberOfCells()}")
    print(f"Timesteps: {len(timesteps)}")
    print("Point arrays: " + (", ".join(point_arrays) if point_arrays else "(none)"))
    print("Cell arrays: " + (", ".join(cell_arrays) if cell_arrays else "(none)"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: pvpython inspect_d3plot.py /path/to/d3plot")
    inspect(sys.argv[1])
