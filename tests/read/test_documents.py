import json

import pytest
from click.testing import CliRunner

from kaiten_cli import cli
from kaiten_cli.read import KaitenAdapter


UID = "a3f7c2d1-84e5-4b2a-9c6f-1d2e3f4a5b6c"
URL = f"https://example.kaiten.ru/documents/d/{UID}"
PATH = f"/documents/{UID}"


def paragraph(text):
    return {"type": "paragraph", "content": [{"type": "text", "text": text}]}


@pytest.fixture
def view(local_store, fake_api, monkeypatch):
    def invoke(reply, reference=UID, *options):
        adapter = KaitenAdapter(local_store, **fake_api({PATH: reply}))
        monkeypatch.setattr(cli, "KaitenAdapter", lambda store: adapter)
        return CliRunner().invoke(cli.kaiten, ["documents", "view", reference, *options])
    return invoke


def test_reads_formatted_body_as_text_and_json(view, fake_api):
    row = {"type": "table_row", "content": [
        {"type": "table_cell", "content": [paragraph("A")]},
        {"type": "table_cell", "content": [paragraph("B")]},
    ]}
    body = {"type": "doc", "content": [
        {"type": "paragraph", "content": [
            {"type": "text", "text": "Часть ", "marks": [{"type": "strong"}]},
            {"type": "text", "text": "строки"}, {"type": "hard_break"},
            {"type": "text", "text": "Сайт", "marks": [{"type": "link", "attrs": {"href": "https://example.org"}}]},
        ]},
        {"type": "bullet_list", "content": [{"type": "list_item", "content": [paragraph("пункт")]}]},
        {"type": "table", "content": [row, row]},
        {"type": "image", "attrs": {"src": "https://example.org/image.png", "alt": "Схема"}},
        {"type": "image", "attrs": {"src": "https://example.org/file?signature=SECRET"}},
    ]}
    expected = "Часть строки\nСайт (https://example.org)\n- пункт\nA | B\nA | B\n[Схема] (https://example.org/image.png)\n[image]"
    for data, reference, options in [
        (json.dumps(body), URL + "?from=share#heading", ("--json",)),
        (body, UID.upper(), ()),
    ]:
        result = view({"uid": UID, "title": "Инструкция", "data": data}, reference, *options)
        assert result.exit_code == 0, result.output
        if options:
            assert json.loads(result.output)["data"] == {"uid": UID, "title": "Инструкция", "url": URL, "text": expected}
        else:
            assert result.output == "Инструкция\n\n" + expected + "\n"
    assert [(c["method"], c["path"], c["params"]) for c in fake_api.calls()] == [("GET", PATH, {})] * 2


@pytest.mark.parametrize("reference", [
    "https://other.kaiten.ru/documents/d/" + UID, URL.replace("https:", "http:"),
    URL.replace("example.", "user@example."), URL.replace("/d/", "/"),
    URL + "/comments", "99", "https://[broken",
])
def test_bad_reference_never_sends_request(view, fake_api, reference):
    result = view({}, reference, "--json")
    assert result.exit_code == 1
    assert json.loads(result.output)["error"]["code"] in {"document_invalid", "forbidden"}
    assert fake_api.calls() == []


@pytest.mark.parametrize("reply,code", [
    ({"status": 403}, "forbidden"), ({"status": 404}, "not_found"),
    ({"uid": UID, "title": "Title", "data": "bad"}, "bad_json"),
    ({"uid": UID, "title": "Title"}, "bad_json"),
    ({"uid": UID, "title": "Title", "data": {"type": "doc", "content": [None]}}, "bad_json"),
    ({"uid": "other", "title": "Title", "data": None}, "bad_json"),
])
def test_document_failures_use_error_envelope(view, reply, code):
    result = view(reply, UID, "--json")
    assert result.exit_code == 1
    assert json.loads(result.output)["error"]["code"] == code


def test_unsaved_document_has_empty_text_and_plain_output_is_terminal_safe(view):
    result = view({"uid": UID, "title": "Empty\x1b", "data": None})
    assert result.exit_code == 0 and result.output == "Empty\n"
