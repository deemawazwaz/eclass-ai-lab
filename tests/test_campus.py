from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import sessionmaker

from app import seed
from app.db import get_db, make_engine, migrate
from app.demo_catalog import SAMPLE_COURSES
from app.main import app
from app.models import Announcement, Base, CalendarEvent, Course, Enrollment, InstructorProfile, Material, Message, Quiz, User
from app.security import create_session, hash_password, verify_password


@pytest.fixture
def upgraded_demo(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    # Simulate a schema v1 deployment: the original tables exist and contain user data.
    with engine.begin() as conn:
        Base.metadata.create_all(
            conn, tables=[t for t in Base.metadata.tables.values()
                          if t.name not in {"announcements", "calendar_events", "instructor_profiles"}],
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
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE materials DROP COLUMN pdf_data"))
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
    assert {"announcements", "calendar_events", "instructor_profiles"} <= set(inspect(engine).get_table_names())
    assert "pdf_data" in {c["name"] for c in inspect(engine).get_columns("materials")}
    with engine.connect() as conn:
        assert conn.execute(text("SELECT version FROM schema_migrations ORDER BY version")).scalars().all() == [1, 2, 3, 4]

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
        assert len(original_events) == 10
        assert len(original_notices) == 11
        assert len(list(db.scalars(select(Course)))) == 8
        synthetic_hashes = {u.id: u.password_hash for u in db.scalars(select(User).where(
            User.email.in_(["demo-web-instructor@example.test", "demo-net-instructor@example.test"])
        ))}
        assert len(synthetic_hashes) == 2
        assert len(set(synthetic_hashes.values())) == 2
        assert all(not verify_password("DifferentConfiguredPassword", h) for h in synthetic_hashes.values())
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
        assert len(list(db.scalars(select(Course)))) == 8
        assert {uid: db.get(User, uid).password_hash for uid in synthetic_hashes} == synthetic_hashes
        assert db.get(Material, removed_material_id) is None
        assert db.scalar(select(User).where(User.email == "student@example.test")).password_hash == original_hash

    student = auth(client, "student@example.test")
    assert {c["code"] for c in client.get("/api/courses", headers=student).json()} == {
        "SE101", "DB201", "WEB202", "NET203", "DS204",
    }
    teacher = auth(client, "instructor@example.test")
    assert {c["code"] for c in client.get("/api/courses", headers=teacher).json()} == {
        "SE101", "DB201", "ARCH301", "QA302",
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
        teacher_items = client.get(path, headers=teacher).json()
        assert len(teacher_items) == (6 if endpoint == "announcements" else 5)
        assert {item["course_code"] for item in teacher_items} == {"SE101", "DB201", "ARCH301", "QA302"}
        assert client.get(path, headers=outsider).json() == []
        assert [x["course_id"] for x in client.get(path, headers=private_teacher).json()] == [private_id]
        assert len(client.get(path, headers=admin).json()) == expected_count + 3
        instructor_only = next(item for item in teacher_items if item["course_code"] == "ARCH301")
        assert client.get(f"/api/courses/{instructor_only['course_id']}/{endpoint}", headers=student).status_code == 403
        web_item = next(item for item in own_items if item["course_code"] == "WEB202")
        assert client.get(f"/api/courses/{web_item['course_id']}/{endpoint}", headers=teacher).status_code == 403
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
    _, factory, client, _, _ = upgraded_demo
    student = auth(client, "student@example.test")
    demo_teacher = auth(client, "instructor@example.test")
    courses = client.get("/api/courses", headers=student).json()
    web = next(c for c in courses if c["code"] == "WEB202")
    assert web["title_ar"] == "تطوير الويب"
    path = f"/api/courses/{web['id']}"
    assert client.get(f"{path}/materials", headers=demo_teacher).status_code == 403
    with factory() as db:
        teacher = db.get(User, web["instructor_id"])
        teacher_headers = {"Authorization": "Bearer " + create_session(db, teacher)}
    materials = client.get(f"{path}/materials", headers=teacher_headers).json()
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
        assert len(list(db.scalars(select(Course)))) == 7
        assert verify_password("TestDemoPassword", demo.password_hash)
    engine.dispose()


def test_instructor_profiles_follow_course_access_and_do_not_expose_credentials(upgraded_demo):
    _, _, client, _, private_id = upgraded_demo
    student = auth(client, "student@example.test")
    teacher = auth(client, "instructor@example.test")
    outsider = auth(client, "other@example.test")
    admin = auth(client, "admin@example.test", "ExistingAdminPassword")
    accessible = {c["code"]: c for c in client.get("/api/courses", headers=student).json()}
    for course in accessible.values():
        profile = course["instructor"]
        assert profile["id"] == course["instructor_id"]
        assert profile["name"] and profile["name_ar"]
        assert profile["office_hours"] and profile["office_hours_ar"]
        assert profile["office_location"] and profile["office_location_ar"]
        assert profile["is_demo"] is True
        assert "email" not in profile and "password_hash" not in profile
        assert client.get(f"/api/courses/{course['id']}", headers=student).json() == course
        assert client.get(f"/api/courses/{course['id']}", headers=outsider).status_code == 403
        assert client.get(f"/api/courses/{course['id']}").status_code == 401
    assert accessible["SE101"]["instructor"] == accessible["DB201"]["instructor"]
    assert accessible["WEB202"]["instructor"] == accessible["DS204"]["instructor"]
    assert len({c["instructor_id"] for c in accessible.values()}) == 3
    assert client.get(f"/api/courses/{accessible['WEB202']['id']}", headers=teacher).status_code == 403
    private = client.get(f"/api/courses/{private_id}", headers=admin).json()["instructor"]
    assert private["name"] == "Other Instructor"
    assert private["is_demo"] is False
    assert private["name_ar"] is None and private["office_hours"] is None and private["office_location"] is None
    assert client.get(f"/api/courses/{private_id}", headers=student).status_code == 403
    for course in client.get("/api/courses", headers=teacher).json():
        if course["code"] in {"ARCH301", "QA302"}:
            assert client.get(f"/api/courses/{course['id']}", headers=student).status_code == 403
            assert client.get(f"/api/courses/{course['id']}/materials", headers=teacher).json()


def test_v2_upgrade_transfers_known_demo_courses_without_changing_linked_records(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite:///{tmp_path / 'v2.db'}")
    with engine.begin() as conn:
        Base.metadata.create_all(conn, tables=[
            t for t in Base.metadata.tables.values() if t.name != "instructor_profiles"
        ])
        conn.execute(text("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY)"))
        conn.execute(text("INSERT INTO schema_migrations (version) VALUES (1), (2)"))
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        pw = hash_password("OldDemoPassword")
        teacher = User(name="Demo Instructor", email="instructor@example.test", role="instructor", password_hash=pw)
        student = User(name="Demo Student", email="student@example.test", role="student", password_hash=pw)
        other = User(name="Non-demo student", email="another@example.test", role="student", password_hash=pw)
        admin = User(name="Admin", email="admin@example.test", role="admin", password_hash=pw)
        db.add_all([teacher, student, other, admin])
        db.flush()
        sources = {sample["code"]: sample for sample in SAMPLE_COURSES}
        course_ids = {}
        for code in ("WEB202", "DS204", "NET203"):
            sample = sources[code]
            course = Course(code=code, title=sample["title"], instructor_id=teacher.id,
                            guidance="Preserve this existing guidance")
            db.add(course)
            db.flush()
            course_ids[code] = course.id
            db.add(Enrollment(student_id=student.id, course_id=course.id))
            db.add(Announcement(course_id=course.id, title=sample["notice_title"], body=sample["notice_body"],
                                title_ar=sample["notice_title_ar"], body_ar=sample["notice_body_ar"]))
            db.add(CalendarEvent(course_id=course.id, title=sample["event_title"], title_ar=sample["event_title_ar"],
                                 description=sample["event_description"], description_ar=sample["event_description_ar"],
                                 date=date(2026, 12, 11), kind=sample["event_kind"]))
        web_id, data_id, net_id = (course_ids[k] for k in ("WEB202", "DS204", "NET203"))
        material = Material(course_id=web_id, title="Customized lecture", kind="lecture",
                            content="Preserve instructor edits.", approved=True)
        quiz = Quiz(course_id=web_id, student_id=student.id, topic="web", submitted=True, score=2)
        message = Message(course_id=web_id, student_id=student.id, mode="explain", question="test question",
                          answer="test reply", sources="[]", engine="source-retrieval")
        db.add_all([material, quiz, message])
        # A real/non-demo student's records make this course ineligible for automatic transfer.
        db.add(Enrollment(student_id=other.id, course_id=net_id))
        db.commit()
        original_teacher_id, original_student_id = teacher.id, student.id
        ids = (material.id, quiz.id, message.id)
        event_ids = {e.id: e.date for e in db.scalars(select(CalendarEvent))}
        notice_ids = {n.id for n in db.scalars(select(Announcement))}

    monkeypatch.setattr(seed, "SessionLocal", factory)
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEMO_PASSWORD", "DifferentDemoPassword")
    migrate(engine)
    seed.seed_demo()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT version FROM schema_migrations ORDER BY version")).scalars().all() == [1, 2, 3, 4]
    with factory() as db:
        web, data, net = (db.get(Course, c) for c in (web_id, data_id, net_id))
        assert web.instructor_id != original_teacher_id
        assert web.instructor_id == data.instructor_id
        assert net.instructor_id == original_teacher_id
        assert all(c.guidance == "Preserve this existing guidance" for c in (web, data, net))
        assert db.get(Enrollment, (original_student_id, web_id)) is not None
        assert db.get(Material, ids[0]).content == "Preserve instructor edits."
        assert db.get(Quiz, ids[1]).score == 2 and db.get(Quiz, ids[1]).submitted
        assert db.get(Message, ids[2]).answer == "test reply"
        assert all(db.get(CalendarEvent, event_id).date == old_date for event_id, old_date in event_ids.items())
        assert all(db.get(Announcement, notice_id) is not None for notice_id in notice_ids)
        assert db.get(InstructorProfile, web.instructor_id).is_demo
        assert db.get(User, original_teacher_id).password_hash == pw
        transferred_instructor_id = web.instructor_id
    seed.seed_demo()
    with factory() as db:
        assert db.get(Course, web_id).instructor_id == transferred_instructor_id
        assert db.get(Course, net_id).instructor_id == original_teacher_id
    engine.dispose()


def test_requested_demo_names_update_without_changing_passwords(upgraded_demo):
    _, factory, client, se_id, _ = upgraded_demo
    with factory() as db:
        student = db.scalar(select(User).where(User.email == "student@example.test"))
        teacher = db.scalar(select(User).where(User.email == "instructor@example.test"))
        assert (student.name, teacher.name) == ("Deema", "Dr. Hassan")
        original_hashes = (student.password_hash, teacher.password_hash)
        # Simulate the prior v3 production display names while retaining profile data.
        student.name = "Demo Student"
        teacher.name = "Demo Instructor"
        profile = db.get(InstructorProfile, teacher.id)
        profile.display_name = "Dr. Samir"
        profile.display_name_ar = "د. سمير"
        original_hours = profile.office_hours
        db.commit()

    seed.seed_demo()
    with factory() as db:
        student = db.scalar(select(User).where(User.email == "student@example.test"))
        teacher = db.scalar(select(User).where(User.email == "instructor@example.test"))
        assert (student.name, teacher.name) == ("Deema", "Dr. Hassan")
        assert (student.password_hash, teacher.password_hash) == original_hashes
        assert db.get(InstructorProfile, teacher.id).office_hours == original_hours

    student = auth(client, "student@example.test")
    assert client.get("/api/auth/me", headers=student).json()["name_ar"] == "ديما"
    teacher = auth(client, "instructor@example.test")
    assert client.get("/api/auth/me", headers=teacher).json()["name_ar"] == "د. حسن"
    profile = client.get(f"/api/courses/{se_id}", headers=student).json()["instructor"]
    assert (profile["name"], profile["name_ar"]) == ("Dr. Hassan", "د. حسن")
