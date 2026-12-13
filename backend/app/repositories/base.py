from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Lớp cơ sở cho Repository Pattern dùng chung AsyncSession theo từng transaction."""

    model: type[ModelT]

    def __init__(self, db: AsyncSession, model: type[ModelT]) -> None:
        self.db = db
        self.model = model

    async def get_by_id(
        self, entity_id: int, *, for_update: bool = False
    ) -> ModelT | None:
        return await self.db.get(
            self.model, entity_id, with_for_update=for_update
        )

    def add(self, entity: ModelT) -> ModelT:
        self.db.add(entity)
        return entity

    async def delete(self, entity: ModelT) -> None:
        await self.db.delete(entity)

    async def flush(self) -> None:
        await self.db.flush()

    async def commit(self) -> None:
        await self.db.commit()

    async def refresh(self, entity: ModelT) -> None:
        await self.db.refresh(entity)

    async def rollback(self) -> None:
        await self.db.rollback()
