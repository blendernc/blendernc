#!/usr/bin/env python3
# Imports
import bpy


class BlenderNCNodeTree(bpy.types.NodeTree):
    # Description string
    """Visualize datacubes in Blender"""
    # Optional identifier string. If not explicitly defined,
    # the python class name is used.
    bl_idname = "BlenderNCNodeTree"
    # Label for nice name display
    bl_label = "BlenderNC"
    # Icon identifier
    bl_icon = "WORLD"

    fake_user_given: bpy.props.BoolProperty(
        description=(
            "BlenderNC gave the tree a fake user when it first baked a grid "
            "or volume or wrote a texture (see node_utils.keep_tree_on_save)"
        ),
        default=False,
    )

    @classmethod
    def poll(cls, context):
        """Allow the tree type in every context.

        Returns
        -------
        bool
            Always ``True``.
        """
        return True
