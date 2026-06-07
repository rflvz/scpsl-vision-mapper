"""Render the topological graph in real time.

DNT-487. Adapts the pure ``TopologicalGraph`` into NetworkX and draws it
(matplotlib or Pygame — decided at integration). This is an outer-layer adapter:
the domain graph never imports this module.
"""

from __future__ import annotations

import networkx as nx

from scpsl_vision.domain.topology.graph import TopologicalGraph


def render(graph: TopologicalGraph) -> None:
    """Draw/update the live graph visualization.

    This intentionally uses matplotlib lazily so importing the module remains
    cheap in headless test environments.
    """
    import matplotlib.pyplot as plt

    nx_graph = to_networkx(graph)
    labels = nx.get_node_attributes(nx_graph, "label")
    edge_labels = nx.get_edge_attributes(nx_graph, "direction")
    pos = nx.spring_layout(nx_graph, seed=42) if nx_graph.nodes else {}
    plt.clf()
    nx.draw(nx_graph, pos, labels=labels, with_labels=True, node_size=1800)
    nx.draw_networkx_edge_labels(nx_graph, pos, edge_labels=edge_labels)
    plt.pause(0.001)


def to_networkx(graph: TopologicalGraph) -> nx.DiGraph:
    """Convert the pure domain graph to a NetworkX directed graph."""
    nx_graph = nx.DiGraph()
    for node in graph.nodes:
        nx_graph.add_node(
            node.id,
            room_type=node.room_type.value,
            label=f"{node.id}:{node.room_type.value}",
        )
    for edge in graph.edges:
        nx_graph.add_edge(edge.source, edge.target, direction=edge.direction.value)
    return nx_graph
