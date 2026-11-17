from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.deps import DB, AdminUser
from app.models import Connector, ConnectorStatus, Transaction
from app.schemas import ConnectorRead, ConnectorUpdate

router = APIRouter(prefix="/connectors", tags=["Connectors"])


async def _get_connector(db, connector_id: int, lock: bool = False) -> Connector:
    stmt = select(Connector).where(Connector.connector_id == connector_id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    connector = await db.scalar(stmt)
    if connector is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy súng sạc")
    return connector


@router.get("/{connector_id}", response_model=ConnectorRead)
async def get_connector(connector_id: int, db: DB):
    return await _get_connector(db, connector_id)


@router.patch("/{connector_id}", response_model=ConnectorRead)
async def update_connector(connector_id: int, data: ConnectorUpdate, _: AdminUser, db: DB):
    connector = await _get_connector(db, connector_id, lock=True)
    if connector.status == ConnectorStatus.CHARGING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Súng đang sạc, không thể chỉnh sửa")
    if data.status == ConnectorStatus.CHARGING:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Trạng thái Charging chỉ được đặt thông qua phiên sạc",
        )
    if data.status is not None:
        connector.status = data.status
    if data.price_per_kwh is not None:
        connector.price_per_kwh = data.price_per_kwh
    await db.commit()
    return connector


@router.delete("/{connector_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connector(connector_id: int, _: AdminUser, db: DB):
    connector = await _get_connector(db, connector_id, lock=True)
    if connector.status == ConnectorStatus.CHARGING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Súng đang sạc, không thể xoá")
    used = await db.scalar(
        select(Transaction.transaction_id).where(Transaction.connector_id == connector_id).limit(1)
    )
    if used is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Súng đã có lịch sử giao dịch, hãy chuyển sang Maintenance"
        )
    await db.delete(connector)
    await db.commit()
