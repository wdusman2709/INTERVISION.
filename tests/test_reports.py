from modules.reports import evaluation_pdf

def test_pdf_report_generation():
    row={"id":7,"evaluation_type":"general","prompt":"Question","response_text":"Answer","result":{"overall_score":85,"dimensions":{"accuracy":90,"clarity":None},"dimension_weights":{"accuracy":70,"clarity":30},"dimension_feedback":{"accuracy":"Correct","clarity":"N/A"},"strengths":["Accurate"],"improvements":["Add context"],"missing_concepts":[],"suggested_next_steps":["Practice"],"feedback":"Good work"}}
    content=evaluation_pdf(row)
    assert content.startswith(b"%PDF")
