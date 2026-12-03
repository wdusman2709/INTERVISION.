"""Single path for 'evaluate -> persist -> audit'. Every module (Assessments, Coding Lab, Interview Studio)
uses this so scoring is never re-implemented."""
from integrations.provider_manager import get_provider
from modules.evaluation_repository import save_evaluation
from modules.audit import record_event
from modules.hardening.ai_controls import evaluate_for_user

def run_and_save(db_path, user, *, prompt, response_text, evaluation_type, source_type,
                 source_id=None, reference_answer="", rubric_instructions="", org_id=None, provider="gemini"):
    """Returns (result, evaluation_id). evaluation_id is None unless a completed result was saved."""
    result = evaluate_for_user(db_path, user["id"], get_provider(provider), prompt=prompt, response_text=response_text, evaluation_type=evaluation_type,
                                    reference_answer=reference_answer, rubric_instructions=rubric_instructions)
    if result.get("status") != "completed":
        return result, None
    eid = save_evaluation(db_path, owner_id=user["id"], org_id=org_id, source_type=source_type,
                          source_id=None if source_id is None else str(source_id),
                          prompt=prompt, response_text=response_text, result=result)
    record_event(db_path, user["id"], "evaluation_saved", f"{source_type} · {evaluation_type} · {result['overall_score']}/100 · id {eid}")
    return result, eid
