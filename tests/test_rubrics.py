from modules.rubrics import get_rubric
import pytest

def test_custom_rubric_weight_validation():
 assert sum(get_rubric('custom',{'name':'x','dimensions':{'a':60,'b':40}})['dimensions'].values())==100
 with pytest.raises(ValueError): get_rubric('custom',{'dimensions':{'a':50,'b':30}})
