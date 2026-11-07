"""
Fixture và hàm dùng chung cho mọi spec trong qa/e2e/.

Trạng thái đặc biệt:
  - blocked("lý do")   → case BLOCKED: thiếu điều kiện để chạy (server tắt, thiếu tài khoản,
                         hết hạn mức…), không phải lỗi của web.
  - @pytest.mark.skip(reason="PENDING: …") → case PENDING: kiểm tra tay hoặc tạm hoãn.
  - @pytest.mark.rate_limited(attempts=N)  → case tốn N lượt đăng nhập sai; chỉ chạy khi
                         QA_ALLOW_RATE_LIMITED=1 và tự xếp xuống cuối lượt chạy.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

import pytest
import requests
from playwright.sync_api import Page, Response, expect

from support.env import env

ACCESS_KEY = "nqb.accessToken"
REFRESH_KEY = "nqb.refreshToken"
LOGIN_API = "**/auth/login"

# Chờ mặc định của expect(...) — đủ cho Next dev biên dịch trang lần đầu.
expect.set_options(timeout=10_000)


# ---------------------------------------------------------------- trạng thái

def blocked(reason: str):
    """Dừng case với trạng thái BLOCKED."""
    pytest.skip(f"BLOCKED: {reason}")


def qa_name(label: str) -> str:
    """Tên dữ liệu test, luôn có tiền tố [QA] để dễ nhận ra và dọn."""
    return f"[QA] {label} {_stamp()}"


def qa_email(label: str = "user") -> str:
    """Email không trùng cho tài khoản test tạo trong lúc chạy."""
    return f"qa-{label}-{_stamp()}@example.com"


def _stamp() -> str:
    return format(int(time.time() * 1000), "x")


# ---------------------------------------------------------------- hạn mức đăng nhập sai

class LoginQuota:
    """
    Theo dõi hạn mức đăng nhập sai còn lại, đọc từ header RateLimit của server
    (dạng "limit=5, remaining=3, reset=900"). None = chưa biết.
    """

    remaining: int | None = None

    @classmethod
    def observe(cls, response: Response | requests.Response) -> None:
        headers = response.headers
        raw = headers.get("ratelimit") or headers.get("RateLimit") or ""
        match = re.search(r"remaining=(\d+)", raw)
        if match:
            cls.remaining = int(match.group(1))
        status = response.status if isinstance(response, Response) else response.status_code
        if status == 429:
            cls.remaining = 0


def _rate_limit_message() -> str:
    return (
        "server đang khóa đăng nhập vì sai quá 5 lần trong 15 phút — "
        "khởi động lại API (npm run dev ở server/) hoặc đợi 15 phút rồi chạy lại case này"
    )


def submit_login(page: Page, submit) -> Response:
    """
    Bấm gửi form đăng nhập (submit là hàm thực hiện thao tác bấm / nhấn Enter),
    chờ phản hồi của POST /auth/login và trả về phản hồi đó.
    Server trả 429 (đang khóa) thì case thành BLOCKED thay vì FAIL.
    """
    with page.expect_response(lambda r: r.url.endswith("/auth/login") and r.request.method == "POST") as info:
        submit()
    response = info.value
    LoginQuota.observe(response)
    if response.status == 429:
        blocked(_rate_limit_message())
    return response


# ---------------------------------------------------------------- gọi API trực tiếp

@dataclass
class Session:
    user: dict[str, Any]
    # repr=False: không in token ra màn hình khi test fail.
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)


def api_login(email: str, password: str) -> Session:
    """Đăng nhập qua API. Đăng nhập đúng không bị tính vào hạn mức sai."""
    response = requests.post(
        f"{env.api_url}/auth/login", json={"email": email, "password": password}, timeout=15
    )
    LoginQuota.observe(response)
    if response.status_code == 429:
        blocked(_rate_limit_message())
    payload = _json(response)
    if not response.ok:
        message = (payload or {}).get("error", {}).get("message", "")
        raise RuntimeError(f"Đăng nhập API thất bại ({response.status_code}): {message}")
    data = payload["data"]
    return Session(user=data["user"], access_token=data["accessToken"], refresh_token=data["refreshToken"])


class AdminApi:
    """Gọi API quản trị bằng một phiên. Bản ghi tạo qua create() tự xóa (mềm) khi case xong."""

    def __init__(self, session: Session):
        self.session = session
        self._created: list[str] = []

    @property
    def user(self) -> dict[str, Any]:
        return self.session.user

    def request(self, method: str, path: str, body: Any = None) -> Any:
        response = requests.request(
            method,
            f"{env.api_url}{path}",
            json=body,
            headers={"Authorization": f"Bearer {self.session.access_token}"},
            timeout=15,
        )
        payload = _json(response)
        if not response.ok:
            message = (payload or {}).get("error", {}).get("message", "")
            raise RuntimeError(f"{method} {path} → {response.status_code}: {message}")
        return (payload or {}).get("data")

    def create(self, endpoint: str, body: Any) -> dict[str, Any]:
        record = self.request("POST", endpoint, body)
        self._created.append(f"{endpoint}/{record['id']}")
        return record

    def cleanup(self) -> None:
        for path in reversed(self._created):
            try:
                self.request("DELETE", path)
            except Exception:
                pass
        self._created.clear()


def _json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def sign_in_page(page: Page, session: Session) -> None:
    """
    Đặt sẵn token vào localStorage như khi vừa đăng nhập thật.
    Mở trang đăng nhập trước (chưa có token nên trang không chuyển hướng) để có
    đúng origin, ghi token, rồi case tự mở trang cần test.
    """
    page.goto(f"{env.web_url}/admin/login")
    set_tokens(page, session.access_token, session.refresh_token)


def set_tokens(page: Page, access: str | None, refresh: str | None) -> None:
    page.evaluate(
        """([accessKey, refreshKey, access, refresh]) => {
            access === null ? localStorage.removeItem(accessKey) : localStorage.setItem(accessKey, access);
            refresh === null ? localStorage.removeItem(refreshKey) : localStorage.setItem(refreshKey, refresh);
        }""",
        [ACCESS_KEY, REFRESH_KEY, access, refresh],
    )


def get_tokens(page: Page) -> tuple[str | None, str | None]:
    return tuple(page.evaluate(
        "([a, r]) => [localStorage.getItem(a), localStorage.getItem(r)]", [ACCESS_KEY, REFRESH_KEY]
    ))


# ---------------------------------------------------------------- kiểm tra môi trường

def _reachable(url: str) -> bool:
    # 30 giây: Next dev biên dịch trang lần đầu có thể mất 10 giây trở lên.
    try:
        return requests.get(url, timeout=30).status_code < 500
    except requests.RequestException:
        return False


@pytest.fixture(scope="session")
def health() -> dict[str, bool]:
    return {"web": _reachable(env.web_url), "api": _reachable(f"{env.api_url}/settings")}


@pytest.fixture(autouse=True)
def guard(health, request):
    """Chạy trước mọi case: web không truy cập được thì BLOCKED; case tốn hạn mức thì kiểm tra cờ."""
    if not health["web"]:
        blocked(f"Không truy cập được web tại {env.web_url}")

    marker = request.node.get_closest_marker("rate_limited")
    if marker:
        attempts = marker.kwargs.get("attempts", 1)
        if not env.allow_rate_limited:
            blocked(
                f"case tốn {attempts} lượt đăng nhập sai — đặt QA_ALLOW_RATE_LIMITED=1 để chạy "
                "(server chỉ cho 5 lần / 15 phút)"
            )
        if LoginQuota.remaining is not None and LoginQuota.remaining < attempts:
            blocked(
                f"hết hạn mức đăng nhập sai (còn {LoginQuota.remaining}, case cần {attempts}) — "
                "khởi động lại API rồi chạy lại riêng case này"
            )


@pytest.fixture
def need_api(health):
    """Gọi trong case cần API (đăng nhập, dữ liệu quản trị)."""
    if not health["api"]:
        blocked(f"Không truy cập được API tại {env.api_url}")


@pytest.fixture(scope="session")
def _admin_session_cache() -> dict[str, Session]:
    return {}


@pytest.fixture
def admin_session(need_api, _admin_session_cache) -> Session:
    """Phiên super_admin đăng nhập qua API, dùng lại cho cả lượt chạy."""
    if "admin" not in _admin_session_cache:
        if not env.admin_email or not env.admin_password:
            blocked("Thiếu QA_ADMIN_EMAIL / QA_ADMIN_PASSWORD trong qa/.env")
        try:
            _admin_session_cache["admin"] = api_login(env.admin_email, env.admin_password)
        except RuntimeError as error:
            blocked(f"Không đăng nhập được tài khoản test: {error}")
    return _admin_session_cache["admin"]


@pytest.fixture
def admin_api(admin_session):
    api = AdminApi(admin_session)
    yield api
    api.cleanup()


QA_USER_PASSWORD = "QaPassword@2026"


@pytest.fixture
def qa_session(admin_api) -> Session:
    """
    Phiên của một tài khoản editor [QA] tạo riêng cho case (tự xóa khi xong).
    Dùng cho case đăng xuất / thu hồi token: đăng xuất thu hồi MỌI token của
    tài khoản, làm bằng tài khoản admin thật sẽ đá văng phiên admin dùng chung.
    """
    user = admin_api.create(
        "/admin/users",
        {"email": qa_email("editor"), "password": QA_USER_PASSWORD, "fullName": qa_name("Editor"), "role": "editor"},
    )
    return api_login(user["email"], QA_USER_PASSWORD)


@pytest.fixture
def qa_page(page: Page, qa_session) -> Page:
    """Trang đã đăng nhập bằng tài khoản [QA] của qa_session."""
    sign_in_page(page, qa_session)
    return page


@pytest.fixture
def admin_page(page: Page, admin_session) -> Page:
    """Trang đã đăng nhập super_admin (chưa mở trang nào trong khu quản trị)."""
    sign_in_page(page, admin_session)
    return page


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "locale": "vi-VN",
        "timezone_id": "Asia/Ho_Chi_Minh",
        "viewport": {"width": 1366, "height": 860},
    }


def pytest_collection_modifyitems(items):
    """Case tốn hạn mức chạy sau cùng: hết hạn mức thì cả đăng nhập đúng cũng bị chặn."""
    items.sort(key=lambda item: item.get_closest_marker("rate_limited") is not None)
