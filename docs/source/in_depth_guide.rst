.. _in_depth_guide:

In-Depth Guide
##############

WIP

.. _datacube_coords_and_variable:

Datacube Coords and Datacube Variable
=====================================

Both nodes take the ``xarray datacube`` output of a **Datacube Import**
node and list what the dataset holds as string outputs that you link to
other nodes.

* **Datacube Coords** has one output per coordinate.
* **Datacube Variable** has one output per data variable, named after it,
  as long as the dataset has at most 10 variables. With more, the node
  shows a **Select Variable** drop-down and a single ``Variable`` output
  carrying the variable picked. Picking another keeps that output and its
  links, so the nodes after it switch to the new variable.

Linking another dataset, or pointing the Import node at another file,
replaces the outputs with the new dataset's names. An output whose name is
in both datasets keeps its links; the others are removed with their links.
A file that cannot be opened leaves the outputs as they were.

.. TODO: screenshot of a Datacube Variable node with one output per
   variable next to one with the drop-down and its single Variable output.
   Save as docs/images/variable_node.png and uncomment:

   .. image:: ../images/variable_node.png
      :width: 60%
      :alt: Datacube Variable node with one output per variable and with a
            drop-down

.. _datacube_slice:

Datacube Slice
==============

The **Datacube Slice** node keeps a range of positions along one
coordinate of a variable or of a whole datacube: a latitude band, the upper
levels of the ocean, a few steps of a time series. You find it under
**Add > Selection > Slice Range** in the BlenderNC node editor.

Its input takes either a variable or a datacube, and its output is of the
same kind; the input's label and colour show which one is linked.

**A variable**
   Link a variable output, from a **Datacube Variable** node for example;
   the ``Variable`` output carries the sliced variable to a **Datacube
   Volume**, **Texture** or **Select** node. The coordinates are left whole,
   so use it on dimensions the grid does not show, such as depth or time.

   A coordinate output of a **Datacube Coords** node is sliced along
   itself: the node picks that coordinate, starting from its full range,
   and hides the coordinate drop-down. Linking a sliced ``X`` to the X
   input of a **Datacube Grid** crops the grid along X.

**A datacube**
   Link the ``xarray datacube`` output of a **Datacube Import** or
   **Resolution** node, then link the node's ``xarray datacube`` output to
   **Datacube Coords** and **Datacube Variable** nodes. Every coordinate and
   variable after the node is sliced, so a **Datacube Grid** baked from
   those coordinates covers only the range kept, and a texture of a variable
   from the same Slice node fits it. Use it to crop a region.

The grid keeps a range from any of its inputs, so its other coordinates and
its Z variable may come from nodes before the Slice node. Linking a datacube
in place of a variable, or the other way round, replaces the output and
removes its links; the coordinate and bounds are kept.

Pick the coordinate and choose how to give the range with **Slice by**:

**Index**
   **First** and **Last** are positions along the coordinate, counted from
   0 on the full coordinate as in **Datacube Select**, and both are kept.
   Bounds in the wrong order are swapped, and **Last** is clamped to the
   coordinate size.

**Value**
   **Minimum** and **Maximum** are in the coordinate's units, for example
   -30 to 30 for latitude; every position whose value lies between them is
   kept. Dates cannot be typed this way, so slice a time coordinate by
   index.

Picking a coordinate sets the bounds to its whole extent. Below them the
node shows the values and positions kept, or why nothing is sliced: a 2D
coordinate, or no value in the range.

The range combines with a **Subsample** or **Resolution** step on the same
dimension, in whichever order the nodes come: slicing positions 2 to 7 of a
coordinate subsampled by 2 keeps positions 2, 4 and 6.

.. TODO: screenshot of the Datacube Slice node in Value mode, between a
   Datacube Variable and a Datacube Volume node, showing the summary line.
   Save as docs/images/slice_node.png and uncomment:

   .. image:: ../images/slice_node.png
      :width: 60%
      :alt: Datacube Slice node

.. TODO: screenshot of a Datacube Slice node fed a datacube, between a
   Datacube Import node and Datacube Coords and Variable nodes, with the
   grid baked from the sliced coordinates in the 3D view.
   Save as docs/images/slice_node_datacube.png and uncomment:

   .. image:: ../images/slice_node_datacube.png
      :width: 100%
      :alt: Datacube Slice node cropping a datacube before a Datacube Grid

.. _unstructured_grids:

Unstructured grids
==================

Some models store their values at scattered points rather than on a grid
of rows and columns. FESOM and ICON ocean output, for example, has a single
horizontal dimension, often ``ncells`` or ``nod2``, and locates each value
with two 1D coordinates over it:

.. code-block:: text

   float thetao(time, depth, ncells) ;
       thetao:coordinates = "lat lon" ;
   double lat(ncells) ;
   double lon(ncells) ;

The **Datacube Grid** node recognises this layout when the coordinates
linked to **X** and **Y** are 1D and share their dimension. Instead of a
grid of rows and columns, it bakes one vertex per point, in the order of
the points, so vertex ``i`` is cell ``i``, and joins the vertices with
triangles.

Baking the points
-----------------

1. Link a **Datacube Import** node to a **Datacube Coords** node.
2. Link ``lon`` to **X** and ``lat`` to **Y** of a **Datacube Grid** node.
   **Z** is optional; any coordinate or variable linked to it must span the
   points only, such as a bathymetry ``depth(ncells)``.
3. Press **Bake Grid**.

Longitudes and latitudes are recognised by their name (containing ``lon``
or ``lat``), their ``standard_name`` or their units (``degrees_east``,
``degrees_north``). They are triangulated on the sphere, so evenly spread
points stay evenly spread up to the poles. The mesh is still laid out
flat, longitude along X and latitude along Y. Other coordinates, such as
``x`` and ``y`` in metres, are triangulated in their own plane.

A triangulation covers the whole area around the points, so it would also
bridge continents, islands and the outside of a regional domain. The
node drops every triangle whose longest edge is more than **Max Edge**
times the spacing of the points around it, measured to their 6 nearest
neighbours. **Max Edge** appears on the node once X and Y share a
dimension, and changing it bakes the grid again. Raise it if gaps open
in the ocean; lower it if triangles still cross land. 0 keeps every
triangle.

.. TODO: screenshot of the node tree (Import, Coords, Variable, two
   Select nodes, Grid with Max Edge, Datacube Texture) next to the baked
   FESOM ocean mesh in the 3D view, continents open.
   Save as docs/images/unstructured_grid.png and uncomment:

   .. image:: ../images/unstructured_grid.png
      :width: 100%
      :alt: Datacube Grid baked from lon(ncells) and lat(ncells)

Colouring the points
--------------------

A texture on scattered points has one dimension, the points':

* **Datacube Texture** writes a field over ``ncells``. Pick the time and
  the depth first with **Datacube Select** nodes, e.g. ``thetao`` at
  ``time = 0`` and ``depth = 0`` for the surface temperature.
* **Datacube Animate Texture** animates a field with one more dimension,
  e.g. ``thetao`` at ``depth = 0``, which is ``(time, ncells)``.
* **Datacube Resolution** strides the points too: a step of 3 keeps every
  third point, and the grid is triangulated again.

Then press **Apply Material** to colour the mesh. Values are stored on
the vertices, so colours blend smoothly across each triangle.

Limitations
-----------

* Laid out flat, the mesh has a thin gap along the antimeridian (±180°)
  and a small hole at the poles, where triangles would wrap around.
* Cell bounds (``lon_bnds``, ``lat_bnds``) and UGRID connectivity are not
  used: the triangles join the points themselves.
* **Datacube Volume** refuses scattered points, since voxels need a
  regular grid. Use a Datacube Grid and a Datacube Texture node instead.

.. _datacube_volume:

Datacube Volume
===============

The **Datacube Volume** node turns a 3D or 4D variable into a Blender
*Volume* object, so a field with depth (ocean temperature, cloud water,
a time series stacked into a cube) can be rendered as voxels instead of a
surface. The variable is written to `OpenVDB <https://www.openvdb.org/>`_
files with the ``openvdb`` module that ships with Blender; no extra
package is needed.

You find the node under **Add > Grid > Datacube Volume** in the BlenderNC
node editor.

.. TODO: screenshot of the Datacube Volume node in the node editor, linked
   from a Datacube Variable node, showing all its settings.
   Save as docs/images/volume_node.png and uncomment:

   .. image:: ../images/volume_node.png
      :width: 60%
      :alt: Datacube Volume node

Connecting the node
-------------------

Link the variable output of a **Datacube Variable** node (or of a
**Datacube Select**, **Slice**, **Subsample** or **Resolution** node in
between) to
the ``Variable`` input, then press **Bake Volume**. The node creates the
Volume object and exposes it on its ``Object`` output.

How dimensions become voxels
----------------------------

The two horizontal dimensions (``lon``/``lat``, ``x``/``y`` and similar
names) become the voxel x and y axes. What happens to the remaining
dimensions depends on the variable:

=====================  ==================================================
Variable dimensions    Result
=====================  ==================================================
(x, y)                 Refused: use a **Datacube Texture** node.
(x, y, z)              One static volume, z running upwards.
(x, y, time)           One static *space-time cube*, time running upwards.
(x, y, z, time)        A volume animated along time, z running upwards.
More than 4            Refused: pick a slice with **Datacube Select**.
=====================  ==================================================

.. TODO: screenshot of a space-time cube baked from an (x, y, time)
   variable, next to the Datacube Grid baked from the same coordinates.
   Save as docs/images/volume_space_time_cube.png and uncomment:

   .. image:: ../images/volume_space_time_cube.png
      :width: 100%
      :alt: Space-time cube of a 3D variable

Settings
--------

**Volume name**
   Name of the Volume object to create or update. An existing object of
   another type (a mesh, for instance) is never overwritten.

**Animate along**
   Dimension spread over frames. *Auto* animates the time dimension of a
   4D variable and nothing for a 3D one. *None (static)* never animates,
   so a 4D variable is refused until a level is selected. Choosing a
   dimension explicitly lets you, for example, animate an (x, y, time)
   variable along time; each frame is then a one-voxel-thick slab. Only
   the dimensions left after the tree's slicing are listed.

**Frames**
   Only used when a dimension is animated.

   * *Bake all frames* writes one VDB file per step, and Blender plays them
     as a volume sequence: frame 0 shows the first step and the last step
     holds afterwards. Playback and rendering need no add-on, so this mode
     suits render farms. It takes the most disk space and bake time; use
     **Datacube Subsample** or **Datacube Resolution** to make it lighter.
   * *Current frame* writes only the step shown, and rewrites it whenever
     the frame changes. It uses little disk space, but BlenderNC must be
     installed wherever the scene is played or rendered.

**Vertical**
   How unevenly spaced vertical levels, such as the stretched depth levels
   of an ocean model, become voxels (see `Placement`_).

   * *True depth* (the default) places each level at its height, so a
     layer of 10 m looks ten times thinner than a layer of 100 m.
   * *One voxel per level* stacks the levels one voxel each, whatever
     their spacing, so thin surface layers stay as visible as the deep
     ones.

**Vertical voxels**
   Only shown in *True depth* mode, and only used when the levels are
   unevenly spaced: the number of voxels along the vertical axis. At *0*,
   the finest spacing between levels sets the voxel height, up to twice as
   many voxels as levels. Ask for more when thin layers matter; each voxel
   adds a full horizontal layer to every file.

**Vertical scale**
   Multiplies the numeric vertical coordinate (see `Placement`_); without
   one, such as the time axis of a space-time cube, it is the height of one
   voxel. Changing it moves and stretches the object without writing the
   files again.

**VDB folder**
   Where the files are written. The default, ``//blendernc_vdb/``, is a
   folder next to the ``.blend`` file. Each node writes into its own
   sub-folder and removes the files of its previous bake there.
   Deleting the node deletes its sub-folder too, unless a Volume still
   reads files from it; the Volume object stays in the scene when the node
   is deleted, so its files are kept.

   While the ``.blend`` file has never been saved, the files go to
   Blender's temporary folder, which Blender deletes when it quits. The
   node shows a warning; save the file and bake again to keep them.

.. TODO: screenshot or short GIF of an animated (x, y, z, time) volume
   playing back in the viewport.
   Save as docs/videos/volume_animation.gif and uncomment:

   .. image:: ../videos/volume_animation.gif
      :width: 100%
      :alt: Animated volume

Placement
---------

The voxels are placed on the coordinates, so the volume lines up with a
**Datacube Grid** baked from the same coordinates:

* **Evenly spaced** horizontal coordinates set the object's location (the
  first value) and scale (the spacing). A descending coordinate, such as
  latitude from 90 to -90, is flipped so the scale stays positive.
* **Unevenly spaced** coordinates are resampled onto as many evenly spaced
  values over the same extent; each voxel takes the value at the nearest
  original position.
* **Curvilinear** coordinates (2D longitude and latitude, as in rotated or
  ocean-model grids) are resampled onto a regular grid over their extent,
  with as many points per axis as the original. Each voxel column takes
  the nearest original column, and columns outside the data stay empty.
  2D coordinates that only change along their own axis are used directly.

Horizontal resampling picks values; it never averages them. The node lists
what was resampled below its button, and the same note goes to the status
bar and the log.

An evenly spaced numeric vertical coordinate places the voxels the same
way, multiplied by **Vertical scale**. A coordinate marked
``positive = "down"`` (CF depth or pressure) is turned around, so deeper
levels sit lower, below zero.

OpenVDB voxels all have the same height, so unevenly spaced levels cannot
be used as they are. In *True depth* mode (see **Vertical** above) they are
resampled onto evenly spaced heights between the top and bottom levels,
each voxel blending linearly the two levels around it. Next to missing
data, such as the sea floor, a voxel takes the nearer level instead, so
the data reaches half way to the first missing level. The note on the node
gives the number of voxels and their height. For example, levels at 0, 10,
50 and 300 m give 8 voxels, about 43 m high; set **Vertical voxels** to 31
for 10 m voxels. In *One voxel per level* mode, and for levels that repeat
a value, each level is one voxel of height **Vertical scale**. Dates (the
time axis of a space-time cube) always give one voxel per step.

.. TODO: two screenshots of the same ocean volume with stretched depth
   levels, one in True depth mode and one in One voxel per level mode.
   Save as docs/images/volume_true_depth.png and
   docs/images/volume_one_voxel_per_level.png and uncomment:

   .. image:: ../images/volume_true_depth.png
      :width: 49%
      :alt: Volume at true depth

   .. image:: ../images/volume_one_voxel_per_level.png
      :width: 49%
      :alt: Volume with one voxel per level

.. note::
   With depths in metres and horizontal coordinates in degrees, the volume
   is far taller than it is wide. Set a small **Vertical scale**, such as
   0.001, to flatten it.

Rebaking
--------

The volume follows the node tree. Changing the slicing upstream, the
variable, **Animate along**, **Frames**, **Vertical** or **Vertical voxels**
writes its files again automatically. Every bake uses new file names, because Blender keeps VDB
grids in memory by file path and would otherwise keep showing the old data.

Like the grid, the volume is only *placed* again when its coordinates
change: a **Slice**, **Subsample** or **Resolution** node on one of its
axes, another **Animate along** that changes which dimensions form the
volume, or another **Vertical** or **Vertical voxels**. Picking another variable, or another index of a **Select** along a
dimension the volume does not show (a time step, a level), only rewrites
the values and swaps the material to the new variable's, and the notes
are not reported again.

Moving, rotating or scaling the Volume object is kept through every bake,
including **Bake Volume** and a change of **Vertical scale**. BlenderNC
remembers the placement it applied last and applies your transform on top
of the new one. With the same coordinates nothing moves. After a **Slice**,
the slice lands where that part of the volume was, and after a
**Subsample** your scale along that axis grows with the voxel size. To put
the volume back on its coordinates, delete the Volume object and bake
again.

Material
--------

Each VDB file holds two grids: ``<variable>``, the values, and
``<variable>_mask``, which is 1 where the variable has data and 0 where it
is missing (land, the sea floor, outside a curvilinear grid). Both are
listed in the **Grids** panel of the Volume object's data properties, and
an *Attribute* node, a **Volume to Mesh** modifier or Geometry Nodes can
read either one by name.

Each bake assigns a material called ``<variable> volume``: an
*Attribute* node reads the values, a *Map Range* node maps them from the
object's ``Min value`` to ``Max value`` custom properties onto 0 to 1, and
the result drives the density of a *Principled Volume*. Colour, emission,
the density multiplier and the mask are left for you to set.

Missing values are written as empty voxels holding zero, the grids'
*background*. When Blender renders, it blends each sample from the voxels
around it, so next to missing data real values blend towards zero. For a
variable that stays above zero, such as salinity or a temperature in
kelvin, that blend soon falls below **Min value**. The Map Range clamps it,
so it gets no density and the edge stays sharp.

.. note::
   For a variable that crosses zero, such as a velocity or an anomaly, zero
   lies inside the range, so missing data gets the density of a zero value.
   Land surrounded by data, such as an island or everything below the sea
   floor, then renders as solid in Cycles and EEVEE. To keep it empty,
   multiply the density by the mask: add an *Attribute* node reading
   ``<variable>_mask`` and a *Math* node set to *Multiply* between the
   *Map Range* and the *Principled Volume*.

.. note::
   The *Principled Volume* also multiplies its density by the grid named in
   its **Density Attribute** field, ``density`` by default. If your variable
   is called ``density``, clear that field, or the density is multiplied by
   the variable's raw values.

The range is computed over the whole variable at bake time. With the
scene's **Lock range** setting on (node editor sidebar, *BlenderNC* tab,
*Settings*), a rebake keeps the range already stored on the object, so the
colour scale stays fixed and the variable is not read twice.

.. TODO: screenshot of the "<variable> volume" material in the shader
   editor. Save as docs/images/volume_material.png and uncomment:

   .. image:: ../images/volume_material.png
      :width: 100%
      :alt: Default volume material
