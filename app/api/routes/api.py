"""JSON admin API used by the dashboard (and external integrations)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_api_admin
from app.api.schemas import (
    ChatOut,
    ChatUpdate,
    OverviewOut,
    ReactionLogOut,
    SettingIn,
    UserOut,
)
from app.core.constants import is_valid_reaction
from app.database.repositories import (
    ChatRepository,
    ReactionLogRepository,
    ReactionRepository,
    SettingsRepository,
    UserRepository,
)
from app.database.session import get_session
from app.services.analytics_service import AnalyticsService

router = APIRouter(
    prefix="/api", tags=["api"], dependencies=[Depends(require_api_admin)]
)


@router.get("/overview", response_model=OverviewOut)
async def get_overview(session: AsyncSession = Depends(get_session)) -> OverviewOut:
    data = await AnalyticsService(session).overview(recent_limit=0)
    return OverviewOut(**{k: data[k] for k in OverviewOut.model_fields})


@router.get("/chats", response_model=list[ChatOut])
async def get_chats(
    kind: str | None = Query(default=None, pattern="^(channel|group)$"),
    session: AsyncSession = Depends(get_session),
) -> list[ChatOut]:
    chats = await ChatRepository(session).list_all(kind=kind)
    return [ChatOut.model_validate(chat) for chat in chats]


@router.patch("/chats/{chat_id}", response_model=ChatOut)
async def update_chat(
    chat_id: int,
    payload: ChatUpdate,
    session: AsyncSession = Depends(get_session),
) -> ChatOut:
    repo = ChatRepository(session)
    chat = await repo.get(chat_id)
    if chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")

    if payload.is_active is not None:
        chat.is_active = payload.is_active
    if payload.monitoring_enabled is not None:
        chat.monitoring_enabled = payload.monitoring_enabled
    if payload.reaction_mode is not None:
        chat.reaction_mode = payload.reaction_mode

    if payload.reactions is not None:
        invalid = [e for e in payload.reactions if not is_valid_reaction(e)]
        if invalid:
            raise HTTPException(
                status_code=422, detail=f"Invalid reactions: {', '.join(invalid)}"
            )
        await ReactionRepository(session).replace_for_chat(chat.id, payload.reactions)

    await session.commit()
    await session.refresh(chat)
    return ChatOut.model_validate(chat)


@router.get("/chats/{chat_id}/reactions")
async def get_chat_reactions(
    chat_id: int, session: AsyncSession = Depends(get_session)
) -> list[str]:
    reactions = await ReactionRepository(session).list_for_chat(chat_id)
    return [reaction.emoji for reaction in reactions]


@router.get("/logs", response_model=list[ReactionLogOut])
async def get_logs(
    limit: int = Query(default=50, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
) -> list[ReactionLogOut]:
    logs = await ReactionLogRepository(session).recent(limit)
    return [ReactionLogOut.model_validate(log) for log in logs]


@router.get("/users", response_model=list[UserOut])
async def get_users(
    limit: int = Query(default=100, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
) -> list[UserOut]:
    users = await UserRepository(session).list_paginated(limit=limit)
    return [UserOut.model_validate(user) for user in users]


@router.get("/settings")
async def get_settings(session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    return await SettingsRepository(session).all_dict()


@router.put("/settings")
async def put_setting(
    payload: SettingIn, session: AsyncSession = Depends(get_session)
) -> dict[str, str]:
    repo = SettingsRepository(session)
    await repo.set(payload.key, payload.value)
    await session.commit()
    return {"key": payload.key, "value": payload.value}
