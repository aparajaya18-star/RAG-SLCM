from app.models import Document, Subject, StudySession, ChatMessage, Assessment, Attempt

def document_to_dict(document: Document):
    return {
        "document_id": document.id,
        "filename": document.filename,
        "pages": document.pages,
        "chunks": document.chunks,
        "subject_id": document.subject_id,
        "session_id": document.session_id,
        "document_type": document.document_type
    }

def attempt_to_dict(attempt: Attempt):
    return {
        "attempt_id": attempt.id,
        "assessment_id": attempt.assessment_id,
        "score": attempt.score,
        "total": attempt.total,
        "data": attempt.data,
        "created_at": attempt.created_at.isoformat()
    }

def subject_to_dict(subject: Subject, document_count: int = 0):
    return {
        "subject_id": subject.id,
        "name": subject.name,
        "code": subject.code,
        "description": subject.description,
        "document_count": document_count,
        "created_at": subject.created_at.isoformat()
    }

def session_to_dict(session: StudySession):
    return {
        "session_id": session.id,
        "subject_id": session.subject_id,
        "title": session.title,
        "created_at": session.created_at.isoformat()
    }

def message_to_dict(message: ChatMessage):
    return {
        "role": message.role,
        "content": message.content,
        "sources": message.sources or [],
        "created_at": message.created_at.isoformat()
    }

def assessment_to_dict(assessment: Assessment, include_content: bool = True):
    data = {
        "assessment_id": assessment.id,
        "kind": assessment.kind,
        "title": assessment.title,
        "subject_id": assessment.subject_id,
        "session_id": assessment.session_id,
        "config": assessment.config,
        "created_at": assessment.created_at.isoformat()
    }
    if include_content:
        data["content"] = assessment.content
    return data