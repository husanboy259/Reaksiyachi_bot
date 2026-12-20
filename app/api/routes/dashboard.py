"""Server-rendered admin dashboard."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user, is_dashboard_authenticated, require_admin, require_login
from app.core.config import settings
from app.core.constants import is_valid_reaction
from app.core.security import verify_login_token
from app.database.repositories import (
    AuditRepository,
    ChatRepository,
    ReactionLogRepository,
    ReactionRepository,
    SettingsRepository,
    UserRepository,
)
from app.database.session import get_session
from app.services.analytics_service import AnalyticsService
from app.services.monitoring_service import MonitoringService

APP_DIR = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = APP_DIR / "dashboard" / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.filters["dt"] = lambda value: value.strftime("%Y-%m-%d %H:%M") if value else "—"

auth_router = APIRouter(tags=["auth"])
router = APIRouter(tags=["dashboard"], dependencies=[Depends(require_login)])
admin_router = APIRouter(tags=["dashboard-admin"], dependencies=[Depends(require_admin)])


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url=url, status_code=303)


def _ctx(request: Request, **extra):
    user = current_user(request)
    base = {"authenticated": user is not None, "user": user}
    base.update(extra)
    return base


@auth_router.get("/login")
async def login_page(
    request: Request,
    token: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    if token:
        user_id = verify_login_token(token)
        if user_id is not None:
            user = await UserRepository(session).get_by_id(user_id)
            if user is not None and user.is_active:
                request.session["user_id"] = user.id
                request.session["is_admin"] = bool(user.is_admin)
                request.session["name"] = user.full_name or user.username or str(user.id)
                return _redirect("/reactions" if not user.is_admin else "/")
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context=_ctx(request, error="Login link is invalid or expired."),
            status_code=401,
        )
    if is_dashboard_authenticated(request):
        user = current_user(request)
        return _redirect("/reactions" if user and not user["is_admin"] else "/")
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"authenticated": False, "user": None, "error": None},
    )


@auth_router.post("/login")
async def login_submit(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "authenticated": False,
            "user": None,
            "error": "Use the /login link from the Telegram bot.",
        },
        status_code=403,
    )


@auth_router.get("/logout")
@auth_router.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return _redirect("/login")


@router.get("/")
async def overview(request: Request, session: AsyncSession = Depends(get_session)):
    user = require_login(request)
    if not user["is_admin"]:
        return _redirect("/reactions")
    data = await AnalyticsService(session).overview()
    chats = await ChatRepository(session).list_all()
    return templates.TemplateResponse(
        request=request,
        name="overview.html",
        context=_ctx(request, data=data, chats=chats[:8]),
    )


@router.get("/reactions")
async def reactions_page(
    request: Request,
    ok: str | None = None,
    err: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    chat_repo = ChatRepository(session)
    reaction_repo = ReactionRepository(session)
    chats = [c for c in await chat_repo.list_all() if c.is_active]
    items = []
    for chat in chats:
        reactions = await reaction_repo.list_for_chat(chat.id)
        items.append({"chat": chat, "reactions": [r.emoji for r in reactions]})
    return templates.TemplateResponse(
        request=request,
        name="reactions.html",
        context=_ctx(request, chats=chats, items=items, message=ok, error=err),
    )


@router.post("/reactions/send")
async def send_reaction(
    request: Request,
    chat_id: int = Form(...),
    message_id: int = Form(...),
    emoji: str = Form(...),
    session: AsyncSession = Depends(get_session),
):
    user = require_login(request)
    chat = await ChatRepository(session).get(chat_id)
    if chat is None or not chat.is_active:
        return _redirect("/reactions?err=Chat+not+found")
    emoji = emoji.strip()
    if not is_valid_reaction(emoji):
        return _redirect("/reactions?err=Unsupported+emoji")
    if not settings.bot_configured:
        return _redirect("/reactions?err=BOT_TOKEN%2FBOT_TOKENS+is+not+configured")

    logs = ReactionLogRepository(session)
    if await logs.already_reacted(chat.telegram_id, message_id):
        return _redirect("/reactions?err=Already+reacted")

    from app.bot import build_bots
    from app.services.reaction_service import ReactionService

    bots = build_bots()
    try:
        result = await ReactionService(bots).send_reaction(chat.telegram_id, message_id, emoji)
    finally:
        for bot in bots:
            await bot.session.close()

    if result.success:
        try:
            await logs.create(
                telegram_chat_id=chat.telegram_id,
                message_id=message_id,
                emoji=emoji,
                status="success",
                source="dashboard",
                chat_id=chat.id,
                approved_by=int(user["id"]) if user["id"] else None,
                error=result.error,
            )
            await session.commit()
        except IntegrityError:
            await session.rollback()
            return _redirect("/reactions?err=Already+reacted")
        return _redirect(f"/reactions?ok=Reaction+sent+({result.successes}/{result.total})")
    return _redirect(f"/reactions?err={result.error or 'Failed'}")


@admin_router.get("/chats")
async def chats_page(request: Request, session: AsyncSession = Depends(get_session)):
    chat_repo = ChatRepository(session)
    reaction_repo = ReactionRepository(session)
    items = []
    for chat in await chat_repo.list_all():
        reactions = await reaction_repo.list_for_chat(chat.id)
        items.append({"chat": chat, "reactions": [r.emoji for r in reactions]})
    return templates.TemplateResponse(
        request=request, name="chats.html", context=_ctx(request, items=items)
    )


@admin_router.get("/logs")
async def logs_page(
    request: Request,
    status: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    logs = await ReactionLogRepository(session).recent(200)
    if status:
        logs = [log for log in logs if log.status == status]
    return templates.TemplateResponse(
        request=request,
        name="logs.html",
        context=_ctx(request, logs=logs, status=status or ""),
    )


@admin_router.get("/users")
async def users_page(request: Request, session: AsyncSession = Depends(get_session)):
    users = await UserRepository(session).list_paginated(limit=200)
    return templates.TemplateResponse(
        request=request, name="users.html", context=_ctx(request, users=users)
    )


@admin_router.get("/settings")
async def settings_page(request: Request, session: AsyncSession = Depends(get_session)):
    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context=_ctx(
            request,
            bot_settings=await SettingsRepository(session).all_dict(),
            audit=await AuditRepository(session).recent(30),
            info={
                "bot_configured": settings.bot_configured,
                "bots": len(settings.bot_token_list),
                "database": settings.database_url.split("@")[-1],
                "redis": settings.redis_url or "disabled",
                "admins": len(settings.admin_id_list),
                "default_language": settings.default_language,
                "default_mode": settings.default_reaction_mode,
            },
        ),
    )


@admin_router.post("/chats/{chat_id}/monitoring")
async def toggle_monitoring(chat_id: int, session: AsyncSession = Depends(get_session)):
    chat = await ChatRepository(session).get(chat_id)
    if chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    chat.monitoring_enabled = not chat.monitoring_enabled
    await session.commit()
    return _redirect("/chats")


@admin_router.post("/chats/{chat_id}/active")
async def toggle_active(chat_id: int, session: AsyncSession = Depends(get_session)):
    chat = await ChatRepository(session).get(chat_id)
    if chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    chat.is_active = not chat.is_active
    await session.commit()
    return _redirect("/chats")


@admin_router.post("/chats/{chat_id}/mode")
async def change_mode(
    chat_id: int, mode: str = Form(...), session: AsyncSession = Depends(get_session)
):
    if mode not in {"auto", "manual"}:
        raise HTTPException(status_code=422, detail="Invalid mode")
    await ChatRepository(session).set_reaction_mode(chat_id, mode)
    await session.commit()
    return _redirect("/chats")


@admin_router.post("/chats/{chat_id}/reactions")
async def change_reactions(
    chat_id: int, reactions: str = Form(""), session: AsyncSession = Depends(get_session)
):
    emojis = [part for part in reactions.split() if part]
    invalid = [emoji for emoji in emojis if not is_valid_reaction(emoji)]
    if invalid:
        raise HTTPException(status_code=422, detail=f"Invalid reactions: {' '.join(invalid)}")
    await ReactionRepository(session).replace_for_chat(chat_id, emojis)
    await session.commit()
    return _redirect("/chats")


@admin_router.post("/logs/{log_id}/{action}")
async def resolve_log(log_id: int, action: str, session: AsyncSession = Depends(get_session)):
    if action not in {"approve", "reject", "retry"}:
        raise HTTPException(status_code=404, detail="Unknown action")
    if not settings.bot_configured:
        raise HTTPException(status_code=400, detail="BOT_TOKEN/BOT_TOKENS is not configured")

    from app.bot import build_bots

    bots = build_bots()
    try:
        service = MonitoringService(session, bots)
        handler = getattr(service, action)
        log = await handler(log_id, 0)
    finally:
        for bot in bots:
            await bot.session.close()

    if log is None:
        raise HTTPException(status_code=404, detail="Log not found or processed")
    return _redirect("/logs")


@admin_router.post("/settings")
async def save_setting(
    key: str = Form(...), value: str = Form(""), session: AsyncSession = Depends(get_session)
):
    await SettingsRepository(session).set(key.strip(), value)
    await session.commit()
    return _redirect("/settings")


@admin_router.post("/settings/{key}/delete")
async def delete_setting(key: str, session: AsyncSession = Depends(get_session)):
    repo = SettingsRepository(session)
    setting = await repo.get(key)
    if setting is not None:
        await repo.delete(setting)
        await session.commit()
    return _redirect("/settings")


