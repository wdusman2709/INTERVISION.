from modules.rubrics import RUBRICS, get_rubric

def test_builtin_rubrics_have_valid_weights():
    for key in RUBRICS:
        rubric=get_rubric(key)
        assert 2 <= len(rubric['dimensions']) <= 8
        assert sum(rubric['dimensions'].values()) == 100

def test_coding_explanation_dimensions():
    rubric=get_rubric('coding_explanation')
    assert 'technical_accuracy' in rubric['dimensions']
    assert 'edge_cases' in rubric['dimensions']
