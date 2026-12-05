import json

from wohnungsakte import evaluation, llm


def test_to_documents_groups_by_type_and_split():
    names = ["a", "b", "c", "d", "e", "f"]
    types = ["kaufvertrag", "kaufvertrag", "ignorieren", "mietvertrag", "mietvertrag", "mietvertrag"]
    splits = [False, False, False, False, False, True]  # f starts a second Mietvertrag
    assert evaluation.to_documents(names, types, splits) == [
        {"item_id": "kaufvertrag", "pages": ["a", "b"]},
        {"item_id": "mietvertrag", "pages": ["d", "e"]},
        {"item_id": "mietvertrag", "pages": ["f"]},
    ]


def test_score():
    s = evaluation.score([
        {"expected": "kaufvertrag", "predicted": "kaufvertrag", "quality_ok": True},
        {"expected": "kaufvertrag", "predicted": "mietvertrag", "quality_ok": True},
        {"expected": "mietvertrag", "predicted": "mietvertrag", "quality_ok": False},
    ])
    assert s["accuracy"] == 0.667
    assert s["false_retakes"] == 1
    assert s["per_type"]["kaufvertrag"] == {"n": 2, "correct": 1}
    assert s["confusions"] == {"kaufvertrag -> mietvertrag": 1}


def test_run_writes_result_file(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    (tmp_path / "photos").mkdir()
    for n in ("1.jpg", "2.jpg"):
        (tmp_path / "photos" / n).write_bytes(b"x")
    evaluation.save_labels([{"item_id": "kaufvertrag", "pages": ["1.jpg"]},
                            {"item_id": "mietvertrag", "pages": ["2.jpg"]}])
    monkeypatch.setattr(llm, "check_quality", lambda imgs: llm.Quality(pages=[llm.PageQuality(page=1, ok=True, problem="")]))
    monkeypatch.setattr(llm, "classify", lambda imgs, opts: llm.Classification(item_id="kaufvertrag", confidence=0.8, reason="x"))

    out = evaluation.run()
    data = json.loads(out.read_text())
    assert data["summary"]["accuracy"] == 0.5
    assert evaluation.history()[0]["summary"]["documents"] == 2
