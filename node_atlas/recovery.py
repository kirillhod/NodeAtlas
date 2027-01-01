# SPDX-License-Identifier: GPL-3.0-or-later
"""Crash-safe copy of the editor appearance a capture changes.

The capture changes global preferences: the node background, the grid, the
selected-link tint, ``view.ui_scale`` and ``view.smooth_view``. Blender saves
preferences on a normal exit, so quitting during an export (or a crash that
still flushes preferences) can persist those temporary values. This module
writes them before the first change and offers a one-click restore afterwards;
it never touches the tree, the selection or the view.

The values live in the Blender config folder, not in the .blend, because they
belong to the session and must survive a restart (report section 5 item 26).
Each Blender instance writes its own marker file so concurrent instances cannot
overwrite or clear each other's recovery data.
"""

from __future__ import annotations

import json
import math
import os
import uuid
from dataclasses import asdict, dataclass

import bpy

from . import capture
from .log import get_logger

log = get_logger()
VERSION = 1
NAME = "pending_export.json"
PREFIX = "pending_export-"
SUFFIX = ".json"


@dataclass
class Appearance:
    """The preferences a capture may change."""

    theme: str = ""
    backdrop: tuple[float, float, float] | None = None
    grid_levels: int | None = None
    link_alpha: float | None = None
    ui_scale: float = 1.0
    smooth_view: int = 1


_OWNER_PATH: str | None = None
_MARKERS: list[tuple[str, Appearance]] = []
_SIGNATURE: tuple | None = None
_PENDING_PATH: str | None = None


def _override() -> str | None:
    """Return the explicit single-marker path used by tests or isolation."""
    return os.environ.get("NODEATLAS_RECOVERY_FILE") or None


def folder() -> str | None:
    """Return the folder holding recovery markers, or ``None``."""
    override = _override()
    if override:
        return os.path.dirname(os.path.abspath(override))
    try:
        root = bpy.utils.user_resource("CONFIG", path="node_atlas", create=True)
    except Exception as exc:
        log.warning("Could not find the Blender config folder: %s", exc)
        return None
    return root or None


def _is_marker_name(name: str) -> bool:
    if name == NAME:
        return True
    return name.startswith(PREFIX) and name.endswith(SUFFIX)


def _marker_entries() -> list[tuple[str, int, int]]:
    override = _override()
    if override:
        paths = [override]
    else:
        root = folder()
        if root is None:
            return []
        try:
            names = os.listdir(root)
        except OSError:
            return []
        paths = [os.path.join(root, name) for name in names if _is_marker_name(name)]
    entries: list[tuple[str, int, int]] = []
    for path in paths:
        try:
            if not os.path.isfile(path):
                continue
            info = os.stat(path)
        except OSError:
            continue
        entries.append((path, info.st_mtime_ns, info.st_size))
    return entries


def _sorted_entries() -> list[tuple[str, int, int]]:
    return sorted(_marker_entries(), key=lambda item: (-item[1], item[0]))


def _new_target() -> str | None:
    override = _override()
    if override:
        return override
    root = folder()
    if root is None:
        return None
    return os.path.join(root, f"{PREFIX}{os.getpid()}-{uuid.uuid4().hex}{SUFFIX}")


def current() -> Appearance:
    """Read the appearance the capture is about to change."""
    prefs = bpy.context.preferences
    theme = prefs.themes[0] if len(prefs.themes) else None
    color = capture.link_highlight_color()
    return Appearance(
        theme=theme.name if theme is not None else "",
        backdrop=capture.current_theme_backdrop(),
        grid_levels=capture.current_theme_grid_levels(),
        link_alpha=float(color[3]) if color is not None else None,
        ui_scale=float(prefs.view.ui_scale),
        smooth_view=int(prefs.view.smooth_view),
    )


def save(appearance: Appearance, filepath: str | None = None) -> bool:
    """Write a marker before the first mutation. Never raises."""
    target = filepath or _new_target()
    if target is None:
        return False
    try:
        directory = os.path.dirname(target)
        if directory:
            os.makedirs(directory, exist_ok=True)
        temporary = target + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump({"version": VERSION, **asdict(appearance)}, handle)
        os.replace(temporary, target)
    except (OSError, TypeError, ValueError) as exc:
        log.warning("Could not write the editor recovery file: %s", exc)
        return False
    global _OWNER_PATH
    _OWNER_PATH = target
    _invalidate()
    return True


def _load_file(target: str) -> Appearance | None:
    try:
        with open(target, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        log.warning("Could not read the editor recovery file: %s", exc)
        return None
    return _appearance(data)


def load(filepath: str | None = None) -> Appearance | None:
    """Read the newest marker, or ``None`` when it is absent or malformed."""
    if filepath is not None:
        return _load_file(filepath)
    override = _override()
    if override:
        return _load_file(override)
    for path, _mtime, _size in _sorted_entries():
        appearance = _load_file(path)
        if appearance is not None:
            return appearance
    return None


def _remove(target: str) -> None:
    try:
        os.remove(target)
    except FileNotFoundError:
        pass
    except OSError as exc:
        log.warning("Could not remove the editor recovery file: %s", exc)


def clear(filepath: str | None = None) -> None:
    """Remove this instance's marker (or *filepath*). Never raises."""
    global _OWNER_PATH
    target = filepath if filepath is not None else _OWNER_PATH
    if target is None:
        target = _override()
    if target is not None:
        _remove(target)
        if target == _OWNER_PATH:
            _OWNER_PATH = None
    _invalidate()


def clear_pending() -> None:
    """Remove the marker :func:`pending` offered last. Never raises."""
    global _OWNER_PATH
    target = _PENDING_PATH
    if target is not None:
        _remove(target)
        if target == _OWNER_PATH:
            _OWNER_PATH = None
    _invalidate()


def _invalidate() -> None:
    global _MARKERS, _SIGNATURE, _PENDING_PATH
    _MARKERS = []
    _SIGNATURE = None
    _PENDING_PATH = None


def reset_cache() -> None:
    """Forget the cached markers; the next :func:`pending` reads the folder."""
    _invalidate()


def pending() -> Appearance | None:
    """Return the newest interrupted appearance that still needs a restore.

    The cache is keyed by the marker list (path, mtime, size), so a file
    written by another Blender instance is noticed without a restart. A marker
    whose values already match the preferences means Blender did not save them
    before it exited: it is skipped and left for another instance.
    """
    global _MARKERS, _SIGNATURE, _PENDING_PATH
    entries = _sorted_entries()
    signature = tuple(entries)
    if signature != _SIGNATURE:
        markers: list[tuple[str, Appearance]] = []
        for path, _mtime, _size in entries:
            appearance = _load_file(path)
            if appearance is not None:
                markers.append((path, appearance))
        _MARKERS = markers
        _SIGNATURE = signature
    for path, appearance in _MARKERS:
        if actionable(appearance):
            _PENDING_PATH = path
            return appearance
    _PENDING_PATH = None
    return None


def actionable(appearance: Appearance) -> bool:
    """Return whether restoring would change something that is still wrong."""
    now = current()
    if abs(now.ui_scale - appearance.ui_scale) > 1e-4:
        return True
    if now.smooth_view != appearance.smooth_view:
        return True
    if appearance.theme and appearance.theme != now.theme:
        # Theme values belong to their theme; do not touch another one.
        return False
    if appearance.grid_levels is not None and now.grid_levels != appearance.grid_levels:
        return True
    if appearance.backdrop is not None and now.backdrop is not None:
        if any(abs(a - b) > 1e-4 for a, b in zip(now.backdrop, appearance.backdrop)):
            return True
    if appearance.link_alpha is not None and now.link_alpha is not None:
        if abs(now.link_alpha - appearance.link_alpha) > 1e-3:
            return True
    return False


def apply(appearance: Appearance) -> tuple[list[str], list[str]]:
    """Restore the saved appearance. Returns ``(errors, warnings)``."""
    errors: list[str] = []
    warnings: list[str] = []
    now = current()
    theme_is_same = not appearance.theme or appearance.theme == now.theme
    if theme_is_same:
        errors.extend(
            capture.apply_appearance(
                appearance.backdrop,
                appearance.grid_levels,
                appearance.link_alpha,
            )
        )
    else:
        warnings.append(
            f"the active theme is {now.theme!r}, the saved one was "
            f"{appearance.theme!r}; theme colours were left unchanged"
        )

    prefs = bpy.context.preferences
    try:
        prefs.view.ui_scale = appearance.ui_scale
    except Exception as exc:
        errors.append(f"ui_scale restore failed: {exc}")
    try:
        prefs.view.smooth_view = appearance.smooth_view
    except Exception as exc:
        errors.append(f"smooth_view restore failed: {exc}")
    return errors, warnings


def _appearance(data) -> Appearance | None:
    """Build an :class:`Appearance` from JSON, ignoring broken fields."""
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None
    ui_scale = _number(data.get("ui_scale"))
    smooth_view = _number(data.get("smooth_view"))
    if ui_scale is None or smooth_view is None:
        return None
    backdrop = None
    raw = data.get("backdrop")
    if isinstance(raw, (list, tuple)) and len(raw) == 3:
        values = [_number(channel) for channel in raw]
        if all(value is not None for value in values):
            backdrop = tuple(float(value) for value in values)
    grid = _number(data.get("grid_levels"))
    alpha = _number(data.get("link_alpha"))
    theme = data.get("theme")
    return Appearance(
        theme=theme if isinstance(theme, str) else "",
        backdrop=backdrop,
        grid_levels=int(round(grid)) if grid is not None else None,
        link_alpha=alpha,
        ui_scale=ui_scale,
        smooth_view=int(round(smooth_view)),
    )


def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None
