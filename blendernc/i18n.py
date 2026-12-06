"""BlenderNC's translations, as Blender sees them.

The catalogs are the gettext files in ``blendernc/locale``, one per Blender
locale code (``es.po``, ``fr_FR.po`` ...). :func:`register` hands them to
``bpy.app.translations``; Blender then translates class labels, property
names and tooltips, enum items and constant ``text=`` arguments by itself.
Text composed at runtime goes through :func:`iface_` (UI text), or through
:class:`~blendernc.core.i18n.UserMessage` (messages, which are logged in
English and shown translated).

Blender's own catalog is looked up before an add-on's in the default
context, so a word Blender already translates (e.g. "Index") keeps
Blender's translation there. Strings whose meaning differs from Blender's
use :data:`BNC_CONTEXT`. Enums listing dataset names (variables,
coordinates) use :data:`DATA_CONTEXT`, which only holds the names of those
enums, so a variable called "Time" is never shown translated; their fixed
items are translated by the enum callbacks.

Run ``update_translations.py`` after changing user-facing text; see the
"Translating BlenderNC" section of the contributor guide.
"""

import glob
import logging
import os

import bpy
from bpy.app.translations import pgettext_iface as iface_  # noqa: F401
from bpy.app.translations import pgettext_rpt as rpt_
from bpy.app.translations import pgettext_tip as tip_  # noqa: F401

from .core.i18n import (  # noqa: F401
    N_,
    UserError,
    UserMessage,
    local_text,
    set_translator,
    user_message,
)
from .core.po import read_translations

logger = logging.getLogger(__name__)

# Context of the strings whose translation must differ from Blender's.
BNC_CONTEXT = "BlenderNC"
# Context of the enums listing dataset names: it holds the enums' own names
# only, so Blender's catalog never translates a variable or coordinate.
DATA_CONTEXT = "BlenderNC_Data"
# Blender's name for the default context; ``.po`` files leave it out.
DEFAULT_CONTEXT = "*"

LOCALE_DIR = os.path.join(os.path.dirname(__file__), "locale")


def load_catalogs(locale_dir=LOCALE_DIR):
    """Read every ``<locale>.po`` of ``locale_dir`` for Blender.

    Returns
    -------
    dict
        ``{locale: {(context, msgid): translation}}``, the form
        ``bpy.app.translations.register`` takes. A catalog that cannot be
        read is logged and left out.
    """
    catalogs = {}
    for path in sorted(glob.glob(os.path.join(locale_dir, "*.po"))):
        locale = os.path.splitext(os.path.basename(path))[0]
        try:
            entries = read_translations(path)
        except (OSError, ValueError) as exc:
            logger.warning(f"Skipping translation catalog {path}: {exc}")
            continue
        catalogs[locale] = {
            (msgctxt or DEFAULT_CONTEXT, msgid): msgstr
            for (msgctxt, msgid), msgstr in entries.items()
        }
    return catalogs


def register():
    """Give Blender the catalogs and translate messages from now on."""
    bpy.app.translations.unregister(__name__)  # a no-op unless reloading
    bpy.app.translations.register(__name__, load_catalogs())
    set_translator(rpt_)


def unregister():
    """Remove the catalogs; messages go back to English."""
    set_translator(None)
    bpy.app.translations.unregister(__name__)
