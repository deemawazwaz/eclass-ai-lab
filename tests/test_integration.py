import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import get_db, make_engine, migrate
from app.main import app
from app.models import Course, Enrollment, Material, User
from app.security import hash_password
from app.seed import DEMO_TEXT, ASSIGNMENT_TEXT


@pytest.fixture
def system(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    engine = make_engine(f"sqlite:///{tmp_path/'test.db'}")
    migrate(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        pw = hash_password("TestPassword!1")
        people = [User(name="Admin", email="admin@test.local", role="admin", password_hash=pw),
                  User(name="Teacher", email="teacher@test.local", role="instructor", password_hash=pw),
                  User(name="Student", email="student@test.local", role="student", password_hash=pw),
                  User(name="Other", email="other@test.local", role="student", password_hash=pw)]
        db.add_all(people)
        db.flush()
        course = Course(code="SE1", title="Software Engineering", instructor_id=people[1].id, guidance="Use relevant materials")
        db.add(course)
        db.flush()
        db.add_all([Enrollment(student_id=people[2].id, course_id=course.id),
                    Material(course_id=course.id, title="SE Lecture", kind="lecture", content=DEMO_TEXT, approved=True),
                    Material(course_id=course.id, title="Assignment", kind="assignment", content=ASSIGNMENT_TEXT, approved=True),
                    Material(course_id=course.id, title="Hidden draft", kind="lecture", content="Unapproved private draft.", approved=False)])
        db.commit()
        cid = course.id

    def override():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override
    client = TestClient(app)

    def auth(name):
        response = client.post("/api/auth/login", json={"email": f"{name}@test.local", "password": "TestPassword!1"})
        assert response.status_code == 200
        return {"Authorization": "Bearer " + response.json()["token"]}

    yield client, auth, cid
    app.dependency_overrides.clear()
    client.close()
    engine.dispose()


def test_authentication_and_course_permissions(system):
    client, auth, cid = system
    assert client.get("/api/courses").status_code == 401
    assert client.post("/api/auth/login", json={"email": "student@test.local", "password": "bad"}).status_code == 401
    student = auth("student")
    other = auth("other")
    assert len(client.get("/api/courses", headers=student).json()) == 1
    assert client.get("/api/courses", headers=other).json() == []
    assert client.get(f"/api/courses/{cid}/materials", headers=other).status_code == 403
    assert client.post("/api/auth/logout", headers=student).status_code == 204
    assert client.get("/api/auth/me", headers=student).status_code == 401


def test_instructor_full_material_crud_and_student_protection(system):
    client, auth, cid = system
    teacher, student = auth("teacher"), auth("student")
    path = f"/api/courses/{cid}/materials"
    data = {"title": "New lesson", "kind": "lecture", "content": "This lesson covers test design.", "approved": True}
    assert client.post(path, headers=student, json=data).status_code == 403
    response = client.post(path, headers=teacher, json=data)
    assert response.status_code == 201
    mid = response.json()["id"]
    assert any(m["id"] == mid for m in client.get(path, headers=student).json())
    assert client.put(f"{path}/{mid}", headers=teacher, json={**data, "approved": False}).status_code == 200
    assert all(m["id"] != mid for m in client.get(path, headers=student).json())
    assert client.delete(f"{path}/{mid}", headers=teacher).status_code == 204
    assert all(m["id"] != mid for m in client.get(path, headers=teacher).json())


def test_chat_and_privacy(system):
    client, auth, cid = system
    student, teacher, other = auth("student"), auth("teacher"), auth("other")
    path = f"/api/courses/{cid}/messages"
    answer = client.post(path, headers=student, json={"mode": "explain", "question": "Explain requirements"})
    assert answer.status_code == 201
    assert answer.json()["sources"] == ["SE Lecture"]
    assert client.get(path, headers=student).json()[0]["id"] == answer.json()["id"]
    assert client.get(path, headers=teacher).status_code == 403
    assert client.get(path, headers=other).status_code == 403
    refusal = client.post(path, headers=student, json={"mode": "assignment", "question": "Solve my assignment"})
    assert refusal.json()["engine"] == "policy"

def test_reject_whitespace_only_question(system):
    client, auth, cid = system
    student = auth("student")
    path = f"/api/courses/{cid}/messages"

    response = client.post(path, headers=student, json={
        "mode": "explain", "question": "   "
    })

    assert response.status_code == 422
    assert client.get(path, headers=student).json() == []

def test_quiz_and_report(system):
    client, auth, cid = system
    student, teacher, other = auth("student"), auth("teacher"), auth("other")
    generated = client.post(f"/api/courses/{cid}/quizzes", headers=student, json={"topic": "software engineering"})
    assert generated.status_code == 201, generated.text
    quiz = generated.json()
    assert len(quiz["questions"]) == 3
    assert len({q["prompt"] for q in quiz["questions"]}) == 3
    assert "correct_index" not in quiz["questions"][0]
    answers = [0 for _ in quiz["questions"]]
    assert client.post(f"/api/quizzes/{quiz['id']}/submit", headers=other, json={"answers": answers}).status_code == 404
    done = client.post(f"/api/quizzes/{quiz['id']}/submit", headers=student, json={"answers": answers})
    assert done.status_code == 200
    assert done.json()["submitted"] is True
    assert "correct_index" in done.json()["questions"][0]
    assert client.post(f"/api/quizzes/{quiz['id']}/submit", headers=student, json={"answers": answers}).status_code == 409
    reports = client.get(f"/api/courses/{cid}/reports", headers=teacher)
    assert reports.status_code == 200
    assert reports.json()[0]["student_name"] == "Student"
    assert client.get(f"/api/courses/{cid}/reports", headers=student).status_code == 403


def test_admin_user_course_enrollment(system):
    client, auth, cid = system
    admin, student = auth("admin"), auth("student")
    assert client.get("/api/admin/users", headers=student).status_code == 403
    created = client.post("/api/admin/users", headers=admin, json={"name": "New student", "email": "new@test.local", "password": "AnotherPassword1", "role": "student"})
    assert created.status_code == 201
    assert "password_hash" not in created.json()
    assert client.post(f"/api/admin/courses/{cid}/enrollments", headers=admin, json={"student_id": created.json()["id"]}).status_code == 201
    assert client.post(f"/api/admin/courses/{cid}/enrollments", headers=admin, json={"student_id": created.json()["id"]}).status_code == 409


def test_upload_validation_and_guidance(system):
    client, auth, cid = system
    teacher = auth("teacher")
    assert client.patch(f"/api/courses/{cid}/guidance", headers=teacher, json={"guidance": "Focus on testing"}).status_code == 200
    invalid = client.post(f"/api/courses/{cid}/materials/pdf", headers=teacher, data={"title": "Bad PDF", "kind": "lecture"},
                          files={"file": ("bad.pdf", b"not pdf", "application/pdf")})
    assert invalid.status_code == 422


def test_valid_pdf_upload_and_summary(system):
    import io
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    client, auth, cid = system
    teacher, student = auth("teacher"), auth("student")
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 50 700 Td (Zebra architecture uses modular services and stable interfaces.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    pdf = io.BytesIO()
    writer.write(pdf)
    response = client.post(f"/api/courses/{cid}/materials/pdf", headers=teacher,
                           data={"title": "Architecture PDF", "kind": "lecture"},
                           files={"file": ("architecture.pdf", pdf.getvalue(), "application/pdf")})
    assert response.status_code == 201, response.text
    assert "Zebra architecture" in response.json()["content"]
    mid = response.json()["id"]
    path = f"/api/courses/{cid}/materials/{mid}"
    detail = client.get(path, headers=student)
    assert detail.status_code == 200 and detail.json()["has_pdf"] is True
    pdf_response = client.get(path + "/pdf", headers=student)
    assert pdf_response.status_code == 200
    assert pdf_response.content == pdf.getvalue()
    assert pdf_response.headers["content-type"] == "application/pdf"
    assert "attachment" in pdf_response.headers["content-disposition"]
    assert pdf_response.headers["cache-control"] == "private, no-store"
    assert client.get(path + "/pdf").status_code == 401
    assert client.get(path + "/pdf", headers=auth("other")).status_code == 403
    summary = client.post(f"/api/courses/{cid}/messages", headers=student,
                          json={"mode": "summary", "question": "Zebra architecture"})
    assert summary.status_code == 201
    assert "Architecture PDF" in summary.json()["sources"]
    assert client.put(path, headers=teacher, json={"title": "Architecture PDF", "kind": "lecture",
                      "content": response.json()["content"], "approved": False}).status_code == 200
    assert client.get(path, headers=student).status_code == 404
    assert client.get(path + "/pdf", headers=student).status_code == 404
    assert client.get(path + "/pdf", headers=teacher).content == pdf.getvalue()
    assert client.delete(path, headers=teacher).status_code == 204
    assert client.get(path + "/pdf", headers=teacher).status_code == 404
    assert client.get("/").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}
    spec = client.get("/openapi.json").json()
    assert "HTTPBearer" in spec["components"]["securitySchemes"]


def test_frontend_assets_and_api_documentation(system):
    client, _, _ = system

    home = client.get("/")
    assert home.status_code == 200
    assert "text/html" in home.headers["content-type"]
    assert 'id="app"' in home.text

    for asset, media_type in (
        ("/static/app.js", "javascript"),
        ("/static/translations.js", "javascript"),
        ("/static/fonts.css", "text/css"),
        ("/static/style.css", "text/css"),
        ("/static/logo.svg", "image/svg+xml"),
    ):
        assert asset in home.text
        response = client.get(asset)
        assert response.status_code == 200
        assert media_type in response.headers["content-type"]
        assert response.content

    icons = client.get("/static/campus-icons.svg")
    assert icons.status_code == 200
    assert "image/svg+xml" in icons.headers["content-type"]
    assert 'id="database"' in icons.text and 'id="welcome"' in icons.text

    font_css = client.get("/static/fonts.css").text
    for filename in ("plex-latin-400-700.woff2", "plex-arabic-400.woff2",
                     "plex-arabic-600.woff2", "plex-arabic-700.woff2"):
        assert filename in font_css
        response = client.get(f"/static/fonts/{filename}")
        assert response.status_code == 200
        assert response.content.startswith(b"wOF2")

    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "/openapi.json" in docs.text

    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert paths["/api/auth/login"]["post"]["responses"]["200"]
    assert paths["/api/courses"]["get"]["security"] == [{"HTTPBearer": []}]
    assert not paths["/health"]["get"].get("security")

def test_material_reader_permissions_and_legacy_text(system):
    client, auth, cid = system
    student, teacher, other, admin = (auth(role) for role in ("student", "teacher", "other", "admin"))
    path = f"/api/courses/{cid}/materials"
    materials = client.get(path, headers=teacher).json()
    approved = next(m for m in materials if m["title"] == "SE Lecture")
    draft = next(m for m in materials if m["title"] == "Hidden draft")
    url = f"{path}/{approved['id']}"
    draft_url = f"{path}/{draft['id']}"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=other).status_code == 403
    assert client.get(url, headers=admin).status_code == 403
    assert client.get(url, headers=student).json()["content"] == DEMO_TEXT
    assert client.get(url, headers=student).json()["has_pdf"] is False
    assert client.get(url + "/pdf", headers=student).status_code == 404
    assert client.get(draft_url, headers=student).status_code == 404
    assert client.get(draft_url, headers=teacher).json()["content"] == "Unapproved private draft."
    assert client.get(path, headers=student).json()[0].get("content") is None


def test_saved_guidance_visible_and_forwarded_to_both_ai_paths(system, monkeypatch):
    import json
    from app.assistant import GeminiAdapter

    client, auth, cid = system
    teacher, student, other = auth("teacher"), auth("student"), auth("other")
    path = f"/api/courses/{cid}"
    guidance = "Focus on unit testing. Use short numbered answers. " + " " * 1500 + "GUIDANCE-END-MARKER"
    assert client.patch(path + "/guidance", headers=student, json={"guidance": "Change guidance"}).status_code == 403
    saved = client.patch(path + "/guidance", headers=teacher, json={"guidance": guidance})
    assert saved.status_code == 200
    assert saved.json()["guidance"] == guidance
    assert client.get(path, headers=teacher).json()["guidance"] == guidance
    assert client.get(path, headers=student).json()["guidance"] == guidance
    assert client.get(path, headers=other).status_code == 403
    calls = []

    def mock_generate(self, prompt, json_output=False):
        calls.append((prompt, json_output))
        assert "INSTRUCTOR GUIDANCE:" in prompt and guidance in prompt
        assert "GUIDANCE-END-MARKER" in prompt
        if json_output:
            return json.dumps([])
        return "1. Unit testing checks individual units in isolation."

    monkeypatch.setattr(GeminiAdapter, "generate", mock_generate)
    answer = client.post(path + "/messages", headers=student, json={"mode": "explain", "question": "unit testing"})
    assert answer.status_code == 201
    assert answer.json()["engine"] == "external-model"
    assert answer.json()["answer"].startswith("1.")
    quiz = client.post(path + "/quizzes", headers=student, json={"topic": "software engineering"})
    assert quiz.status_code == 201
    assert len(quiz.json()["questions"]) == 3
    assert [is_json for _, is_json in calls] == [False, True]
    assert client.patch(path + "/guidance", headers=teacher, json={"guidance": "   "}).json()["guidance"] == ""
    assert client.get(path, headers=student).json()["guidance"] == ""
