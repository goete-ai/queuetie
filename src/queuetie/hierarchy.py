"""Organizational parentage, deliberately independent of scheduling edges.

The catalogue is a flat set of stable identities; parent pointers form a forest.
Validation and traversal are iterative, with no nesting limit or Python recursion.
"""
from __future__ import annotations
from .errors import TaskError, require


def index_parents(tasks):
    """Validate live references/cycles and return detached adjacency/depth indexes.

    O(V) time and space: each item has at most one parent. A missing parent is
    rejected rather than inferred from ID spelling, group, prose, or dependencies.
    Archived definitions are historical; they are revalidated on restoration.
    """
    parents = {ident: task.parent for ident, task in tasks.items()}
    children = {ident: [] for ident in tasks}
    for ident, parent in parents.items():
        require(parent is None or parent in tasks,
                f'{ident}: unknown or removed parent {parent}; choose a live parent or clear the relationship',
                details={'task': ident, 'parent': parent, 'relationship': 'parent'})
        if parent is not None:
            children[parent].append(ident)
    depths = {}
    for root in tasks:
        if root in depths:
            continue
        chain, active = [], {}
        current = root
        while current is not None and current not in depths:
            if current in active:
                cycle = chain[active[current]:] + [current]
                raise TaskError('parenthood cycle: ' + ' -> '.join(cycle),
                                details={'relationship': 'parent', 'cycle': cycle})
            active[current] = len(chain)
            chain.append(current)
            current = parents[current]
        depth = -1 if current is None else depths[current]
        for ident in reversed(chain):
            depth += 1
            depths[ident] = depth
    return parents, children, depths


def resolve_parent(tracker, parent):
    """Authoring accepts aliases, but persists only an existing canonical identity."""
    if parent is None:
        return None
    parent = tracker.resolve_id(parent)
    require(parent in tracker.tasks, f'unknown or removed parent {parent}', code='unknown_identity')
    return parent


def walk_tree(tracker, root=None):
    """Yield (ID, relative depth) in catalogue-stable preorder without recursion."""
    roots = [root] if root is not None else [i for i, p in tracker.parents.items() if p is None]
    stack = [(i, 0) for i in reversed(roots)]
    while stack:
        ident, depth = stack.pop()
        yield ident, depth
        stack.extend((i, depth + 1) for i in reversed(tracker.children[ident]))


def tree_status(tracker, root=None):
    """Return a flat JSON-safe preorder, even beyond the JSON encoder depth limit.

    This is an organizational view of all live items (including done/optional
    work), never a recommendation or a dependency traversal.
    """
    if root is not None:
        root = tracker.resolve_id(root)
        require(root in tracker.tasks, f'unknown or removed tree root {root}', code='unknown_identity')
    from .disposition_inspection import inspection_planning
    from .inventory import count_dispositions, eligibility_fields
    rows = []
    for ident, depth in walk_tree(tracker, root):
        task = tracker.tasks[ident]
        rows.append({'task': ident, 'title': task.title, 'parent': task.parent,
                     'disposition': task.disposition, **inspection_planning(tracker, ident),
                     'delivery_membership': tracker.delivery_membership(ident),
                     **eligibility_fields(tracker, ident),
                     'children': list(tracker.children[ident]), 'depth': depth,
                     'state': 'done' if task.done else 'pending',
                     'optional': task.group in tracker.optional_groups, 'model_override': task.model_override})
    return {'view': 'tree', 'root': root, 'items': rows, 'total': len(rows),
            'disposition_counts': count_dispositions(tracker.tasks[r['task']] for r in rows),
            'roots': [r['task'] for r in rows if r['depth'] == 0]}


# Presentation only, never a limit on stored parentage or iterative traversal.
# Repeating all ancestor indentation for N items in a chain emits O(N**2) spaces,
# including on every mutation that regenerates TODO. Keep shallow output intact;
# deeper rows name their exact depth and parent instead of silently flattening.
MAX_TEXT_INDENT_DEPTH = 16


def text_tree_layout(depth, parent):
    """Return bounded indentation plus an exact annotation for compacted rows.

    A subtree's depth is relative to its requested root, matching tree JSON.
    The parent remains the actual canonical identity in the full forest.
    """
    indent = '  ' * min(depth, MAX_TEXT_INDENT_DEPTH)
    annotation = f' (depth {depth}; parent {parent})' if depth > MAX_TEXT_INDENT_DEPTH else ''
    return indent, annotation
