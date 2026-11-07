"""
Spec tự động cho AD-AUTH — Quản trị: Đăng nhập, đăng xuất, phiên.
Bộ test case: qa/cases/AD-AUTH.json · Dữ liệu: qa/test_data/ad_auth.py

Mỗi case một hàm test, tên bắt đầu bằng đúng id (dấu "-" viết thành "_"):
    test_AD_AUTH_001_...  →  AD-AUTH-001
Reporter dựa vào id này để ghi kết quả vào qa/results/AD-AUTH.json.

Chạy:            .venv\\Scripts\\python.exe -m pytest e2e/test_ad_auth.py
Chạy một case:   .venv\\Scripts\\python.exe -m pytest e2e/test_ad_auth.py -k AD_AUTH_006
"""
import re

import pytest
import requests
from playwright.sync_api import Page, expect

from support.env import env
from support.fixtures import (
    LOGIN_API,
    AdminApi,
    api_login,
    get_tokens,
    qa_email,
    qa_name,
    set_tokens,
    sign_in_page,
    submit_login,
)
from test_data import ad_auth as data
from test_data.common import (
    ADMIN_PAGE,
    ARTICLES_PAGE,
    HOME_PAGE,
    LOGIN_PAGE,
    QA_USER_PASSWORD,
    ROLE_LABELS,
)

# ---------------------------------------------------------------- phần tử trên trang đăng nhập

def email_input(page: Page):
    return page.get_by_label("Email")


def password_input(page: Page):
    return page.get_by_label("Mật khẩu")


def submit_button(page: Page):
    # Không tìm theo chữ: chữ trên nút đổi thành "Đang đăng nhập" khi đang gửi.
    return page.locator("form button[type=submit]")


def form_error(page: Page):
    """Khung cảnh báo ở đầu form (lỗi từ server hoặc lỗi mạng)."""
    return page.locator("form [role=alert]")


def email_error(page: Page):
    return page.locator("#login-email-error")


def password_error(page: Page):
    return page.locator("#login-password-error")


def admin_nav(page: Page):
    """Sidebar quản trị — chỉ có khi đã vào được khu quản trị."""
    return page.get_by_role("navigation", name=data.ADMIN_NAV)


def header(page: Page):
    return page.locator("header")


# ---------------------------------------------------------------- thao tác

def open_login(page: Page) -> None:
    page.goto(LOGIN_PAGE)
    expect(submit_button(page)).to_be_visible()


def login_via_form(page: Page, email: str, password: str):
    """Nhập form đăng nhập, bấm Đăng nhập, trả về phản hồi của server."""
    open_login(page)
    email_input(page).fill(email)
    password_input(page).fill(password)
    return submit_login(page, submit_button(page).click)


def track_login_requests(page: Page) -> list:
    """Ghi lại mọi request POST /auth/login mà trang gửi đi."""
    sent: list = []
    page.on(
        "request",
        lambda r: sent.append(r) if r.method == "POST" and r.url.endswith("/auth/login") else None,
    )
    return sent


def create_qa_user(admin_api: AdminApi, *, active: bool = True, role: str = "editor") -> dict:
    """Tạo tài khoản [QA] qua API; tự xóa (mềm) khi case xong."""
    return admin_api.create(
        "/admin/users",
        {
            "email": qa_email(role),
            "password": QA_USER_PASSWORD,
            "fullName": qa_name("Tài khoản"),
            "role": role,
            "isActive": active,
        },
    )


# ================================================================ đăng nhập thành công

def test_AD_AUTH_001_dang_nhap_thanh_cong(page: Page, admin_session):
    login_via_form(page, env.admin_email, env.admin_password)

    expect(page).to_have_url(ADMIN_PAGE)
    expect(header(page).get_by_text(admin_session.user["fullName"])).to_be_visible()
    expect(header(page).get_by_text(ROLE_LABELS["super_admin"])).to_be_visible()
    access, refresh = get_tokens(page)
    assert access and refresh, "localStorage phải có nqb.accessToken và nqb.refreshToken"


def test_AD_AUTH_002_email_khong_phan_biet_hoa_thuong_va_bo_khoang_trang(page: Page, admin_session):
    login_via_form(page, f"  {env.admin_email.upper()}  ", env.admin_password)

    expect(page).to_have_url(ADMIN_PAGE)
    expect(admin_nav(page)).to_be_visible()


# ================================================================ kiểm tra ở trình duyệt (không gửi lên server)

def test_AD_AUTH_003_bo_trong_ca_email_va_mat_khau(page: Page):
    sent = track_login_requests(page)
    open_login(page)
    submit_button(page).click()

    expect(email_error(page)).to_have_text(data.ERR_EMAIL_REQUIRED)
    expect(password_error(page)).to_have_text(data.ERR_PASSWORD_REQUIRED)
    page.wait_for_timeout(500)
    assert sent == [], "Không được gửi request POST /auth/login khi form còn trống"
    expect(page).to_have_url(LOGIN_PAGE)


def test_AD_AUTH_004_email_chi_toan_khoang_trang_bi_coi_la_bo_trong(page: Page):
    sent = track_login_requests(page)
    open_login(page)
    email_input(page).fill(data.BLANK_EMAIL)
    password_input(page).fill(data.ANY_PASSWORD)
    submit_button(page).click()

    expect(email_error(page)).to_have_text(data.ERR_EMAIL_REQUIRED)
    page.wait_for_timeout(500)
    assert sent == [], "Email toàn khoảng trắng không được gửi lên server"


def test_AD_AUTH_005_loi_cua_o_bien_mat_khi_nhap_lai(page: Page, admin_session):
    open_login(page)
    submit_button(page).click()
    expect(email_error(page)).to_be_visible()
    expect(password_error(page)).to_be_visible()

    email_input(page).fill(env.admin_email)
    password_input(page).fill(env.admin_password)
    submit_login(page, submit_button(page).click)

    expect(page).to_have_url(ADMIN_PAGE)
    expect(email_error(page)).to_have_count(0)
    expect(password_error(page)).to_have_count(0)


# ================================================================ đăng nhập sai (tốn hạn mức của server)

@pytest.mark.rate_limited(attempts=1)
def test_AD_AUTH_006_sai_mat_khau(page: Page):
    login_via_form(page, env.admin_email, data.WRONG_PASSWORD)

    expect(form_error(page)).to_have_text(data.ERR_INVALID_CREDENTIALS)
    expect(password_input(page)).to_have_value("")
    expect(email_input(page)).to_have_value(env.admin_email)
    expect(page).to_have_url(LOGIN_PAGE)
    assert get_tokens(page) == (None, None), "Đăng nhập sai không được lưu token"


@pytest.mark.rate_limited(attempts=1)
def test_AD_AUTH_007_email_khong_ton_tai_bao_loi_giong_sai_mat_khau(page: Page):
    login_via_form(page, data.UNKNOWN_EMAIL, data.ANY_PASSWORD)

    expect(form_error(page)).to_have_text(data.ERR_INVALID_CREDENTIALS)
    expect(page).to_have_url(LOGIN_PAGE)


@pytest.mark.rate_limited(attempts=1)
def test_AD_AUTH_008_email_sai_dinh_dang_bi_server_tu_choi(page: Page):
    response = login_via_form(page, data.MALFORMED_EMAIL, data.ANY_PASSWORD)

    assert response.status == 400
    expect(form_error(page)).to_contain_text(data.ERR_EMAIL_FORMAT)
    expect(page).to_have_url(LOGIN_PAGE)


@pytest.mark.rate_limited(attempts=1)
def test_AD_AUTH_009_tai_khoan_bi_khoa_mat_khau_dung(page: Page, admin_api):
    user = create_qa_user(admin_api, active=False)
    login_via_form(page, user["email"], QA_USER_PASSWORD)

    expect(form_error(page)).to_have_text(data.ERR_ACCOUNT_LOCKED)
    expect(page).to_have_url(LOGIN_PAGE)


# ================================================================ giao diện, bàn phím, khả năng tiếp cận

def test_AD_AUTH_010_nut_dang_nhap_bao_dang_xu_ly_va_khong_bam_lap(page: Page, admin_session):
    held = []
    page.route(LOGIN_API, lambda route: held.append(route))  # giữ request lại = server trả lời chậm
    sent = track_login_requests(page)

    open_login(page)
    email_input(page).fill(env.admin_email)
    password_input(page).fill(env.admin_password)
    submit_button(page).click()

    expect(submit_button(page)).to_have_text(data.BUTTON_LOGIN_BUSY)
    expect(submit_button(page)).to_be_disabled()
    # Cố bấm thêm hai lần và nhấn Enter trong lúc đang chờ.
    submit_button(page).click(force=True)
    submit_button(page).click(force=True)
    password_input(page).press("Enter")
    page.wait_for_timeout(500)
    assert len(sent) == 1, f"Chỉ được gửi đúng 1 request đăng nhập, thực tế {len(sent)}"

    for route in held:  # thả request ra = server trả lời
        route.continue_()
    expect(page).to_have_url(ADMIN_PAGE)


def test_AD_AUTH_011_dang_nhap_chi_bang_ban_phim(page: Page, admin_session):
    open_login(page)

    page.keyboard.press("Tab")
    expect(email_input(page)).to_be_focused()
    page.keyboard.type(env.admin_email)

    page.keyboard.press("Tab")
    expect(password_input(page)).to_be_focused()
    page.keyboard.type(env.admin_password)

    page.keyboard.press("Tab")
    expect(submit_button(page)).to_be_focused()

    page.keyboard.press("Shift+Tab")
    submit_login(page, lambda: page.keyboard.press("Enter"))
    expect(page).to_have_url(ADMIN_PAGE)


def test_AD_AUTH_012_o_nhap_co_nhan_dung_va_goi_y_mat_khau(page: Page):
    open_login(page)

    for name, value in data.EMAIL_ATTRS.items():
        expect(email_input(page)).to_have_attribute(name, value)
    for name, value in data.PASSWORD_ATTRS.items():
        expect(password_input(page)).to_have_attribute(name, value)


# ================================================================ chặn truy cập và phiên

def test_AD_AUTH_013_chua_dang_nhap_vao_trang_quan_tri_bi_chuyen_ve_dang_nhap(page: Page):
    for path in data.PROTECTED_PATHS:
        page.goto(env.web_url + path)
        expect(page).to_have_url(LOGIN_PAGE)
        expect(admin_nav(page)).to_have_count(0)


def test_AD_AUTH_014_da_dang_nhap_mo_trang_dang_nhap_thi_vao_admin(admin_page: Page):
    admin_page.goto(LOGIN_PAGE)
    expect(admin_page).to_have_url(ADMIN_PAGE)


def test_AD_AUTH_015_dang_xuat(qa_page: Page):
    page = qa_page
    page.goto(ADMIN_PAGE)
    page.get_by_role("button", name=data.BUTTON_LOGOUT).click()

    expect(page).to_have_url(LOGIN_PAGE)
    assert get_tokens(page) == (None, None), "Đăng xuất phải xóa cả hai token"
    page.goto(ADMIN_PAGE)
    expect(page).to_have_url(LOGIN_PAGE)


def test_AD_AUTH_016_giu_phien_sau_khi_tai_lai_trang(admin_page: Page, admin_session):
    page = admin_page
    page.goto(ADMIN_PAGE)
    expect(header(page).get_by_text(admin_session.user["fullName"])).to_be_visible()

    page.reload()
    expect(page).to_have_url(ADMIN_PAGE)
    expect(header(page).get_by_text(admin_session.user["fullName"])).to_be_visible()


def test_AD_AUTH_017_access_token_het_han_tu_lam_moi(admin_page: Page):
    page = admin_page
    set_tokens(page, data.INVALID_TOKEN, get_tokens(page)[1])

    with page.expect_request(lambda r: r.method == "POST" and r.url.endswith("/auth/refresh")):
        page.goto(ADMIN_PAGE)

    expect(admin_nav(page)).to_be_visible()
    expect(page).to_have_url(ADMIN_PAGE)
    access, _ = get_tokens(page)
    assert access and access != data.INVALID_TOKEN, "Access token phải được thay bằng token mới"


def test_AD_AUTH_018_ca_hai_token_khong_hop_le_phai_dang_nhap_lai(page: Page, need_api):
    page.goto(LOGIN_PAGE)
    set_tokens(page, data.INVALID_TOKEN, data.INVALID_TOKEN)
    page.goto(ADMIN_PAGE)

    expect(page).to_have_url(LOGIN_PAGE)
    assert get_tokens(page) == (None, None), "Token sai phải bị xóa khỏi localStorage"


def test_AD_AUTH_019_tai_khoan_bi_khoa_khi_dang_dung_bi_day_ra(page: Page, admin_api):
    user = create_qa_user(admin_api, active=True)
    sign_in_page(page, api_login(user["email"], QA_USER_PASSWORD))
    page.goto(ADMIN_PAGE)
    expect(admin_nav(page)).to_be_visible()

    admin_api.request("PATCH", f"/admin/users/{user['id']}", {"isActive": False})
    page.reload()

    expect(page).to_have_url(LOGIN_PAGE)
    expect(admin_nav(page)).to_have_count(0)


def test_AD_AUTH_020_header_hien_dung_vai_tro_editor(page: Page, admin_api):
    # Tạo tài khoản editor [QA] thay vì dùng QA_EDITOR_EMAIL: không phụ thuộc mật khẩu ngoài,
    # và không có nguy cơ đăng nhập sai làm tốn hạn mức.
    user = create_qa_user(admin_api, role="editor")
    sign_in_page(page, api_login(user["email"], QA_USER_PASSWORD))
    page.goto(ADMIN_PAGE)

    expect(header(page).get_by_text(ROLE_LABELS["editor"], exact=True)).to_be_visible()


def test_AD_AUTH_021_khu_quan_tri_khong_cho_lap_chi_muc(page: Page):
    open_login(page)
    robots = page.locator('meta[name="robots"]')

    expect(robots).to_have_attribute("content", re.compile(r"noindex"))
    expect(robots).to_have_attribute("content", re.compile(r"nofollow"))


def test_AD_AUTH_022_lien_ket_quay_ve_trang_chu(page: Page):
    open_login(page)
    page.get_by_role("link", name=data.LINK_HOME).click()
    expect(page).to_have_url(HOME_PAGE)


@pytest.mark.skip(
    reason="PENDING: kiểm tra tay — cần đợi 15 phút để xác nhận mở khóa; "
    "phần 'báo lỗi khi bị khóa' đã được các case tốn hạn mức tự phát hiện (BLOCKED khi gặp 429)"
)
def test_AD_AUTH_023_khoa_dang_nhap_sau_5_lan_sai():
    pass


def test_AD_AUTH_024_mat_ket_noi_toi_api_khi_dang_nhap(page: Page):
    page.route(f"{env.api_url}/**", lambda route: route.abort())  # giả lập API tắt

    open_login(page)
    email_input(page).fill(env.admin_email or "qa@example.com")
    password_input(page).fill(data.ANY_PASSWORD)
    submit_button(page).click()

    expect(form_error(page)).to_have_text(re.compile("^" + re.escape(data.ERR_NETWORK_PREFIX)))
    expect(form_error(page)).to_contain_text(env.api_url)
    expect(submit_button(page)).to_be_enabled()


def test_AD_AUTH_025_refresh_token_cu_khong_dung_duoc_sau_dang_xuat(qa_page: Page):
    page = qa_page
    page.goto(ADMIN_PAGE)
    expect(admin_nav(page)).to_be_visible()
    old_access, old_refresh = get_tokens(page)

    # Đợi web báo server thu hồi token xong rồi mới thử dùng lại token cũ.
    with page.expect_response(lambda r: r.url.endswith("/auth/logout")):
        page.get_by_role("button", name=data.BUTTON_LOGOUT).click()
    expect(page).to_have_url(LOGIN_PAGE)

    refreshed = requests.post(f"{env.api_url}/auth/refresh", json={"refreshToken": old_refresh}, timeout=15)
    assert refreshed.status_code == 401, f"Refresh token cũ phải bị từ chối, thực tế {refreshed.status_code}"
    me = requests.get(f"{env.api_url}/auth/me", headers={"Authorization": f"Bearer {old_access}"}, timeout=15)
    assert me.status_code == 401, f"Access token cũ phải bị từ chối, thực tế {me.status_code}"


@pytest.mark.rate_limited(attempts=1)
def test_AD_AUTH_026_tai_khoan_bi_khoa_mat_khau_sai_khong_tiet_lo(page: Page, admin_api):
    user = create_qa_user(admin_api, active=False)
    login_via_form(page, user["email"], data.WRONG_PASSWORD)

    # Phải giống hệt khi email không tồn tại — không được nói "Tài khoản đã bị khóa".
    expect(form_error(page)).to_have_text(data.ERR_INVALID_CREDENTIALS)


@pytest.mark.rate_limited(attempts=1)
def test_AD_AUTH_027_mat_khau_khong_bi_cat_khoang_trang(page: Page, admin_session):
    login_via_form(page, env.admin_email, f" {env.admin_password} ")

    expect(form_error(page)).to_have_text(data.ERR_INVALID_CREDENTIALS)
    expect(page).to_have_url(LOGIN_PAGE)


# ================================================================ giá trị biên độ dài

@pytest.mark.parametrize("length", [data.EMAIL_MAX - 1, data.EMAIL_MAX, data.EMAIL_MAX + 1])
def test_AD_AUTH_028_gia_tri_bien_do_dai_email(page: Page, length: int):
    open_login(page)
    value = data.email_of_length(length)
    email_input(page).press_sequentially(value)  # gõ từng phím như người dùng: ô tự chặn khi quá maxlength

    expect(email_input(page)).to_have_value(value[: data.EMAIL_MAX])


@pytest.mark.parametrize("length", [data.PASSWORD_MAX - 1, data.PASSWORD_MAX, data.PASSWORD_MAX + 1])
def test_AD_AUTH_029_gia_tri_bien_do_dai_mat_khau(page: Page, length: int):
    open_login(page)
    value = data.password_of_length(length)
    password_input(page).press_sequentially(value)

    expect(password_input(page)).to_have_value(value[: data.PASSWORD_MAX])


# ================================================================ bảo mật

@pytest.mark.rate_limited(attempts=2)
def test_AD_AUTH_030_chuoi_tan_cong_trong_o_email(page: Page):
    dialogs = []
    page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))
    open_login(page)

    for attack in data.ATTACK_EMAILS:
        email_input(page).fill(attack)
        password_input(page).fill(data.ANY_PASSWORD)
        response = submit_login(page, submit_button(page).click)

        assert response.status < 500, f"Server lỗi {response.status} với email {attack!r}"
        expect(form_error(page)).to_contain_text(data.ERR_EMAIL_FORMAT)
        expect(email_input(page)).to_have_value(attack)

    assert dialogs == [], f"Không được có hộp thoại nào bật lên, thực tế: {dialogs}"


def test_AD_AUTH_031_bam_back_sau_dang_xuat_khong_quay_lai_quan_tri(qa_page: Page):
    page = qa_page
    page.goto(ADMIN_PAGE)
    page.goto(ARTICLES_PAGE)
    expect(admin_nav(page)).to_be_visible()

    page.get_by_role("button", name=data.BUTTON_LOGOUT).click()
    expect(page).to_have_url(LOGIN_PAGE)

    page.go_back()
    expect(page).to_have_url(LOGIN_PAGE)
    expect(admin_nav(page)).to_have_count(0)


def test_AD_AUTH_032_dang_xuat_o_tab_nay_thi_tab_khac_cung_ra(qa_page: Page):
    tab_a = qa_page
    tab_b = tab_a.context.new_page()

    tab_a.goto(ADMIN_PAGE)
    tab_b.goto(ARTICLES_PAGE)
    expect(admin_nav(tab_a)).to_be_visible()
    expect(admin_nav(tab_b)).to_be_visible()

    tab_a.get_by_role("button", name=data.BUTTON_LOGOUT).click()
    expect(tab_a).to_have_url(LOGIN_PAGE)

    admin_nav(tab_b).get_by_role("link", name=data.NAV_DESTINATIONS).click()
    expect(tab_b).to_have_url(LOGIN_PAGE)
