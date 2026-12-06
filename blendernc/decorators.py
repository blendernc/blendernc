from collections import defaultdict
from functools import wraps

import bpy

from .i18n import UserMessage
from .messages import report_error
from .node_utils import node_updates_enabled, remove_links


def is_linked(update_function):
    """Run an update only when the node has at least one linked input."""

    @wraps(update_function)
    def wrapper(self, context):
        """Proceed when an input is linked; otherwise clear the node and cancel.

        ``self`` is the operator; the node it acts on is looked up by name.
        """
        node_tree = bpy.data.node_groups.get(self.node_tree)
        node = node_tree.nodes.get(self.node_name) if node_tree else None
        if node is None:
            return report_error(
                self, UserMessage("Node {node!r} not found.", node=self.node_name)
            )
        if any(input_socket.is_linked for input_socket in node.inputs):
            return update_function(self, context)
        _clear_datastruct(node.BNC_datastructs[0])
        node.outputs.clear()
        return report_error(
            self,
            UserMessage("Node has no linked inputs. Connect to bake grid."),
            "WARNING",
        )

    return wrapper


def _clear_datastruct(datastruct):
    """Reset every string field of a ``BNCData`` item.

    Parameters
    ----------
    datastruct : BNCData
        Data item attached to a node.

    Returns
    -------
    BNCData
        The same item with ``filename``, ``datafile`` and ``slicing`` set to
        empty strings.
    """
    datastruct.filename = ""
    datastruct.datafile = ""
    datastruct.slicing = ""
    return datastruct


def _clear_default_values(inputs):
    """Blank the ``default_value`` of every input socket except ``Object`` sockets.

    Parameters
    ----------
    inputs : bpy.types.NodeInputs
        Input sockets of a node.
    """
    for input_socket in inputs:
        if hasattr(input_socket, "default_value") and input_socket.bl_label != "Object":
            input_socket.default_value = ""


def _copy_datastruct(source, target):
    """Copy the string fields of one ``BNCData`` item onto another.

    Parameters
    ----------
    source : BNCData
        Item to copy from.
    target : BNCData
        Item to copy into.

    Returns
    -------
    BNCData
        ``target`` with ``filename``, ``datafile`` and ``slicing`` taken from
        ``source``.
    """
    target.filename = source.filename
    target.datafile = source.datafile
    target.slicing = source.slicing
    return target


def _update_datastruct_if_filename_exists(self, datastruct, input_socket):
    """Pull the upstream node's data item through a linked input socket.

    If the upstream node has a loaded dataset, its data item is copied onto
    ``datastruct``. Otherwise ``datastruct`` is cleared; the link stays, so
    the tree is not edited from inside ``update``.

    Parameters
    ----------
    self : bpy.types.Node
        Node that owns ``input_socket``.
    datastruct : BNCData
        Data item of ``self`` to update.
    input_socket : bpy.types.NodeSocket
        Linked input socket whose first link is inspected.

    Returns
    -------
    BNCData
        The updated (or cleared) data item.
    """
    from_node = input_socket.links[0].from_node
    datastruct_from_node = from_node.BNC_datastructs[0]
    if datastruct_from_node.filename in datastruct_from_node.dict:
        return _copy_datastruct(datastruct_from_node, datastruct)
    # Keep the link: it becomes useful again once the upstream file loads.
    return _clear_datastruct(datastruct)


def _update_data_in_link(self, datastruct, input_socket):
    """Propagate data item and socket value from the upstream node of a link.

    Parameters
    ----------
    self : bpy.types.Node
        Node that owns ``input_socket``.
    datastruct : BNCData
        Data item of ``self`` to update.
    input_socket : bpy.types.NodeSocket
        Linked input socket to read from.
    """
    link = input_socket.links[0]
    if hasattr(link.from_node, "BNC_datastructs"):
        _update_datastruct_if_filename_exists(self, datastruct, input_socket)
    # A node that accepts any link (Debug) can be fed a value its socket
    # cannot hold; only same-type sockets copy the value.
    if hasattr(link.from_socket, "default_value") and _compatible(link):
        input_socket.default_value = link.from_socket.default_value


def _connected_inputs(node):
    """Return the input sockets of a node that currently have a link.

    Parameters
    ----------
    node : bpy.types.Node
        Node to inspect.

    Returns
    -------
    list of bpy.types.NodeSocket
        Linked input sockets, in socket order, leaving out links the node
        does not accept (they are queued for removal).
    """
    return [
        input_socket
        for input_socket in node.inputs
        if input_socket.is_linked and _accepts_link(node, input_socket.links[0])
    ]


# Links joining sockets of different types are removed from a timer rather
# than from inside ``update``: Blender is still walking the tree when it
# calls ``update``, and editing links there is not supported. Until then the
# link is ignored, so its value is never copied.
_pending_unlinks = []


def _compatible(link):
    """True when both ends of ``link`` are sockets of the same type."""
    return link.from_socket.bl_idname == link.to_socket.bl_idname


def _accepts_link(node, link):
    """True when ``node`` keeps ``link``.

    Nodes with ``accepts_any_link`` set (the Debug node) keep every link,
    and nodes with an ``accepts_link`` method (the Slice node) decide for
    themselves; the others only keep links between sockets of the same type.
    """
    if hasattr(node, "accepts_link"):
        return node.accepts_link(link)
    return getattr(node, "accepts_any_link", False) or _compatible(link)


def _link_key(link):
    """Identify a link by tree, nodes and socket identifiers."""
    return (
        link.id_data.name,
        link.from_node.name,
        link.from_socket.identifier,
        link.to_node.name,
        link.to_socket.identifier,
    )


def flush_pending_unlinks():
    """Remove the links queued by :func:`_queue_mismatched_links`.

    Registered with ``bpy.app.timers`` so it runs once Blender has finished
    updating the tree. Timers do not run in background mode, so scripts and
    tests call it directly.

    Returns
    -------
    None
        So the timer does not repeat.
    """
    while _pending_unlinks:
        key = _pending_unlinks.pop()
        tree = bpy.data.node_groups.get(key[0])
        if tree:
            remove_links(tree, lambda link: _link_key(link) == key)
    return None


def _queue_mismatched_links(node):
    """Queue links between sockets of different types and warn once each.

    A custom node tree accepts any link, but copying an ``Object`` into a
    ``String`` socket (or the other way round) raises ``TypeError`` when the
    value is synced.

    Parameters
    ----------
    node : bpy.types.Node
        Node whose input links are checked.
    """
    for input_socket in node.inputs:
        for link in input_socket.links:
            key = _link_key(link)
            if _accepts_link(node, link) or key in _pending_unlinks:
                continue
            _pending_unlinks.append(key)
            from_socket = link.from_socket
            report_error(
                node,
                f"{node.name}: {from_socket.bl_label} output "
                f"{from_socket.name!r} cannot feed {input_socket.bl_label} input "
                f"{input_socket.name!r}; link removed.",
                "WARNING",
            )
    if _pending_unlinks and not bpy.app.timers.is_registered(flush_pending_unlinks):
        bpy.app.timers.register(flush_pending_unlinks, first_interval=0.0)


def _sync_linked_inputs(node, datastruct, connected_inputs):
    """Copy each linked input onto the node's data item, in socket order.

    Each copy replaces the previous one, so the last input's dataset and
    slicing are kept. A node with a ``merge_input_slicings`` method (the
    grid, whose inputs all shape one mesh) gets the slicing that method
    builds from every input's instead.
    """
    slicings = []
    for input_socket in connected_inputs:
        _update_data_in_link(node, datastruct, input_socket)
        slicings.append(datastruct.slicing)
    if hasattr(node, "merge_input_slicings"):
        datastruct.slicing = node.merge_input_slicings(slicings)


def is_single_input_linked(update_function):
    """Sync the node's data item with its linked inputs, then run the update.

    The data item takes the dataset and slicing of the linked inputs (see
    :func:`_sync_linked_inputs`); with no input linked, the inputs' values
    and the data item are cleared instead. The update runs in both cases,
    and is skipped only while node updates are disabled (see
    :func:`blendernc.node_utils.node_updates_enabled`).
    """

    @wraps(update_function)
    def wrapper(self, *args, **kwargs):
        """Sync the node's data item with its linked inputs, then run the update."""
        if not node_updates_enabled():
            return None
        _queue_mismatched_links(self)
        datastruct = self.BNC_datastructs[0]
        connected_inputs = _connected_inputs(self)
        _sync_linked_inputs(self, datastruct, connected_inputs)

        if not connected_inputs:
            _clear_default_values(self.inputs)
            datastruct = _clear_datastruct(datastruct)

        return update_function(self, *args, **kwargs)

    return wrapper


def initialize_bnc_datastructs(update_function):
    """Initialize a new data item before running the update function."""

    @wraps(update_function)
    def wrapper(self, context):
        """Add an empty ``BNCData`` item to the node, then run the update."""
        if hasattr(self, "BNC_datastructs"):
            item = self.BNC_datastructs.add()
            item.filename = ""
            item.datafile = ""
            item.dict = defaultdict()
            # This is a global dictionary that will store the datasets for all
            # the nodes and node_trees. It can be used to access the datasets
            # from any node or node_tree in the BlenderNC workflow.
        return update_function(self, context)

    return wrapper


def has_datastructs(update_function):
    """
    Check if the node has a BNC_datastructs attribute
    before running the update function.
    """

    @wraps(update_function)
    def wrapper(self, *args, **kwargs):
        """Run the update when a dataset is loaded; otherwise remove all outputs."""

        datastruct = getattr(self, "BNC_datastructs")[0]

        if hasattr(datastruct, "dict") and datastruct.filename:
            return update_function(self, *args, **kwargs)
        self.outputs.clear()

    return wrapper
