from fastapi import APIRouter

from app.core.exceptions import AppError
from app.db.database import (
    create_interview_session,
    get_interview_question,
    get_interview_report_by_session,
    get_interview_session,
    get_match_result,
    init_db,
    list_interview_answers,
    list_interview_questions,
    list_interview_sessions,
    save_interview_answer,
    save_interview_questions,
    save_interview_report,
)
from app.schemas.answer import AnswerSubmitRequest, InterviewAnswerResponse
from app.schemas.interview import InterviewSessionCreate, InterviewSessionResponse
from app.schemas.question import GenerateQuestionsRequest, InterviewQuestionResponse
from app.schemas.report import InterviewReportResponse
from app.schemas.response import ApiResponse, success_response
from app.services.answer_scorer import score_answer_with_llm
from app.services.question_generator import generate_questions_with_llm
from app.services.report_generator import generate_report_with_llm

router = APIRouter(prefix="/interviews", tags=["interviews"])


@router.post("", response_model=ApiResponse[InterviewSessionResponse])
def create_interview(
    request: InterviewSessionCreate,
) -> ApiResponse[InterviewSessionResponse]:
    """根据岗位匹配结果创建面试会话。"""
    init_db()

    try:
        session = create_interview_session(
            match_result_id=request.match_result_id,
            title=request.title,
        )
    except ValueError as exc:
        raise AppError(code=7001, message=str(exc)) from exc

    return success_response(data=InterviewSessionResponse(**session))


@router.get("", response_model=ApiResponse[list[InterviewSessionResponse]])
def list_interviews() -> ApiResponse[list[InterviewSessionResponse]]:
    """查询所有面试会话。"""
    init_db()
    sessions = [
        InterviewSessionResponse(**item)
        for item in list_interview_sessions()
    ]
    return success_response(data=sessions)


@router.post(
    "/{interview_id}/questions/generate",
    response_model=ApiResponse[list[InterviewQuestionResponse]],
)
def generate_questions(
    interview_id: int,
    request: GenerateQuestionsRequest,
) -> ApiResponse[list[InterviewQuestionResponse]]:
    """根据面试会话生成面试题。"""
    init_db()

    interview = get_interview_session(interview_id)

    if interview is None:
        raise AppError(code=7002, message="面试会话不存在")

    match_result = get_match_result(interview["match_result_id"])

    if match_result is None:
        raise AppError(code=7003, message="匹配结果不存在")

    generated = generate_questions_with_llm(
        match_result=match_result,
        count=request.count,
    )

    try:
        saved_questions = save_interview_questions(
            interview_session_id=interview_id,
            questions=[
                item.model_dump()
                for item in generated.questions
            ],
        )
    except ValueError as exc:
        raise AppError(code=7004, message=str(exc)) from exc

    questions = [
        InterviewQuestionResponse(**item)
        for item in saved_questions
    ]

    return success_response(data=questions)


@router.get(
    "/{interview_id}/questions",
    response_model=ApiResponse[list[InterviewQuestionResponse]],
)
def list_questions(
    interview_id: int,
) -> ApiResponse[list[InterviewQuestionResponse]]:
    """查询某个面试会话下的面试题。"""
    init_db()

    if get_interview_session(interview_id) is None:
        raise AppError(code=7002, message="面试会话不存在")

    questions = [
        InterviewQuestionResponse(**item)
        for item in list_interview_questions(interview_id)
    ]

    return success_response(data=questions)


@router.post(
    "/questions/{question_id}/answer",
    response_model=ApiResponse[InterviewAnswerResponse],
)
def submit_answer(
    question_id: int,
    request: AnswerSubmitRequest,
) -> ApiResponse[InterviewAnswerResponse]:
    """提交用户回答，并调用 AI 评分。"""
    init_db()

    question = get_interview_question(question_id)

    if question is None:
        raise AppError(code=7101, message="面试题不存在")

    score_result = score_answer_with_llm(
        question=question,
        answer=request.answer,
    )

    try:
        saved_answer = save_interview_answer(
            interview_question_id=question_id,
            answer=request.answer,
            score=score_result.score,
            strengths=score_result.strengths,
            weaknesses=score_result.weaknesses,
            suggestions=score_result.suggestions,
        )
    except ValueError as exc:
        raise AppError(code=7102, message=str(exc)) from exc

    return success_response(data=InterviewAnswerResponse(**saved_answer))


@router.get(
    "/questions/{question_id}/answers",
    response_model=ApiResponse[list[InterviewAnswerResponse]],
)
def list_answers(
    question_id: int,
) -> ApiResponse[list[InterviewAnswerResponse]]:
    """查询某道题下的回答记录。"""
    init_db()

    if get_interview_question(question_id) is None:
        raise AppError(code=7101, message="面试题不存在")

    answers = [
        InterviewAnswerResponse(**item)
        for item in list_interview_answers(question_id)
    ]

    return success_response(data=answers)


@router.post(
    "/{interview_id}/report/generate",
    response_model=ApiResponse[InterviewReportResponse],
)
def generate_report(
    interview_id: int,
) -> ApiResponse[InterviewReportResponse]:
    """根据整场面试回答生成面试报告。"""
    init_db()

    interview = get_interview_session(interview_id)

    if interview is None:
        raise AppError(code=7002, message="面试会话不存在")

    questions = list_interview_questions(interview_id)

    question_answer_items = []

    for question in questions:
        answers = list_interview_answers(question["id"])

        if not answers:
            continue

        latest_answer = answers[0]
        question_answer_items.append(
            {
                "question": question,
                "answer": latest_answer,
            }
        )

    generated = generate_report_with_llm(
        interview=interview,
        question_answer_items=question_answer_items,
    )

    try:
        saved_report = save_interview_report(
            interview_session_id=interview_id,
            overall_score=generated.overall_score,
            summary=generated.summary,
            strengths=generated.strengths,
            weaknesses=generated.weaknesses,
            suggestions=generated.suggestions,
        )
    except ValueError as exc:
        raise AppError(code=9004, message=str(exc)) from exc

    return success_response(data=InterviewReportResponse(**saved_report))


@router.get(
    "/{interview_id}/report",
    response_model=ApiResponse[InterviewReportResponse | None],
)
def get_report(
    interview_id: int,
) -> ApiResponse[InterviewReportResponse | None]:
    """查询某个面试会话的最新报告。"""
    init_db()

    if get_interview_session(interview_id) is None:
        raise AppError(code=7002, message="面试会话不存在")

    report = get_interview_report_by_session(interview_id)

    if report is None:
        return success_response(data=None)

    return success_response(data=InterviewReportResponse(**report))