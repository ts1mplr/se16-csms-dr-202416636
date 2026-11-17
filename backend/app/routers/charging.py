import asyncio
from datetime import datetime, timezone
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import AsyncSessionLocal, get_db
from app.core.redis import (
    acquire_connector_lock,
    cache_delete,
    cache_get_json,
    cache_set_json,
    invalidate_stations_cache,
    release_connector_lock,
)
from app.core.security import get_current_user
from app.models.station import Connector, ConnectorStatus
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import (
    ChargingProgressResponse,
    MeterUpdateRequest,
    StartChargingRequest,
    StopChargingRequest,
    TransactionResponse,
)

router = APIRouter(tags=["Charging & Transactions"])


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_transaction(tx: Transaction) -> TransactionResponse:
    connector = tx.connector
    station = connector.station if connector else None
    return TransactionResponse(
        transaction_id=tx.transaction_id,
        user_id=tx.user_id,
        connector_id=tx.connector_id,
        start_time=tx.start_time,
        end_time=tx.end_time,
        energy_consumed=round(tx.energy_consumed, 4),
        total_cost=round(tx.total_cost, 2),
        station_id=station.station_id if station else None,
        station_name=station.station_name if station else None,
        location_name=station.location_name if station else None,
        price_per_kwh=connector.price_per_kwh if connector else None,
        is_active=tx.end_time is None,
    )


async def _calculate_live_progress(
    tx: Transaction,
    user: User,
) -> ChargingProgressResponse:
    now = datetime.now(timezone.utc)
    start_utc = _ensure_utc(tx.start_time)
    end_utc = _ensure_utc(tx.end_time) if tx.end_time else now
    elapsed_seconds = max((end_utc - start_utc).total_seconds(), 0.0)

    connector = tx.connector
    station = connector.station
    price_per_kwh = connector.price_per_kwh

    session_meta = await cache_get_json(f"charging:session:{tx.transaction_id}")
    power_kw = settings.DEFAULT_CHARGING_POWER_KW
    manual_energy: float | None = None

    if session_meta is not None:
        power_kw = float(session_meta.get("power_kw", power_kw))
        if session_meta.get("manual_energy_kwh") is not None:
            manual_energy = float(session_meta["manual_energy_kwh"])

    if tx.end_time is not None:
        energy_consumed = tx.energy_consumed
        estimated_cost = tx.total_cost
    elif manual_energy is not None:
        energy_consumed = manual_energy
        estimated_cost = round(energy_consumed * price_per_kwh, 2)
    else:
        simulated_hours = (elapsed_seconds * settings.SIMULATION_SPEED_MULTIPLIER) / 3600.0
        raw_energy = simulated_hours * power_kw
        if price_per_kwh > 0 and user.balance > 0:
            max_affordable_kwh = user.balance / price_per_kwh
            energy_consumed = min(raw_energy, max_affordable_kwh)
        else:
            energy_consumed = raw_energy
        estimated_cost = round(energy_consumed * price_per_kwh, 2)

    remaining_balance = max(round(user.balance - estimated_cost, 2), 0.0)

    return ChargingProgressResponse(
        transaction_id=tx.transaction_id,
        user_id=user.user_id,
        connector_id=connector.connector_id,
        station_id=station.station_id,
        station_name=station.station_name,
        location_name=station.location_name,
        price_per_kwh=price_per_kwh,
        power_kw=power_kw,
        start_time=tx.start_time,
        elapsed_seconds=round(elapsed_seconds, 2),
        energy_consumed=round(energy_consumed, 4),
        estimated_cost=round(estimated_cost, 2),
        user_balance=round(user.balance, 2),
        remaining_balance=remaining_balance,
        is_active=tx.end_time is None,
    )


@router.post(
    "/charging/start",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Bắt đầu phiên sạc mới trên một súng sạc (Connector)",
)
async def start_charging(
    payload: StartChargingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    if current_user.balance <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Số dư ví không đủ để bắt đầu phiên sạc. Vui lòng nạp thêm tiền vào ví.",
        )

    locked = await acquire_connector_lock(payload.connector_id)
    if not locked:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Súng sạc đang được thao tác bởi người dùng khác, vui lòng thử lại.",
        )

    try:
        stmt = (
            select(Connector)
            .options(selectinload(Connector.station))
            .where(Connector.connector_id == payload.connector_id)
        )
        result = await db.execute(stmt)
        connector = result.scalar_one_or_none()
        if connector is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy súng sạc với ID {payload.connector_id}",
            )

        if connector.status != ConnectorStatus.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Súng sạc hiện không khả dụng (Trạng thái: {connector.status.value})",
            )

        now = datetime.now(timezone.utc)
        connector.status = ConnectorStatus.CHARGING

        transaction = Transaction(
            user_id=current_user.user_id,
            connector_id=connector.connector_id,
            start_time=now,
            end_time=None,
            energy_consumed=0.0,
            total_cost=0.0,
        )
        db.add(transaction)
        await db.commit()

        tx_stmt = (
            select(Transaction)
            .options(selectinload(Transaction.connector).selectinload(Connector.station))
            .where(Transaction.transaction_id == transaction.transaction_id)
        )
        tx_res = await db.execute(tx_stmt)
        created_tx = tx_res.scalar_one()

        power_kw = payload.power_kw or settings.DEFAULT_CHARGING_POWER_KW
        await cache_set_json(
            f"charging:session:{created_tx.transaction_id}",
            {
                "transaction_id": created_tx.transaction_id,
                "user_id": current_user.user_id,
                "connector_id": connector.connector_id,
                "station_id": connector.station_id,
                "price_per_kwh": connector.price_per_kwh,
                "power_kw": power_kw,
                "start_time": now.isoformat(),
                "manual_energy_kwh": None,
            },
            ttl=86400,
        )
        await invalidate_stations_cache(connector.station_id)
        return _format_transaction(created_tx)
    finally:
        await release_connector_lock(payload.connector_id)


async def _stop_charging_session(
    tx: Transaction,
    user: User,
    explicit_energy: float | None,
    db: AsyncSession,
) -> TransactionResponse:
    if tx.end_time is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phiên sạc này đã kết thúc trước đó",
        )

    now = datetime.now(timezone.utc)
    if explicit_energy is not None:
        energy_consumed = round(explicit_energy, 4)
    else:
        progress = await _calculate_live_progress(tx, user)
        energy_consumed = progress.energy_consumed

    connector = tx.connector
    price_per_kwh = connector.price_per_kwh if connector else 0.0
    total_cost = round(energy_consumed * price_per_kwh, 2)

    # Deduct from user wallet balance
    user.balance = max(round(user.balance - total_cost, 2), 0.0)

    tx.end_time = now
    tx.energy_consumed = energy_consumed
    tx.total_cost = total_cost

    if connector is not None:
        connector.status = ConnectorStatus.AVAILABLE

    await db.commit()
    await db.refresh(tx)

    await cache_delete(f"charging:session:{tx.transaction_id}")
    if connector is not None:
        await invalidate_stations_cache(connector.station_id)

    return _format_transaction(tx)


@router.post(
    "/charging/stop",
    response_model=TransactionResponse,
    summary="Dừng phiên sạc và thanh toán tự động từ số dư ví",
)
async def stop_charging(
    payload: StopChargingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    stmt = select(Transaction).options(
        selectinload(Transaction.connector).selectinload(Connector.station)
    )
    if payload.transaction_id is not None:
        stmt = stmt.where(Transaction.transaction_id == payload.transaction_id)
    else:
        stmt = (
            stmt.where(
                Transaction.user_id == current_user.user_id,
                Transaction.end_time.is_(None),
            )
            .order_by(Transaction.start_time.desc())
            .limit(1)
        )

    result = await db.execute(stmt)
    tx = result.scalar_one_or_none()
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy phiên sạc đang hoạt động để dừng",
        )

    if tx.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền dừng phiên sạc của người dùng khác",
        )

    return await _stop_charging_session(tx, current_user, payload.energy_consumed, db)


@router.post(
    "/charging/{transaction_id}/stop",
    response_model=TransactionResponse,
    summary="Dừng phiên sạc theo transaction_id",
)
async def stop_charging_by_id(
    transaction_id: int,
    energy_consumed: float | None = Query(
        default=None,
        ge=0,
        description="Sản lượng điện tiêu thụ (kWh) nếu muốn truyền thủ công",
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.connector).selectinload(Connector.station))
        .where(Transaction.transaction_id == transaction_id)
    )
    result = await db.execute(stmt)
    tx = result.scalar_one_or_none()
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phiên sạc #{transaction_id}",
        )

    if tx.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền dừng phiên sạc của người dùng khác",
        )

    return await _stop_charging_session(tx, current_user, energy_consumed, db)


@router.get(
    "/charging/active",
    response_model=list[ChargingProgressResponse],
    summary="Danh sách các phiên sạc đang diễn ra của người dùng hiện tại",
)
async def get_my_active_charging_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChargingProgressResponse]:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.connector).selectinload(Connector.station))
        .where(
            Transaction.user_id == current_user.user_id,
            Transaction.end_time.is_(None),
        )
        .order_by(Transaction.start_time.desc())
    )
    result = await db.execute(stmt)
    active_txs = result.scalars().all()
    return [await _calculate_live_progress(tx, current_user) for tx in active_txs]


@router.get(
    "/charging/{transaction_id}/status",
    response_model=ChargingProgressResponse,
    summary="Xem tiến độ thời gian thực của một phiên sạc",
)
async def get_charging_status(
    transaction_id: int,
    db: AsyncSession = Depends(get_db),
) -> ChargingProgressResponse:
    stmt = (
        select(Transaction)
        .options(
            selectinload(Transaction.user),
            selectinload(Transaction.connector).selectinload(Connector.station),
        )
        .where(Transaction.transaction_id == transaction_id)
    )
    result = await db.execute(stmt)
    tx = result.scalar_one_or_none()
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phiên sạc #{transaction_id}",
        )
    return await _calculate_live_progress(tx, tx.user)


@router.post(
    "/charging/{transaction_id}/meter",
    response_model=ChargingProgressResponse,
    summary="Cập nhật chỉ số điện tiêu thụ (MeterValues) cho phiên sạc đang chạy",
)
async def update_charging_meter(
    transaction_id: int,
    payload: MeterUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> ChargingProgressResponse:
    stmt = (
        select(Transaction)
        .options(
            selectinload(Transaction.user),
            selectinload(Transaction.connector).selectinload(Connector.station),
        )
        .where(Transaction.transaction_id == transaction_id)
    )
    result = await db.execute(stmt)
    tx = result.scalar_one_or_none()
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phiên sạc #{transaction_id}",
        )
    if tx.end_time is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phiên sạc đã kết thúc, không thể cập nhật chỉ số điện",
        )

    tx.energy_consumed = round(payload.energy_consumed, 4)
    tx.total_cost = round(tx.energy_consumed * tx.connector.price_per_kwh, 2)
    await db.commit()

    session_key = f"charging:session:{transaction_id}"
    session_meta = await cache_get_json(session_key) or {
        "transaction_id": transaction_id,
        "user_id": tx.user_id,
        "connector_id": tx.connector_id,
        "station_id": tx.connector.station_id,
        "price_per_kwh": tx.connector.price_per_kwh,
        "power_kw": settings.DEFAULT_CHARGING_POWER_KW,
        "start_time": tx.start_time.isoformat(),
    }
    session_meta["manual_energy_kwh"] = round(payload.energy_consumed, 4)
    await cache_set_json(session_key, session_meta, ttl=86400)

    return await _calculate_live_progress(tx, tx.user)


@router.get(
    "/transactions",
    response_model=list[TransactionResponse],
    summary="Danh sách toàn bộ lịch sử phiên sạc (hỗ trợ lọc theo user, súng sạc, trạng thái)",
)
async def list_transactions(
    user_id: int | None = Query(default=None, description="Lọc theo ID người dùng"),
    connector_id: int | None = Query(default=None, description="Lọc theo ID súng sạc"),
    active_only: bool = Query(default=False, description="Chỉ lấy các phiên đang sạc"),
    db: AsyncSession = Depends(get_db),
) -> list[TransactionResponse]:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.connector).selectinload(Connector.station))
        .order_by(Transaction.start_time.desc())
    )
    if user_id is not None:
        stmt = stmt.where(Transaction.user_id == user_id)
    if connector_id is not None:
        stmt = stmt.where(Transaction.connector_id == connector_id)
    if active_only:
        stmt = stmt.where(Transaction.end_time.is_(None))

    result = await db.execute(stmt)
    txs = result.scalars().all()
    return [_format_transaction(tx) for tx in txs]


@router.get(
    "/transactions/{transaction_id}",
    response_model=TransactionResponse,
    summary="Chi tiết một phiên sạc theo ID",
)
async def get_transaction(
    transaction_id: int,
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.connector).selectinload(Connector.station))
        .where(Transaction.transaction_id == transaction_id)
    )
    result = await db.execute(stmt)
    tx = result.scalar_one_or_none()
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phiên sạc #{transaction_id}",
        )
    return _format_transaction(tx)


@router.websocket("/charging/ws/{transaction_id}")
async def charging_progress_websocket(websocket: WebSocket, transaction_id: int) -> None:
    """Real-time WebSocket stream for monitoring an active charging session."""
    await websocket.accept()
    try:
        while True:
            async with AsyncSessionLocal() as db:
                stmt = (
                    select(Transaction)
                    .options(
                        selectinload(Transaction.user),
                        selectinload(Transaction.connector).selectinload(Connector.station),
                    )
                    .where(Transaction.transaction_id == transaction_id)
                )
                result = await db.execute(stmt)
                tx = result.scalar_one_or_none()
                if tx is None:
                    await websocket.send_json({"error": "Transaction not found"})
                    break

                progress = await _calculate_live_progress(tx, tx.user)
                await websocket.send_json(progress.model_dump(mode="json"))

                if not progress.is_active:
                    break

            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
