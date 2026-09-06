# ParaView MCP Server

Dedicated MCP server for headless solver-result post-processing with ParaView.

It owns MCP tools, LS-DYNA and ERFH5 workflow code, headless `pvbatch`
execution, local artifact folders, and optional private S3 publication. It does
not contain an autonomous agent or a UI.

## Supported tools

- `inspect_solver_result` identifies supported LS-DYNA `d3plot`, LS-DYNA
  `binout`, and ERFH5 result files.
- `create_strain_animation` creates an LS-DYNA or ERFH5 plastic-strain GIF.
- `create_force_stroke_and_energy_plots` creates LS-DYNA `binout` energy-balance
  and force-versus-stroke PNG charts.

## Retained PoC utilities (not MCP tools)These scripts remain under MCP workflow ownership as technical PoC utilities, butare not agent-callable and do not add MCP tools:- ERFH5 force-versus-stroke extraction and chart rendering- ERFH5 and LS-DYNA reader diagnostics- ERFH5 converted-state preview renderingTheir result definitions and units require engineering validation before design use.
Solver inputs, generated artifacts, virtual environments, and credentials are
local-only and ignored by Git.

## Local setup

```bash
uv sync
cp .env.example .env
```

Set `PARAVIEW_MCP_PVBATCH` to the local ParaView `pvbatch` executable. To
publish artifacts, set a private `PARAVIEW_MCP_S3_BUCKET` and either an AWS
profile or local AWS credentials in `.env`. Never commit `.env`.

Without an S3 bucket, tools retain artifacts under `outputs/mcp_server/` and
return a `not_configured` publication status. With a bucket configured, the
server uploads the artifact and returns an S3 URI plus a time-limited presigned
read URL. It does not set public S3 object ACLs.

## MCP Inspector configuration

Use a stdio server configuration like this after running `uv sync`:

```json
{
  "command": "/home/sasuke/invisibl/Tachyon/paraview-mcp-server/.venv/bin/python",
  "args": ["-m", "paraview_mcp_server.server"],
  "cwd": "/home/sasuke/invisibl/Tachyon/paraview-mcp-server"
}
```

## Technical-feasibility boundary

This server proves that the selected workflows can be run headlessly; it does
not validate vehicle-crash engineering interpretation. Confirm units, field
definitions, measurement locations, signs, and time bases before using an
artifact for a design decision. In particular, the current LS-DYNA
force-versus-stroke workflow still requires engineering confirmation of its
