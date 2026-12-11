from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import main
from app.db import get_db
from app.generation import practice as generation
from app.models import Document
from app.routers import practice

CHUNKS = [
    {"text": "UDP is connectionless.", "metadata": {"document_id": "d1", "source": "net.pdf", "page": 2, "chunk": 0}},
    {"text": "UDP has a checksum.", "metadata": {"document_id": "d1", "source": "net.pdf", "page": 3, "chunk": 1}},
]


def node(key, label, sources=("S1",)):
    return generation.MapNodeDraft(id=key, label=label, note=f"About {label}.", source_ids=list(sources))


def edge(a, b, label="leads to"):
    return generation.MapEdgeDraft(source=a, target=b, label=label)


def draft(nodes, edges, root="n1"):
    return generation.MapDraft(title="  Transport   layer ", root=root, nodes=nodes, edges=edges)


def build(map_draft, count=10):
    with patch.object(generation, "generate_structured", return_value=map_draft):
        return generation.generate_concept_map(CHUNKS, count, None)


def test_valid_map_is_kept_with_sources_filtered():
    result = build(draft(
        [node("n1", "UDP", ("S1", "S9")), node("n2", "Checksum"), node("n3", "Connectionless")],
        [edge("n1", "n2", "has a"), edge("n1", "n3", "is")],
    ))
    assert result["root"] == "n1"
    assert [n["id"] for n in result["nodes"]] == ["n1", "n2", "n3"]
    assert result["nodes"][0]["source_ids"] == ["S1"]
    assert result["title"] == "Transport layer"
    assert len(result["sources"]) == 2


def test_bad_edges_duplicates_and_orphans_are_removed():
    result = build(draft(
        [node("n1", "UDP"), node("n2", "Checksum"), node("n3", "Ports"), node("n4", "Island"), node("n5", "udp")],
        [edge("n1", "n2"), edge("n2", "n1", "again"), edge("n1", "n1"), edge("n1", "nope"), edge("n1", "n3"), edge("n4", "n5")],
    ))
    assert [n["id"] for n in result["nodes"]] == ["n1", "n2", "n3"]
    assert [(e["source"], e["target"]) for e in result["edges"]] == [("n1", "n2"), ("n1", "n3")]


def test_unknown_root_falls_back_to_most_connected_node():
    result = build(draft(
        [node("n1", "A node"), node("n2", "Hub node"), node("n3", "Third node")],
        [edge("n1", "n2"), edge("n2", "n3")], root="missing"))
    assert result["root"] == "n2"


def test_long_labels_are_shortened():
    result = build(draft(
        [node("n1", "x" * 80), node("n2", "Short"), node("n3", "Other")],
        [edge("n1", "n2", "y" * 80), edge("n1", "n3")]))
    assert len(result["nodes"][0]["label"]) <= generation.MAX_LABEL
    assert len(result["edges"][0]["label"]) <= generation.MAX_EDGE_LABEL


def test_map_too_small_to_use_is_an_error():
    with pytest.raises(RuntimeError):
        build(draft([node("n1", "UDP"), node("n2", "Checksum")], [edge("n1", "n2")]))


@pytest.fixture
def client():
    session = next(main.app.dependency_overrides[get_db]())
    session.add(Document(id="d1", filename="net.pdf", pages=3, chunks=2, owner="local"))
    session.commit()
    with patch.object(practice, "gather_chunks", return_value=CHUNKS):
        yield TestClient(main.app)


def test_endpoint_saves_the_map_and_has_no_attempts(client):
    map_draft = draft(
        [node("n1", "UDP"), node("n2", "Checksum"), node("n3", "Ports")],
        [edge("n1", "n2"), edge("n1", "n3")])
    with patch.object(generation, "generate_structured", return_value=map_draft):
        response = client.post("/practice/map", json={"document_ids": ["d1"], "count": 8})

    assert response.status_code == 200
    saved = response.json()
    assert saved["kind"] == "map" and saved["content"]["root"] == "n1"
    assert client.get("/usage").json()["used"] == 1
    assert client.post(f"/practice/{saved['assessment_id']}/attempts", json={}).status_code == 400
    assert client.get(f"/practice/{saved['assessment_id']}").json()["content"]["nodes"][0]["label"] == "UDP"


def test_endpoint_refunds_and_hides_errors_when_generation_fails(client):
    with patch.object(generation, "generate_structured", side_effect=RuntimeError("secret detail")):
        response = client.post("/practice/map", json={"document_ids": ["d1"]})
    assert response.status_code >= 400
    assert "secret detail" not in response.text
    assert client.get("/usage").json()["used"] == 0


def test_endpoint_rejects_out_of_range_count(client):
    assert client.post("/practice/map", json={"document_ids": ["d1"], "count": 2}).status_code == 422
    assert client.post("/practice/map", json={"document_ids": ["d1"], "count": 99}).status_code == 422
