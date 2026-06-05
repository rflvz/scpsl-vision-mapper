"""Render the topological graph in real time.

DNT-487. Adapts the pure ``TopologicalGraph`` into NetworkX and draws it
(matplotlib or Pygame — decided at integration). This is an outer-layer adapter:
the domain graph never imports this module.
"""

from __future__ import annotations

from scpsl_vision.domain.topology.graph import TopologicalGraph


def render(graph: TopologicalGraph) -> None:
    """Draw/update the live graph visualization.

    TODO(DNT-487): build NetworkX graph from domain model and render.
    """
    raise NotImplementedError("DNT-487: implement live graph rendering")
