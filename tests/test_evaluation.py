import pytest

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
    monkeypatch.setattr(llm, "classify", lambda imgs, opts, *_: llm.Classification(item_id="kaufvertrag", confidence=0.8, reason="x"))

    out = evaluation.run()
    data = json.loads(out.read_text())
    assert data["summary"]["accuracy"] == 0.5
    assert evaluation.history()[0]["summary"]["documents"] == 2


def test_suggestions_only_for_open_photos_and_failures_stay_open(tmp_path, monkeypatch):
    from wohnungsakte import evaluation, llm

    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    evaluation.photos_dir().mkdir(parents=True)
    for n in ("1.jpg", "2.jpg", "3.jpg", "4.jpg"):
        (evaluation.photos_dir() / n).write_bytes(n.encode())
    evaluation.save_labels([{"item_id": "kaufvertrag", "pages": ["1.jpg"]}])
    evaluation.save_ignored({"2.jpg"})

    def classify(images, options, *_):
        if images == [b"4.jpg"]:
            raise RuntimeError("API down")
        assert "versteigerung" in options and "hv_schreiben" in options
        return llm.Classification(item_id="versteigerung", confidence=.9, reason="Bezirksgericht")

    monkeypatch.setattr(llm, "classify", classify)
    assert evaluation.suggest() == (1, 1)
    assert evaluation.load_suggestions() == {"3.jpg": "versteigerung"}
    monkeypatch.setattr(llm, "classify", lambda images, options, *_: pytest.fail("3.jpg is done") if images == [b"3.jpg"]
                        else llm.Classification(item_id="hv_schreiben", confidence=.9, reason="HV"))
    assert evaluation.suggest() == (1, 0)  # only the failed one again
    assert evaluation.load_suggestions() == {"3.jpg": "versteigerung", "4.jpg": "hv_schreiben"}
