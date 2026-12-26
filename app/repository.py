from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Course, Enrollment, Material


class CourseRepository:
    """Repository pattern: isolate course and material persistence from routes and services."""

    def __init__(self, db: Session):
        self.db = db

    def accessible(self, user):
        query = select(Course).order_by(Course.code)
        if user.role == "instructor":
            query = query.where(Course.instructor_id == user.id)
        elif user.role == "student":
            query = query.join(Enrollment, Enrollment.course_id == Course.id).where(Enrollment.student_id == user.id)
        return list(self.db.scalars(query))

    def get(self, course_id):
        return self.db.get(Course, course_id)

    def can_access(self, user, course):
        if user.role == "admin":
            return True
        if user.role == "instructor":
            return course.instructor_id == user.id
        return self.db.get(Enrollment, (user.id, course.id)) is not None

    def materials(self, course_id, only_approved=False):
        query = select(Material).where(Material.course_id == course_id).order_by(Material.id)
        if only_approved:
            query = query.where(Material.approved.is_(True))
        return list(self.db.scalars(query))

    def save(self, entity):
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, entity):
        self.db.delete(entity)
        self.db.commit()
