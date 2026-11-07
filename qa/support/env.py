"""Đọc qa/.env. Mọi giá trị phụ thuộc môi trường (địa chỉ, tài khoản, cờ) lấy từ đây."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

QA_DIR = Path(__file__).resolve().parent.parent
load_dotenv(QA_DIR / ".env")


def _trim(url: str) -> str:
    return url.rstrip("/")


@dataclass(frozen=True)
class Env:
    web_url: str
    api_url: str
    admin_email: str
    # repr=False: pytest in giá trị biến khi test fail — không để lộ mật khẩu.
    admin_password: str = field(repr=False)
    editor_email: str = ""
    editor_password: str = field(default="", repr=False)
    # Cho phép chạy case làm "tốn" hạn mức của server (đăng nhập sai: 5 lần / 15 phút).
    allow_rate_limited: bool = False


env = Env(
    web_url=_trim(os.getenv("QA_WEB_URL", "http://localhost:3000")),
    api_url=_trim(os.getenv("QA_API_URL", "http://localhost:5000/api/v1")),
    admin_email=os.getenv("QA_ADMIN_EMAIL", ""),
    admin_password=os.getenv("QA_ADMIN_PASSWORD", ""),
    editor_email=os.getenv("QA_EDITOR_EMAIL", ""),
    editor_password=os.getenv("QA_EDITOR_PASSWORD", ""),
    allow_rate_limited=os.getenv("QA_ALLOW_RATE_LIMITED") == "1",
)
