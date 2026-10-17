import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.bot.bot_instance import bot, dp
from app.bot.handlers import router as bot_router
from app.config import settings
from app.routers.commitments import router as commitments_router
from app.services.scheduler import scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

dp.include_router(bot_router)


async def _run_polling() -> None:
    try:
        # handle_signals=False: uvicorn owns SIGTERM/SIGINT for this process via the
        # FastAPI lifespan below. Leaving aiogram's default (True) makes it install its
        # own loop.add_signal_handler(SIGTERM, ...), which steals the signal from uvicorn
        # and leaves this coroutine's cancellation (and everything after `yield` in
        # lifespan) never running — the process then just hangs until systemd SIGKILLs it.
        await dp.start_polling(bot, handle_signals=False)
    except Exception:
        logger.exception("Bot polling crashed")
        raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    logger.info("APScheduler started")

    polling_task = asyncio.create_task(_run_polling())
    logger.info("Bot polling started")

    yield

    polling_task.cancel()
    try:
        # bounded wait: don't let a stuck polling task hang shutdown indefinitely
        # (previously this was fire-and-forget, which left the process stuck in
        # systemd's "deactivating" state for the full 90s stop timeout)
        await asyncio.wait_for(polling_task, timeout=5)
    except (asyncio.CancelledError, asyncio.TimeoutError):
        pass

    scheduler.shutdown(wait=False)
    await bot.session.close()


app = FastAPI(title="ShameStake API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.webapp_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(commitments_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
