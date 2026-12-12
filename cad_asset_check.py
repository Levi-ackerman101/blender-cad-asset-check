"""CAD Asset Check & GLB Export — a small Blender add-on for mesh handoff."""

bl_info = {
    "name": "CAD Asset Check & GLB Export",
    "author": "Levi",
    "version": (0, 1, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > CAD Check",
    "description": "Audit selected mesh objects and export them to GLB",
    "category": "Import-Export",
}

import os

import bpy
import bmesh
from bpy.props import StringProperty


_AREA_TOLERANCE = 1e-12
_SCALE_TOLERANCE = 1e-4


def _audit_mesh_object(obj):
    """Return read-only mesh checks for one object."""
    mesh = obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        boundary_or_nonmanifold_edges = sum(
            1 for edge in bm.edges if not edge.is_manifold
        )
        wire_edges = sum(1 for edge in bm.edges if edge.is_wire)
        zero_area_faces = sum(
            1 for face in bm.faces if face.calc_area() <= _AREA_TOLERANCE
        )
    finally:
        bm.free()

    unit_scale = all(
        abs(component - 1.0) <= _SCALE_TOLERANCE
        for component in obj.scale
    )

    return {
        "name": obj.name,
        "boundary_or_nonmanifold_edges": boundary_or_nonmanifold_edges,
        "wire_edges": wire_edges,
        "zero_area_faces": zero_area_faces,
        "has_uv_map": len(mesh.uv_layers) > 0,
        "unit_scale": unit_scale,
    }


class CADASSET_OT_audit_selected(bpy.types.Operator):
    """Inspect selected mesh objects without changing them."""

    bl_idname = "cad_asset.audit_selected"
    bl_label = "Audit Selected Meshes"
    bl_options = {"REGISTER"}

    def execute(self, context):
        if context.mode != "OBJECT":
            self.report({"WARNING"}, "Switch to Object Mode before running the audit.")
            return {"CANCELLED"}

        objects = [
            obj for obj in context.selected_objects
            if obj.type == "MESH" and obj.data is not None
        ]
        if not objects:
            self.report({"WARNING"}, "Select at least one mesh object first.")
            return {"CANCELLED"}

        lines = [f"Checked {len(objects)} selected mesh object(s)."]
        totals = {
            "boundary_or_nonmanifold_edges": 0,
            "wire_edges": 0,
            "zero_area_faces": 0,
            "objects_without_uv": 0,
            "objects_without_unit_scale": 0,
        }

        for obj in objects:
            result = _audit_mesh_object(obj)
            totals["boundary_or_nonmanifold_edges"] += result[
                "boundary_or_nonmanifold_edges"
            ]
            totals["wire_edges"] += result["wire_edges"]
            totals["zero_area_faces"] += result["zero_area_faces"]
            totals["objects_without_uv"] += not result["has_uv_map"]
            totals["objects_without_unit_scale"] += not result["unit_scale"]

            lines.append(
                "{name}: open/non-manifold edges {boundary_or_nonmanifold_edges}; "
                "wire edges {wire_edges}; zero-area faces {zero_area_faces}; "
                "UV map {uv}; unit scale {scale}.".format(
                    **result,
                    uv="present" if result["has_uv_map"] else "missing",
                    scale="yes" if result["unit_scale"] else "no",
                )
            )

        lines.append(
            "Totals: open/non-manifold edges {boundary_or_nonmanifold_edges}; "
            "wire edges {wire_edges}; zero-area faces {zero_area_faces}; "
            "objects without UV maps {objects_without_uv}; "
            "objects without unit scale {objects_without_unit_scale}.".format(
                **totals
            )
        )
        context.scene.cad_asset_audit_report = "\n".join(lines)
        self.report({"INFO"}, f"Checked {len(objects)} mesh object(s). See the panel.")
        return {"FINISHED"}


class CADASSET_OT_export_selected_glb(bpy.types.Operator):
    """Export the current selection as one binary glTF file."""

    bl_idname = "cad_asset.export_selected_glb"
    bl_label = "Export Selected as GLB"
    bl_options = {"REGISTER"}

    def execute(self, context):
        if context.mode != "OBJECT":
            self.report({"WARNING"}, "Switch to Object Mode before exporting.")
            return {"CANCELLED"}

        selected_meshes = [
            obj for obj in context.selected_objects if obj.type == "MESH"
        ]
        if not selected_meshes:
            self.report({"WARNING"}, "Select at least one mesh object first.")
            return {"CANCELLED"}

        if not hasattr(bpy.ops.export_scene, "gltf"):
            self.report(
                {"ERROR"},
                "The glTF 2.0 exporter is unavailable. Enable it in Blender first.",
            )
            return {"CANCELLED"}

        raw_path = context.scene.cad_asset_glb_path.strip()
        if not raw_path:
            self.report({"WARNING"}, "Choose an output path for the GLB file.")
            return {"CANCELLED"}

        filepath = bpy.path.abspath(raw_path)
        if not filepath.lower().endswith(".glb"):
            filepath = os.path.splitext(filepath)[0] + ".glb"

        selected_objects = list(context.selected_objects)
        active_object = context.view_layer.objects.active
        selected_nonmeshes = [
            obj for obj in selected_objects if obj.type != "MESH"
        ]

        try:
            for obj in selected_nonmeshes:
                obj.select_set(False)
            bpy.ops.export_scene.gltf(
                filepath=filepath,
                export_format="GLB",
                use_selection=True,
            )
        except Exception as exc:
            self.report({"ERROR"}, f"GLB export failed: {exc}")
            return {"CANCELLED"}
        finally:
            for obj in selected_nonmeshes:
                obj.select_set(True)
            context.view_layer.objects.active = active_object

        self.report({"INFO"}, f"Exported selected meshes to {filepath}")
        return {"FINISHED"}


class CADASSET_PT_sidebar(bpy.types.Panel):
    """Compact controls in the 3D View sidebar."""

    bl_label = "CAD Asset Check"
    bl_idname = "CADASSET_PT_sidebar"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "CAD Check"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        layout.label(text="Read-only mesh checks")
        layout.operator(
            CADASSET_OT_audit_selected.bl_idname,
            icon="VIEWZOOM",
        )

        box = layout.box()
        box.label(text="Latest audit")
        for line in scene.cad_asset_audit_report.splitlines() or ["No audit run yet."]:
            box.label(text=line)

        layout.separator()
        layout.label(text="Selected-object GLB export")
        layout.prop(scene, "cad_asset_glb_path", text="File")
        layout.operator(
            CADASSET_OT_export_selected_glb.bl_idname,
            icon="EXPORT",
        )


_CLASSES = (
    CADASSET_OT_audit_selected,
    CADASSET_OT_export_selected_glb,
    CADASSET_PT_sidebar,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)

    bpy.types.Scene.cad_asset_audit_report = StringProperty(
        name="Latest CAD mesh audit",
        description="Read-only summary from the last mesh audit",
        default="No audit run yet.",
        maxlen=8192,
        options={"HIDDEN"},
    )
    bpy.types.Scene.cad_asset_glb_path = StringProperty(
        name="GLB output path",
        description="Destination file for selected-object GLB export",
        default="//cad_asset.glb",
        subtype="FILE_PATH",
    )


def unregister():
    del bpy.types.Scene.cad_asset_glb_path
    del bpy.types.Scene.cad_asset_audit_report

    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
