from collections import defaultdict

import bpy

from .i18n import DATA_CONTEXT
from .ui import (
    get_possible_coordinates_ui,
    get_possible_variables_ui,
    update_coords_links_ui,
    update_datacube_file_ui,
    update_variable_ui,
)
from .utils import update_lock_range


class BNCData(bpy.types.PropertyGroup):
    """Per-node record of the loaded datacube.

    ``dict`` is a class-level cache shared by every node and node tree; it maps
    ``filename`` to the opened :class:`xarray.Dataset`.
    """

    filename: bpy.props.StringProperty()
    datafile: bpy.props.StringProperty()
    slicing: bpy.props.StringProperty()
    dict = defaultdict()


class BlenderNC_UI_Properties(bpy.types.PropertyGroup):
    """Scene-level properties backing the BlenderNC 3D view panel."""

    bl_idname = "BlenderNC_UI_Properties"

    datacube_file: bpy.props.StringProperty(
        name="",
        description="Datacube file to import, or a glob pattern matching several",
        default="",
        maxlen=1024,
        update=update_datacube_file_ui,
    )
    # The enums list dataset names, which Blender must not translate (see
    # blendernc.i18n.DATA_CONTEXT).
    X: bpy.props.EnumProperty(
        items=get_possible_coordinates_ui,
        name="X:",
        translation_context=DATA_CONTEXT,
        update=update_coords_links_ui,
    )
    Y: bpy.props.EnumProperty(
        items=get_possible_coordinates_ui,
        name="Y:",
        translation_context=DATA_CONTEXT,
        update=update_coords_links_ui,
    )
    Z: bpy.props.EnumProperty(
        items=get_possible_coordinates_ui,
        name="Z:",
        translation_context=DATA_CONTEXT,
        update=update_coords_links_ui,
    )

    variable: bpy.props.EnumProperty(
        items=get_possible_variables_ui,
        name="Select Variable",
        translation_context=DATA_CONTEXT,
        update=update_variable_ui,
    )


class BlenderNC_Settings(bpy.types.PropertyGroup):
    """Scene-wide BlenderNC settings, shown in the node editor's Settings panel.

    New preferences belong here, so they are saved with the .blend file and
    drawn by :class:`blendernc.panels.BlenderNC_NODE_PT_SETTINGS` in the
    sidebar of the BlenderNC node editor.
    """

    bl_idname = "BlenderNC_Settings"

    lock_range: bpy.props.BoolProperty(
        name="Lock range",
        description=(
            "Keep the stored min and max of each texture, so the colour scale "
            "stays fixed when the resolution or the data changes"
        ),
        default=True,
        update=update_lock_range,
    )
