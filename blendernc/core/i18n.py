"""Translation hooks for user-facing text composed without Blender.

Nothing here imports ``bpy``: :mod:`blendernc.i18n` installs Blender's
translation function with :func:`set_translator` when the add-on registers.
Until then, and in the unit tests, text stays English.

Messages are English templates with ``{field}`` placeholders. A
:class:`UserMessage` *is* the English text, so the log and the tests read
English, and :meth:`UserMessage.local` gives the same message in the user's
language. ``update_translations.py`` collects the templates passed to
:class:`UserMessage`, :class:`UserError` and :func:`N_` for the catalogs.
"""

import logging

logger = logging.getLogger(__name__)


def N_(text):
    """Mark ``text`` for the catalogs; it is translated where it is shown."""
    return text


_translate = N_


def set_translator(func=None):
    """Translate message templates with ``func``; ``None`` restores English."""
    global _translate
    _translate = func or N_


def _local_line(line, values):
    """Translate one template and fill it, falling back to English.

    A translation that drops or renames a placeholder must not break the
    UI: the English line is used instead and the problem is logged.
    """
    try:
        return _translate(line).format(**values)
    except (KeyError, IndexError, ValueError, AttributeError) as exc:
        logger.warning(f"Bad translation of {line!r}: {exc}")
        return line.format(**values)


class UserMessage(str):
    """A user-facing message: its English text, translatable on demand.

    Parameters
    ----------
    *lines : str
        English templates, one per line, e.g. what is wrong and then what to
        do about it. Each is translated on its own.
    **values
        Values for the ``{field}`` placeholders of the templates.
    """

    def __new__(cls, *lines, **values):
        """Build the English text and keep the templates for :meth:`local`."""
        message = super().__new__(
            cls, "\n".join(line.format(**values) for line in lines)
        )
        message.lines = lines
        message.values = values
        return message

    def local(self):
        """The message in the user's language (English before registering).

        Values that are messages themselves are translated too, so a
        message can wrap another, e.g. ``"{node}: {reason}"``.
        """
        values = {
            key: value.local() if isinstance(value, UserMessage) else value
            for key, value in self.values.items()
        }
        return "\n".join(_local_line(line, values) for line in self.lines)


class UserError(ValueError):
    """A ``ValueError`` whose text the user can read in their own language.

    ``str(exc)`` is English; :attr:`message` is the :class:`UserMessage`.
    """

    def __init__(self, *lines, **values):
        """Take the same arguments as :class:`UserMessage`."""
        self.message = UserMessage(*lines, **values)
        super().__init__(self.message)


def local_text(message):
    """``message`` in the user's language; other text is returned as it is.

    Plain strings (e.g. an ``OSError`` from xarray) cannot be translated.
    """
    if isinstance(message, UserMessage):
        return message.local()
    return str(message)


def user_message(error):
    """The :class:`UserMessage` of ``error``, or its text for other errors."""
    message = getattr(error, "message", None)
    return message if isinstance(message, UserMessage) else str(error)
