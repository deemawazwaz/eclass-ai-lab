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


def test_scoring():
    questions = [SimpleNamespace(correct_index=0), SimpleNamespace(correct_index=2)]
    assert score_questions(questions, [0, 2]) == 2
    assert score_questions(questions, [1, 2]) == 1
    with pytest.raises(ValueError):
        score_questions(questions, [0])
    with pytest.raises(ValueError):
        score_questions(questions, [0, 4])
