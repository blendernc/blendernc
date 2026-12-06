"""User-facing messages: one place that reports to Blender and logs.

Operators can show text in the status bar through ``report``; nodes,
property groups and plain helpers cannot, so for them the log file is the
only channel. Everything that is meant for the user goes through
:func:`report_error`, and operator ``execute`` methods are wrapped in
:func:`report_errors` so that the ``ValueError``/``OSError`` raised by the
helpers in :mod:`blendernc.utils` end as a report instead of a traceback.

When an operator is called from Python with ``bpy.ops``, Blender re-raises
an ``ERROR`` report as a ``RuntimeError`` carrying the same message.

Messages are :class:`~blendernc.core.i18n.UserMessage` objects where they
can be: the log gets their English text, the user their translation (see
:mod:`blendernc.i18n`). Other text is logged and shown as it is.
"""

import logging
from functools import wraps

from .core.i18n import local_text, user_message

logger = logging.getLogger(__name__)


def _one_line(text):
    """``text`` with its line breaks turned into spaces."""
    return text.replace("\n", " ")


def report_error(owner, message, level="ERROR", one_line=False):
    """Log ``message`` and show it to the user when ``owner`` can report.

    Operators have ``report``; nodes and property groups do not, so for them
    the log is the only channel.

    Parameters
    ----------
    owner : object
        Operator, node or property group the message originates from.
    message : str or UserMessage
        Text shown in the status bar, translated when it is a
        ``UserMessage``, and written to the log in English.
    level : str, optional
        ``"ERROR"`` (default) or ``"WARNING"``, used for both channels.
    one_line : bool, optional
        Join the lines of a multi-line message with spaces, for the status
        bar.

    Returns
    -------
    set
        ``{"CANCELLED"}``, so an operator can ``return report_error(...)``.
    """
    english, local = str(message), local_text(message)
    if one_line:
        english, local = _one_line(english), _one_line(local)
    logger.log(logging.getLevelName(level), english)
    if hasattr(owner, "report"):
        owner.report({level}, local)
    return {"CANCELLED"}


def report_errors(execute):
    """Turn a ``ValueError`` or ``OSError`` from an operator into a report.

    The helpers in :mod:`blendernc.utils` raise these for user-facing
    problems (unreadable file, filenames that share no pattern, coordinates
    that cannot form a grid). At the operator boundary the exception becomes
    a status-bar message, a log entry and ``{"CANCELLED"}``.
    """

    @wraps(execute)
    def wrapper(self, context):
        """Run ``execute`` and convert the known exceptions into a report."""
        try:
            return execute(self, context)
        except (ValueError, OSError) as exc:
            return report_error(self, user_message(exc))

    return wrapper
