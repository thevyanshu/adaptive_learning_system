"""Reset user data in the local SQLite database while preserving test users and ensuring fresh seed curriculum and questions."""

import asyncio
from pathlib import Path
from sqlalchemy import select, delete

from app.db.session import async_session_factory, init_db
from app.learner.models import User, UserConceptState, LearningEvent, UserGoal, LearningSession, UserMisconception
from app.assessment.models import AssessmentAttempt, QuestionAttempt, Question
from app.curriculum.service import CurriculumService
from app.assessment.service import QuestionService


async def reset_users_and_seed():
    await init_db()
    async with async_session_factory() as session:
        # Find non-test users to remove
        stmt = select(User).where(~User.username.like("%test%"))
        result = await session.execute(stmt)
        users_to_delete = result.scalars().all()
        user_ids = [u.id for u in users_to_delete]
        user_names = [u.username for u in users_to_delete]

        print(f"Removing non-test users: {user_names}")

        for uid in user_ids:
            await session.execute(delete(UserConceptState).where(UserConceptState.user_id == uid))
            await session.execute(delete(LearningEvent).where(LearningEvent.user_id == uid))
            await session.execute(delete(UserGoal).where(UserGoal.user_id == uid))
            await session.execute(delete(LearningSession).where(LearningSession.user_id == uid))
            await session.execute(delete(UserMisconception).where(UserMisconception.user_id == uid))
            await session.execute(delete(AssessmentAttempt).where(AssessmentAttempt.user_id == uid))
            await session.execute(delete(User).where(User.id == uid))

        await session.commit()
        print("Non-test user data successfully cleared.")

        # Ensure Curriculum course is ingested
        course_file = Path("data") / "courses" / "python.yaml"
        if course_file.exists():
            curr_svc = CurriculumService(session)
            course = await curr_svc.ingest_course_from_file(course_file)
            print(f"Ingested course: {course.name} ({course.id})")

        # Ensure Question bank is ingested
        q_file = Path("data") / "questions" / "python_questions.yaml"
        if q_file.exists():
            q_svc = QuestionService(session)
            q_count = await q_svc.ingest_questions_from_file(q_file)
            print(f"Ingested {q_count} questions into question bank.")

        await session.commit()
        print("Database successfully prepared for fresh UI launch!")


if __name__ == "__main__":
    asyncio.run(reset_users_and_seed())
