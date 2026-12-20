"""Reaction configuration persistence and selection."""

from __future__ import annotations

import random

from sqlalchemy import select

from app.core.constants import DEFAULT_REACTIONS
from app.database.models import Reaction
from app.database.repositories.base import BaseRepository


class ReactionRepository(BaseRepository[Reaction]):
    model = Reaction

    async def list_for_chat(
        self, chat_id: int, *, active_only: bool = True
    ) -> list[Reaction]:
        stmt = select(Reaction).where(Reaction.chat_id == chat_id)
        if active_only:
            stmt = stmt.where(Reaction.is_active.is_(True))
        stmt = stmt.order_by(Reaction.weight.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def add_for_chat(
        self, chat_id: int, emoji: str, *, weight: int = 100
    ) -> Reaction:
        existing = await self.session.execute(
            select(Reaction).where(
                Reaction.chat_id == chat_id, Reaction.emoji == emoji
            )
        )
        reaction = existing.scalar_one_or_none()
        if reaction is None:
            reaction = Reaction(chat_id=chat_id, emoji=emoji, weight=weight)
            self.session.add(reaction)
        else:
            reaction.is_active = True
            reaction.weight = weight
        await self.session.flush()
        return reaction

    async def replace_for_chat(self, chat_id: int, emojis: list[str]) -> list[Reaction]:
        existing = await self.list_for_chat(chat_id)
        for reaction in existing:
            await self.session.delete(reaction)
        await self.session.flush()

        created: list[Reaction] = []
        for emoji in dict.fromkeys(emojis):
            reaction = Reaction(chat_id=chat_id, emoji=emoji)
            self.session.add(reaction)
            created.append(reaction)
        await self.session.flush()
        return created

    async def pick(self, chat_id: int) -> str:
        """Return a configured emoji or a safe default.

        Selection is weighted so admins can express preference by setting a
        higher ``weight``. If a chat has no configuration a default is used.
        """

        reactions = await self.list_for_chat(chat_id)
        if not reactions:
            return random.choice(DEFAULT_REACTIONS)
        weights = [max(1, r.weight) for r in reactions]
        return random.choices([r.emoji for r in reactions], weights=weights, k=1)[0]

    async def pick_many(self, chat_id: int, count: int) -> list[str]:
        """Return up to ``count`` distinct emojis for a batch of bots."""

        if count <= 0:
            return []
        reactions = await self.list_for_chat(chat_id)
        emojis = [r.emoji for r in reactions]
        for emoji in DEFAULT_REACTIONS:
            if emoji not in emojis:
                emojis.append(emoji)
        if not emojis:
            emojis = list(DEFAULT_REACTIONS)

        pool = emojis.copy()
        random.shuffle(pool)
        selected = pool[: min(count, len(pool))]
        while len(selected) < count:
            selected.append(random.choice(pool))
        return selected
