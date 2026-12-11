"""
Service-level validation helpers for activity dependencies.
Prevents self-loops, cross-project links, and circular dependency graphs.
"""
from collections import deque
from typing import Dict, List
from sqlalchemy.orm import Session
from backend.models_db import Activity, ActivityDependency


class CircularDependencyError(ValueError):
    """Raised when adding an activity dependency would create a cycle."""


def validate_and_create_dependency(
    db: Session,
    project_id: int,
    predecessor_activity_id: int,
    successor_activity_id: int,
    dependency_type: str = "FS",
    lag_working_days: int = 0,
) -> ActivityDependency:
    """
    Validate Finish-to-Start dependency rules and persist the edge only if acyclic.
    Raises ValueError / CircularDependencyError on invalid input.
    """
    if dependency_type != "FS":
        raise ValueError(f"Unsupported dependency_type '{dependency_type}'. Only 'FS' is supported initially.")

    if predecessor_activity_id == successor_activity_id:
        raise CircularDependencyError("An activity cannot depend on itself.")

    pred = db.query(Activity).filter(Activity.id == predecessor_activity_id).first()
    succ = db.query(Activity).filter(Activity.id == successor_activity_id).first()
    if not pred or not succ:
        raise ValueError("Both predecessor and successor activities must exist.")
    if pred.project_id != project_id or succ.project_id != project_id:
        raise ValueError("Dependencies cannot cross project boundaries.")

    # Build adjacency list of existing edges in this project: predecessor -> [successors]
    existing_edges = (
        db.query(ActivityDependency)
        .filter(ActivityDependency.project_id == project_id)
        .all()
    )
    adj: Dict[int, List[int]] = {}
    for edge in existing_edges:
        adj.setdefault(edge.predecessor_activity_id, []).append(edge.successor_activity_id)

    # If predecessor_activity_id is reachable from successor_activity_id, adding pred -> succ forms a cycle
    queue = deque([successor_activity_id])
    visited = set()
    while queue:
        current = queue.popleft()
        if current == predecessor_activity_id:
            raise CircularDependencyError(
                f"Adding dependency {predecessor_activity_id} -> {successor_activity_id} creates a circular dependency."
            )
        if current in visited:
            continue
        visited.add(current)
        for nxt in adj.get(current, []):
            if nxt not in visited:
                queue.append(nxt)

    dep = ActivityDependency(
        project_id=project_id,
        predecessor_activity_id=predecessor_activity_id,
        successor_activity_id=successor_activity_id,
        dependency_type=dependency_type,
        lag_working_days=lag_working_days,
    )
    db.add(dep)
    db.flush()
    return dep
