"""Shared temporary-path conventions for test fixtures.

Fixtures may use the platform default temporary root unchanged, including macOS
/var/... (an alias of /private/var/...). Product code canonicalizes the user,
project and host paths it receives. A fixture that substitutes an internal value
production always derives canonically must supply that canonical form itself.
"""
from __future__ import annotations

from pathlib import Path


def installation_directory(path):
    """Spell a substitute for provider_discovery._PACKAGE_DIRECTORY.

    The running package directory is Path(__file__).resolve().parent, so it is
    never reached through an alias. A substitute must match that invariant;
    otherwise the bundled-root no-follow walk reports a symlink ancestor that
    no installed package can produce.
    """
    return Path(path).resolve()


def reported(path):
    """Expected report spelling of a captured project, root or policy path.

    Project roots, discovery roots and directory policies are canonical
    identities, so a fixture created under /var/... is reported as
    /private/var/... on macOS. Compare identities, not the fixture's spelling.
    """
    return str(Path(path).resolve())


def located(path):
    """Canonical directory plus the final name, without following a final link.

    A virtual-environment interpreter is itself a link to its base Python, so
    fully resolving it names a different file; Python reports it in this form.
    """
    path = Path(path)
    return str(path.parent.resolve() / path.name)


def within(path, base):
    """True when path is base or inside it, comparing canonical identities.

    Reported origins come either canonical (venv-launched interpreters) or in
    the spelling a fixture supplied (a source PYTHONPATH); resolve both sides.
    """
    return Path(path).resolve().is_relative_to(Path(base).resolve())
