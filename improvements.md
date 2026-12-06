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

## Resolved since the first pass

Kept for traceability; all verified against the tree on 2026-11-17.

Removed from section 3 on 2026-12-05, because the 2026-11-17 work below
("Section 3 design work") had done them: UI logic in `decorators.py`,
`check_if_node_tree_exists`, `create_nodes` changing its input, `utils.py`
importing `panels_draw`, `get_possible_coordinates_UI` editing the output
of `get_dims`, the two step properties, and moving the helpers that need
no Blender out of `utils.py` (the copies left behind are in section 4).

- `extract_dimensions_of_grid` no longer builds an unhashable key.
- `get_var` no longer indexes an empty variable list.
- `slicing` records use `|` separators with a wildcard target, so names
  with underscores work and `ssh` no longer matches `ssh_anom`.
- `find_coord_matches` returns a consistent list of tuples and the frame
  handler matches on `data.dims`, clamps the frame and skips variables with
  no animated dimension.
- Vertex ordering on a rectangular grid is verified by edge checks in
  `tests/synthetic_grid.test.py` (but see section 6 on sorted comparisons).
- `docs/source/modules/` no longer references removed modules.
- Dead code, commented-out blocks, shadowed builtins and camelCase locals
  were cleaned up in `4ba59ea` and `7cbb0ea`.

Resolved on 2026-11-25:

- A grid bake no longer leaves geometry node groups in the file, and no
  longer reuses a group by name: `operators._applied_geometry_nodes`
  makes a new group and modifier for each of the two steps, applies them
  and removes both, also on failure. A grid object named after an existing
  node group bakes normally, and that group is left alone.
  `utils.assign_modifier_to_object` is gone.

Resolved between 2026-11-13 and 2026-11-17:

- "Apply Material" builds and assigns a material instead of being a stub.
- The quickstart guide describes the step field, the "Suggest step"
  toggle and "Apply Material"; the "Animate datacube" instruction is gone.
- `add_custom_node_to_menu` only adds the BlenderNC menu in
  `BlenderNCNodeTree` editors.
- Modifiers are applied through `context.temp_override`
  (`operators._apply_modifier`), so a bake keeps the active object and
  works in background mode.
- `test_file_missing` checks that the data item is cleared and the import
  node disconnected.
- Tests now cover `(x, y)`-ordered variables, 2-D coordinates and several
  import nodes (`synthetic_grid.test.py`, `custom_tree.test.py`).
- `black --check` passes on the whole repository and `ruff` finds no
  unused imports or names; the trailing spaces and the stray space in
  `suggested_step :` are gone.
- `develop.blend`, `resolution.blend` and their `.blend1` backups are no
  longer tracked and are listed in `.gitignore`.
- The manifest's empty `wheels = []` is intended: `build_extension.yml`
  fills it at build time with `update_wheels.py`.

Resolved on 2026-11-17 (section 1, and what it touched):

- **Apply Material.** The operator has a docstring and resolves its own
  defaults: no properties means the panel's "Datacube Texture" node. The
  Datacube Texture node has the same button, enabled once its texture is
  written. The variable's material goes into the first slot instead of
  a new slot per click. The material is built by
  `shader_utils.texture_material`, which shares the Attribute + Min/Max +
  Map Range block with `volume_material` (`_range_nodes`). A missing node,
  object or texture is reported instead of raising (was a crash). The
  `create_Shader_nodes` helper and the `basic_shader_nodes` /
  `VOLUME_MATERIAL_*` constants are gone.
- **The panel no longer rebakes on a variable change.**
  `DatacubeGrid.needs_bake` compares the object name, the linked
  coordinates (`baked_coords`) and the slicing, so only the coordinate
  drop-downs and the step rebake the grid. A variable change relinks the
  texture and swaps the material directly (`_follow_variable_material`).
  This also fixes the material lagging one variable behind, since the old
  rebake ran before the texture was relinked.
- **A failed panel bake no longer raises** out of the property callback:
  `_bake_ui_grid` catches the `RuntimeError` (was a crash).
- **`DatacubeSlice`** keeps a range along a 1-D coordinate, by index
  (First/Last) or by value (Minimum/Maximum), shows what it keeps, and is
  listed as "Slice Range" in the Selection menu. `record_selector` merges
  a range with a stride on the same dimension, so Slice, Subsample and
  Resolution combine in any order.
- **Texture sub-menu** renamed to `BlenderNCNodeTexture` /
  `NODE_MT_category_blendernc_texture`.
- **Datacube Volume.** Unevenly spaced and curvilinear horizontal
  coordinates are resampled onto a regular grid by nearest neighbour, and
  the node, status bar and log say so. Descending coordinates are flipped.
  An evenly spaced vertical coordinate sets the voxel height, with CF
  `positive = "down"` pointing down, and Vertical scale multiplies it.
  Deleting the node deletes its VDB folder once no Volume reads from it.
  An unsaved file shows a warning on the node. "Lock range" keeps the
  stored range, and the range takes one pass over a lazy array instead of
  two. "Animate along" lists the dims left after slicing.
- **The volume no longer rebakes on a variable change.** Like the grid, it
  is placed again only when its coordinates change:
  `volume_utils.placement_key` digests the layout, the sizes and the
  coordinate values of the volume's axes, stored as `baked_placement`.
  When the tree changes and the key is unchanged (another variable, another
  index of a Select over time), `bake_volume(..., keep_placement=True)`
  rewrites the values only: it reuses the cached placement, swaps the
  material and reports no notes.
- **The volume keeps the user's transform.** The node records the placement
  it applied last (`placed_location`, `placed_scale`), and
  `volume_utils.place_object` applies the user's move, rotation and scale
  on top of the new one, for every bake, the "Bake Volume" button and
  Vertical scale included. Volumes baked before have no recorded placement
  and are placed afresh once.
- **Coords and Variable outputs follow the dataset.**
  `node_utils.sync_string_outputs` makes a node's outputs one string socket
  per name: outputs still listed keep their links, the others are removed
  (was: appended forever, the "Output sockets accumulate" item). Datacube
  Coords and Datacube Variable use it, and `create_datastruct` refreshes
  the nodes after an Import node whose file changed (they kept reading the
  released dataset). The Variable node has one output per variable up to
  `MAX_VARIABLE_OUTPUTS` (10); with more, a drop-down and a single
  `"Variable"` output, kept when another variable is picked.
  `DatacubeVariable.pick` returns the output carrying a variable, which the
  panel links to the Datacube Texture node in either mode.
- **Datacube Animate Texture works like Datacube Texture.** Both derive from
  `nodes.PointTextureNode`: the attribute is written as soon as the node
  updates (for the animation, the frame shown), `written` and `message`
  are kept, a new or unlinked variable removes the old attribute, a refused
  variable is reported on the node and logged, and the node has the "Apply
  Material" button. The animation stores the range of the first frame it
  loads (honouring "Lock range"); `write_frame`, called by
  `bNC_update_attributes` on every frame, leaves it alone. The animated
  dimension is found by `utils.animation_dim`, preferring the dims the grid
  was baked on. "Lock range", `grid_material` and the operator accept both
  node types (`TEXTURE_NODE_IDNAMES`).
- **Section 3 design work.** The panel's callbacks, the tree it builds
  (`build_ui_tree`, was `decorators._create_UI_nodes`) and
  `use_import_node` live in `ui.py`; `utils.py` no longer imports
  `panels_draw`, and the `UI_*_NODE` labels sit in `node_utils.py` next to
  `UI_NODE_TREE`, used by `panels_draw.py` too.
  `check_if_node_tree_exists` is gone: the panel path calls
  `update_datacube_file_UI`, the Import node loads its own path
  (`DatacubeImport.load`), and the import operator resolves its node
  explicitly. The panel's import node is only ever given the panel's path,
  so the operator sets that path for it instead of writing both.
  `create_nodes` returns a new mapping and leaves its input alone. The
  panel's axis items come from `coordinate_items`, not from editing
  `get_dims` output. The panel draws the Resolution node's step, and the
  scene's `step` mirror, `update_step_UI` and the panel-step handler are
  gone (keyframes on the old panel step are dropped; keys on the node's
  step are applied by `bNC_apply_animated_steps`). The helpers that need
  no Blender moved to `blendernc.core` (`dataset`, `slicing`, `grid`,
  `fields`, `volume`); `utils.py` went from 1822 to about 680 lines and
  `volume_utils.py` from about 1080 to about 500. `blendernc/__init__.py`
  imports the add-on only when registering, so `blendernc.core` imports
  without Blender, and `tests/unit/test_core.py` tests it under `pytest`.
- **Section 4 cleanup.** The no-op `preferences.addons.get(...)` in
  `blendernc/__init__.py` and the root `__main__` block (which registered
  and unregistered at once) are gone. The panel path describes a datacube
  file or pattern, not "Folder with assets blend files". `register` and
  `unregister` return nothing. The Resolution node reads its dataset with
  `get_dataset`. `find_common_name` uses snake_case and a `zip` over
  consecutive names (same results), `name_match` lost its `pass` branch,
  and `get_datacube_path` has a numpydoc docstring.
  `is_single_input_linked` says what it does. `draw_var_and_coords`
  counts the Coords outputs without building a list, and no longer fails
  when the node is missing (was in section 2). The manifest asks for
  Blender 5.2.0. The removed `addon_updater` is no longer excluded in
  `.coveragerc`, `.pre-commit-config.yaml`, `.codeclimate.yml`, the lint
  workflow or mocked in `docs/source/conf.py`.
- **Dropped:** playing "Current frame" volumes without BlenderNC
  installed is not a supported setup.
- `Material.use_nodes`, deprecated in Blender 5.2, is no longer set.
- `DatacubeVariable.update` uses `NO_SELECTION` instead of `"No var"`.
- Tests: Apply Material from the panel and from a node, the variable
  change without a rebake, a failed panel bake, eleven Slice tests
  (`tests/slice.test.py`) and twenty-one new Volume tests for placement,
  range, dims, files, refreshing the values and keeping the user's
  transform.

Resolved on 2026-11-25:

- **Datacube Slice slices a datacube too.** Its input
  (`bNCVariableOrDatacubeSocket`, still named `"Variable"` for scripts)
  takes a variable or a datacube, and the output is of the same type. The
  node decides which links it keeps (`DatacubeSlice.accepts_link`, read by
  `decorators._accepts_link`), so nodes saved with a string input take
  datacubes too. The range is recorded the same way; after a datacube it
  reaches the Coords and Variable nodes after the Slice, so a grid baked
  from those coordinates is cropped like the variable and the texture fits
  it. A linked 1-D coordinate is sliced along itself: the node stores it in
  `datacube_coords`, starting from its full range, and hides the
  drop-down. Tests in `tests/slice.test.py`: the output following the
  input, other links removed, a node saved with a string input, a
  coordinate sliced along itself, a grid cropped by a sliced coordinate,
  the range reaching variables and coordinates, a cropped grid and texture
  rebaked when the range widens, and Resolution combining in either order.
- **The grid no longer drops the slicing of its first inputs.**
  `is_single_input_linked` copied each linked input's data item in turn,
  so the grid kept the last input's `slicing` only: a range on the X
  coordinate was lost when Y came from a Coords node before the Slice, or
  Z from a variable that never went through it. The decorator now hands
  every input's `slicing` to `DatacubeGrid.merge_input_slicings`, which
  uses `core.merge_slicings`: records shared before a branch are kept
  once, then what each input added after it, in socket order. Other
  nodes keep the last input's, so a texture still reads its variable's
  slicing. Two new tests in `tests/slice.test.py`.

Resolved on 2026-11-26:

- **Unstructured grids bake about 3.6 times faster.**
  `utils.build_triangle_mesh` wrote positions through `vertices.co` and
  corners through `loops.vertex_index`. Blender sets both item by item
  even from a float32/int32 buffer: for a million points and two
  million triangles they took 0.5 s of a 0.66 s bake (Blender 5.2). They
  now go through the `position` and `.corner_vert` attributes, which
  `foreach_set` fills with one copy; `.corner_vert` is internal, so
  `_write_corner_verts` falls back to `loops.vertex_index` if it goes
  away. `polygons.loop_start` (90 ms) and `update(calc_edges=True)`
  (70 ms) have no faster route and stay. Rule for new code: write mesh
  data through `mesh.attributes[...].data.foreach_set` with a
  contiguous, native-endian float32/int32 array. A float64, big-endian
  or strided array takes the item-by-item path (about 35 ms per million
  values against 0.14 ms).
- **Less NaN handling per animated frame.** `utils.write_point_attribute`
  zeroed NaNs with `np.nan_to_num`, which took 13.5 ms for four million
  values against 0.5 ms for the write. It now zeroes a float32 copy in
  place with `np.copyto(..., where=np.isnan(...))`, about three times
  faster. The copy stays because the values can be a view of the
  dataset. Infinities are no longer clamped to the float32 maximum.
- **Uneven vertical levels sit at their true depth.** OpenVDB voxels share
  one height, so `core.volume.vertical_placement` interpolates uneven,
  distinct levels linearly onto even steps between the top and bottom
  levels (`depth_interpolation`, applied by `Placement.apply` through
  `interpolate_levels`). Next to a missing level the nearer level is used,
  and `frame_array` now fills missing data after the placement, so
  background values are never blended in. The count follows the finest
  spacing, capped at twice the levels (`vertical_voxel_count`,
  `MAX_LEVEL_FACTOR`). The node's new "Vertical" (True depth, the default,
  or One voxel per level) and "Vertical voxels" (0 = automatic) settings
  are part of its signature and of `placement_key`, so changing them
  rebakes and places the volume again. Tests in `tests/unit/test_core.py`
  and `tests/volume.test.py`.
- **Volume grids have a zero background** (`volume_utils.BACKGROUND`), not
  the field minimum. Missing data is still written as inactive voxels, but
  Blender's render-time interpolation blended the voxels next to it towards
  the minimum, which gave values inside the colour range that are not in
  the data (a fringe along land and the sea floor). With zero, the blend
  of a variable that stays above zero drops below the minimum and the
  clamped Map Range gives it no density.
- **Volume files hold a mask grid**, `<variable>_mask`
  (`core.volume.mask_grid_name`): 1 where there is data, 0 where it is
  missing (infinite values and curvilinear columns outside the data
  included). It is left to the user; the assigned material does not read
  it. `write_vdb` takes a dict of named grids, ready for a vector grid.
  Known limit, checked with Cycles and EEVEE renders: for a variable that
  crosses zero, land surrounded by data (islands, below the sea floor)
  renders as solid with the default material, since zero maps to a
  density; the docs show the Attribute and Multiply nodes that remove it.
  Tests `test_missing_data_is_masked` and `test_frame_grids_mask_missing_data`.
- **The mask grid was scrambled after true-depth interpolation.**
  `interpolate_levels` leaves the frame with odd strides (neither C nor
  Fortran order), `astype` kept them for the mask, and openvdb's
  `copyFromArray` reads the buffer in C order whatever the strides: same
  voxel count as the values, but in the wrong places, with a different
  extent and more leaves. `frame_grids` now returns a C-order mask and
  `write_vdb` makes every array C-contiguous float32 before writing. Tests
  `test_mask_lines_up_after_true_depth` and
  `test_frame_grids_are_c_contiguous_after_true_depth`.

Resolved on 2026-12-05:

- **BlenderNC trees are no longer lost on save.** Blender does not save a
  node group without users, and a BlenderNC tree has none unless a node
  editor shows it: the 3D view panel's `BLENDERNC` tree and trees made by
  scripts were dropped on save (checked headless in Blender 5.2), while
  the grids they baked stayed. A tree now gets a fake user once it has
  made something: `node_utils.keep_tree_on_save` runs after a grid bake
  (`operators._record_bake`), a volume bake and a texture write
  (`PointTextureNode._write_texture`). A tree that made nothing is still
  not saved. The tree records that it got the fake user
  (`BlenderNCNodeTree.fake_user_given`), so a fake user the user removes
  stays removed and later bakes leave it that way. The node tree guide
  explains this instead of asking users to tick the fake user by hand.
  Tests in `tests/save_tree.test.py`: a grid, texture, volume and panel
  bake each give the fake user, an unused tree gets none, a removed one
  stays removed, and after saving and opening the file the trees that made
  something are back and the others are gone.
- **A texture node no longer rewrites what the mesh already holds.**
  Picking a variable in the 3D view panel wrote it 8 times on a 1000 x
  1000 grid, once per update reaching the texture node, and an update with
  nothing changed wrote it again. `PointTextureNode` now stores a key of
  what it wrote (`_write_key`, `nodes.py:919`): object, mesh, vertex
  count, variable, dataset, slicing, animation step and the "Lock range"
  setting. A write whose key matches, with the attribute still on the
  mesh at full length (`_holds`), is skipped. A panel click now writes
  once, and picking another variable takes about 12 ms instead of 29 ms
  from a local file; a large or remote variable gains more, since each
  write read it again. The update cascade was left for later (resolved on
  2026-12-06, below).
  Tests: `test_6e_variable_change_writes_texture_once`
  (`ui_panel.test.py`) and `test_texture_update_without_change_skips_write`
  (`synthetic_grid.test.py`).
- **Animated textures skip the steps they already show.** `write_frame`
  (`nodes.py:1033`) uses the same key, with the step shown
  (`core.fields.animation_step`). Stepping through frames 0 to 9 of a
  5-step variable now writes 5 times instead of 10, and rendering three
  frames writes 4 times (3 frames and the restored one) instead of 7, since
  `frame_change_pre` and `render_pre` no longer both write. With "Lock
  range" off, playback keeps the range while a tree update recomputes it
  from the frame shown; a key written by playback carries `VALUES_ONLY`
  (`nodes.py:999`) so a later update still writes the range. Tests:
  `test_animate_texture_skips_steps_already_shown` and
  `test_animate_texture_unlocked_range_follows_update_not_playback`.
- **BlenderNC nodes only go in BlenderNC trees.** `bNCNodeDefault.poll`
  (`nodes.py:106`) refuses other trees, and every node class now lists the
  mixin before `bpy.types.Node`: `bpy.types.Node` has its own `poll`,
  which hid the mixin's when it came first. A script could add BlenderNC
  nodes to a geometry or shader node group before. `get_all_nodes_by_idname`
  (`node_utils.py:66`), which the frame handlers call on every frame, now
  skips trees that are not `BlenderNCNodeTree`. Test:
  `test_other_trees_refuse_blendernc_nodes` (`create_nodes.test.py`).
- **Curvilinear and scattered-point queries use every core.** The
  `cKDTree.query` calls of `curvilinear_placement`
  (`core/volume.py:730-731`) and `_local_spacing` (`core/points.py:128`)
  pass `workers=-1`. On a 10-core Mac, placing a 1000 x 1000 curvilinear
  grid went from 2.47 s to 0.61 s and the spacing of 1 million scattered
  points from 4.10 s to 0.94 s, with identical results. Triangulating those
  points went from 11.2 s to 8.0 s; the rest is Qhull, which runs on one
  core.
- **Unlinking the panel's import node no longer crashes Blender.**
  `disconnect_links` took a list of the tree's links, then removed those
  on the node. Removing a link updates the tree at once: the Resolution
  node, left without input, clears its outputs and with them its links to
  Coords and Variable, which were still in the list, and the loop then
  read `link.from_node` on freed links. Picking a missing file in the 3D
  view panel after a valid one did this, and `import_xarray.test.py`
  crashed Blender in 2 of 6 runs. `node_utils.remove_links`
  (`node_utils.py:346`) now looks the links up again after each removal,
  and `disconnect_links`, `delete_link` and
  `decorators.flush_pending_unlinks`, which looped the same way, use it.
  `import_xarray.test.py` then passed 15 runs out of 15. Test:
  `test_remove_links_reads_live_links_only` (`link_nodes.test.py`), which
  checks with `as_pointer` that every link `match` sees is still in the
  tree; the old loop showed it 2 freed links.

Resolved on 2026-12-06:

- **Each node is updated once per change.** Every node's `update` ended
  with `refresh_downstream`, and Blender also runs `update` on every node
  of the tree after each link edit, so a node was updated once per path
  reaching it. `refresh_downstream` (`nodes.py:139`) now pushes only when
  what the nodes after it read has changed. `output_state`
  (`nodes.py:114`) gives that as a string, one line per output (name,
  type and value) and one for the data item (dataset, whether it is
  loaded, slicing). An object output also gives its data and vertex
  count. The Debug node shows the linked node's summary and pushed state,
  and whether they still match (`_draw_push_state`, `nodes.py:1332`). The state of the
  last push is kept on the node (`pushed_state`), not in a module cache.
  Undo and file loads then restore it with the rest of the tree, and a
  new node, or a tree deleted and made again, always pushes. The grid and
  volume bake operators call `forget_pushed_state` before `update`
  (`operators.py:293, 354`), since a rebake can keep the object, mesh and
  vertex count and still needs the texture rewritten. Measured as in
  section 9, wrapping every node's `update` with a timer that leaves out
  nested updates (medians of 6):

  | Interaction | Before | After |
  | --- | --- | --- |
  | Panel: pick another variable, 1000 x 1000 grid | 7.7 ms, 1.8 ms in repeats | 5.7 ms, none |
  | Tree: link a Debug node, nothing downstream changes | 6.7 ms, 4.7 ms in repeats | 1.8 ms, 0.04 ms |
  | Tree: Select index (texture rewrites) | 2.4 ms | 2.6 ms |
  | Tree: Slice range (texture and volume rebake) | 152 ms | 141 ms |

  A panel pick used to update the texture node 8 times and the grid 5
  times, and a link edit the texture node 8 times; every node is now
  updated once (the volume twice when it rebakes, once by the operator).
  Tests: `test_link_edit_updates_texture_once`, which sees 5 updates
  without the check, and `test_rebake_with_same_coords_rewrites_texture`,
  which fails without `forget_pushed_state`, as does
  `test_scattered_points_max_edge_rebakes` (`synthetic_grid.test.py`);
  `test_debug_shows_summary_and_pushed_state` (`custom_tree.test.py`).

- **A volume frame needs about half the memory.** Measured with
  `tracemalloc` on a 400 x 300 x 50 float32 frame. Peak memory went from
  4.25 to 2.25 frames without resampling, from 4.25 to 3.0 for a
  curvilinear grid with a reversed vertical axis, and from 9.5 to 4.5 in
  True depth mode (levels doubled). For the global 1/12° frame of 4320 x
  2041 x 50 (1.8 GB) that is about 4 GB instead of 7.5 GB, and 8 GB
  instead of 17 GB. The written grids are bit-identical.
  - `frame_values` (`core/volume.py:289`) makes one C-order float32 copy
    and turns infinities into NaN in place.
  - `frame_grids` (`core/volume.py:327`) takes the mask from one `isnan`
    and puts the background in the frame in place, instead of
    `nan_to_num` and a contiguous copy.
  - `interpolate_levels` (`core/volume.py:557`) fills one C-contiguous
    array in slabs along x of about `SLAB_BYTES` (64 MB). Its copies now
    scale with a slab, so a frame smaller than one slab peaks as before.
  - The curvilinear gather and `np.take` still make one copy each.

  Tests: `test_interpolate_levels_in_slabs_matches_one_pass`.
- **An all-frames volume bake reads the variable once.** `bake_range` was
  called once per bake. That one call reduced the whole dask-backed
  variable, and the frame loop then read it all again. Counting the values
  read through a lazy 12 x 20 x 300 x 400 array gave 2.00 times the
  variable, with one chunk per frame or a single chunk. The loop of
  `bake_volume` (`volume_utils.py:521`) now feeds each frame to a
  `core.volume.FrameRange` (`core/volume.py:261`) while the frame is in
  memory. The frame goes in before the placement, so values the
  resampling leaves out still count. `bake_range` (`volume_utils.py:134`)
  then writes the range once, after the loop, and the same count gives
  1.00 times. "Lock range" is unchanged: `locked_range` returns the stored
  range and nothing is computed. "Current frame" mode writes one frame and
  still reads the whole variable for the range. The range is now taken in
  float32, the precision of the VDB files.
- **`finite_range` skips infinities.** `max(skipna=True)` skips NaN but
  not infinity, so a single infinite value gave a `(0, 0)` range. It now
  masks them first (`core/volume.py:360`), as the VDB files do.

  Tests for both: `test_finite_range_skips_infinities`,
  `test_frame_range_over_all_frames_is_the_variable_range` and
  `test_frame_range_counts_values_the_placement_leaves_out`
  (`tests/unit/test_core.py`), and `test_sequence_range_covers_every_frame`
  and `test_live_range_covers_every_frame` (`tests/volume.test.py`).
- **pre-commit.ci commits no longer fail "Lint Commit Messages".** The
  autoupdate body has one line per hook with two URLs (137 characters in
  `97bb529`). The action (`wagoid/commitlint-github-action@v6`) bundles
  commitlint 19, whose `body-max-line-length` counts those lines against
  the 100-character limit; the local pre-commit hook has commitlint 21,
  which passes them, so only CI failed. `firstParent: true` is not an
  input of the action (every run warned about it), so each push whose
  range held the bot commit linted it again: its branch, the merge to
  `master` (`400ede3`) and `master` merged into `unstructured`
  (`0e858d7`). `commitlint.config.mjs` replaces `.commitlintrc.yml`,
  because `ignores` takes a function and the action only loads JavaScript
  configs written as ES modules. It ignores messages starting with
  `ci(pre-commit.ci):`, which covers the autoupdate and autofix messages
  of `.pre-commit-config.yaml`; the rules are unchanged, and
  `firstParent` is gone from the workflow. Checked with commitlint 19.8.1
  and 21.2.3: the bot commit and the range of the failed `master` push
  pass, a 120-character body line without a URL still fails under
  `chore:`, and an unknown type still fails.
- **The unit tests of `blendernc.core` run in CI.** The `unit` job of
  `.github/workflows/test.yml` (Python 3.13, after the same `pre_job`
  skip check as the Blender tests) installs `requirements.txt`, the
  pinned versions the extension ships, plus pytest, and runs
  `python -m pytest`. Besides numpy, xarray and scipy, the tests need
  dask: without it `test_finite_range_skips_infinities` fails on
  `.chunk()` (`test_core.py:596`). In a clean Python 3.13 venv installed
  the same way, the 61 tests pass in 20 s.
- **Section 4 dead code.** The copies of `clamp_index_range`,
  `value_index_range`, `format_coord_value`, `_decode_selector` and
  `parse_slicing` left in `utils.py` are gone, with the
  `SLICING_FIELD_SEP` and `SLICING_RECORD_SEP` imports only they used and
  the empty "Surface dimensions" banner; every caller already imported
  them from `core.slicing`. `core.grid.find_coord_matches`, called only by
  its unit test, is gone with that test and the `combinations` and `prod`
  imports.
- **Names follow the convention.** Every function name is now
  snake_case: `get_2d_coords` and `stack_2d_coords` (were `get_2D_...`
  and `stack_2D_...`), the handlers `bnc_update_attributes`,
  `bnc_update_volumes` and `bnc_apply_animated_steps` (were `bNC_...`),
  `initialize_bnc_datastructs` (was `initialize_BNC_...`), and the five
  panel callbacks in `ui.py`, whose `_UI` suffix is now `_ui`. The data
  item class `BNC_data` is now `BNCData`. None of them is stored in .blend
  files: handlers are registered at each start, and a node's data items
  are stored under the `BNC_datastructs` property, which keeps its name
  (see section 4). A file saved before the rename opens with its data
  items intact. Earlier entries keep the old names.
