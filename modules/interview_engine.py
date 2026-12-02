from .question_generator import starter_questions

def build_session(topic="General", count=5):
    questions=starter_questions(topic)
    return questions[:max(1,min(int(count),len(questions)))]
