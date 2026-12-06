"""Unit tests for the translation helpers and catalogs, without Blender.

:mod:`blendernc.core.i18n` (messages logged in English, shown translated)
and :mod:`blendernc.core.po` (catalog files) need no Blender, and the
catalogs in ``blendernc/locale`` are checked here: a translation that drops
or renames a ``{field}`` would fail to format at runtime. Run with
``python -m pytest tests/unit``.
"""

import glob
import os
import string

import pytest

from blendernc.core import i18n
from blendernc.core.i18n import UserError, UserMessage, local_text, user_message
from blendernc.core.po import PoEntry, format_po, parse_po, read_translations

LOCALE_DIR = os.path.join(
    os.path.dirname(__file__), os.pardir, os.pardir, "blendernc", "locale"
)
CATALOGS = sorted(glob.glob(os.path.join(LOCALE_DIR, "*.po")))


@pytest.fixture
def spanish():
    """Translate a few templates, as Blender would with the catalogs loaded."""
    table = {
        "{name} is not a mesh.": "{name} no es una malla.",
        "Link a baked Datacube Grid.": "Vincula una cuadrícula.",
        "{node}: {reason}": "{node} → {reason}",
        "{count} steps of {step:.3g}.": "{count} pasos de {step:.3g}.",
        "Broken {name}.": "Roto {nombre}.",
    }
    i18n.set_translator(lambda text: table.get(text, text))
    yield
    i18n.set_translator(None)


# --------------------------------------------------------------------------
# Messages
# --------------------------------------------------------------------------


def test_user_message_is_its_english_text():
    message = UserMessage("{name} is not a mesh.", "Link a grid.", name="Cube")
    assert message == "Cube is not a mesh.\nLink a grid."
    assert isinstance(message, str)
    assert message.local() == message  # no translator installed


def test_user_message_local(spanish):
    message = UserMessage(
        "{name} is not a mesh.", "Link a baked Datacube Grid.", name="Cube"
    )
    assert str(message) == "Cube is not a mesh.\nLink a baked Datacube Grid."
    assert message.local() == "Cube no es una malla.\nVincula una cuadrícula."
    assert local_text(message) == message.local()


def test_format_specs_survive_translation(spanish):
    message = UserMessage("{count} steps of {step:.3g}.", count=3, step=0.12345)
    assert message == "3 steps of 0.123."
    assert message.local() == "3 pasos de 0.123."


def test_nested_messages_are_translated(spanish):
    reason = UserMessage("{name} is not a mesh.", name="Cube")
    message = UserMessage("{node}: {reason}", node="Texture", reason=reason)
    assert message == "Texture: Cube is not a mesh."
    assert message.local() == "Texture → Cube no es una malla."


def test_bad_translation_falls_back_to_english(spanish):
    message = UserMessage("Broken {name}.", name="grid")
    assert message.local() == "Broken grid."


def test_user_error(spanish):
    with pytest.raises(ValueError, match="Cube is not a mesh") as caught:
        raise UserError("{name} is not a mesh.", name="Cube")
    assert user_message(caught.value).local() == "Cube no es una malla."


def test_plain_text_is_left_alone(spanish):
    assert local_text("No such file") == "No such file"
    assert user_message(OSError("disk full")) == "disk full"


# --------------------------------------------------------------------------
# Catalog files
# --------------------------------------------------------------------------


SAMPLE = r"""# A translator comment
msgid ""
msgstr ""
"Language: es\n"
"Content-Type: text/plain; charset=UTF-8\n"

#: blendernc/nodes.py
msgid "Datacube Import"
msgstr "Importar cubo de datos"

#: bpy.types.Import_OT_CreateGrid
msgctxt "Operator"
msgid "Bake Grid"
msgstr "Capturar cuadrícula"

#, python-brace-format
msgid ""
"Unsaved: \"temporary\"\n"
"Save the file."
msgstr ""
"Sin guardar: \"temporal\"\n"
"Guarda el archivo."

#, fuzzy
msgid "Index"
msgstr "Identificador"

msgid "Untranslated"
msgstr ""

#~ msgid "Gone"
#~ msgstr "Ido"
"""


def test_parse_po():
    entries = parse_po(SAMPLE)
    header, label, button, unsaved, fuzzy, empty, gone = entries
    assert header.msgid == "" and "Language: es\n" in header.msgstr
    assert header.comments == ["A translator comment"]
    assert label.key == (None, "Datacube Import")
    assert label.references == ["blendernc/nodes.py"]
    assert button.key == ("Operator", "Bake Grid")
    assert unsaved.msgid == 'Unsaved: "temporary"\nSave the file.'
    assert unsaved.msgstr == 'Sin guardar: "temporal"\nGuarda el archivo.'
    assert unsaved.flags == {"python-brace-format"}
    assert "fuzzy" in fuzzy.flags
    assert empty.msgstr == ""
    assert gone.obsolete and gone.msgid == "Gone"


def test_format_po_round_trip():
    entries = parse_po(SAMPLE)
    assert parse_po(format_po(entries)) == entries
    entry = PoEntry(msgid='back\\slash\ttab "quoted"', msgstr="x")
    assert parse_po(format_po([entry])) == [entry]


def test_read_translations_keeps_finished_entries(tmp_path):
    path = tmp_path / "es.po"
    path.write_text(SAMPLE, encoding="utf-8")
    assert read_translations(path) == {
        (None, "Datacube Import"): "Importar cubo de datos",
        ("Operator", "Bake Grid"): "Capturar cuadrícula",
        (None, 'Unsaved: "temporary"\nSave the file.'): (
            'Sin guardar: "temporal"\nGuarda el archivo.'
        ),
    }


def test_malformed_catalog_is_refused():
    with pytest.raises(ValueError):
        parse_po('msgid "a"\nmsgstr unquoted\n')


# --------------------------------------------------------------------------
# The catalogs shipped
# --------------------------------------------------------------------------


def _fields(text):
    """The ``{field}`` placeholders of a template, with conversion and spec."""
    return sorted(
        (name, conversion or "", spec or "")
        for _, name, spec, conversion in string.Formatter().parse(text)
        if name is not None
    )


def _entries(path):
    with open(path, encoding="utf-8") as file:
        return [entry for entry in parse_po(file.read()) if entry.msgid]


def test_catalogs_exist():
    assert CATALOGS, "no translation catalog in blendernc/locale"


@pytest.mark.parametrize("path", CATALOGS, ids=os.path.basename)
def test_translations_keep_placeholders(path):
    for entry in _entries(path):
        if entry.msgstr:
            assert _fields(entry.msgstr) == _fields(entry.msgid), entry.msgid
            assert entry.msgstr.count("\n") == entry.msgid.count("\n"), entry.msgid


@pytest.mark.parametrize("path", CATALOGS, ids=os.path.basename)
def test_catalog_matches_template(path):
    template = {e.key for e in _entries(os.path.join(LOCALE_DIR, "blendernc.pot"))}
    assert {entry.key for entry in _entries(path)} == template


@pytest.mark.parametrize("path", CATALOGS, ids=os.path.basename)
def test_catalog_header_names_its_locale(path):
    with open(path, encoding="utf-8") as file:
        header = parse_po(file.read())[0]
    locale = os.path.splitext(os.path.basename(path))[0]
    assert f"Language: {locale}\n" in header.msgstr
