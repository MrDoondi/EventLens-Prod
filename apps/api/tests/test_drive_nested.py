from __future__ import annotations

from unittest.mock import MagicMock, patch

from app.integrations.google_drive import (
    DRIVE_FOLDER_MIME,
    DRIVE_IMPORT_MAX_DEPTH,
    list_drive_folders,
    list_drive_images,
)


def _drive_response(files: list[dict], *, next_page: str | None = None) -> MagicMock:
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "files": files,
        "nextPageToken": next_page,
    }
    return response


def test_list_drive_images_includes_nested_folders_up_to_depth() -> None:
    # root (depth 0): img_a + folder_a
    # folder_a (depth 1): img_b + folder_b
    # folder_b (depth 2): img_c + folder_c
    # folder_c (depth 3): img_d + folder_d
    # folder_d (depth 4): img_e  — beyond max depth 3, not visited
    pages = {
        "root": [
            {"id": "img_a", "name": "a.jpg", "mimeType": "image/jpeg", "size": "10"},
            {"id": "folder_a", "name": "A", "mimeType": DRIVE_FOLDER_MIME},
            {
                "id": "shortcut",
                "name": "skip",
                "mimeType": "application/vnd.google-apps.shortcut",
            },
        ],
        "folder_a": [
            {"id": "img_b", "name": "b.jpg", "mimeType": "image/jpeg", "size": "11"},
            {"id": "folder_b", "name": "B", "mimeType": DRIVE_FOLDER_MIME},
        ],
        "folder_b": [
            {"id": "img_c", "name": "c.png", "mimeType": "image/png", "size": "12"},
            {"id": "folder_c", "name": "C", "mimeType": DRIVE_FOLDER_MIME},
        ],
        "folder_c": [
            {"id": "img_d", "name": "d.webp", "mimeType": "image/webp", "size": "13"},
            {"id": "folder_d", "name": "D", "mimeType": DRIVE_FOLDER_MIME},
        ],
        "folder_d": [
            {"id": "img_e", "name": "e.jpg", "mimeType": "image/jpeg", "size": "14"},
        ],
    }

    def fake_get(url, params=None, headers=None, timeout=None):  # noqa: ANN001
        q = (params or {}).get("q", "")
        for folder_id, files in pages.items():
            if f"'{folder_id}' in parents" in q:
                return _drive_response(files)
        return _drive_response([])

    with patch("app.integrations.google_drive.httpx.get", side_effect=fake_get):
        found = list_drive_images("token", "root", max_depth=DRIVE_IMPORT_MAX_DEPTH)

    ids = {f.id for f in found}
    assert ids == {"img_a", "img_b", "img_c", "img_d"}
    assert "img_e" not in ids
    assert "shortcut" not in ids


def test_list_drive_images_respects_max_files_across_folders() -> None:
    pages = {
        "root": [
            {"id": "img_1", "name": "1.jpg", "mimeType": "image/jpeg", "size": "1"},
            {"id": "sub", "name": "Sub", "mimeType": DRIVE_FOLDER_MIME},
        ],
        "sub": [
            {"id": "img_2", "name": "2.jpg", "mimeType": "image/jpeg", "size": "2"},
            {"id": "img_3", "name": "3.jpg", "mimeType": "image/jpeg", "size": "3"},
        ],
    }

    def fake_get(url, params=None, headers=None, timeout=None):  # noqa: ANN001
        q = (params or {}).get("q", "")
        for folder_id, files in pages.items():
            if f"'{folder_id}' in parents" in q:
                return _drive_response(files)
        return _drive_response([])

    with patch("app.integrations.google_drive.httpx.get", side_effect=fake_get):
        found = list_drive_images("token", "root", max_files=2, max_depth=3)

    assert len(found) == 2
    assert found[0].id == "img_1"
    assert found[1].id == "img_2"


def test_list_drive_images_depth_zero_is_direct_children_only() -> None:
    pages = {
        "root": [
            {"id": "img_a", "name": "a.jpg", "mimeType": "image/jpeg", "size": "10"},
            {"id": "folder_a", "name": "A", "mimeType": DRIVE_FOLDER_MIME},
        ],
        "folder_a": [
            {"id": "img_b", "name": "b.jpg", "mimeType": "image/jpeg", "size": "11"},
        ],
    }

    def fake_get(url, params=None, headers=None, timeout=None):  # noqa: ANN001
        q = (params or {}).get("q", "")
        for folder_id, files in pages.items():
            if f"'{folder_id}' in parents" in q:
                return _drive_response(files)
        return _drive_response([])

    with patch("app.integrations.google_drive.httpx.get", side_effect=fake_get):
        found = list_drive_images("token", "root", max_depth=0)

    assert [f.id for f in found] == ["img_a"]


def test_list_drive_folders_builds_nested_paths_and_sorts() -> None:
    files = [
        {"id": "c", "name": "Ceremony", "parents": ["b"]},
        {"id": "z", "name": "Zebra", "parents": ["my-drive"]},
        {"id": "b", "name": "Wedding", "parents": ["my-drive"]},
        {"id": "p", "name": "Portraits", "parents": ["c"]},
    ]

    with patch(
        "app.integrations.google_drive.httpx.get",
        return_value=_drive_response(files),
    ):
        found = list_drive_folders("token")

    by_id = {f.id: f for f in found}
    assert by_id["b"].path == "Wedding"
    assert by_id["b"].depth == 0
    assert by_id["c"].path == "Wedding / Ceremony"
    assert by_id["c"].depth == 1
    assert by_id["p"].path == "Wedding / Ceremony / Portraits"
    assert by_id["p"].depth == 2
    assert by_id["z"].path == "Zebra"
    assert [f.path for f in found] == [
        "Wedding",
        "Wedding / Ceremony",
        "Wedding / Ceremony / Portraits",
        "Zebra",
    ]


def test_list_drive_folders_orphan_parent_is_top_level() -> None:
    files = [
        {
            "id": "shared",
            "name": "Shared Album",
            "parents": ["someone-elses-drive"],
        },
        {"id": "rootish", "name": "My Events"},
    ]

    with patch(
        "app.integrations.google_drive.httpx.get",
        return_value=_drive_response(files),
    ):
        found = list_drive_folders("token")

    by_id = {f.id: f for f in found}
    assert by_id["shared"].path == "Shared Album"
    assert by_id["shared"].depth == 0
    assert by_id["rootish"].path == "My Events"
    assert by_id["rootish"].depth == 0
