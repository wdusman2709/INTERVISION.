import pytest
from modules.universal_evaluator import calculate_weighted_score

def test_na_dimensions_are_excluded_from_weighted_score():
    assert calculate_weighted_score({'accuracy':100,'edge_cases':None},{'accuracy':30,'edge_cases':70}) == 100

def test_required_missing_dimension_is_still_scored():
    assert calculate_weighted_score({'accuracy':100,'completeness':0},{'accuracy':50,'completeness':50}) == 50

def test_no_applicable_dimensions_fails():
    with pytest.raises(ValueError): calculate_weighted_score({'a':None},{'a':50})
