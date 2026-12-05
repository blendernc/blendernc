"""BlenderNC trees are saved with the file once they have made something.

Blender does not save a node group without users, and a BlenderNC tree has
none unless a node editor shows it. A tree gets a fake user, once, when it
bakes a grid or a volume or writes a texture, the 3D view panel's tree
included. A tree that made nothing is not saved, and a fake user the user
removes stays removed. The last test saves the file, opens it again and
checks which trees came back.
"""

import os
import shutil
import sys
import tempfile
import unittest

import bpy
import numpy as np
import xarray as xr

from blendernc.node_utils import UI_NODE_TREE, create_blenderncnodetree

NX, NY, NZ = 12, 8, 4
VOLUME_VARIABLE = "noise"
TEXTURE_VARIABLE = "surface"
DATACUBE = "xarray datacube"

UNUSED_TREE = "BNC_SAVE_unused"
GRID_TREE = "BNC_SAVE_grid"
TEXTURE_TREE = "BNC_SAVE_texture"
VOLUME_TREE = "BNC_SAVE_volume"
UNTICKED_TREE = "BNC_SAVE_unticked"


def make_dataset(path):
    """Write a 3-D and a 2-D noise variable on X, Y and Z."""
    rng = np.random.default_rng(0)
    xr.Dataset(
        {
            VOLUME_VARIABLE: (("Z", "Y", "X"), rng.standard_normal((NZ, NY, NX))),
            TEXTURE_VARIABLE: (("Y", "X"), rng.standard_normal((NY, NX))),
        },
        coords={
            "X": np.linspace(0.0, 360.0, NX, endpoint=False),
            "Y": np.linspace(-80.0, 80.0, NY),
            "Z": np.linspace(0.0, 300.0, NZ),
        },
    ).to_netcdf(path)


class TestTreeSavedOnceUsed(unittest.TestCase):
    """Fake user given by grid, texture and volume nodes, and kept on save."""

    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp(prefix="blendernc_save_")
        cls.path = os.path.join(cls.tmpdir, "cube.nc")
        make_dataset(cls.path)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    # -- trees --------------------------------------------------------------

    def import_tree(self, name):
        """A tree with an Import node linked to a Variable node."""
        tree = create_blenderncnodetree(name)
        import_node = tree.nodes.new("BlenderNCNodeImport")
        variable = tree.nodes.new("BlenderNCNodeVariable")
        import_node.datacube_file = self.path
        tree.links.new(import_node.outputs[DATACUBE], variable.inputs[DATACUBE])
        return tree, import_node, variable

    def grid_tree(self, name):
        """An import tree with X and Y linked to a grid node, baked."""
        tree, import_node, variable = self.import_tree(name)
        coords = tree.nodes.new("BlenderNCNodeCoords")
        grid = tree.nodes.new("BlenderNCNodeGrid")
        tree.links.new(import_node.outputs[DATACUBE], coords.inputs[DATACUBE])
        tree.links.new(coords.outputs["X"], grid.inputs["X"])
        tree.links.new(coords.outputs["Y"], grid.inputs["Y"])
        grid.grid_obj_name = f"Grid_{name}"
        self.bake_grid(tree, grid)
        return tree, variable, grid

    def bake_grid(self, tree, grid):
        """Run the grid bake operator on ``grid``."""
        bpy.ops.blendernc.create_grid_from_coords(
            node_name=grid.name, node_tree=tree.name
        )

    # -- tests --------------------------------------------------------------

    def test_1_tree_that_made_nothing_has_no_fake_user(self):
        tree, _, _ = self.import_tree(UNUSED_TREE)
        self.assertEqual(tree.users, 0)
        self.assertFalse(tree.use_fake_user)
        self.assertFalse(tree.fake_user_given)

    def test_2_grid_bake_gives_fake_user(self):
        tree, _, _ = self.grid_tree(GRID_TREE)
        self.assertTrue(tree.use_fake_user)
        self.assertTrue(tree.fake_user_given)

    def test_3_texture_write_gives_fake_user(self):
        tree, variable, grid = self.grid_tree(TEXTURE_TREE)
        tree.use_fake_user = tree.fake_user_given = False  # as before the bake
        texture = tree.nodes.new("BlenderNCNodeTexture")
        tree.links.new(grid.outputs["Object"], texture.inputs["Object"])
        tree.links.new(variable.outputs[TEXTURE_VARIABLE], texture.inputs["Variable"])
        self.assertEqual(texture.written, TEXTURE_VARIABLE, texture.message)
        self.assertTrue(tree.use_fake_user)

    def test_4_volume_bake_gives_fake_user(self):
        tree, _, variable = self.import_tree(VOLUME_TREE)
        volume = tree.nodes.new("BlenderNCNodeVolume")
        volume.volume_obj_name = "Volume_save"
        volume.vdb_dir = os.path.join(self.tmpdir, "vdb")
        tree.links.new(variable.outputs[VOLUME_VARIABLE], volume.inputs["Variable"])
        self.assertFalse(tree.use_fake_user)
        bpy.ops.blendernc.create_volume(node_name=volume.name, node_tree=tree.name)
        self.assertTrue(tree.use_fake_user)

    def test_5_panel_tree_gets_fake_user_once_it_bakes(self):
        props = bpy.context.scene.BlenderNC_UI_Properties
        props.datacube_file = self.path
        tree = bpy.data.node_groups[UI_NODE_TREE]
        self.assertFalse(tree.use_fake_user)
        props.X, props.Y = "X", "Y"
        props.variable = TEXTURE_VARIABLE
        self.assertTrue(tree.use_fake_user)

    def test_6_removed_fake_user_stays_removed(self):
        tree, _, grid = self.grid_tree(UNTICKED_TREE)
        tree.use_fake_user = False  # the user unticks it
        self.bake_grid(tree, grid)
        self.assertFalse(tree.use_fake_user)

    def test_9_saved_file_keeps_trees_that_made_something(self):
        """Runs last: opening the saved file replaces the session's data."""
        path = os.path.join(self.tmpdir, "trees.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        trees = bpy.data.node_groups
        for name in (GRID_TREE, TEXTURE_TREE, VOLUME_TREE, UI_NODE_TREE):
            self.assertIn(name, trees)
            self.assertTrue(trees[name].fake_user_given)
        for name in (UNUSED_TREE, UNTICKED_TREE):
            self.assertNotIn(name, trees)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestTreeSavedOnceUsed)
test = unittest.TextTestRunner(verbosity=2).run(suite)

ret = not test.wasSuccessful()
sys.exit(ret)
