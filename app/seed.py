import os
from sqlalchemy import select
from app.db import SessionLocal, migrate
from app.models import Course, Enrollment, Material, User
from app.security import hash_password

DEMO_TEXT = """Software engineering is the systematic application of engineering principles to software development. Requirements describe the behavior and constraints of a system. Functional requirements describe what a system does. Non-functional requirements describe quality attributes and operational constraints. A use case documents interactions between an actor and a system. An entity relationship diagram represents data entities and their relationships. Unit testing checks individual units in isolation. Integration testing verifies interactions among components. The Repository pattern encapsulates persistence operations behind an abstraction. The Adapter pattern converts one interface into another expected by a client. Role-based access control authorizes operations according to a user's assigned role. Continuous integration automatically builds and tests code changes. A pull request allows teammates to review proposed changes before merging."""

ASSIGNMENT_TEXT = "Assignment instructions: Design a small course management system. Submit a use case diagram showing actors and system boundary, a numbered list of functional requirements, and an explanation of two design decisions. Each student must prepare their own diagrams and explanations."


def seed_demo():
    # Explicitly opt in. Never seed known passwords on an internet-facing deployment.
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
        if db.scalar(select(User).where(User.email == "student@example.test")):
            return
        student = User(name="Demo Student", email="student@example.test", role="student", password_hash=hash_password(password))
        teacher = User(name="Demo Instructor", email="instructor@example.test", role="instructor", password_hash=hash_password(password))
        db.add_all([student, teacher])
        db.flush()
        course = Course(code="SE101", title="Software Engineering", instructor_id=teacher.id,
                        guidance="Use examples for understanding. Clarify assignment requirements without completing assessed work.")
        db.add(course)
        db.flush()
        db.add(Enrollment(student_id=student.id, course_id=course.id))
        db.add_all([
            Material(course_id=course.id, title="Sample SE fundamentals", kind="lecture", content=DEMO_TEXT, approved=True),
            Material(course_id=course.id, title="Sample assignment instructions", kind="assignment", content=ASSIGNMENT_TEXT, approved=True),
        ])
        db.commit()


if __name__ == "__main__":
    migrate()
    seed_demo()
