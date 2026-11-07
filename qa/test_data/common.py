"""
Dữ liệu DÙNG CHUNG cho mọi file spec.
Địa chỉ và tài khoản thật lấy từ qa/.env (support/env.py), không ghi thẳng vào đây.
"""
from support.env import env

# ---------- Trang ----------
HOME_PAGE = env.web_url + "/"
LOGIN_PAGE = env.web_url + "/admin/login"
ADMIN_PAGE = env.web_url + "/admin"
ARTICLES_PAGE = env.web_url + "/admin/articles"
USERS_PAGE = env.web_url + "/admin/users"

# ---------- Vai trò hiển thị ở header (web/src/lib/admin/types.ts) ----------
ROLE_LABELS = {
    "editor": "Cộng tác viên",
    "admin": "Quản trị viên",
    "super_admin": "Quản trị cấp cao",
}

# ---------- Tài khoản test tạo trong lúc chạy ----------
# Mật khẩu của tài khoản [QA] (server yêu cầu tối thiểu 10 ký tự; ô đăng nhập tối đa 20).
from support.fixtures import QA_USER_PASSWORD  # noqa: E402,F401 — một nguồn duy nhất
