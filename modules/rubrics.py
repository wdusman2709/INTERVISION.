from copy import deepcopy
RUBRIC_VERSION='2.0.0'
RUBRICS={
 'general':{'label':'General answer','dimensions':{'accuracy':25,'relevance':20,'completeness':20,'clarity':15,'reasoning':10,'structure':10},'guidance':'Assess factual correctness, relevance, completeness, clarity, reasoning and structure.'},
 'academic':{'label':'Academic answer','dimensions':{'accuracy':25,'relevance':15,'completeness':20,'conceptual_understanding':20,'reasoning':10,'clarity':10},'guidance':'Assess subject knowledge, conceptual understanding, evidence, reasoning and direct response to the prompt.'},
 'interview':{'label':'Interview answer','dimensions':{'relevance':20,'accuracy':20,'completeness':15,'communication':15,'depth':15,'problem_solving':15},'guidance':'Assess role relevance, correctness, depth, communication and problem solving.'},
 'writing':{'label':'Writing','dimensions':{'purpose':20,'content_quality':25,'organization':20,'clarity':20,'language':15},'guidance':'Assess purpose, content quality, organization, clarity and language.'},
 'coding_explanation':{'label':'Coding explanation','dimensions':{'technical_accuracy':30,'approach':20,'complexity_awareness':15,'completeness':15,'clarity':10,'edge_cases':10},'guidance':'Evaluate explanation and code reasoning. Do not claim code was executed. Mark a dimension N/A only when it genuinely cannot be assessed from the task.'},
}
def get_rubric(name, override=None):
    if override:
        dims={str(k):int(v) for k,v in override.get('dimensions',{}).items()}
        if not 2<=len(dims)<=8 or any(v<=0 for v in dims.values()) or sum(dims.values())!=100: raise ValueError('Custom rubric weights must be positive and total 100.')
        return {'label':override.get('label',override.get('name','Custom rubric')),'dimensions':dims,'guidance':override.get('guidance','Assess each dimension fairly.')}
    if name not in RUBRICS: raise ValueError(f'Unknown rubric: {name}')
    return deepcopy(RUBRICS[name])
