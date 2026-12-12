# CAD Asset Check & GLB Export

A small Blender add-on for preparing mesh versions of CAD models for review or real-time handoff.

## What it does

- Audits selected mesh objects for boundary or non-manifold edges, wire edges, zero-area faces, missing UV maps, and non-unit object scale.
- Shows the findings in the 3D View sidebar under **CAD Check**.
- Exports selected mesh objects as a binary glTF `.glb` file.
- Leaves the model unchanged during the audit. It reports conditions; it does not repair geometry or apply transforms.

## Install or run

Save `cad_asset_check.py` locally. To install it as an add-on, use Blender's add-on or extension **Install from Disk** control, select the file, then enable it. The exact menu name and location vary by Blender version. For a one-session trial, open the **Scripting** workspace, load the file in Blender's Text Editor, and choose **Run Script**.

In Object Mode, open the 3D View sidebar with **N**, choose **CAD Check**, and select the mesh objects to inspect. Run **Audit Selected Meshes** to view the report. Set a destination path and use **Export Selected as GLB** to export the selected meshes. The installed glTF 2.0 exporter must be available for export.

## Scope and limits

This is a personal portfolio sample, not a production-validated CAD repair or manufacturing tool. Open/non-manifold edge counts can flag mesh boundaries; they do not prove that a model is watertight or suitable for manufacturing. The audit does not test self-intersections, tolerances, dimensions, UV quality, materials, or downstream performance. Missing UVs and non-unit scale are warnings for review, not automatic failures. Export behavior follows Blender's glTF 2.0 exporter and its settings.

No team or client use is claimed. The project should be tried on personal sample files before describing it as used in a production workflow.

## Blender version

The add-on metadata targets Blender 3.6 and newer. Export availability depends on the glTF 2.0 exporter being enabled in that Blender installation.
