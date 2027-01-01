"""Checks that the Cypher matches how jQAssistant models Java code.

The tool tests use canned rows, so they can't notice a query that never matches.
"""

import re

import pytest

from codegraph_mcp.cypher import queries

ALL_QUERIES = {
    name: value
    for name, value in vars(queries).items()
    if name.isupper() and isinstance(value, str)
}

NODE = r"\((?P<{0}>[^()]*)\)"
INVOKES = re.compile(
    NODE.format("left")
    + r"\s*(?P<arrow><?-\[[^\]]*\bINVOKES\b[^\]]*\]->?)\s*"
    + NODE.format("right")
)


def method_variables(cypher: str) -> set[str]:
    return set(re.findall(r"\((\w+):Method\b", cypher))


@pytest.mark.parametrize("name", [n for n, c in ALL_QUERIES.items() if "INVOKES" in c])
def test_invokes_links_methods_only(name):
    # jQAssistant records (:Method)-[:INVOKES]->(:Method). A Type never has one.
    cypher = ALL_QUERIES[name]
    links = list(INVOKES.finditer(cypher))
    assert links, f"{name}: no INVOKES pattern recognised"
    for link in links:
        for node in (link["left"], link["right"]):
            variable, _, label = node.partition(":")
            is_method = label.startswith("Method") or (
                not label and variable.strip() in method_variables(cypher)
            )
            assert is_method, f"{name}: INVOKES touches ({node}), which is not a Method"


def test_class_layer_path_starts_from_the_methods_a_layer_class_declares():
    assert "(entry:Type)-[:DECLARES]->(:Method)-[:INVOKES*1..6]->" in queries.CLASS_LAYER_PATH
