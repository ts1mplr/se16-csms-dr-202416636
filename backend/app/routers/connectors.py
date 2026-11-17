from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import invalidate_stations_cache
from app.models.station import Connector, ConnectorStatus
from app.schemas.station import ConnectorResponse, ConnectorUpdate

router = APIRouter(prefix="/connectors", tags=["Connectors"])


@router.get(
    "",
    response_model=list[ConnectorResponse],
    summary="Danh sách các súng sạc (lọc theo trạm hoặc trạng thái)",
)
async def list_connectors(
    station_id: int | None = Query(default=None, description="Lọc theo ID trạm sạc"),
    connector_status: ConnectorStatus | None = Query(
        default=None,
        alias="status",
        description="Lọc theo trạng thái (Available, Charging, Maintenance)",
    ),
    db: AsyncSession = Depends(get_db),
) -> list[ConnectorResponse]:
    stmt = select(Connector).order_by(Connector.connector_id)
    if station_id is not None:
        stmt = stmt.where(Connector.station_id == station_id)
    if connector_status is not None:
        stmt = stmt.where(Connector.status == connector_status)

    result = await db.execute(stmt)
    connectors = result.scalars().all()
    return [ConnectorResponse.model_validate(c) for c in connectors]


@router.get(
    "/{connector_id}",
    response_model=ConnectorResponse,
    summary="Lấy thông tin chi tiết một súng sạc",
)
async def get_connector(
    connector_id: int,
    db: AsyncSession = Depends(get_db),
) -> ConnectorResponse:
    result = await db.execute(select(Connector).where(Connector.connector_id == connector_id))
    connector = result.scalar_one_or_none()
    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy súng sạc với ID {connector_id}",
        )
    return ConnectorResponse.model_validate(connector)


@router.patch(
    "/{connector_id}",
    response_model=ConnectorResponse,
    summary="Cập nhật trạng thái hoặc đơn giá của súng sạc",
)
@router.put(
    "/{connector_id}",
    response_model=ConnectorResponse,
    summary="Cập nhật súng sạc",
)
async def update_connector(
    connector_id: int,
    payload: ConnectorUpdate,
    db: AsyncSession = Depends(get_db),
) -> ConnectorResponse:
    result = await db.execute(select(Connector).where(Connector.connector_id == connector_id))
    connector = result.scalar_one_or_none()
    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy súng sạc với ID {connector_id}",
        )

    if payload.status is not None:
        connector.status = payload.status
    if payload.price_per_kwh is not None:
        connector.price_per_kwh = payload.price_per_kwh

    await db.commit()
    await db.refresh(connector)
    await invalidate_stations_cache(connector.station_id)
    return ConnectorResponse.model_validate(connector)


@router.delete(
    "/{connector_id}",
    summary="Xóa súng sạc",
)
async def delete_connector(
    connector_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    result = await db.execute(select(Connector).where(Connector.connector_id == connector_id))
    connector = result.scalar_one_or_none()
    if connector is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy súng sạc với ID {connector_id}",
        )

    if connector.status == ConnectorStatus.CHARGING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể xóa súng sạc đang trong phiên sạc (Charging)",
        )

    station_id = connector.station_id
    await db.delete(connector)
    await db.commit()
    await invalidate_stations_cache(station_id)
    return {"message": f"Đã xóa súng sạc #{connector_id} thành công"}
