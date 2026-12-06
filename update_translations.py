"""Keep BlenderNC's translation catalogs in step with the code.

Run it in Blender from the repository root, with BlenderNC enabled::

    PYTHONPATH=. blender --addons blendernc -b --python update_translations.py
    PYTHONPATH=. blender ... --python update_translations.py -- --check
    PYTHONPATH=. blender ... --python update_translations.py -- --add it_IT

It collects every user-facing string of BlenderNC, each in the translation
context Blender looks it up in:

* from the registered classes: labels and explicit ``bl_description``
  texts, and the names, descriptions and static enum items of their
  properties (names in the property's ``translation_context``, descriptions
  in the default one, as Blender's own extractor does). Class docstrings are
  developer text and are left out, and so are properties declared without
  a ``name`` argument: they hold the nodes' internal state and are never
  drawn (a drawn property without a label passes ``name=""``);
* from the source: the first argument of ``iface_``, ``tip_``, ``rpt_`` and
  ``N_``, every line of ``UserMessage`` and ``UserError``, constant
  ``text=``/``heading=`` arguments of layout calls (an operator button in
  the operator's context) and socket names given to ``inputs.new`` and
  ``outputs.new``.

It then writes ``blendernc/locale/blendernc.pot`` and merges it into every
``<locale>.po``: translations are kept, new strings are added empty and
strings gone from the code are dropped. For each catalog it prints how much
is translated, and the strings Blender's own catalog already translates:
in the default context Blender's translation is used, not ours, so a string
whose meaning differs from Blender's needs ``BNC_CONTEXT``.

``--check`` writes nothing and fails when the template is out of date.
``--add LOCALE [LOCALE ...]`` starts catalogs for Blender locale codes.
"""

import argparse
import ast
import os
import string
import sys
import tomllib

import bpy

from blendernc import blendernc as bnc
from blendernc import i18n
from blendernc.core.po import PoEntry, format_po, parse_po

ROOT = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.join(ROOT, "blendernc")
LOCALE_DIR = i18n.LOCALE_DIR
TEMPLATE = os.path.join(LOCALE_DIR, "blendernc.pot")

DEFAULT = i18n.DEFAULT_CONTEXT
# Names, not words: shown as they are in every language.
UNTRANSLATED = {"BlenderNC", "X", "Y", "Z", "X:", "Y:", "Z:"}
# Context constants the source may pass, by name.
CONTEXT_NAMES = {
    "BNC_CONTEXT": i18n.BNC_CONTEXT,
    "DATA_CONTEXT": i18n.DATA_CONTEXT,
    "DEFAULT_CONTEXT": DEFAULT,
}
# Functions whose first argument is a msgid, and the position of the context.
MSGID_FUNCTIONS = {"iface_", "tip_", "rpt_", "N_"}
# Functions whose every positional string is a msgid (one line each).
MESSAGE_CLASSES = {"UserMessage", "UserError"}
# Keyword arguments of layout calls that Blender translates.
TEXT_KEYWORDS = {"text": "text_ctxt", "heading": "heading_ctxt"}


class Catalog:
    """The collected strings, in the order they are first met."""

    def __init__(self):
        self.entries = {}

    def add(self, context, msgid, reference):
        """Record ``msgid`` in ``context``, seen at ``reference``."""
        if not isinstance(msgid, str) or not msgid.strip() or msgid in UNTRANSLATED:
            return
        msgctxt = None if context in (None, "", DEFAULT) else context
        entry = self.entries.get((msgctxt, msgid))
        if entry is None:
            entry = PoEntry(msgid=msgid, msgctxt=msgctxt, flags=_flags(msgid))
            self.entries[entry.key] = entry
        if reference not in entry.references:
            entry.references.append(reference)


def _flags(msgid):
    """``python-brace-format`` for templates with ``{field}`` placeholders."""
    try:
        fields = [name for _, name, _, _ in string.Formatter().parse(msgid) if name]
    except ValueError:
        return set()
    return {"python-brace-format"} if fields else set()


# --------------------------------------------------------------------------
# Registered classes
# --------------------------------------------------------------------------


def _own_classes(cls):
    """``cls`` and its BlenderNC bases, without Blender's own classes."""
    return [k for k in cls.__mro__ if "blendernc" in getattr(k, "__module__", "")]


def _class_attribute(cls, name):
    """A ``bl_*`` text set by BlenderNC on ``cls`` or a base, or ``None``."""
    for klass in _own_classes(cls):
        value = klass.__dict__.get(name)
        if isinstance(value, str):
            return value
    return None


def _properties(cls):
    """``{name: deferred property}`` declared by ``cls`` and its bases."""
    found = {}
    for klass in reversed(_own_classes(cls)):
        for name, value in klass.__dict__.get("__annotations__", {}).items():
            if hasattr(value, "keywords"):
                found[name] = value
    return found


def _add_property(catalog, prefix, name, prop):
    """Collect the name, description and static enum items of a property."""
    keywords = prop.keywords
    if "name" not in keywords:
        return  # internal state, never drawn
    context = keywords.get("translation_context", DEFAULT)
    reference = f"{prefix}.{name}"
    catalog.add(context, keywords.get("name"), reference)
    catalog.add(DEFAULT, keywords.get("description"), reference)
    items = keywords.get("items")
    if isinstance(items, (list, tuple)):
        for item in items:
            catalog.add(context, item[1], f"{reference}:{item[0]}")
            catalog.add(DEFAULT, item[2] if len(item) > 2 else "", reference)


def collect_classes(catalog, classes):
    """Collect the strings of the registered classes (see the module)."""
    for cls in classes:
        prefix = f"bpy.types.{cls.__name__}"
        context = cls.bl_rna.translation_context
        catalog.add(context, _class_attribute(cls, "bl_label"), prefix)
        catalog.add(DEFAULT, _class_attribute(cls, "bl_description"), prefix)
        for name, prop in _properties(cls).items():
            _add_property(catalog, prefix, name, prop)


# --------------------------------------------------------------------------
# Source
# --------------------------------------------------------------------------


def _constant(node):
    """The string of a constant node, or ``None``."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _context(node):
    """The context a node names: a string or one of ``CONTEXT_NAMES``."""
    if node is None:
        return DEFAULT
    if isinstance(node, (ast.Name, ast.Attribute)):
        name = node.id if isinstance(node, ast.Name) else node.attr
        return CONTEXT_NAMES.get(name, DEFAULT)
    return _constant(node) or DEFAULT


def _operator_context(call):
    """The translation context of the operator a ``layout.operator`` names."""
    idname = _constant(call.args[0]) if call.args else None
    if not idname or "." not in idname:
        return bpy.app.translations.contexts.operator_default
    module, name = idname.split(".", 1)
    try:
        operator = getattr(getattr(bpy.ops, module), name)
        return operator.get_rna_type().translation_context
    except (AttributeError, KeyError):
        return bpy.app.translations.contexts.operator_default


def _function_name(call):
    """``foo`` for ``foo(...)`` and ``obj.foo(...)``."""
    func = call.func
    return func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")


def _keywords(call):
    """The keyword arguments of a call, by name."""
    return {kw.arg: kw.value for kw in call.keywords if kw.arg}


def _text_context(call, keywords, context_keyword):
    """The context Blender translates a layout call's text in.

    An explicit ``text_ctxt``/``heading_ctxt`` wins; an operator button
    takes the operator's context; anything else the default one.
    """
    if context_keyword in keywords:
        return _context(keywords[context_keyword])
    if _function_name(call) == "operator":
        return _operator_context(call)
    return DEFAULT


def _layout_texts(call, keywords):
    """``(context, msgid)`` of the ``text=``/``heading=`` of a layout call."""
    translate = keywords.get("translate")
    if isinstance(translate, ast.Constant) and translate.value is False:
        return
    for keyword, context_keyword in TEXT_KEYWORDS.items():
        msgid = _constant(keywords.get(keyword))
        if msgid is not None:
            yield _text_context(call, keywords, context_keyword), msgid


def _socket_name(call):
    """The name given to ``node.inputs.new``/``node.outputs.new``, or ``None``."""
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr == "new"):
        return None
    owner = func.value
    if getattr(owner, "attr", None) in ("inputs", "outputs") and len(call.args) > 1:
        return _constant(call.args[1])
    return None


def _call_messages(call):
    """Every ``(context, msgid)`` one call of the source holds."""
    name, keywords = _function_name(call), _keywords(call)
    if name in MSGID_FUNCTIONS and call.args:
        context = call.args[1] if len(call.args) > 1 else keywords.get("msgctxt")
        yield _context(context), _constant(call.args[0])
    elif name in MESSAGE_CLASSES:
        for arg in call.args:
            yield DEFAULT, _constant(arg)
    yield from _layout_texts(call, keywords)
    socket = _socket_name(call)
    if socket:
        yield DEFAULT, socket


def collect_source(catalog, package=PACKAGE):
    """Collect the strings of the source files (see the module)."""
    for folder, _, files in sorted(os.walk(package)):
        for filename in sorted(f for f in files if f.endswith(".py")):
            path = os.path.join(folder, filename)
            with open(path, encoding="utf-8") as file:
                tree = ast.parse(file.read(), path)
            relative = os.path.relpath(path, ROOT)
            calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
            for call in sorted(calls, key=lambda n: (n.lineno, n.col_offset)):
                for context, msgid in _call_messages(call):
                    catalog.add(context, msgid, relative)


# --------------------------------------------------------------------------
# Catalogs
# --------------------------------------------------------------------------


def _version():
    """BlenderNC's version, from the extension manifest."""
    with open(os.path.join(ROOT, "blender_manifest.toml"), "rb") as file:
        return tomllib.load(file)["version"]


def header(locale=None, comments=()):
    """The header entry of the template, or of the catalog of ``locale``."""
    fields = [
        f"Project-Id-Version: BlenderNC {_version()}",
        f"Language: {locale}" if locale else "Language: ",
        "MIME-Version: 1.0",
        "Content-Type: text/plain; charset=UTF-8",
        "Content-Transfer-Encoding: 8bit",
    ]
    return PoEntry(
        msgid="",
        msgstr="".join(f"{line}\n" for line in fields),
        comments=list(comments),
    )


def build_template():
    """The entries of the template: the header, then every string found."""
    catalog = Catalog()
    collect_classes(catalog, bnc.classes)
    collect_source(catalog)
    return [header()] + list(catalog.entries.values())


def merge(template, entries, locale):
    """The catalog of ``locale``: ``template`` with the translations kept."""
    previous = {e.key: e for e in entries if e.msgid and not e.obsolete}
    old_header = next((e for e in entries if not e.msgid and not e.obsolete), None)
    merged = [header(locale, old_header.comments if old_header else ())]
    for entry in template[1:]:
        old = previous.get(entry.key)
        merged.append(
            PoEntry(
                msgid=entry.msgid,
                msgctxt=entry.msgctxt,
                msgstr=old.msgstr if old else "",
                flags=entry.flags | (old.flags & {"fuzzy"} if old else set()),
                comments=old.comments if old else [],
                references=entry.references,
            )
        )
    return merged


def catalog_paths():
    """``{locale: path}`` of every catalog."""
    return {
        os.path.splitext(name)[0]: os.path.join(LOCALE_DIR, name)
        for name in sorted(os.listdir(LOCALE_DIR))
        if name.endswith(".po")
    }


def read_entries(path):
    """The entries of a catalog file."""
    with open(path, encoding="utf-8") as file:
        return parse_po(file.read())


def write_entries(path, entries):
    """Write ``entries`` to ``path`` when its text changes; True if it did."""
    text = format_po(entries)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as file:
            if file.read() == text:
                return False
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)
    return True


# --------------------------------------------------------------------------
# Reports
# --------------------------------------------------------------------------


def _unregister_ours():
    """Remove every registered copy of BlenderNC's catalogs.

    A development setup can load the add-on twice (as an extension and from
    ``PYTHONPATH``), each copy under its own module name.
    """
    for name, module in list(sys.modules.items()):
        if getattr(module, "load_catalogs", None) and name.endswith("i18n"):
            bpy.app.translations.unregister(name)


def shadowed(template, locales):
    """``{locale: [(entry, Blender's translation)]}`` Blender translates itself.

    Our catalogs are unregistered first and the language is switched to each
    locale in turn; preferences are not saved and the language is restored.
    """
    _unregister_ours()
    prefs = bpy.context.preferences
    saving, language = prefs.use_preferences_save, prefs.view.language
    prefs.use_preferences_save = False
    found = {}
    try:
        for locale in locales:
            prefs.view.language = locale
            found[locale] = [
                (entry, text)
                for entry in template[1:]
                if (text := bpy.app.translations.pgettext(entry.msgid, entry.msgctxt))
                != entry.msgid
            ]
    finally:
        prefs.view.language = language
        prefs.use_preferences_save = saving
        i18n.register()
    return found


def report(catalogs, template):
    """Print how much of each catalog is translated, and the shadowed strings."""
    total = len(template) - 1
    for locale, entries in catalogs.items():
        done = sum(1 for e in entries[1:] if e.msgstr and "fuzzy" not in e.flags)
        print(f"{locale}: {done}/{total} translated")
    for locale, pairs in shadowed(template, list(catalogs)).items():
        if not pairs:
            continue
        print(f"\n{locale}: Blender's own translation is used for:")
        ours = {e.key: e.msgstr for e in catalogs[locale]}
        for entry, text in pairs:
            context = f"[{entry.msgctxt}] " if entry.msgctxt else ""
            mine = ours.get(entry.key)
            print(f"  {context}{entry.msgid!r} -> {text!r} (ours: {mine!r})")


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def _arguments(argv):
    parser = argparse.ArgumentParser(prog="update_translations.py")
    parser.add_argument(
        "--check", action="store_true", help="fail if the template is out of date"
    )
    parser.add_argument(
        "--add", metavar="LOCALE", nargs="+", default=[], help="start catalogs"
    )
    parser.add_argument(
        "--quiet", action="store_true", help="skip the per-catalog report"
    )
    return parser.parse_args(argv)


def check_template(template):
    """0 when the template on disk holds the strings of the code, 1 otherwise.

    Only the strings and their contexts are compared, not where they are.
    """
    current = set()
    if os.path.exists(TEMPLATE):
        current = {entry.key for entry in read_entries(TEMPLATE) if entry.msgid}
    wanted = {entry.key for entry in template if entry.msgid}
    if current == wanted:
        print("Translation template is up to date.")
        return 0
    for label, keys in (("New", wanted - current), ("Gone", current - wanted)):
        for msgctxt, msgid in sorted(keys, key=lambda key: (key[0] or "", key[1])):
            print(f"{label}: {f'[{msgctxt}] ' if msgctxt else ''}{msgid!r}")
    print("Translation template is out of date: run update_translations.py.")
    return 1


def add_catalog(locale, template):
    """Start an empty catalog for ``locale``; 1 if it is not a Blender locale."""
    if locale not in bpy.app.translations.locales:
        print(
            f"{locale!r} is not a Blender locale: {list(bpy.app.translations.locales)}"
        )
        return 1
    path = os.path.join(LOCALE_DIR, f"{locale}.po")
    if os.path.exists(path):
        print(f"{path} exists already.")
        return 1
    write_entries(path, merge(template, [], locale))
    print(f"Created {path}")
    return 0


def update_catalogs(template):
    """Merge ``template`` into every catalog; returns ``{locale: entries}``."""
    catalogs = {}
    for locale, path in catalog_paths().items():
        catalogs[locale] = merge(template, read_entries(path), locale)
        if write_entries(path, catalogs[locale]):
            print(f"Updated {path}")
    return catalogs


def main(argv=()):
    """Run the tool; returns the exit status."""
    args = _arguments(argv)
    template = build_template()
    if args.check:
        return check_template(template)
    os.makedirs(LOCALE_DIR, exist_ok=True)
    if write_entries(TEMPLATE, template):
        print(f"Updated {TEMPLATE}")
    if any(add_catalog(locale, template) for locale in args.add):
        return 1
    catalogs = update_catalogs(template)
    if not args.quiet:
        report(catalogs, template)
    return 0


if __name__ == "__main__":
    status = main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    sys.exit(status)
