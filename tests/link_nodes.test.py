import os
import sys
import unittest

import bpy

from blendernc.node_utils import (
    create_blenderncnodetree,
    create_links,
    create_nodes,
    remove_links,
)

nodes_dict = {}


class Test_nodes(unittest.TestCase):
    """Linking the basic nodes together and baking a grid."""

    def test_create_basic_nodes(self):
        """Create the basic nodes and load a dataset into the import node."""
        global nodes_dict

        nodes_dict = {
            "BlenderNCNodeImport": {},
            "BlenderNCNodeCoords": {},
            "BlenderNCNodeVariable": {},
            "BlenderNCNodeSlice": {},
            "BlenderNCNodeGrid": {},
        }

        node_tree = create_blenderncnodetree("BLENDERNC")
        nodes_dict = create_nodes(node_tree, nodes_dict)
        node_import = nodes_dict["BlenderNCNodeImport"]["node"]
        node_import.datacube_file = os.path.abspath("./dataset/ssh_1995-01.nc")

        datastruct = node_import.BNC_datastructs[0]

        datastruct_dict_exists = datastruct.dict[datastruct.filename] is not None
        self.assertTrue(datastruct_dict_exists)

    def test_link_input_and_coords(self):
        """Linking import to coords exposes one output per dataset coordinate."""
        node_tree = create_blenderncnodetree("BLENDERNC")

        nodes_dict["BlenderNCNodeImport"]["links"] = {
            "xarray datacube": {"BlenderNCNodeCoords": "xarray datacube"}
        }

        create_links(node_tree, nodes_dict)

        coord_node = nodes_dict["BlenderNCNodeCoords"]["node"]
        datastruct = coord_node.BNC_datastructs[0]
        dataset = datastruct.dict[datastruct.filename]

        socket_coords = [socket.name for socket in coord_node.outputs]
        self.assertEqual(list(dataset.coords), socket_coords)

    def test_link_variable_and_grid(self):
        """Linking coordinate outputs to the grid node marks its inputs as linked."""
        node_tree = create_blenderncnodetree("BLENDERNC")

        coords_node = nodes_dict["BlenderNCNodeCoords"]["node"]

        nodes_dict["BlenderNCNodeImport"]["links"] = {
            "xarray datacube": {"BlenderNCNodeVariable": "xarray datacube"}
        }
        nodes_dict["BlenderNCNodeCoords"]["links"] = {
            coords_node.outputs[0].name: {"BlenderNCNodeGrid": "X"},
            coords_node.outputs[1].name: {"BlenderNCNodeGrid": "Y"},
        }

        create_links(node_tree, nodes_dict)

        grid_node = nodes_dict["BlenderNCNodeGrid"]["node"]

        is_linked = grid_node.inputs[0].is_linked
        self.assertTrue(is_linked)

    def test_xarray_grid(self):
        """The create-grid operator produces an object named after the grid node."""
        node_tree = create_blenderncnodetree("BLENDERNC")
        grid_node = nodes_dict["BlenderNCNodeGrid"]["node"]

        bpy.ops.blendernc.create_grid_from_coords(
            node_name=grid_node.name, node_tree=node_tree.name
        )

        object = grid_node.grid_obj_name
        objects_scene = [obj.name for obj in bpy.data.objects]
        object_exists = object in objects_scene
        self.assertTrue(object_exists)

    def test_remove_links_reads_live_links_only(self):
        """A link freed by an earlier removal is never read.

        Unlinking the import node makes the Resolution node clear its
        outputs, which frees its links to Coords and Variable. Reading a
        freed link can crash Blender, so ``remove_links`` must only pass
        ``match`` links still in the tree. ``as_pointer`` reads no memory
        behind the link, so the check itself is safe.
        """
        tree = create_blenderncnodetree("BNC_UNLINK")
        node_import = tree.nodes.new("BlenderNCNodeImport")
        node_import.datacube_file = os.path.abspath("./dataset/ssh_1995-01.nc")
        resolution = tree.nodes.new("BlenderNCNodeResolution")
        tree.links.new(node_import.outputs[0], resolution.inputs[0])
        for idname in ("BlenderNCNodeCoords", "BlenderNCNodeVariable"):
            node = tree.nodes.new(idname)
            tree.links.new(resolution.outputs[0], node.inputs[0])
        self.assertEqual(len(tree.links), 3)

        freed = []

        def from_import(link):
            if link.as_pointer() not in {live.as_pointer() for live in tree.links}:
                freed.append(link.as_pointer())
                return False
            return link.from_node == node_import

        remove_links(tree, from_import)
        self.assertEqual(freed, [])
        # The case covered: the one removal also freed the links below.
        self.assertEqual(len(tree.links), 0)
        bpy.data.node_groups.remove(tree)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(Test_nodes)
test = unittest.TextTestRunner().run(suite)

ret = not test.wasSuccessful()
sys.exit(ret)
