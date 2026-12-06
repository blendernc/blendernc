"""Read and write gettext ``.po`` catalogs, without Blender.

Only what BlenderNC's catalogs use is supported: ``msgctxt``, ``msgid`` and
``msgstr`` (no plurals), comments, flags and obsolete (``#~``) entries.
:func:`read_translations` loads a catalog for Blender; ``update_translations.py``
uses :func:`parse_po` and :func:`format_po` to keep the catalogs in step with
the code.
"""

from dataclasses import dataclass, field

_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
_UNESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t"}
_KEYWORDS = ("msgctxt", "msgid", "msgstr")


@dataclass
class PoEntry:
    """One message of a catalog."""

    msgid: str
    msgstr: str = ""
    msgctxt: str = None
    flags: set = field(default_factory=set)
    comments: list = field(default_factory=list)
    extracted: list = field(default_factory=list)
    references: list = field(default_factory=list)
    obsolete: bool = False

    @property
    def key(self):
        """``(msgctxt, msgid)``; ``msgctxt`` is ``None`` for the default."""
        return self.msgctxt, self.msgid


def unescape(text):
    """Decode the C escapes of a quoted ``.po`` string (quotes removed)."""
    out, chars = [], iter(text)
    for char in chars:
        if char == "\\":
            escaped = next(chars, "")
            out.append(_ESCAPES.get(escaped, escaped))
        else:
            out.append(char)
    return "".join(out)


def escape(text):
    """Encode ``text`` for a quoted ``.po`` string."""
    return "".join(_UNESCAPES.get(char, char) for char in text)


def _quoted(line):
    """The decoded content of a line holding one quoted string."""
    line = line.strip()
    if len(line) < 2 or line[0] != '"' or line[-1] != '"':
        raise ValueError(f"Expected a quoted string, got {line!r}")
    return unescape(line[1:-1])


class _Parser:
    """Turns the lines of a catalog into :class:`PoEntry` objects."""

    def __init__(self):
        self.entries = []
        self._reset()

    def _reset(self):
        self.fields = {}
        self.current = None
        self.meta = {
            "flags": set(),
            "comments": [],
            "extracted": [],
            "references": [],
            "obsolete": False,
        }

    def flush(self):
        """Close the entry being read, if it has a ``msgid``."""
        if "msgid" in self.fields:
            self.entries.append(
                PoEntry(
                    msgid=self.fields["msgid"],
                    msgstr=self.fields.get("msgstr", ""),
                    msgctxt=self.fields.get("msgctxt"),
                    **self.meta,
                )
            )
        self._reset()

    def comment(self, line):
        """Read a ``#`` line: flags, references, comments or obsolete text."""
        if line.startswith("#~"):
            # Read first: a new keyword closes the previous entry.
            self.keyword_or_string(line[2:].strip())
            self.meta["obsolete"] = True
        elif line.startswith("#,"):
            flags = (flag.strip() for flag in line[2:].split(","))
            self.meta["flags"].update(flag for flag in flags if flag)
        elif line.startswith("#:"):
            self.meta["references"].extend(line[2:].split())
        elif line.startswith("#."):
            self.meta["extracted"].append(line[2:].strip())
        else:
            self.meta["comments"].append(line[1:].strip())

    def keyword_or_string(self, line):
        """Read a ``msgctxt``/``msgid``/``msgstr`` line or a continuation."""
        if line.startswith('"'):
            if self.current is None:
                raise ValueError(f"String outside of an entry: {line!r}")
            self.fields[self.current] += _quoted(line)
            return
        keyword, _, rest = line.partition(" ")
        if keyword not in _KEYWORDS:
            raise ValueError(f"Unsupported line: {line!r}")
        if keyword in self.fields or (keyword == "msgctxt" and "msgid" in self.fields):
            self.flush()
        self.current = keyword
        self.fields[keyword] = _quoted(rest)

    def feed(self, line):
        """Read one line of the catalog."""
        line = line.strip()
        if not line:
            self.flush()
        elif line.startswith("#"):
            if "msgid" in self.fields and not line.startswith("#~"):
                self.flush()
            self.comment(line)
        else:
            self.keyword_or_string(line)


def parse_po(text):
    """Every entry of a catalog, the header and obsolete ones included."""
    parser = _Parser()
    for line in text.splitlines():
        parser.feed(line)
    parser.flush()
    return parser.entries


def read_translations(path):
    """The translations of a catalog, as ``{(msgctxt, msgid): msgstr}``.

    The header, untranslated, fuzzy and obsolete entries are left out;
    ``msgctxt`` is ``None`` for the default context.
    """
    with open(path, encoding="utf-8") as file:
        entries = parse_po(file.read())
    return {
        entry.key: entry.msgstr
        for entry in entries
        if entry.msgid
        and entry.msgstr
        and not entry.obsolete
        and "fuzzy" not in entry.flags
    }


def _format_string(keyword, text, prefix=""):
    """``keyword "text"``, one line per ``\\n`` when there are several."""
    lines = text.splitlines(keepends=True)
    if len(lines) <= 1:
        return [f'{prefix}{keyword} "{escape(text)}"']
    return [f'{prefix}{keyword} ""'] + [f'{prefix}"{escape(line)}"' for line in lines]


def format_entry(entry):
    """The lines of one entry, without the blank line that separates them."""
    lines = [f"# {comment}".rstrip() for comment in entry.comments]
    lines += [f"#. {comment}" for comment in entry.extracted]
    lines += [f"#: {reference}" for reference in entry.references]
    if entry.flags:
        lines.append("#, " + ", ".join(sorted(entry.flags)))
    prefix = "#~ " if entry.obsolete else ""
    if entry.msgctxt is not None:
        lines += _format_string("msgctxt", entry.msgctxt, prefix)
    lines += _format_string("msgid", entry.msgid, prefix)
    lines += _format_string("msgstr", entry.msgstr, prefix)
    return lines


def format_po(entries):
    """The text of a catalog holding ``entries``, in that order."""
    return "\n\n".join("\n".join(format_entry(entry)) for entry in entries) + "\n"
