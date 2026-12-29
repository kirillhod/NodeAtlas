<p align="center"><img src="docs/images/NodeAtlas_Logo_256.png" alt="Node Atlas" width="96"></p>

Exports any Blender node tree as one high-resolution PNG — Shader, Geometry Nodes,
Compositor or Texture, the whole graph, on the real editor background or on a transparent
one.

`Blender 4.2+` · `GPL-3.0-or-later` · `Windows tested`

![A whole shader tree in one 6756 × 3340 PNG](docs/images/example-export.png)

## What it does

| Capability | Detail |
| --- | --- |
| **Whole graph** | Tiles the editor and stitches the tiles; nodes outside the view are included |
| **Density** | Output DPI sets the size (96 = 1:1, default 128); monitor DPI and zoom do not matter |
| **Padding** | Set in units: 1 unit = 1 px at 96 DPI, so 20 units = 27 px at 128 DPI |
| **Transparent Background** | Removes the editor background and the padding; takes about twice as long |
| **Preview** | Optional dashed rectangle and size label over the capture area; the export hides it |
| **Scope** | Current tree, or selected nodes, optionally keeping links to connected nodes |
| **Output** | PNG file or clipboard; `Esc` cancels |
| **Safety** | Max Megapixels limit; read-only folders and full disks are checked before capture |
| **Undo** | No undo step; editor, selection and view are restored after success, error or cancel |

> [!NOTE]
> During export the editor is maximized and scrolled, and the interface scale may rise for
> dense output. Everything is restored afterwards.

## Use

Press `N` in a Node Editor → **Node Atlas** → **Export Current Tree**, **Export As…** or
**Copy to Clipboard**. Turn on **Show Capture Area** to see the exported rectangle with its
estimated size and padding; turn on **Transparent Background** to drop the background and
the padding.

<p align="center"><img src="docs/images/node_atlas_preview.png" alt="The Node Atlas sidebar over a shader tree, with the capture-area preview outlined" width="900"></p>

## Install

| | |
| --- | --- |
| **Extension** | **Edit → Preferences → Extensions → Install from Disk…**, then pick `node_atlas-*.zip` from [Releases](https://github.com/kirillhod/NodeAtlas/releases) |
| **Classic** | Copy `node_atlas/` into `scripts/addons/` and enable it in **Add-ons** |

## Limits

- **GUI only.** Exports need a real window; `--background` cannot capture the editor.
- **One tree per export.** No batch export or SVG/JSON output.
- **Windows is the tested platform.** Linux, macOS and a second physical monitor are
  untested.
- **Selected Compositor nodes need Blender 5.1+.** Whole-tree compositor export works on
  4.2 and newer.
- **Copy to Clipboard may fail on very large images.** Save to a file instead.
- **The capture shows the editor as it is drawn.** A node row under the pointer keeps its
  hover highlight, so park the pointer outside the graph.
- **A transparent PNG keeps straight alpha.** Viewers show a checkerboard, and pasting it
  into another application may flatten it.

## Settings and defaults

| Setting | Default |
| --- | --- |
| Output DPI | `128` (96 = 1:1) |
| Padding | `20` units |
| Transparent Background | Off |
| Max Megapixels | `200` |
| Scope | Current Tree |
| Keep Links to Connected Nodes | Off (Selected Nodes scope only) |
| Show Capture Area | Off |
| Default Directory | Desktop (home if absent); `~` is expanded |
| Filename Pattern | `{blend}_{tree}_{date}.png`, plus `{datablock}` and `{type}` |
| Hide UI During Export, Header Buttons | On |
| Advanced | Off (folder, filename, UI and shortcut options hidden) |

## Troubleshooting

| Message | Fix |
| --- | --- |
| Editor still looks changed after an export that did not finish | Open the **Node Atlas** sidebar and use **Restore Editor Settings** |
| Output directory … is not writable | Choose a writable folder |
| Not enough free disk space | Free space on the destination drive |
| DPI clamped from X to Y | Lower Output DPI or raise Blender's UI scale |
| Output would be … above the N MP limit | Raise Max Megapixels or lower Output DPI |
| Node Editor is too small for export | Enlarge the Node Editor |
| `no image clipboard support` or `clipboard copy returned …` | Lower Output DPI or save to a file |
| No application could open … | Install a PNG viewer, or check that `xdg-open` exists on Linux |
| Could not measure the background step | Retry the export; report it if it repeats |

---

[Changelog](CHANGELOG.md) ·
[GPL-3.0](https://www.gnu.org/licenses/gpl-3.0.html) ·
[Issues](https://github.com/kirillhod/NodeAtlas/issues)
