import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .core.config import settings
from .db import AsyncSessionLocal, engine
from .db.session import IncompatibleSchemaError, create_all
from .routers import admin, auth, reservations, sessions, stations, wallet
from .seed import seed_all
from .services.ticker import ticker_loop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("csms")


async def _init_database() -> None:
    """Chờ PostgreSQL sẵn sàng rồi tạo bảng + seed dữ liệu."""
    last_error: Exception | None = None
    for attempt in range(1, 11):
        try:
            await create_all()
            async with AsyncSessionLocal() as db:
                await seed_all(db)
            logger.info("Khởi tạo database + seed dữ liệu thành công")
            return
        except IncompatibleSchemaError:
            raise
        except Exception as exc:  # pragma: no cover - phụ thuộc môi trường
            last_error = exc
            logger.warning("Kết nối database thất bại (lần %s/10): %s", attempt, exc)
            await asyncio.sleep(2)
    raise RuntimeError(f"Không thể khởi tạo database: {last_error}")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await _init_database()

    stop_event = asyncio.Event()
    ticker_task = asyncio.create_task(ticker_loop(stop_event), name="csms-ticker")

    try:
        yield
    finally:
        stop_event.set()
        ticker_task.cancel()
        try:
            await ticker_task
        except asyncio.CancelledError:
            pass
        await engine.dispose()


class ValidationErrorOut(BaseModel):
    detail: str


app = FastAPI(
    title="CSMS – Hệ thống quản lý trạm sạc xe điện (giả lập)",
    version="1.0.0",
    lifespan=lifespan,
    responses={422: {"model": ValidationErrorOut, "description": "Dữ liệu không hợp lệ"}},
    # Đưa tài liệu vào dưới tiền tố /api/* để Nginx trong container frontend
    # proxy được toàn bộ (mặc định /docs + /openapi.json nằm ngoài /api/).
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    # Tắt redirect thêm/bớt dấu "/": Starlette dựng URL tuyệt đối từ header Host,
    # mà phía sau Cloudflare Tunnel header này là 127.0.0.1 -> trả Location sai.
    redirect_slashes=False,
)

FIELD_LABELS = {
    "username": "Tên đăng nhập", "password": "Mật khẩu", "amount": "Số tiền",
    "start_time": "Giờ bắt đầu", "end_time": "Giờ kết thúc", "charger_id": "Mã trụ",
    "lat": "Vĩ độ", "lon": "Kinh độ", "price_per_hour": "Đơn giá",
    "address": "Địa chỉ", "code": "Mã trụ", "reason": "Lý do", "status": "Trạng thái",
    "current_password": "Mật khẩu hiện tại", "new_password": "Mật khẩu mới",
}


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    messages = []
    for error in exc.errors():
        field = FIELD_LABELS.get(str(error["loc"][-1]), "Dữ liệu") if error["loc"] else "Dữ liệu"
        context = error.get("ctx", {})
        kind = error["type"]
        templates = {
            "missing": " không được bỏ trống.",
            "string_too_short": " phải có ít nhất {min_length} ký tự.",
            "string_too_long": " chỉ được tối đa {max_length} ký tự.",
            "greater_than": " phải lớn hơn {gt}.",
            "greater_than_equal": " phải từ {ge} trở lên.",
            "less_than_equal": " không được vượt quá {le}.",
            "int_type": " phải là số nguyên.",
            "int_parsing": " phải là số nguyên.",
            "int_from_float": " phải là số nguyên.",
            "float_parsing": " phải là số hợp lệ.",
            "decimal_parsing": " phải là số hợp lệ.",
            "decimal_max_places": " phải có tối đa {decimal_places} chữ số thập phân.",
            "literal_error": " có giá trị không hợp lệ.",
            "timezone_aware": " phải có thông tin múi giờ.",
            "json_invalid": " có định dạng JSON không hợp lệ.",
        }
        context = {key: (f"{value:,}".replace(",", ".") if isinstance(value, int) else value) for key, value in context.items()}
        message = templates.get(kind, " không hợp lệ.")
        messages.append(field + message.format(**context))
    return JSONResponse(status_code=422, content={"detail": " ".join(messages)})


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for api_router in (
    auth.router,
    wallet.router,
    wallet.rewards,
    stations.router,
    reservations.router,
    sessions.router,
    admin.router,
    admin.operations,
):
    app.include_router(api_router)


@app.get("/api/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
