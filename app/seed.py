import os
import secrets
from datetime import date, timedelta

from sqlalchemy import select

from app.db import SessionLocal, migrate
from app.demo_catalog import (
    DEMO_ACCOUNT_NAMES, DEMO_COURSE_INSTRUCTORS, DEMO_INSTRUCTOR_PROFILES, EXTRA_DEMO_EVENTS, EXTRA_DEMO_NOTICES,
    INSTRUCTOR_ONLY_COURSES, SAMPLE_COURSES, SE_CAMPUS,
)
from app.models import Announcement, CalendarEvent, Course, Enrollment, InstructorProfile, Material, Message, Quiz, User, now
from app.security import hash_password

DEMO_TEXT = """Software engineering is the systematic application of engineering principles to software development. Requirements describe the behavior and constraints of a system. Functional requirements describe what a system does. Non-functional requirements describe quality attributes and operational constraints. A use case documents interactions between an actor and a system. An entity relationship diagram represents data entities and their relationships. Unit testing checks individual units in isolation. Integration testing verifies interactions among components. The Repository pattern encapsulates persistence operations behind an abstraction. The Adapter pattern converts one interface into another expected by a client. Role-based access control authorizes operations according to a user's assigned role. Continuous integration automatically builds and tests code changes. A pull request allows teammates to review proposed changes before merging."""

ASSIGNMENT_TEXT = "Assignment instructions: Design a small course management system. Submit a use case diagram showing actors and system boundary, a numbered list of functional requirements, and an explanation of two design decisions. Each student must prepare their own diagrams and explanations."


def _demo_user(db, email, name, role, password, previous_name):
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(name=name, email=email, role=role, password_hash=hash_password(password))
        db.add(user)
        db.flush()
    # The requested display-only rename applies to exact legacy demo names, never credentials or other accounts.
    if user.role == role and user.name == previous_name:
        user.name = name
    return user if user.role == role else None


def _profile(db, teacher, profile_key):
    profile = db.get(InstructorProfile, teacher.id)
    if profile is None:
        db.add(InstructorProfile(user_id=teacher.id, is_demo=True, **DEMO_INSTRUCTOR_PROFILES[profile_key]))
    elif profile_key == "primary" and profile.is_demo and profile.display_name in ("Dr. Samir", "Dr. Samir (Demo)"):
        profile.display_name = DEMO_INSTRUCTOR_PROFILES[profile_key]["display_name"]
        profile.display_name_ar = DEMO_INSTRUCTOR_PROFILES[profile_key]["display_name_ar"]


def _synthetic_teacher(db, profile_key):
    email = f"demo-{profile_key}-instructor@example.test"
    user = db.scalar(select(User).where(User.email == email))
    if user is not None:
        profile = db.get(InstructorProfile, user.id)
        # Never adopt an existing unrecognized account or change its password.
        return user if user.role == "instructor" and profile is not None and profile.is_demo else None
    user = User(
        name=DEMO_INSTRUCTOR_PROFILES[profile_key]["display_name"] + " (Demo)", email=email, role="instructor",
        password_hash=hash_password(secrets.token_urlsafe(48)),
    )
    db.add(user)
    db.flush()
    _profile(db, user, profile_key)
    return user


def _known_sample(db, course, sample):
    """Recognize only original demo content before moving a legacy course."""
    notice = db.scalar(select(Announcement.id).where(
        Announcement.course_id == course.id, Announcement.title == sample["notice_title"],
        Announcement.body == sample["notice_body"],
    ))
    return bool(notice or (sample["code"] != "SE101" and db.scalar(select(Material.id).where(
        Material.course_id == course.id, Material.title == sample["lecture_title"], Material.content == sample["lecture"],
    ))))


def _has_non_demo_student_records(db, course, student):
    # Do not automatically transfer access to any other student's records.
    return any(db.execute(select(model.student_id).where(
        model.course_id == course.id, model.student_id != student.id
    ).limit(1)).first() is not None for model in (Enrollment, Message, Quiz))


def _demo_course(db, student, teacher, primary_teacher, sample, enroll_student):
    course = db.scalar(select(Course).where(Course.code == sample["code"]))
    if course is not None:
        if course.title != sample["title"]:
            return None
        if course.instructor_id != teacher.id:
            # Version 2 originally assigned every sample course to one instructor.
            # Transfer an exact known sample only, retaining all linked data and enrollments.
            if (course.instructor_id != primary_teacher.id or not _known_sample(db, course, sample)
                    or _has_non_demo_student_records(db, course, student)):
                return None
            course.instructor_id = teacher.id
        elif sample["code"] != "SE101" and not _known_sample(db, course, sample):
            # A matching code and title alone are not proof of demo provenance.
            return None
    else:
        course = Course(
            code=sample["code"], title=sample["title"], instructor_id=teacher.id,
            guidance="Use examples for understanding. Clarify assignment requirements without completing assessed work.",
        )
        db.add(course)
        db.flush()
        if enroll_student:
            db.add(Enrollment(student_id=student.id, course_id=course.id))
        if sample["code"] == "SE101":
            materials = (("Sample SE fundamentals", "lecture", DEMO_TEXT),
                         ("Sample assignment instructions", "assignment", ASSIGNMENT_TEXT))
        else:
            materials = ((sample["lecture_title"], "lecture", sample["lecture"]),
                         (sample["assignment_title"], "assignment", sample["assignment"]))
        db.add_all(
            Material(course_id=course.id, title=title, kind=kind, content=content, approved=True)
            for title, kind, content in materials
        )

    # Existing course enrollments, materials, guidance and grades remain unchanged.
    if not db.scalar(select(Announcement).where(
        Announcement.course_id == course.id, Announcement.title == sample["notice_title"]
    )):
        db.add(Announcement(
            course_id=course.id, title=sample["notice_title"], title_ar=sample["notice_title_ar"],
            body=sample["notice_body"], body_ar=sample["notice_body_ar"],
        ))
    if not db.scalar(select(CalendarEvent).where(
        CalendarEvent.course_id == course.id, CalendarEvent.title == sample["event_title"]
    )):
        db.add(CalendarEvent(
            course_id=course.id, title=sample["event_title"], title_ar=sample["event_title_ar"],
            description=sample["event_description"], description_ar=sample["event_description_ar"],
            date=now().date() + timedelta(days=sample["event_offset"]), kind=sample["event_kind"],
        ))
    return course



def _extra_demo_content(db, courses):
    # Courses were individually validated/seeded against their expected demo owners.
    for code, title, title_ar, body, body_ar in EXTRA_DEMO_NOTICES:
        course = courses.get(code)
        if course and not db.scalar(select(Announcement).where(
            Announcement.course_id == course.id, Announcement.title == title
        )):
            db.add(Announcement(course_id=course.id, title=title, title_ar=title_ar, body=body, body_ar=body_ar))
    for code, title, title_ar, description, description_ar, day, kind in EXTRA_DEMO_EVENTS:
        course = courses.get(code)
        if course and not db.scalar(select(CalendarEvent).where(
            CalendarEvent.course_id == course.id, CalendarEvent.title == title
        )):
            db.add(CalendarEvent(
                course_id=course.id, title=title, title_ar=title_ar, description=description,
                description_ar=description_ar, date=date(*day), kind=kind,
            ))

def seed_demo():
    # Explicit opt-in; use the configured production password for newly created demo accounts.
    demo = os.environ.get("DEMO_MODE") == "1"
    password = os.getenv("DEMO_PASSWORD") or ("LocalDemo!2026" if demo and os.getenv("APP_ENV") != "production" else None)
    admin_password = os.getenv("ADMIN_PASSWORD")
    with SessionLocal() as db:
        if not db.scalar(select(User).where(User.role == "admin")):
            if not (admin_password or (demo and password)):
                return
            db.add(User(name="Administrator", email="admin@example.test", role="admin",
                        password_hash=hash_password(admin_password or password)))
            db.commit()
        if not demo or not password:
            return
        student_name, _, previous_student_name = DEMO_ACCOUNT_NAMES[("student@example.test", "student")]
        teacher_name, _, previous_teacher_name = DEMO_ACCOUNT_NAMES[("instructor@example.test", "instructor")]
        student = _demo_user(db, "student@example.test", student_name, "student", password, previous_student_name)
        teacher = _demo_user(db, "instructor@example.test", teacher_name, "instructor", password, previous_teacher_name)
        if student is None or teacher is None:
            return
        _profile(db, teacher, "primary")
        teachers = {"primary": teacher, "web": _synthetic_teacher(db, "web"), "net": _synthetic_teacher(db, "net")}
        courses = {}
        for sample in (SE_CAMPUS, *SAMPLE_COURSES, *INSTRUCTOR_ONLY_COURSES):
            owner = teachers[DEMO_COURSE_INSTRUCTORS[sample["code"]]]
            if owner is not None:
                course = _demo_course(db, student, owner, teacher, sample, sample not in INSTRUCTOR_ONLY_COURSES)
                if course is not None:
                    courses[course.code] = course
        _extra_demo_content(db, courses)
        db.commit()


if __name__ == "__main__":
    migrate()
    seed_demo()
