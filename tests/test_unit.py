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


def _assert_three_english_questions(quiz):
    assert len(quiz) == 3
    assert len({item["prompt"] for item in quiz}) == 3
    assert len({item["explanation"] for item in quiz}) == 3
    for item in quiz:
        assert len(item["options"]) == 4
        assert len({o.casefold() for o in item["options"]}) == 4
        assert 0 <= item["correct_index"] < 4
        assert not re.search(r"[\u0600-\u06ff]", " ".join([item["prompt"], item["explanation"], *item["options"]]))


def test_offline_bilingual_quiz_is_english_and_nonrepeating():
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=Offline())
    _assert_three_english_questions(quiz)
    for item in quiz:
        assert item["options"][item["correct_index"]] in item["explanation"]
        assert item["prompt"].startswith("Complete the source statement:")
        assert item["source_title"] == "Database fundamentals"


class QuizProvider:
    def __init__(self, items):
        self.items = items
        self.calls = []

    def generate(self, prompt, json_output=False):
        self.calls.append((prompt, json_output))
        return json.dumps(self.items)


def _provider_item(prompt, options, fact_id=1, explanation="A relational database stores rows and columns."):
    return {
        "fact_id": fact_id, "prompt": prompt, "options": options,
        "correct_index": 0, "explanation": explanation,
    }


def _assert_quiz_provider_called(provider):
    assert len(provider.calls) == 1
    prompt, json_output = provider.calls[0]
    assert json_output is True
    assert "English only" in prompt
    assert "DIFFERENT fact ID" in prompt


@pytest.mark.parametrize(("prompt", "options"), [
    pytest.param("Which kind of database stores rows and columns?",
                 ["relational", "جدول", "records", "التطبيع"], id="mixed-options"),
    pytest.param("أين تخزن قاعدة البيانات العلائقية البيانات؟",
                 ["indexes", "files", "tables", "keys"], id="arabic-prompt-latin-options"),
    pytest.param("Where does a relational database store data?",
                 ["فهرس", "ملفات", "جداول", "مفاتيح"], id="latin-prompt-arabic-options"),
    pytest.param("Where does a relational database store data?",
                 ["rows جدول", "files", "records", "keys"], id="balanced-mixed-option"),
    pytest.param("Where does a relational database store data?",
                 ["relational", "relational ", "files", "keys"], id="duplicate-options"),
])
def test_provider_mismatched_language_uses_english_fallback(prompt, options):
    provider = QuizProvider([_provider_item(prompt, options)])
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=provider)
    _assert_quiz_provider_called(provider)
    _assert_three_english_questions(quiz)
    assert all(item["prompt"].startswith("Complete the source statement:") for item in quiz)


@pytest.mark.parametrize(("prompt", "options"), [
    pytest.param("Where does a relational database store data?",
                 ["tables", "files", "indexes", "keys"], id="latin"),
    pytest.param("How many choices are available?",
                 ["1", "2", "3", "4"], id="neutral-numbers"),
    pytest.param("Which symbol represents equality?",
                 ["=", ">", "<", "!="], id="neutral-symbols"),
])
def test_provider_valid_item_is_preserved_and_partial_result_is_filled(prompt, options):
    provider = QuizProvider([_provider_item(prompt, options)])
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=provider)
    _assert_quiz_provider_called(provider)
    _assert_three_english_questions(quiz)
    assert quiz[0]["prompt"] == prompt
    assert quiz[0]["source_title"] == "Database fundamentals"


def test_provider_translation_and_duplicate_fact_ids_are_removed():
    first = _provider_item("Where does a relational database store data?", ["tables", "files", "indexes", "keys"])
    duplicate = _provider_item("Where is relational database information stored?", ["tables", "files", "indexes", "keys"])
    translation = _provider_item("أين تخزن قاعدة البيانات المعلومات؟", ["جداول", "ملفات", "فهارس", "مفاتيح"], fact_id=2)
    provider = QuizProvider([first, duplicate, translation])
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=provider)
    _assert_three_english_questions(quiz)
    assert quiz[0]["prompt"] == first["prompt"]
    assert duplicate["prompt"] not in [item["prompt"] for item in quiz]


def test_duplicate_source_statements_cannot_make_a_full_quiz():
    sentence = "A relational database stores data in tables with rows and columns."
    provider = QuizProvider([])
    assert make_quiz([resource("Database fundamentals", (sentence + " ") * 5)],
                     "database", adapter=provider) == []
    assert provider.calls == []


def test_provider_all_distinct_english_facts_are_used():
    provider = QuizProvider([
        _provider_item("Where are relational data stored?", ["tables", "files", "indexes", "keys"], fact_id=1),
        _provider_item("What uniquely identifies a row?", ["primary key", "column", "transaction", "query"],
                       fact_id=2, explanation="A primary key identifies a record."),
        _provider_item("Why normalize a database?", ["reduce duplication", "increase duplication", "remove rows", "hide data"],
                       fact_id=3, explanation="Normalization reduces redundant data."),
    ])
    quiz = make_quiz([resource("Database fundamentals", BILINGUAL_LECTURE)],
                     "database", adapter=provider)
    _assert_three_english_questions(quiz)
    assert [item["prompt"] for item in quiz] == [item["prompt"] for item in provider.items]


def test_provider_english_questions_can_use_arabic_only_material():
    source = "تخزن قواعد البيانات العلائقية المعلومات في جداول تحتوي صفوف وأعمدة. يحدد المفتاح الأساسي السجل الفريد وتربط المفاتيح الخارجية الجداول. يساعد التطبيع في تقليل التكرار والحفاظ على سلامة البيانات."
    provider = QuizProvider([
        _provider_item("Where are relational data stored?", ["tables", "files", "indexes", "keys"], fact_id=1),
        _provider_item("What uniquely identifies a row?", ["primary key", "column", "transaction", "query"],
                       fact_id=2, explanation="A primary key identifies a record."),
        _provider_item("Why normalize a database?", ["reduce duplication", "increase duplication", "remove rows", "hide data"],
                       fact_id=3, explanation="Normalization reduces redundant data."),
    ])
    quiz = make_quiz([resource("Database fundamentals", source)], "البيانات", adapter=provider)
    _assert_three_english_questions(quiz)
    assert all(item["source_title"] == "Database fundamentals" for item in quiz)
    assert make_quiz([resource("Database fundamentals", source)], "البيانات", adapter=Offline()) == []


def test_scoring():
    questions = [SimpleNamespace(correct_index=0), SimpleNamespace(correct_index=2)]
    assert score_questions(questions, [0, 2]) == 2
    assert score_questions(questions, [1, 2]) == 1
    with pytest.raises(ValueError):
        score_questions(questions, [0])
    with pytest.raises(ValueError):
        score_questions(questions, [0, 4])


def test_guidance_prioritizes_relevant_source_without_overriding_query():
    materials = [
        resource("Concept A", "Testing helps developers verify code."),
        resource("Concept B", "Testing checks integration boundaries."),
        resource("Unrelated", "Integration boundaries describe a network."),
    ]
    result = retrieve(materials, "testing", guidance="Focus on integration boundaries")
    assert [p.title for p in result] == ["Concept B", "Concept A"]
    fallback = answer_question(materials, "testing", "explain",
                               "Focus on integration boundaries", adapter=Offline())
    assert fallback["sources"][0] == "Concept B"
    assert "custom teaching instructions may not be fully applied" in fallback["answer"]
