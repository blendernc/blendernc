# Possible improvements for `blendernc/`

Findings from a re-read of every module, test, doc and CI file on
2026-11-13 (branch `Blender5.2`), re-checked on 2026-11-17 (branch
`voxel` at `5dff8cb`) and on 2026-12-05 (branch `docs` at `0f42c05`).
The 2026-12-05 pass removed the items already done (see "Resolved" at the
end), updated the line numbers, and added section 9 on performance,
measured headless in Blender 5.2 and on `blendernc.core` alone. It covers
design, robustness, cleanup, tests, docs and performance. Line numbers
refer to the working tree after the 2026-12-06 performance work (see
"Resolved").


## 1. Work in progress to finish

- **Datacube Volume follow-ups** (left after the 2026-11-17 work).
  - Nothing packs the VDB files into the .blend file. In an unsaved file
    they go to Blender's temporary folder, and the node only warns (the
    chosen behaviour); nothing moves them when the file is first saved.
  - Curvilinear resampling (`core.volume.curvilinear_placement`,
    `core/volume.py:694`) is nearest neighbour at the source resolution,
    and it treats longitude as a plain number: a grid that crosses the
    dateline (179° to -179°) is resampled over the whole -180 to 180 range.
  - "Lock range" (on by default) keeps the stored range when the
    variable changes, for textures (`utils.write_field_range`) and
    volumes (`volume_utils.locked_range`) alike, so a new variable is
    coloured with the old one's range. The lock could store which
    variable the range belongs to and only hold it for that variable.
  - Releasing "Lock range" recomputes the texture ranges
    (`utils.update_lock_range`, `utils.py:546`) but not the volume
    ranges, which wait for the next bake.
  - A node's VDB sub-folder is named after its tree and itself
    (`vdb_directory`, `volume_utils.py:222`); renaming either leaves the
    old folder behind.
  - Add more property types, for example temperature, and velocities. In
    the case of velocities, we will need a supplementary node that merges
    u,v, and w velocities to then pass it as a vector.

- **Unstructured grid follow-ups** (left after the 2026-11-25 work that
  bakes `lon(ncells)`/`lat(ncells)` into Delaunay triangles,
  `core/points.py`).
  - The Datacube Volume node refuses scattered points
    (`core.volume._refuse_scattered_points`). They could be resampled
    onto a regular lon/lat grid by nearest neighbour, as
    `curvilinear_placement` already does for 2-D coordinates.
  - Laid out flat, a geographic mesh has a one-triangle gap along the
    antimeridian, and a small hole at a pole, because the triangles that
    cross it are dropped (`MAX_LONGITUDE_SPAN`). Closing it would take
    duplicated seam vertices, which breaks "vertex `i` is cell `i`", so
    the texture nodes would need to write the duplicates too.
  - CF cell bounds (`lon_bnds`/`lat_bnds`, e.g. 18 vertices per cell in
    FESOM 1.4) are ignored. They could give one polygon per cell with
    values on the face domain, for a flat colour per cell.
  - A UGRID file's own connectivity (`face_node_connectivity`) is ignored
    too; using it would skip the triangulation and keep the model's mesh.
  - The long-edge filter (`max_edge`, 2.5 times the mean distance to the
    6 nearest points) was tuned on evenly spread synthetic points; a
    strongly refined mesh may need another default.
  - Only the Datacube Grid knows points are scattered: the 3D view panel
    just bakes what is picked for X and Y, and does not suggest the
    longitude and latitude.

## 2. Robustness

- **Caches outlive the file.** No `load_pre` or `load_post` handler is
  registered (`blendernc.py:97-103`), and Blender does not call a node's
  `free` when another file is loaded. Checked: after `wm.read_homefile`,
  `BNCData.dict` still held the previous file's dataset, so its files
  stay open until Blender quits. `_PLACEMENTS` (`volume_utils.py:166`)
  and `_ENUM_ITEMS` (`utils.py:241`) are keyed by `as_pointer()`, which
  changes when a file is loaded and can change on undo, and their old
  entries are never dropped. A curvilinear placement holds two arrays
  with one entry per voxel column (`flat` and `outside`, about 80 MB for
  a 4320 x 2041 grid). A `load_pre` handler that clears the three would
  stop the leak, and keying placements by tree and node name would also
  survive an undo.
- **A failed volume bake leaves the object without files.**
  `bake_volume` bumps `bake_token` and `baked_placement`
  (`volume_utils.py:511-513`) and deletes the node's VDB files
  (`volume_utils.py:516`) before it writes the new ones. If a write fails
  (disk full, no permission), the Volume still points at the deleted files
  and renders empty. The new files have new names, so writing them first,
  pointing the Volume at them, then removing the others with
  `remove_vdb_files(directory, keep=...)` would leave the last good bake
  in place.
- **Opening several files relies on defaults xarray is changing.**
  `load_dataset` (`core/dataset.py:87`) passes only the engine to
  `xr.open_mfdataset`. xarray 2026.9 warns on every multi-file open that
  `coords` will default to `"minimal"` instead of `"different"`, which is
  "likely to lead to different results". Choosing `data_vars`, `coords`,
  `compat` and `join` explicitly keeps the result the same across xarray
  versions. For model output split along time, where every file holds
  the same grid, `data_vars="minimal", coords="minimal",
  compat="override", join="override"` also skips comparing the
  coordinates of every file: 60 small files opened in 351 ms against
  418 ms with the defaults, and in 290 ms with `parallel=True` added.
- **Shared mutable cache on a class attribute.** `BNCData.dict`
  (`properties.py:25`) is one `defaultdict` for every node in every file;
  `initialize_bnc_datastructs` (`decorators.py:290`) assigns `item.dict`
  on a transient `PropertyGroup` wrapper (`decorators.py:300`), so the
  per-item assignment has no lasting effect. A small cache module (`get`,
  `put`, `drop`, keyed by the full path, with reference counts) would make
  the lifetime explicit, and would be the place for the `load_pre`
  clean-up above.
- **Read paths create data.** `_get_ui_node` (`ui.py:128-131`), called by
  the panel's enum callbacks, and both panel draw functions
  (`panels_draw.py:42, 80`) call `create_blenderncnodetree`, so drawing a
  drop-down or the panel can create a node group. Look the tree up with
  `bpy.data.node_groups.get` in read paths.
- **`create_blenderncnodetree` ignores the tree type.** It returns any
  group with the requested name (`node_utils.py:165-166`). Only the 3D
  view panel still looks its tree up this way (`ui.py`, `panels_draw.py`),
  so a geometry node group called like `UI_NODE_TREE` would be taken for
  the panel's tree. Check `bl_idname`, and pick a new name when the
  existing group has another type.
- **`get_grid_coords` has no missing-key handling.** `utils.py:473`
  passes the socket value to `get_data_from_datastruct`, which indexes
  `dataset[var_name]` (`utils.py:433`). A renamed coordinate raises
  `KeyError`, and an unloaded dataset raises `TypeError`. `report_errors`
  only turns `ValueError` and `OSError` into a report, so both end as a
  traceback.
- **`_clear_default_values` matches on `bl_label`.** `decorators.py:63`
  compares `input_socket.bl_label != "Object"`; `isinstance(socket,
  bpy.types.NodeSocketObject)` is the stable test.
- **Node mappings and their locations must stay in step.** `basic_nodes`
  and `locations` (`node_utils.py:16-45`) are parallel module constants, as
  are `COLORBAR_MATERIAL_NODES` and `COLORBAR_MATERIAL_LOCATIONS`
  (`shader_utils.py:248-264`); `texture_material` and `volume_material`
  extend `RANGE_NODE_LOCATIONS` by hand (`shader_utils.py:89, 337`).
  `create_nodes` uses `zip(strict=True)`, so a node added to one list but
  not the other raises. Put the location inside each entry.
- **Grid and Volume nodes run operators from `update`.**
  `DatacubeGrid.update` (through `bake`) and `DatacubeVolume.update` call
  `bpy.ops` to rebake (`nodes.py:512, 1296`), and so does the grid's Max
  Edge callback (`_rebake_grid`, `nodes.py:380`). The operator creates
  objects, applies modifiers and calls `update()` again.
  `decorators.py:160-163` notes that Blender is still walking the tree
  during `update` and moves link edits to a timer for that reason.
  Rebakes could be deferred the same way.

## 3. Design and architecture

- **Selections do not reach a grid baked from coordinates.** Select,
  Subsample, and a Slice of a data variable, record along the Variable
  chain. A Datacube Grid whose X and Y come from a Coords node only sees
  them through a linked Z, so the texture of a subsampled variable does not
  fit the grid (the Texture node says to bake the grid from the variable's
  coordinates). A Slice fed a datacube or a coordinate, and Resolution,
  reach the grid; Subsample could take a datacube the same way. Volumes
  are unaffected: they read their coordinates from the sliced variable.
- **The datacube path lives in three places** (`datacube_file` on the
  node, `datacube_file` on the scene properties, `datafile` on the data
  item). The import operator writes the scene's path for the panel's
  import node and the node's path otherwise (`operators.py:99-102`),
  `build_ui_tree` copies the scene's path to the node (`ui.py:89`), and
  `store_dataset` records it on the data item (`utils.py:98-106`, called
  from `DatacubeImport.load` and `update`, `nodes.py:211-238`).

## 4. Dead code and cleanup

- **`BNC_datastructs` breaks the snake_case convention but is stored.**
  It is a node property, so .blend files keep its data under that name.
  Renamed, the property of a saved node comes back empty, and every
  `BNC_datastructs[0]` (in `update`, the draw code and the handlers)
  raises `IndexError`. The old data stays in the file, readable with
  `node.bl_system_properties_get()["BNC_datastructs"]` (Blender 5:
  `node[...]` no longer reaches add-on properties), so a `load_post`
  handler could copy it across. Checked headless on 2026-12-06 with a
  stand-in node; renaming the item class (now `BNCData`) kept the data.

## 5. Blender API usage

- `bNCdatacubeSocket` subclasses `NodeSocketFloat` (`sockets.py:12`) but
  carries no float; subclass `bpy.types.NodeSocket`, as `bNCAnySocket`
  does, and implement `draw_color_simple` (classmethod) for Blender 4.x
  and later.
- `BlenderNCNodeTree.poll` always returns `True` (`nodetree.py:17-26`),
  so the editor type appears in every file.
- `BlenderNCNodeImport` and `BlenderNCNodeSelection` both add the
  `DatacubeVariable` node under different labels (`menus.py:30, 63`).
- The import operator's file filter (`operators.py:54`) lists `.nc`,
  `.grib` and `.zarr`, but `load_dataset` also reads `.grib2`, `.grb` and
  `.grb2` (`DATASET_ENGINES`, `core/dataset.py:41-47`), which the file
  browser then hides. Building the filter from `DATASET_ENGINES` keeps the
  two in step.

## 6. Testing

- **Some assertions still compare sorted arrays**, so a transposed field
  would pass them: `assert_frame_attribute`, `test_xy_variable_as_z`,
  `test_xy_static_texture` and
  `test_animate_texture_writes_frame_shown_and_its_range`
  (`synthetic_grid.test.py:357, 368, 389, 863`).
  `test_field_values_follow_vertices_for_both_dim_orders` already compares
  in mesh order with `field_at_vertices`; the older tests could use it too.
- `tests/ui_panel.test.py` covers a single 2-D dataset: it never changes
  file, and links Z only in the failing-bake case.
- `tests/build-test.sh:25-27, 59` still runs a `test_nolib` pass that
  matches no files; drop it or add the tests it was meant to run.
- `tests/unit/test_core.py` runs `blendernc.core` under `pytest`
  without Blender (48 test functions, five of them parametrized), also in
  CI (the `unit` job of `.github/workflows/test.yml`).
  `get_2d_coords`, `stack_2d_coords`, `extract_dimensions_of_grid`,
  `merge_slicings`, `vertical_placement`, `curvilinear_placement` and
  `frame_values` still have no direct unit tests; the Blender tests cover
  them through the nodes.

## 7. Documentation

- `docs/source/modules/` has pages for `core`, `utils`, `ui`,
  `blendernc`, `handlers`, `messages`, `operators`, `panels`, `sockets`
  and `nodes`, but none for
  `decorators`, `node_utils`, `menus`, `nodetree`, `properties`,
  `panels_draw`, `volume_utils`, `shader_utils` or `shader_nodes`, so
  about half of the numpydoc docstrings are not rendered.
- The user guides do not mention the Debug node, and the Colormap shader
  node only shows up in a figure caption (`nodetree_guide.rst:192`). The
  node editor's Settings panel ("Lock range") is only mentioned in the
  Datacube Volume section (`in_depth_guide.rst:443`), not for textures.
- `nodetree_guide.rst` puts the Datacube Volume node in a "Volume"
  sub-menu (lines 43 and 220). There is no such sub-menu; the node is
  under "Grid" (`menus.py:50`).
- `nodetree_guide.rst` has three sections that still read "WIP" (lines
  222, 228 and 233: the end of the 3-D volume walk-through, 4-D datacubes
  and unstructured grids).
- `in_depth_guide.rst` has nine commented-out image placeholders (marked
  TODO, lines 27, 95, 103, 160, 210, 244, 314, 361 and 447), waiting for
  UI screenshots.
- Type hints are absent throughout; adding them to the pure helpers would
  let `autodoc_typehints = "description"` do useful work.


## 8. CI

No CI improvements at the moment.

## 9. Performance

No performance improvements at the moment.