"""Local checkout simulator. No connection to a bank."""
import hmac
import os
from html import escape
from typing import Literal
from uuid import UUID

import httpx
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse

app = FastAPI()
secret = os.environ["GATEWAY_SECRET"].encode()
route = "/pay/{reference}/{amount}/{signature}"


def sign(message):
    return hmac.digest(secret, message.encode(), "sha256").hex()


def validate(reference, amount, signature):
    if not hmac.compare_digest(signature, sign(f"{reference.hex}:{amount}")):
        raise HTTPException(403, "Liên kết không hợp lệ.")


def page(body):
    return HTMLResponse(f"""<!doctype html><html lang="vi"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Nạp ví CSMS</title><style>
    body{{font:17px system-ui;background:#eff6f5;color:#183740;padding:6vw}}
    main{{max-width:430px;margin:auto;background:white;padding:32px;border-radius:18px}}
    button,a{{display:block;width:100%;margin:12px 0;padding:14px;border:0;
    border-radius:9px;font:inherit;cursor:pointer}}button:first-child{{background:#047857;color:white}}
    </style><main>Cổng thanh toán giả lập · CSMS{body}</main></html>""")


@app.get(route)
async def checkout(reference: UUID, amount: int, signature: str):
    validate(reference, amount, signature)
    return page(f"""<h1>{amount:,} ₫</h1><small>Mã lệnh {reference.hex}</small>
    <form method="post"><button name="status" value="success">Xác nhận nạp ví</button>
    <button name="status" value="failed">Mô phỏng thất bại</button>
    <button name="status" value="cancelled">Hủy giao dịch</button></form>""")


@app.post(route)
async def submit(reference: UUID, amount: int, signature: str,
                 status: Literal["success", "failed", "cancelled"] = Form()):
    validate(reference, amount, signature)
    payload = dict(reference=reference.hex, amount=amount, status=status,
                   signature=sign(f"{reference.hex}:{amount}:{status}"))
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            result = await client.post(os.environ["WEBHOOK_URL"], json=payload)
            result.raise_for_status()
    except httpx.HTTPError:
        return page("<p>Chưa xác nhận được kết quả. Tải lại trang để gửi lại cùng mã lệnh.</p>")
    labels = {"success": "Đã nạp ví", "failed": "Thanh toán thất bại", "cancelled": "Đã hủy"}
    title = labels[result.json()["status"]]
    return page(f'<h1>{title}</h1><a href="{escape(os.environ["RETURN_URL"])}">Quay lại CSMS</a>')
