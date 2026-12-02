from modules.evaluation_repository import initialize_evaluation_storage,save_evaluation,list_evaluations

def test_personal_and_org_evaluation_scoping(tmp_path):
 db=tmp_path/'e.db'; initialize_evaluation_storage(db)
 result={'status':'completed','evaluation_type':'general','rubric_version':'2.0.0','overall_score':80}
 save_evaluation(db,owner_id=1,prompt='Q',response_text='A',result=result)
 save_evaluation(db,owner_id=2,org_id=9,prompt='Q2',response_text='A2',result=result)
 assert len(list_evaluations(db,owner_id=1))==1
 assert len(list_evaluations(db,owner_id=2))==1
 assert len(list_evaluations(db,org_id=9))==1
 assert list_evaluations(db,owner_id=3)==[]
