from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class InterviewQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    question_text: str
    category: str
    difficulty: str
    suggested_answer: Optional[str] = None
    user_answer: Optional[str] = None
    ai_evaluation: Optional[str] = None
    score: float
    time_spent_seconds: int

class InterviewResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    overall_score: float
    technical_depth_score: float
    communication_score: float
    problem_solving_score: float
    project_knowledge_score: float
    strengths: List[str] = []
    weaknesses: List[str] = []
    recommendations: List[str] = []
    created_at: datetime

class InterviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    job_id: Optional[int] = None
    role_title: str
    interview_type: str
    difficulty: str
    status: str
    score: float
    feedback_summary: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    questions: List[InterviewQuestionOut] = []
    result: Optional[InterviewResultOut] = None

class CreateInterviewRequest(BaseModel):
    role_title: str = Field(..., min_length=2, max_length=255)
    interview_type: str = "Technical"  # Technical, Behavioral, HR, System Design, Project
    difficulty: str = "Medium"  # Easy, Medium, Hard
    job_id: Optional[int] = None
    num_questions: int = Field(default=3, ge=1, le=10)

class SubmitAnswerRequest(BaseModel):
    user_answer: str = Field(..., min_length=5)
    time_spent_seconds: int = Field(default=60, ge=0)

class QuestionBankItem(BaseModel):
    id: str
    role: str
    category: str
    difficulty: str
    question: str
    key_points: List[str]
    sample_answer: str
