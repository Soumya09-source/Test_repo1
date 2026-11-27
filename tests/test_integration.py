from fastapi.testclient import TestClient

from src.main import PROJECT_ROOT, create_app


def test_api_task_filter_and_sort_order(tmp_path):
    with TestClient(create_app(tmp_path / "integration.db")) as client:
        first = client.post("/tasks", json={"title": "First"}).json()
        second = client.post("/tasks", json={"title": "Second"}).json()
        client.post(f"/tasks/{first['id']}/complete")

        assert [task["title"] for task in client.get("/tasks?sort=asc").json()] == [
            "First",
            "Second",
        ]
        assert [
            task["title"] for task in client.get("/tasks?completed=true").json()
        ] == ["First"]


def test_api_completed_filter_returns_only_completed_tasks(tmp_path):
    with TestClient(create_app(tmp_path / "filter.db")) as client:
        completed = client.post("/tasks", json={"title": "Done"}).json()
        client.post("/tasks", json={"title": "Still open"})
        client.post(f"/tasks/{completed['id']}/complete")

        assert [
            task["title"] for task in client.get("/tasks?completed=true").json()
        ] == ["Done"]


def test_api_rejects_nonpositive_task_id(tmp_path):
    with TestClient(create_app(tmp_path / "ids.db")) as client:
        assert client.get("/tasks/0").status_code == 422


def test_delete_removes_only_the_requested_task(tmp_path):
    with TestClient(create_app(tmp_path / "delete.db")) as client:
        first = client.post("/tasks", json={"title": "Keep"}).json()
        second = client.post("/tasks", json={"title": "Remove"}).json()

        response = client.delete(f"/tasks/{second['id']}")

        assert response.status_code == 204
        assert [task["id"] for task in client.get("/tasks").json()] == [first["id"]]


def test_relative_database_path_uses_project_configuration(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)

    create_app()

    assert (PROJECT_ROOT / "data" / "tasks.db").exists()
    assert not (tmp_path / "data" / "tasks.db").exists()


def test_api_supports_description_only_updates(tmp_path):
    with TestClient(create_app(tmp_path / "update.db")) as client:
        task = client.post("/tasks", json={"title": "Task"}).json()

        response = client.put(
            f"/tasks/{task['id']}", json={"description": "New description"}
        )

        assert response.status_code == 200
        assert response.json()["description"] == "New description"


def test_api_task_pagination_returns_the_requested_page(tmp_path):
    with TestClient(create_app(tmp_path / "pages.db")) as client:
        client.post("/tasks", json={"title": "First"})
        client.post("/tasks", json={"title": "Second"})
        client.post("/tasks", json={"title": "Third"})

        page = client.get("/tasks?sort=desc&limit=1&offset=1")

        assert [task["title"] for task in page.json()] == ["Second"]
