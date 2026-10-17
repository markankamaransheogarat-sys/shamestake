import logging

from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings

logger = logging.getLogger(__name__)

# APScheduler's SQLAlchemyJobStore uses plain (sync) SQLAlchemy, not asyncpg,
# so we derive a psycopg (v3) URL from the async one used everywhere else.
_JOBSTORE_URL = settings.database_url.replace("postgresql+asyncpg", "postgresql+psycopg")

scheduler = AsyncIOScheduler(
    jobstores={"default": SQLAlchemyJobStore(url=_JOBSTORE_URL, tablename="apscheduler_jobs")},
    # our jobs are coroutines (check_deadline_job) — run them on the event loop itself
    # instead of APScheduler's default ThreadPoolExecutor, whose non-daemon worker
    # threads otherwise block the process from exiting on shutdown.
    executors={"default": AsyncIOExecutor()},
    timezone=settings.timezone,
)


def schedule_deadline_check(commitment_id: str, deadline_at) -> None:
    from app.services.deadline import check_deadline_job  # local import avoids circular import

    scheduler.add_job(
        check_deadline_job,
        trigger="date",
        run_date=deadline_at,
        args=[commitment_id],
        id=commitment_id,
        replace_existing=True,
        misfire_grace_time=None,  # a job that fires late (server was down) must still run
    )
    logger.info("Scheduled deadline check for commitment %s at %s", commitment_id, deadline_at)


def cancel_deadline_check(commitment_id: str) -> None:
    if scheduler.get_job(commitment_id):
        scheduler.remove_job(commitment_id)
        logger.info("Cancelled deadline check for commitment %s", commitment_id)
