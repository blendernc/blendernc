"""BlenderNC in another language.

The catalogs load under Blender's locale codes and translate labels,
operator buttons and messages; a message is logged in English and shown
translated; dataset names in the drop-downs are never translated; and the
3D view panel still finds its nodes when Blender translates new node names
("Translate New Data"). The translation template must hold every string of
the code (``update_translations.py --check``).

The language is switched with preference saving off and restored after
each test, so the user's preferences are left alone.
"""

import contextlib
import os
import shutil
import sys
import tempfile
import unittest

import bpy
import numpy as np
import xarray as xr

from blendernc import i18n
from blendernc.core.i18n import UserMessage
from blendernc.messages import report_error
from blendernc.node_utils import (
    UI_COORDS_NODE,
    UI_GRID_NODE,
    UI_IMPORT_NODE,
    UI_NODE_TREE,
    UI_STEP_NODE,
    UI_TEXTURE_NODE,
    UI_VARIABLE_NODE,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)  # update_translations.py

LOCALES = {"es", "fr_FR", "de_DE", "pt_BR", "ja_JP", "zh_HANS"}
NX, NY = 6, 4
# Names Blender's own Spanish catalog translates ("Tiempo", "Profundidad").
VARIABLE, EXTRA_COORD = "Time", "Depth"


@contextlib.contextmanager
def language(locale, new_data=False):
    """Run the block with Blender's interface in ``locale``."""
    view = bpy.context.preferences.view
    flags = (
        "use_translate_interface",
        "use_translate_tooltips",
        "use_translate_reports",
        "use_translate_new_dataname",
    )
    saved_language = view.language
    saved = {flag: getattr(view, flag) for flag in flags}
    view.language = locale
    for flag in flags[:3]:
        setattr(view, flag, True)
    view.use_translate_new_dataname = new_data
    try:
        yield
    finally:
        view.language = saved_language
        for flag, value in saved.items():
            setattr(view, flag, value)


class RecordingOperator:
    """Stands in for an operator: keeps what it is asked to report."""

    def __init__(self):
        self.reports = []

    def report(self, levels, message):
        self.reports.append((levels, message))


class TestTranslations(unittest.TestCase):
    """Catalogs, messages, data names and the panel in Spanish."""

    @classmethod
    def setUpClass(cls):
        prefs = bpy.context.preferences
        cls.saving = prefs.use_preferences_save
        prefs.use_preferences_save = False
        cls.tmpdir = tempfile.mkdtemp(prefix="blendernc_i18n_")
        cls.path = f"{cls.tmpdir}/xy.nc"
        rng = np.random.default_rng(2)
        xr.Dataset(
            {VARIABLE: (("Y", "X"), rng.standard_normal((NY, NX)))},
            coords={
                "X": np.arange(float(NX)),
                "Y": np.arange(float(NY)),
                EXTRA_COORD: np.arange(3.0),
            },
        ).to_netcdf(cls.path)

    @classmethod
    def tearDownClass(cls):
        bpy.context.preferences.use_preferences_save = cls.saving
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def test_catalogs_use_blender_locales(self):
        """Every catalog is named after a locale Blender knows."""
        catalogs = i18n.load_catalogs()
        self.assertEqual(set(catalogs), LOCALES)
        for locale in catalogs:
            self.assertIn(locale, bpy.app.translations.locales)

    def test_labels_and_buttons_are_translated(self):
        """A node label, an operator button and a BlenderNC-context word."""
        iface = bpy.app.translations.pgettext_iface
        with language("es"):
            self.assertEqual(iface("Datacube Import"), "Importar cubo de datos")
            self.assertEqual(iface("Bake Grid", "Operator"), "Capturar cuadrícula")
            # Blender's own catalog says "Identificador" in the default context.
            self.assertEqual(iface("Index", i18n.BNC_CONTEXT), "Índice")
        self.assertEqual(iface("Datacube Import"), "Datacube Import")

    def test_draw_label_is_translated(self):
        """Blender does not translate draw_label(): the node does."""
        tree = bpy.data.node_groups.new("i18n labels", "BlenderNCNodeTree")
        try:
            node = tree.nodes.new("BlenderNCNodeVariable")
            with language("es"):
                self.assertEqual(node.draw_label(), "Variable del cubo de datos")
        finally:
            bpy.data.node_groups.remove(tree)

    def test_message_is_logged_in_english_and_shown_translated(self):
        """report_error logs the English text and reports the translation."""
        message = UserMessage(
            "{name} is not a mesh.", "Link a baked Datacube Grid.", name="Cube"
        )
        operator = RecordingOperator()
        with language("es"):
            with self.assertLogs("blendernc.messages", level="WARNING") as logs:
                report_error(operator, message, "WARNING")
        self.assertEqual(
            str(message), "Cube is not a mesh.\nLink a baked Datacube Grid."
        )
        self.assertIn("Cube is not a mesh.", logs.output[0])
        self.assertEqual(
            operator.reports,
            [
                (
                    {"WARNING"},
                    "Cube no es una malla.\n"
                    "Vincula una Cuadrícula del cubo de datos capturada.",
                )
            ],
        )

    def test_panel_in_spanish_with_new_data_translated(self):
        """The panel's nodes keep their names; dataset names stay as they are."""
        self.assertNotIn(UI_NODE_TREE, bpy.data.node_groups)
        props = bpy.context.scene.BlenderNC_UI_Properties
        with language("es", new_data=True):
            scratch = bpy.data.node_groups.new("i18n names", "BlenderNCNodeTree")
            # What the panel must not rely on: new nodes get translated names.
            node = scratch.nodes.new("BlenderNCNodeImport")
            self.assertEqual(node.name, "Importar cubo de datos")
            bpy.data.node_groups.remove(scratch)

            props.datacube_file = self.path
            tree = bpy.data.node_groups[UI_NODE_TREE]
            names = (
                UI_IMPORT_NODE,
                UI_STEP_NODE,
                UI_COORDS_NODE,
                UI_VARIABLE_NODE,
                UI_GRID_NODE,
                UI_TEXTURE_NODE,
            )
            for name in names:
                self.assertIn(name, tree.nodes)

            item_name = bpy.types.UILayout.enum_item_name
            self.assertEqual(item_name(props, "variable", VARIABLE), VARIABLE)
            self.assertEqual(item_name(props, "X", EXTRA_COORD), EXTRA_COORD)

            props.X, props.Y = "X", "Y"
            props.variable = VARIABLE
            obj = bpy.data.objects["Grid"]
            self.assertEqual(len(obj.data.vertices), NX * NY)
            self.assertIn(VARIABLE, obj.data.attributes)

    def test_template_is_up_to_date(self):
        """blendernc.pot holds exactly the strings of the code."""
        import update_translations

        self.assertEqual(update_translations.main(["--check"]), 0)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestTranslations)
test = unittest.TextTestRunner(verbosity=2).run(suite)

ret = not test.wasSuccessful()
sys.exit(ret)
