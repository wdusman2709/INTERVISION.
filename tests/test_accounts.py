from modules.accounts import (initialize_accounts, create_user, authenticate, create_organization, join_organization, list_user_organizations, save_custom_rubric, list_custom_rubrics, save_organization_assessment, list_organization_assessments)

def test_accounts_and_orgs(tmp_path):
    db=tmp_path/'a.db'; initialize_accounts(db)
    uid=create_user(db,'a@example.com','Alice','correct horse battery')
    assert authenticate(db,'a@example.com','correct horse battery')['id']==uid
    assert authenticate(db,'a@example.com','wrong password') is None
    org=create_organization(db,uid,'Example Team')
    uid2=create_user(db,'b@example.com','Bob','another strong password')
    join_organization(db,uid2,org['invite_code'])
    assert len(list_user_organizations(db,uid2))==1
    save_custom_rubric(db,org['id'],uid,'Team rubric',{'accuracy':50,'clarity':50},'Be fair')
    assert list_custom_rubrics(db,org['id'])[0]['dimensions']=={'accuracy':50,'clarity':50}
    aid=save_organization_assessment(db,org['id'],uid,'Python basics','coding_explanation','Explain modulo')
    assert list_organization_assessments(db,org['id'])[0]['id']==aid
