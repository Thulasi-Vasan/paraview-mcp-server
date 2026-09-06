"""Print the arrays and reader selections ParaView exposes for an ERFH5 file."""

import sys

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
    print(f"Input: {filename}")
    print(f"Reader: {reader.GetXMLName()}")
    print(f"Points: {data.GetNumberOfPoints()}")
    print(f"Cells: {data.GetNumberOfCells()}")
    print(f"Timesteps: {len(timesteps)}")
    print("Reader properties: " + ", ".join(reader.ListProperties()))
    print("Reader variables: " + (", ".join(variables) if variables else "(none)"))
    print(
        "Point arrays: "
        + (", ".join(array_names(reader.GetPointDataInformation())) or "(none)")
    )
    print(
        "Cell arrays: "
        + (", ".join(array_names(reader.GetCellDataInformation())) or "(none)")
    )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: pvpython inspect_erfh5.py /path/to/result.erfh5 [variable ...]")
    inspect(sys.argv[1], sys.argv[2:] or None)
