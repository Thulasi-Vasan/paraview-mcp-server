"""Print the arrays and reader selections ParaView exposes for an ERFH5 file."""

import argparse
import json

from paraview.simple import OpenDataFile


def array_names(data_information):
    return [
        data_information.GetArray(index).GetName()
        for index in range(data_information.GetNumberOfArrays())
    ]


def inspect(filename, selected_variables=None):
    reader = OpenDataFile(filename)
    if reader is None:
        raise RuntimeError(f"ParaView could not select a reader for: {filename}")

    reader.UpdatePipelineInformation()
    if selected_variables:
        reader.Variables = selected_variables
        reader.UpdateVTKObjects()
    variables = list(reader.Variables) if hasattr(reader, "Variables") else []
    reader.UpdatePipeline()

    data = reader.GetDataInformation()
    timesteps = list(reader.TimestepValues) if hasattr(reader, "TimestepValues") else []
    return {
        "reader": reader.GetXMLName(),
        "point_count": data.GetNumberOfPoints(),
        "cell_count": data.GetNumberOfCells(),
        "point_arrays": array_names(reader.GetPointDataInformation()),
        "cell_arrays": array_names(reader.GetCellDataInformation()),
        "reader_variables": variables,
        "timestep_count": len(timesteps),
        "first_time": timesteps[0] if timesteps else None,
        "last_time": timesteps[-1] if timesteps else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("variables", nargs="*")
    parser.add_argument("--json-output", action="store_true")
    arguments = parser.parse_args()
    inventory = inspect(arguments.input, arguments.variables or None)
    if arguments.json_output:
        print(json.dumps(inventory))
    else:
        print(json.dumps(inventory, indent=2))
