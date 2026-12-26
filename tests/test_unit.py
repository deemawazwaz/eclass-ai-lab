import json
import re
from types import SimpleNamespace

import pytest

from app.assistant import answer_question, make_quiz, retrieve, score_questions
from app.security import hash_password, verify_password


class Offline:
    def generate(self, *args, **kwargs):
        raise RuntimeError("offline")


def resource(title, content, kind="lecture"):
    return SimpleNamespace(title=title, content=content, kind=kind)


def test_password_hash_and_verify():
    hashed = hash_password("course-password")
    assert hashed != "course-password"
    assert verify_password("course-password", hashed)
    assert not verify_password("wrong", hashed)
    assert hash_password("course-password") != hashed


def test_retrieval_is_relevant_and_does_not_use_assignment_in_explanation():
    resources = [resource("Programming", "A stack uses last in first out."),
                 resource("Assignment", "Implement stack using C++.", "assignment")]
    result = retrieve(resources, "What is a stack?")
    assert [p.title for p in result] == ["Programming"]
    assert retrieve(resources, "astronomy") == []


@pytest.mark.parametrize(("query", "content"), [
    pytest.param("اشرح البَرْمَجَة", "مقدمة في البرمجة", id="vocalized-query"),
    pytest.param("اشرح البرمجة", "مقدمة في البَرْمَجَة", id="vocalized-source"),
])
def test_retrieval_ignores_arabic_diacritics(query, content):
    resources = [resource("Networks", "مقدمة في الشبكات"), resource("Programming", content)]
    result = retrieve(resources, query)
    assert [(p.title, p.text) for p in result] == [("Programming", content)]


def test_assignment_solution_refusal():
    result = answer_question([resource("Assignment", "Implement a stack.", "assignment")],
                             "Solve my assignment", "assignment", adapter=Offline())
    assert result["engine"] == "policy"
    assert "cannot provide" in result["answer"]


def test_offline_answer_is_labeled_and_sourced():
    result = answer_question([resource("Lecture", "Unit testing checks modules in isolation.")],
                             "Explain unit testing", "explain", adapter=Offline())
    assert result["engine"] == "source-retrieval"
    assert result["sources"] == ["Lecture"]


def test_adapter_response_is_used():
    class MockProvider:
        def generate(self, prompt, json_output=False):
            assert "Lecture" in prompt
            assert "IMPORTANT" in prompt
            return "Unit tests check isolated components [1]."
    result = answer_question([resource("Lecture", "Unit testing checks isolated modules.")],
                             "Unit testing", "explain", "IMPORTANT", adapter=MockProvider())
    assert result["engine"] == "external-model"
    assert "[1]" in result["answer"]


def test_offline_quiz_is_source_based():
    material = resource("Requirements", "Functional requirements describe system behavior. "
                        "Integration testing verifies interactions between components. "
                        "The Repository pattern encapsulates persistence operations.")
    quiz = make_quiz([material], "requirements", adapter=Offline())
    assert quiz
    for question in quiz:
        assert len(question["options"]) == 4
        assert question["source_title"] == "Requirements"
        assert question["options"][question["correct_index"]] in question["explanation"]


BILINGUAL_LECTURE = (
    "A relational database stores data in tables with rows and columns. "
    "A primary key uniquely identifies a row and foreign keys reference related records. "
    "Normalization reduces duplication and maintains integrity across tables.\n"
    "تخزن قواعد البيانات العلائقية المعلومات في جداول تحتوي صفوف وأعمدة. "
    "يحدد المفتاح الأساسي السجل الفريد وتربط المفاتيح الخارجية الجداول. "
    "يساعد التطبيع في تقليل التكرار والحفاظ على سلامة البيانات."
)


def test_offline_bilingual_quiz_keeps_options_in_question_language():
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "", adapter=Offline(), count=6)
    assert len(quiz) == 6
    english, arabic = 0, 0
    for item in quiz:
        assert item["options"][item["correct_index"]] in item["explanation"]
        if item["prompt"].startswith("أكمل العبارة"):
            arabic += 1
            assert all(re.fullmatch(r"[\u0600-\u06ff]+", option) for option in item["options"])
        else:
            english += 1
            assert item["prompt"].startswith("Complete the source statement:")
            assert all(re.fullmatch(r"[a-zA-Z]+", option) for option in item["options"])
    assert english and arabic


class QuizProvider:
    def __init__(self, item):
        self.item = item
        self.calls = []

    def generate(self, prompt, json_output=False):
        self.calls.append((prompt, json_output))
        return json.dumps([self.item])


def _provider_item(prompt, options):
    return {
        "prompt": prompt,
        "options": options,
        "correct_index": 0,
        "explanation": "A relational database stores rows and columns.",
        "source_title": "Database fundamentals",
    }


def _assert_quiz_provider_called(provider):
    assert len(provider.calls) == 1
    prompt, json_output = provider.calls[0]
    assert json_output is True
    assert "do not mix Arabic and English distractors" in prompt


@pytest.mark.parametrize(("prompt", "options"), [
    pytest.param("Which kind of database stores rows and columns?",
                 ["relational", "جدول", "records", "التطبيع"], id="mixed-options"),
    pytest.param("أين تخزن قاعدة البيانات العلائقية البيانات؟",
                 ["indexes", "files", "tables", "keys"], id="arabic-prompt-latin-options"),
    pytest.param("Where does a relational database store data?",
                 ["فهرس", "ملفات", "جداول", "مفاتيح"], id="latin-prompt-arabic-options"),
    pytest.param("Where does a relational database store data?",
                 ["rows جدول", "files", "records", "keys"], id="balanced-mixed-option"),
])
def test_provider_mismatched_language_uses_consistent_fallback(prompt, options):
    provider = QuizProvider(_provider_item(prompt, options))
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=provider)
    _assert_quiz_provider_called(provider)
    assert quiz
    assert provider.item not in quiz
    assert all(item["prompt"].startswith("Complete the source statement:") for item in quiz)
    assert all(re.fullmatch(r"[a-zA-Z]+", option) for item in quiz for option in item["options"])


@pytest.mark.parametrize(("prompt", "options"), [
    pytest.param("Where does a relational database store data?",
                 ["tables", "files", "indexes", "keys"], id="latin"),
    pytest.param("أين تخزن قاعدة البيانات العلائقية البيانات؟",
                 ["جداول", "ملفات", "فهارس", "مفاتيح"], id="arabic"),
    pytest.param("How many choices are available?",
                 ["1", "2", "3", "4"], id="neutral-numbers"),
    pytest.param("أي رمز يمثل المقارنة؟",
                 ["=", ">", "<", "!="], id="neutral-symbols"),
])
def test_provider_consistent_language_preserves_item(prompt, options):
    provider = QuizProvider(_provider_item(prompt, options))
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=provider)
    _assert_quiz_provider_called(provider)
    assert quiz == [provider.item]


def test_scoring():
    questions = [SimpleNamespace(correct_index=0), SimpleNamespace(correct_index=2)]
    assert score_questions(questions, [0, 2]) == 2
    assert score_questions(questions, [1, 2]) == 1
    with pytest.raises(ValueError):
        score_questions(questions, [0])
    with pytest.raises(ValueError):
        score_questions(questions, [0, 4])
