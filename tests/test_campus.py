from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import sessionmaker

from app import seed
from app.db import get_db, make_engine, migrate
from app.main import app
from app.models import Announcement, Base, CalendarEvent, Course, Enrollment, Material, User
from app.security import hash_password, verify_password


@pytest.fixture
def upgraded_demo(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    # Simulate a schema v1 deployment: the original tables exist and contain user data.
    with engine.begin() as conn:
        Base.metadata.create_all(
            conn, tables=[t for t in Base.metadata.tables.values()
                          if t.name not in {"announcements", "calendar_events"}],
        )
        conn.execute(text("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY)"))
        conn.execute(text("INSERT INTO schema_migrations (version) VALUES (1)"))
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        old_password_hash = hash_password("ExistingDemoPassword")
        student = User(name="Demo Student", email="student@example.test", role="student", password_hash=old_password_hash)
        instructor = User(name="Demo Instructor", email="instructor@example.test", role="instructor", password_hash=old_password_hash)
        outsider = User(name="Other Student", email="other@example.test", role="student", password_hash=old_password_hash)
        other_instructor = User(name="Other Instructor", email="other-teacher@example.test", role="instructor", password_hash=old_password_hash)
        admin = User(name="Administrator", email="admin@example.test", role="admin", password_hash=hash_password("ExistingAdminPassword"))
        db.add_all([student, instructor, outsider, other_instructor, admin])
        db.flush()
        se = Course(code="SE101", title="Software Engineering", instructor_id=instructor.id, guidance="Keep my custom guidance")
        private = Course(code="PRIVATE1", title="Private course", instructor_id=other_instructor.id)
        db.add_all([se, private])
        db.flush()
        db.add_all([
            Enrollment(student_id=student.id, course_id=se.id),
            Material(course_id=se.id, title="Existing material", kind="lecture", content="Custom material preserved.", approved=True),
        ])
        db.commit()
        se_id, private_id = se.id, private.id
    migrate(engine)
    monkeypatch.setattr(seed, "SessionLocal", factory)
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEMO_PASSWORD", "DifferentConfiguredPassword")
    monkeypatch.setenv("ADMIN_PASSWORD", "DifferentConfiguredAdminPassword")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(seed, "now", lambda: datetime(2026, 12, 26, tzinfo=timezone.utc))
    seed.seed_demo()
    with factory() as db:
        db.add_all([
            Announcement(course_id=private_id, title="Private notice", body="Private course only"),
            CalendarEvent(course_id=private_id, title="Private event", date=date(2026, 12, 28)),
        ])
        db.commit()

    def override():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override
    client = TestClient(app)
    try:
        yield engine, factory, client, se_id, private_id
    finally:
        app.dependency_overrides.clear()
        client.close()
        engine.dispose()


def auth(client, email, password="ExistingDemoPassword"):
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": "Bearer " + login.json()["token"]}


def test_legacy_migration_and_seed_are_additive_and_idempotent(upgraded_demo, monkeypatch):
    engine, factory, client, se_id, _ = upgraded_demo
    assert {"announcements", "calendar_events"} <= set(inspect(engine).get_table_names())
    with engine.connect() as conn:
        assert conn.execute(text("SELECT version FROM schema_migrations ORDER BY version")).scalars().all() == [1, 2]

    with factory() as db:
        demo_student = db.scalar(select(User).where(User.email == "student@example.test"))
        original_hash = demo_student.password_hash
        assert verify_password("ExistingDemoPassword", original_hash)
        admin = db.scalar(select(User).where(User.email == "admin@example.test"))
        assert verify_password("ExistingAdminPassword", admin.password_hash)
        assert db.get(Course, se_id).guidance == "Keep my custom guidance"
        assert db.scalar(select(Material).where(Material.course_id == se_id)).content == "Custom material preserved."
        original_events = {e.id: e.date for e in db.scalars(select(CalendarEvent))}
        original_notices = {e.id for e in db.scalars(select(Announcement))}
        assert len(original_events) == 8
        assert len(original_notices) == 9
        assert len(list(db.scalars(select(Course)))) == 6
        # Simulate an instructor removing a sample material: startup must not recreate it.
        db_course = db.scalar(select(Course).where(Course.code == "DB201"))
        material = db.scalar(select(Material).where(Material.course_id == db_course.id))
        db.delete(material)
        db.commit()
        removed_material_id = material.id

    migrate(engine)
    monkeypatch.setattr(seed, "now", lambda: datetime(2026, 12, 30, tzinfo=timezone.utc))
    seed.seed_demo()
    with factory() as db:
        assert {e.id: e.date for e in db.scalars(select(CalendarEvent))} == original_events
        assert {e.id for e in db.scalars(select(Announcement))} == original_notices
        assert len(list(db.scalars(select(Course)))) == 6
        assert db.get(Material, removed_material_id) is None
        assert db.scalar(select(User).where(User.email == "student@example.test")).password_hash == original_hash

    student = auth(client, "student@example.test")
    assert {c["code"] for c in client.get("/api/courses", headers=student).json()} == {
        "SE101", "DB201", "WEB202", "NET203", "DS204",
    }


def test_announcements_and_calendar_are_course_scoped_and_bilingual(upgraded_demo):
    _, _, client, se_id, private_id = upgraded_demo
    student = auth(client, "student@example.test")
    teacher = auth(client, "instructor@example.test")
    outsider = auth(client, "other@example.test")
    private_teacher = auth(client, "other-teacher@example.test")
    admin = auth(client, "admin@example.test", "ExistingAdminPassword")

    for endpoint, text_key in (("announcements", "body"), ("calendar", "description")):
        path = f"/api/{endpoint}"
        assert client.get(path).status_code == 401
        own_items = client.get(path, headers=student).json()
        expected_count = 8 if endpoint == "announcements" else 7
        assert len(own_items) == expected_count
        assert {item["course_id"] for item in own_items} == {
            c["id"] for c in client.get("/api/courses", headers=student).json()
        }
        assert all(item["title_ar"] and item["course_title_ar"] and item[text_key + "_ar"] for item in own_items)
        assert client.get(path, headers=teacher).json() == own_items
        assert client.get(path, headers=outsider).json() == []
        assert [x["course_id"] for x in client.get(path, headers=private_teacher).json()] == [private_id]
        assert len(client.get(path, headers=admin).json()) == expected_count + 1
        assert client.get(f"/api/courses/{private_id}/{endpoint}", headers=student).status_code == 403
        assert client.get(f"/api/courses/{se_id}/{endpoint}", headers=private_teacher).status_code == 403
        assert client.get(f"/api/courses/{se_id}/{endpoint}", headers=outsider).status_code == 403
        assert client.get(f"/api/courses/99999/{endpoint}", headers=student).status_code == 404
        assert client.get(f"/api/courses/{se_id}/{endpoint}", headers=student).json() == [
            item for item in own_items if item["course_id"] == se_id
        ]

    events = client.get("/api/calendar", headers=student).json()
    assert [e["date"] for e in events] == sorted(e["date"] for e in events)
    assert all(date.fromisoformat(e["date"]) for e in events)
    assert {"assignment", "quiz", "lecture", "holiday"} <= {e["kind"] for e in events}
    holiday = next(e for e in events if e["kind"] == "holiday")
    assert holiday["date"] == "2027-01-01"
    assert "not a verified university closure" in holiday["description"]
    notices = client.get("/api/announcements", headers=student).json()
    assert all(datetime.fromisoformat(n["published_at"]).tzinfo is not None for n in notices)


def test_added_courses_use_existing_material_chat_and_quiz_workflows(upgraded_demo):
    _, _, client, _, _ = upgraded_demo
    student = auth(client, "student@example.test")
    teacher = auth(client, "instructor@example.test")
    courses = client.get("/api/courses", headers=student).json()
    web = next(c for c in courses if c["code"] == "WEB202")
    assert web["title_ar"] == "تطوير الويب"
    path = f"/api/courses/{web['id']}"
    materials = client.get(f"{path}/materials", headers=teacher).json()
    assert {m["kind"] for m in materials} == {"lecture", "assignment"}
    assert all(m["approved"] for m in materials)
    answer = client.post(f"{path}/messages", headers=student,
                         json={"mode": "explain", "question": "Explain semantic HTML"})
    assert answer.status_code == 201
    assert answer.json()["sources"] == ["Sample web fundamentals"]
    arabic_answer = client.post(f"{path}/messages", headers=student,
                                json={"mode": "explain", "question": "ما التصميم المتجاوب"})
    assert arabic_answer.status_code == 201
    assert arabic_answer.json()["sources"] == ["Sample web fundamentals"]
    quiz = client.post(f"{path}/quizzes", headers=student, json={"topic": "responsive design"})
    assert quiz.status_code == 201, quiz.text
    assert quiz.json()["questions"]


def test_demo_seed_respects_disabled_mode_and_course_code_conflicts(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite:///{tmp_path / 'new.db'}")
    migrate(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(seed, "SessionLocal", factory)
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("ADMIN_PASSWORD", "TestAdminPassword")
    seed.seed_demo()
    with factory() as db:
        assert [u.role for u in db.scalars(select(User))] == ["admin"]
        assert list(db.scalars(select(Course))) == []
        other_teacher = User(name="Actual Instructor", email="real@example.test", role="instructor", password_hash="unused")
        db.add(other_teacher)
        db.flush()
        course = Course(code="DB201", title="Actual Database Course", instructor_id=other_teacher.id)
        db.add(course)
        db.commit()
        reserved_id = course.id
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEMO_PASSWORD", "TestDemoPassword")
    seed.seed_demo()
    with factory() as db:
        demo = db.scalar(select(User).where(User.email == "student@example.test"))
        assert db.get(Course, reserved_id).title == "Actual Database Course"
        assert db.get(Enrollment, (demo.id, reserved_id)) is None
        assert db.scalar(select(Material).where(Material.course_id == reserved_id)) is None
        assert db.scalar(select(Announcement).where(Announcement.course_id == reserved_id)) is None
        assert db.scalar(select(CalendarEvent).where(CalendarEvent.course_id == reserved_id)) is None
        assert len(list(db.scalars(select(Course)))) == 5
        assert verify_password("TestDemoPassword", demo.password_hash)
    engine.dispose()
