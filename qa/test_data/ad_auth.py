"""
Dữ liệu test cho: e2e/test_ad_auth.py — AD-AUTH (Quản trị — Đăng nhập, đăng xuất, phiên).
Nguồn: qa/cases/AD-AUTH.json, câu chữ lấy đúng từ web/src/app/admin/login/page.tsx và
server/src/routes/admin/auth.ts, giới hạn độ dài từ web/src/lib/field-limits.ts.
"""

# ---------- Câu báo lỗi ----------
ERR_EMAIL_REQUIRED = "Vui lòng nhập email"                 # web, khi bỏ trống email
ERR_PASSWORD_REQUIRED = "Vui lòng nhập mật khẩu"           # web, khi bỏ trống mật khẩu
ERR_INVALID_CREDENTIALS = "Email hoặc mật khẩu không đúng" # server 401
ERR_ACCOUNT_LOCKED = "Tài khoản đã bị khóa"                # server 403
ERR_EMAIL_FORMAT = "Email không hợp lệ"                    # server 400 (nằm trong câu báo lỗi chung)
ERR_NETWORK_PREFIX = "Không gọi được API tại"              # web, khi không gọi được API

# ---------- Nút ----------
BUTTON_LOGIN = "Đăng nhập"
BUTTON_LOGIN_BUSY = "Đang đăng nhập"
BUTTON_LOGOUT = "Đăng xuất"
LINK_HOME = "Quay về trang chủ"
ADMIN_NAV = "Điều hướng quản trị"  # aria-label của sidebar — chỉ có khi đã vào khu quản trị
NAV_DESTINATIONS = "Điểm đến"

# ---------- Dữ liệu nhập ----------
ANY_PASSWORD = "MatKhauBatKy@123"
WRONG_PASSWORD = "MatKhauSai@123"
UNKNOWN_EMAIL = "khong-ton-tai-qa@example.com"               # AD-AUTH-007
MALFORMED_EMAIL = "abc"                                      # AD-AUTH-008
BLANK_EMAIL = "   "                                          # AD-AUTH-004: ba dấu cách
ATTACK_EMAILS = ["<script>alert(1)</script>", "' OR 1=1 --"]  # AD-AUTH-030
INVALID_TOKEN = "token-khong-hop-le"                         # AD-AUTH-017, 018

# ---------- Thuộc tính ô nhập (AD-AUTH-012) ----------
EMAIL_ATTRS = {"type": "email", "autocomplete": "username", "maxlength": "100"}
PASSWORD_ATTRS = {"type": "password", "autocomplete": "current-password", "maxlength": "20"}

# ---------- Giá trị biên độ dài (AD-AUTH-028, 029) ----------
EMAIL_MAX = 100
PASSWORD_MAX = 20


def email_of_length(length: int) -> str:
    """Chuỗi email dài đúng `length` ký tự: "a" lặp lại, kết thúc bằng "@qa.vn"."""
    suffix = "@qa.vn"
    return "a" * (length - len(suffix)) + suffix


def password_of_length(length: int) -> str:
    return "p" * length


# ---------- Trang bảo vệ phải đẩy về đăng nhập khi chưa đăng nhập (AD-AUTH-013) ----------
PROTECTED_PATHS = ["/admin", "/admin/articles", "/admin/users"]
