import io
import json
from contextlib import asynccontextmanager
from datetime import timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.assistant import answer_question, make_quiz, score_questions
from app.db import get_db, migrate
from app.demo_catalog import arabic_course_title, demo_account_name_ar
from app.models import Announcement, CalendarEvent, Course, Enrollment, InstructorProfile, LoginSession, Material, Message, Quiz, QuizQuestion, User
from app.repository import CourseRepository
from app.security import create_session, current_user, hash_password, require_role, token_digest, verify_password
from app.seed import seed_demo


@asynccontextmanager
async def lifespan(_app):
    migrate()
    seed_demo()
    yield


app = FastAPI(title="eClass AI Lab API", version="1.0.0", lifespan=lifespan)
static = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(static / "index.html")


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok"}


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class NewUser(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=10, max_length=128)
    role: Literal["student", "instructor", "admin"]


class NewCourse(BaseModel):
    code: str = Field(min_length=1, max_length=30)
    title: str = Field(min_length=1, max_length=160)
    instructor_id: int
    guidance: str = Field(default="", max_length=3000)


class Guidance(BaseModel):
    guidance: str = Field(max_length=3000)


class Enroll(BaseModel):
    student_id: int


class MaterialData(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    kind: Literal["lecture", "syllabus", "assignment"]
    content: str = Field(min_length=10, max_length=100000)
    approved: bool = True


class Ask(BaseModel):
    mode: Literal["explain", "summary", "assignment"]
    question: str = Field(min_length=2, max_length=2000)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value):
        return value.strip() if isinstance(value, str) else value

class QuizRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=160)


class QuizSubmit(BaseModel):
    answers: list[int] = Field(min_length=1, max_length=10)


def user_data(user):
    return {"id": user.id, "name": user.name, "name_ar": demo_account_name_ar(user), "email": user.email, "role": user.role}


def instructor_data(db, instructor_id):
    instructor = db.get(User, instructor_id)
    profile = db.get(InstructorProfile, instructor_id)
    return {
        "id": instructor_id,
        "name": (profile.display_name if profile else instructor.name) if instructor else None,
        "name_ar": (profile.display_name_ar or None) if profile else None,
        "office_hours": (profile.office_hours or None) if profile else None,
        "office_hours_ar": (profile.office_hours_ar or None) if profile else None,
        "office_location": (profile.office_location or None) if profile else None,
        "office_location_ar": (profile.office_location_ar or None) if profile else None,
        "is_demo": bool(profile and profile.is_demo),
    }


def course_data(course, db):
    return {"id": course.id, "code": course.code, "title": course.title,
            "title_ar": arabic_course_title(course), "instructor_id": course.instructor_id, "guidance": course.guidance,
            "instructor": instructor_data(db, course.instructor_id)}


def material_data(material, include_content=True):
    result = {"id": material.id, "title": material.title, "kind": material.kind, "approved": material.approved}
    if include_content:
        result["content"] = material.content
    return result


def check_course(db, user, course_id, manage=False):
    repo = CourseRepository(db)
    course = repo.get(course_id)
    if not course:
        raise HTTPException(404, "Course not found")
    if not repo.can_access(user, course) or (manage and user.role != "instructor"):
        raise HTTPException(403, "Course access denied")
    return course


def check_material(db, course_id, material_id):
    item = db.get(Material, material_id)
    if not item or item.course_id != course_id:
        raise HTTPException(404, "Material not found")
    return item


def safe_commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Record conflicts with an existing entry")


@app.post("/api/auth/login")
def login(data: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"token": create_session(db, user), "user": user_data(user)}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return user_data(user)


@app.post("/api/auth/logout", status_code=204)
def logout(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    token = request.headers["Authorization"][7:]
    login_session = db.get(LoginSession, token_digest(token))
    if login_session:
        db.delete(login_session)
        db.commit()


@app.get("/api/courses")
def courses(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [course_data(c, db) for c in CourseRepository(db).accessible(user)]


@app.get("/api/courses/{course_id}")
def course_details(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return course_data(check_course(db, user, course_id), db)


def campus_course_data(course):
    return {"course_id": course.id, "course_code": course.code, "course_title": course.title,
            "course_title_ar": arabic_course_title(course)}


def campus_course_ids(db, user, course_id=None):
    if course_id is not None:
        return [check_course(db, user, course_id).id]
    return [c.id for c in CourseRepository(db).accessible(user)]


def announcement_data(item, course):
    published = item.published_at
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone.utc)
    return {"id": item.id, **campus_course_data(course), "title": item.title, "title_ar": item.title_ar,
            "body": item.body, "body_ar": item.body_ar, "published_at": published.isoformat()}


def announcement_list(db, user, course_id=None):
    ids = campus_course_ids(db, user, course_id)
    query = (select(Announcement, Course)
             .join(Course, Announcement.course_id == Course.id)
             .where(Announcement.course_id.in_(ids))
             .order_by(Announcement.published_at.desc(), Announcement.id.desc()))
    return [announcement_data(item, course) for item, course in db.execute(query)]


@app.get("/api/announcements")
def announcements(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return announcement_list(db, user)


@app.get("/api/courses/{course_id}/announcements")
def course_announcements(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return announcement_list(db, user, course_id)


def calendar_data(item, course):
    return {"id": item.id, **campus_course_data(course), "title": item.title, "title_ar": item.title_ar,
            "description": item.description, "description_ar": item.description_ar,
            "date": item.date.isoformat(), "kind": item.kind}


def calendar_list(db, user, course_id=None):
    ids = campus_course_ids(db, user, course_id)
    query = (select(CalendarEvent, Course)
             .join(Course, CalendarEvent.course_id == Course.id)
             .where(CalendarEvent.course_id.in_(ids))
             .order_by(CalendarEvent.date, CalendarEvent.id))
    return [calendar_data(item, course) for item, course in db.execute(query)]


@app.get("/api/calendar")
def calendar(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return calendar_list(db, user)


@app.get("/api/courses/{course_id}/calendar")
def course_calendar(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return calendar_list(db, user, course_id)


@app.get("/api/admin/users")
def users(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "admin")
    return [user_data(u) for u in db.scalars(select(User).order_by(User.name))]


@app.post("/api/admin/users", status_code=201)
def add_user(data: NewUser, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "admin")
    if "@" not in data.email or " " in data.email:
        raise HTTPException(422, "Enter a valid email")
    new_user = User(name=data.name, email=data.email.strip().lower(), role=data.role, password_hash=hash_password(data.password))
    db.add(new_user)
    safe_commit(db)
    return user_data(new_user)


@app.post("/api/admin/courses", status_code=201)
def create_course(data: NewCourse, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "admin")
    teacher = db.get(User, data.instructor_id)
    if not teacher or teacher.role != "instructor":
        raise HTTPException(422, "Select an instructor")
    course = Course(**data.model_dump())
    db.add(course)
    safe_commit(db)
    return course_data(course, db)


@app.post("/api/admin/courses/{course_id}/enrollments", status_code=201)
def enroll(course_id: int, data: Enroll, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "admin")
    check_course(db, user, course_id)
    student = db.get(User, data.student_id)
    if not student or student.role != "student":
        raise HTTPException(422, "Select a student")
    db.add(Enrollment(student_id=student.id, course_id=course_id))
    safe_commit(db)
    return {"course_id": course_id, "student_id": student.id}


@app.patch("/api/courses/{course_id}/guidance")
def edit_guidance(course_id: int, data: Guidance, user: User = Depends(current_user), db: Session = Depends(get_db)):
    course = check_course(db, user, course_id, manage=True)
    course.guidance = data.guidance.strip()
    CourseRepository(db).save(course)
    return course_data(course, db)


@app.get("/api/courses/{course_id}/materials")
def list_materials(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_course(db, user, course_id)
    return [material_data(m, include_content=user.role == "instructor") for m in CourseRepository(db).materials(course_id, user.role == "student")]


def readable_material(db, user, course_id, material_id):
    require_role(user, "student", "instructor")
    check_course(db, user, course_id)
    material = check_material(db, course_id, material_id)
    if user.role == "student" and not material.approved:
        raise HTTPException(404, "Material not found")
    return material


@app.get("/api/courses/{course_id}/materials/{material_id}")
def read_material(course_id: int, material_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    material = readable_material(db, user, course_id, material_id)
    return {**material_data(material), "has_pdf": material.pdf_data is not None}


@app.get("/api/courses/{course_id}/materials/{material_id}/pdf")
def download_material_pdf(course_id: int, material_id: int, user: User = Depends(current_user),
                          db: Session = Depends(get_db)):
    material = readable_material(db, user, course_id, material_id)
    if material.pdf_data is None:
        raise HTTPException(404, "Original PDF not available")
    return Response(content=material.pdf_data, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="material-{material.id}.pdf"',
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    })


@app.post("/api/courses/{course_id}/materials", status_code=201)
def add_material(course_id: int, data: MaterialData, user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_course(db, user, course_id, manage=True)
    material = Material(course_id=course_id, **data.model_dump())
    return material_data(CourseRepository(db).save(material))


@app.post("/api/courses/{course_id}/materials/pdf", status_code=201)
async def upload_pdf(course_id: int, title: str = Form(...), kind: str = Form("lecture"), file: UploadFile = File(...),
                     user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_course(db, user, course_id, manage=True)
    if kind not in ("lecture", "syllabus", "assignment") or not 1 <= len(title) <= 160:
        raise HTTPException(422, "Invalid title or material kind")
    raw = await file.read(5_000_001)
    if len(raw) > 5_000_000 or not raw.startswith(b"%PDF"):
        raise HTTPException(422, "Upload a PDF file up to 5 MB")
    try:
        reader = PdfReader(io.BytesIO(raw))
        if len(reader.pages) > 100:
            raise ValueError("Too many pages")
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:
        raise HTTPException(422, "Could not read PDF")
    if not 10 <= len(text) <= 100000:
        raise HTTPException(422, "Upload a text-based PDF with 10 to 100,000 extracted characters")
    material = Material(course_id=course_id, title=title, kind=kind, content=text, approved=True, pdf_data=raw)
    return material_data(CourseRepository(db).save(material))


@app.put("/api/courses/{course_id}/materials/{material_id}")
def update_material(course_id: int, material_id: int, data: MaterialData, user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_course(db, user, course_id, manage=True)
    material = check_material(db, course_id, material_id)
    for field, value in data.model_dump().items():
        setattr(material, field, value)
    return material_data(CourseRepository(db).save(material))


@app.delete("/api/courses/{course_id}/materials/{material_id}", status_code=204)
def delete_material(course_id: int, material_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_course(db, user, course_id, manage=True)
    CourseRepository(db).delete(check_material(db, course_id, material_id))


def message_data(m):
    return {"id": m.id, "mode": m.mode, "question": m.question, "answer": m.answer,
            "sources": json.loads(m.sources), "engine": m.engine, "created_at": m.created_at.isoformat()}


@app.get("/api/courses/{course_id}/messages")
def messages(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "student")
    check_course(db, user, course_id)
    query = select(Message).where(Message.student_id == user.id, Message.course_id == course_id).order_by(Message.id)
    return [message_data(m) for m in db.scalars(query)]


@app.post("/api/courses/{course_id}/messages", status_code=201)
def ask(course_id: int, data: Ask, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "student")
    course = check_course(db, user, course_id)
    materials = CourseRepository(db).materials(course_id, only_approved=True)
    result = answer_question(materials, data.question, data.mode, course.guidance)
    message = Message(course_id=course_id, student_id=user.id, mode=data.mode, question=data.question,
                      answer=result["answer"], sources=json.dumps(result["sources"], ensure_ascii=False), engine=result["engine"])
    return message_data(CourseRepository(db).save(message))


def quiz_details(db, quiz):
    questions = list(db.scalars(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id).order_by(QuizQuestion.position)))
    items = []
    for q in questions:
        item = {"id": q.id, "prompt": q.prompt, "options": json.loads(q.options_json), "source_title": q.source_title}
        if quiz.submitted:
            item.update(correct_index=q.correct_index, selected_index=q.selected_index, explanation=q.explanation)
        items.append(item)
    return {"id": quiz.id, "topic": quiz.topic, "submitted": quiz.submitted, "score": quiz.score, "questions": items}


@app.get("/api/courses/{course_id}/quizzes")
def quiz_list(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "student")
    check_course(db, user, course_id)
    return [quiz_details(db, q) for q in db.scalars(select(Quiz).where(Quiz.student_id == user.id, Quiz.course_id == course_id).order_by(Quiz.id.desc()))]


@app.post("/api/courses/{course_id}/quizzes", status_code=201)
def generate_quiz(course_id: int, data: QuizRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "student")
    course = check_course(db, user, course_id)
    items = make_quiz(CourseRepository(db).materials(course_id, True), data.topic, guidance=course.guidance)
    if not items:
        raise HTTPException(422, "Not enough relevant approved material for 3 different English questions. Try a broader topic or ask your instructor for more sources.")
    quiz = Quiz(course_id=course_id, student_id=user.id, topic=data.topic)
    db.add(quiz)
    db.flush()
    for i, q in enumerate(items):
        db.add(QuizQuestion(quiz_id=quiz.id, position=i, prompt=q["prompt"], options_json=json.dumps(q["options"], ensure_ascii=False),
                            correct_index=q["correct_index"], explanation=q["explanation"], source_title=q["source_title"]))
    db.commit()
    return quiz_details(db, quiz)


@app.post("/api/quizzes/{quiz_id}/submit")
def submit_quiz(quiz_id: int, data: QuizSubmit, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "student")
    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_id).with_for_update())
    if not quiz or quiz.student_id != user.id:
        raise HTTPException(404, "Quiz not found")
    check_course(db, user, quiz.course_id)
    if quiz.submitted:
        raise HTTPException(409, "Quiz was already submitted")
    questions = list(db.scalars(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id).order_by(QuizQuestion.position)))
    try:
        quiz.score = score_questions(questions, data.answers)
    except ValueError as e:
        raise HTTPException(422, str(e))
    for q, answer in zip(questions, data.answers):
        q.selected_index = answer
    quiz.submitted = True
    db.commit()
    return quiz_details(db, quiz)


@app.get("/api/courses/{course_id}/reports")
def reports(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_course(db, user, course_id, manage=True)
    query = select(Quiz, User.name).join(User, Quiz.student_id == User.id).where(Quiz.course_id == course_id, Quiz.submitted.is_(True)).order_by(Quiz.id.desc())
    return [{"student_name": name, **quiz_details(db, quiz)} for quiz, name in db.execute(query)]
