"""Print a read-only ParaView inventory for an LS-DYNA d3plot result file.

Run in Ubuntu WSL with ParaView's pvpython:
    pvpython inspect_d3plot.py /path/to/d3plot
"""

import argparse
import json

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

    return {
        "reader": reader.GetXMLName(),
        "point_count": data.GetNumberOfPoints(),
        "cell_count": data.GetNumberOfCells(),
        "point_arrays": point_arrays,
        "cell_arrays": cell_arrays,
        "timestep_count": len(timesteps),
        "first_time": timesteps[0] if timesteps else None,
        "last_time": timesteps[-1] if timesteps else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("--json-output", action="store_true")
    arguments = parser.parse_args()
    inventory = inspect(arguments.input)
    if arguments.json_output:
        print(json.dumps(inventory))
    else:
        print(json.dumps(inventory, indent=2))
