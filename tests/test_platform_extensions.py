from modules.coding_engine import inspect_python
from modules.analytics import summarize_scores
from modules.assessments import create_assessment,list_assessments

def test_code_inspection_never_executes():
    assert inspect_python("x = 1")["valid"]
    assert not inspect_python("def broken(:")["valid"]

def test_analytics_empty_and_scores():
    assert summarize_scores([])["count"] == 0
    assert summarize_scores([{"overall_score":70},{"overall_score":90}])["average"] == 80

def test_assessment_crud(tmp_path):
    db=tmp_path/"x.db"
    create_assessment(db,"u","Basics","Technical","Explain stacks")
    assert list_assessments(db,"u")[0]["title"] == "Basics"
