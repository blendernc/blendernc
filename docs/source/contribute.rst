==========
Contribute
==========

Contributions are welcome: bug reports, ideas, documentation and code. To
report a problem or suggest a feature, open an issue at
`BlenderNC issues <https://github.com/blendernc/blendernc/issues>`_. To
contribute code, open a pull request against the ``master`` branch of the
`BlenderNC repository <https://github.com/blendernc/blendernc>`_.

Development setup
#################

The suggested setup uses Visual Studio Code, which can start Blender with
your local copy of BlenderNC loaded as an extension.

|vscode badge|

.. |vscode badge| image:: https://img.shields.io/badge/vscode-Open%20in%20Visual%20Studio%20Code-blue
   :target: https://vscode.dev/github/blendernc/blendernc

1. Install `Visual Studio Code <https://code.visualstudio.com/>`_ and its
   `Blender Development` extension (``jacqueslucke.blender-development``).
2. Fork the repository on GitHub, then clone it:

   .. code-block:: bash

       git clone https://github.com/<your-user>/blendernc.git
       cd blendernc
       git remote add upstream https://github.com/blendernc/blendernc.git

3. Open the cloned folder in Visual Studio Code.
4. Press ``Ctrl+Shift+P`` (``Cmd+Shift+P`` on macOS), run ``Blender: Start``
   and choose your Blender 5.2 executable.

Blender now runs with BlenderNC loaded from your clone. Run
``Blender: Reload Addons`` after changing the code.

Dependencies
------------

Blender installs the Python libraries BlenderNC needs from the wheels listed
in ``blender_manifest.toml``. Dependencies are managed with
`Poetry <https://python-poetry.org>`_ in ``pyproject.toml``. After changing
them, update the wheels and the manifest from the repository root:

.. code-block:: bash

    poetry lock
    python update_wheels.py

Log file
--------

BlenderNC writes its messages to ``log.txt`` in the extension's user
directory. :func:`blendernc.log_path` returns its location. When BlenderNC is
loaded through Visual Studio Code, import it under the development name:

.. code-block:: python

    import bl_ext.vscode_development.blendernc as blendernc
    print(blendernc.log_path())

Code conventions
################

- **Reporting errors.** Don't raise exceptions from operators, nodes or
  property callbacks: the user never sees the traceback. Use
  ``report_error`` or the ``report_errors`` decorator from
  ``blendernc/messages.py``, which show the message in Blender, write it to
  the log and return ``{"CANCELLED"}``. Helper functions may raise
  ``ValueError``; the operator calling them turns it into a report.
- **User-facing text.** Write it so it can be translated (see
  `Translating BlenderNC`_). Messages are ``UserMessage``/``UserError``
  objects from ``blendernc/i18n.py``: English templates with ``{field}``
  placeholders, logged in English and shown in the user's language. Never
  build them with f-strings or ``+``. UI text composed at runtime goes
  through ``iface_``, drawn with ``translate=False``.
- **Small functions.** flake8 rejects functions with a complexity above 5.
  Split long functions into small helpers.
- **Docstrings.** Use the `numpydoc <https://numpydoc.readthedocs.io/>`_
  style, so the API reference is generated from the code.

Testing
#######

Tests live in ``tests/`` as ``*.test.py`` files. Each file runs inside
Blender in background mode. A pull request is only merged when all tests
pass.

Run one test file
-----------------

From the ``tests/`` folder, with ``blender`` pointing to your Blender 5.2
executable:

.. code-block:: bash

    PYTHONPATH=/path/to/blendernc blender --addons blendernc -E CYCLES -b \
        --python-use-system-env --python ui_panel.test.py

Check the ``Ran N tests`` and ``OK`` / ``FAILED`` lines of the output.

Run all tests
-------------

``tests/run_tests.py`` runs every ``*.test.py`` file and fails if any of
them fails:

.. code-block:: bash

    cd tests
    python run_tests.py /path/to/blender test

Run the tests like the CI
-------------------------

The CI runs the tests in the
`ranchcomputing Blender CPU image <https://github.com/ranchcomputing/blender-cpu-image>`_
with ``tests/build-test.sh``, which also measures coverage. To do the same,
run this from the repository root:

.. code-block:: bash

    docker pull ghcr.io/ranchcomputing/blender-cpu-image:5.2.0
    docker run -w /blendernc --rm \
        --mount type=bind,source="$(pwd)",target=/blendernc \
        -t ghcr.io/ranchcomputing/blender-cpu-image:5.2.0 \
        /bin/sh -c "bash ./tests/build-test.sh"

``tests/docker_test.sh`` wraps the same command.

.. important::
    ``source="$(pwd)"`` mounts the current folder into the container. Run the
    command from the root of the cloned repository, the folder that contains
    ``pyproject.toml``.

Linting and commits
###################

`pre-commit <https://pre-commit.com/>`_ checks the code before each commit
with:

- `Black <https://github.com/psf/black>`_ (formatting, 88 columns),
- `isort <https://pycqa.github.io/isort/>`_ (import order, Black profile),
- `Flake8 <https://flake8.pycqa.org/>`_ (style and complexity; ``tests/`` is
  excluded),
- `commitlint <https://commitlint.js.org/>`_ and
  `Commitizen <https://commitizen-tools.github.io/commitizen/>`_ (commit
  messages).

Install the hooks once:

.. code-block:: bash

    pip install pre-commit
    pre-commit install
    pre-commit install --hook-type commit-msg

To check every file before opening a pull request:

.. code-block:: bash

    pre-commit run --all-files

Commit messages follow
`Conventional Commits <https://www.conventionalcommits.org/>`_, for example
``feat: add colormap node``, ``fix: keep material after rebake`` or
``docs: simplify quickstart``. Releases are versioned from these prefixes, so
use them consistently.

Translating BlenderNC
#####################

BlenderNC's interface follows the language chosen in Blender's
:menuselection:`Preferences --> Interface --> Translation`. The translations
are gettext catalogs in ``blendernc/locale``, one per Blender locale code
(``es.po``, ``fr_FR.po`` ...), made from the template ``blendernc.pot``.

.. list-table::
   :header-rows: 1

   * - Language
     - Catalog
     - Status
   * - Spanish
     - ``es.po``
     - Machine draft, needs review
   * - French
     - ``fr_FR.po``
     - Machine draft, needs review
   * - German
     - ``de_DE.po``
     - Machine draft, needs review
   * - Portuguese (Brazil)
     - ``pt_BR.po``
     - Machine draft, needs review
   * - Japanese
     - ``ja_JP.po``
     - Machine draft, needs review
   * - Simplified Chinese
     - ``zh_HANS.po``
     - Machine draft, needs review

Improve a translation
---------------------

Open the catalog in a gettext editor such as `Poedit <https://poedit.net/>`_
and edit the translations. Keep every ``{field}`` placeholder exactly as it
is in the English text, and the line breaks of multi-line messages; the
unit tests in ``tests/unit/test_i18n.py`` check both. An entry marked
*fuzzy* is ignored by BlenderNC, so clear the flag once the translation is
right. When a catalog has been reviewed, update the table above.

To see the result, reload BlenderNC and switch Blender's language. Node
names are only translated for nodes added afterwards, and messages already
shown on a node change language the next time the node updates.

Sockets of Blender's own types (the ``Variable`` and ``Object`` inputs, the
outputs named after a dataset's variables) are labelled by Blender, with
Blender's catalog: BlenderNC cannot change how they are translated. Blender's
Japanese and Chinese catalogs, for instance, translate "Variable" as
"changeable".

Update the catalogs after changing the code
-------------------------------------------

``update_translations.py`` collects every user-facing string, rewrites the
template and merges it into the catalogs: translations are kept, new strings
are added untranslated and removed ones are dropped. Run it in Blender from
the repository root:

.. code-block:: bash

    PYTHONPATH=. blender --addons blendernc -b --python update_translations.py

It then prints how much of each catalog is translated, and the strings
Blender translates itself. In the default context Blender's own translation
wins over BlenderNC's: "Settings" is shown as Blender says it, which keeps
the terminology consistent. When Blender's word means something else in
BlenderNC (Blender's Spanish for "Index" is "Identificador", a slice index
is an "Índice"), give the property ``translation_context=BNC_CONTEXT``, or
pass ``text_ctxt=BNC_CONTEXT`` to the layout call, and run the tool again.

The catalogs are updated gradually, not with every change, and no test
checks them against the code: a string missing from a catalog is shown in
English until it is added and translated.

Write translatable code
-----------------------

Blender translates class labels, property names and descriptions, enum
items and constant ``text=`` arguments by itself. The rest needs a hand:

- Messages for the user are ``UserMessage("{name} is {ndim}D.", name=...,
  ndim=...)``, or ``raise UserError(...)``, one template per line. Pass them
  to ``report_error``; a node stores ``local_text(message)`` for display.
- UI text built at runtime: ``iface_("Step {step}").format(step=step)``,
  drawn with ``translate=False``.
- Constants shown elsewhere (hint dictionaries, labels in a ``dict``) are
  marked with ``N_("...")`` so the tool finds them.
- Enums listing dataset names (variables, coordinates, dimensions) take
  ``translation_context=DATA_CONTEXT``, so a variable called "Time" is not
  shown as "Tiempo". Their fixed items are translated in the callback.

Add a language
--------------

Pick the locale code from ``bpy.app.translations.locales`` and start its
catalog:

.. code-block:: bash

    PYTHONPATH=. blender --addons blendernc -b --python update_translations.py -- --add it_IT

Documentation
#############

The documentation is written in reStructuredText in ``docs/source`` and built
with `Sphinx <https://www.sphinx-doc.org/>`_. To build it locally:

.. code-block:: bash

    pip install -r docs/requirements.txt
    cd docs
    make html

Open ``docs/build/html/index.html`` to see the result.

Continuous integration
######################

GitHub Actions run these checks:

- **Tests** run on every push and pull request, and coverage is uploaded to
  Codecov.
- **Black, Flake8 and commitlint** check pull requests and pushes.
- **Zip release.** Pushes to ``master``, ``dev`` or ``distribution`` publish
  a zip of the add-on to
  `blendernc-zip-install <https://github.com/blendernc/blendernc-zip-install>`_,
  which users can install in Blender (see
  `ci.yml <https://github.com/blendernc/blendernc/blob/master/.github/workflows/ci.yml>`_).
- **Release.** Pushes to ``master`` run
  `python-semantic-release <https://python-semantic-release.readthedocs.io/>`_,
  which picks the next version from the commit messages, writes the release
  notes and publishes the package to `PyPI <https://pypi.org/project/blendernc/>`_
  (see
  `release.yml <https://github.com/blendernc/blendernc/blob/master/.github/workflows/release.yml>`_).
