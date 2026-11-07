"""
Dữ liệu test cho: tests/test_login.py (chức năng Đăng nhập trang quản trị).

Mỗi test case là một nhóm (class) bên dưới, tên nhóm trùng với tên test:
    test_sai_mat_khau  →  class SaiMatKhau
Trong test dùng:  SaiMatKhau.EMAIL, SaiMatKhau.EXPECTED_ERROR ...

"class" ở đây chỉ dùng như một cái hộp có tên để gom dữ liệu của một case lại với nhau,
không có xử lý gì phức tạp. Dòng mô tả nằm trong ba dấu nháy ngay dưới "class ..." là
lời giải thích case đó (docstring), Python không chạy dòng này.

Quy ước đặt tên trong mỗi nhóm:
    EMAIL, PASSWORD   = dữ liệu NHẬP vào form.
    EXPECTED_...      = kết quả MONG ĐỢI, dùng để kiểm tra (expected = mong đợi).

Dữ liệu dùng chung cho mọi file test (trang login, tài khoản, thời gian chờ) nằm ở common.py.
"""
# Lấy email và mật khẩu admin thật (đã đọc từ .env) trong common.py.
from test_data.common import ADMIN_EMAIL, ADMIN_PASSWORD

# ---------- Dùng lại ở nhiều case trong file này ----------
# Khai báo một lần ở đây; nếu giao diện đổi câu chữ thì chỉ sửa một chỗ.

# Các câu báo lỗi của form đăng nhập (phải đúng nguyên văn từng chữ trên màn hình).
LOI_SAI_TAI_KHOAN = "Email hoặc mật khẩu không đúng"   # lỗi chung ở đầu form
LOI_THIEU_EMAIL = "Vui lòng nhập email"                 # lỗi dưới ô Email
LOI_THIEU_MAT_KHAU = "Vui lòng nhập mật khẩu"           # lỗi dưới ô Mật khẩu

# Một mật khẩu bất kỳ, dùng khi case không quan tâm mật khẩu đúng hay sai.
MAT_KHAU_BAT_KY = "MatKhauBatKy@123"


# ---------- Từng test case ----------

class DangNhapThanhCong:
    """Đăng nhập với tài khoản hợp lệ → vào được trang quản trị."""
    EMAIL = ADMIN_EMAIL                       # email admin thật (từ .env)
    PASSWORD = ADMIN_PASSWORD                 # mật khẩu admin thật (từ .env)
    WRONG_PASSWORD = "mat-khau-sai-de-demo"   # chỉ dùng khi chạy kèm DEMO_FAIL=1
    EXPECTED_BUTTON = "Đăng xuất"             # nút chỉ có khi đã đăng nhập


class SaiMatKhau:
    """Email đúng, mật khẩu sai → báo lỗi, ở lại trang đăng nhập."""
    EMAIL = ADMIN_EMAIL                       # email admin thật (từ .env)
    PASSWORD = "MatKhauSai@123"               # mật khẩu cố ý sai
    EXPECTED_ERROR = LOI_SAI_TAI_KHOAN        # "Email hoặc mật khẩu không đúng"


class EmailKhongTonTai:
    """Email chưa từng đăng ký → báo CÙNG câu lỗi như sai mật khẩu
    (cố ý, để kẻ xấu không đoán được email nào có tài khoản)."""
    EMAIL = "khong-ton-tai@nguoiquangbinh.vn"  # email không có trong hệ thống
    PASSWORD = MAT_KHAU_BAT_KY                 # mật khẩu nào cũng được
    EXPECTED_ERROR = LOI_SAI_TAI_KHOAN         # "Email hoặc mật khẩu không đúng"


class BoTrongEmail:
    """Để trống Email → lỗi ngay dưới ô Email (form tự chặn, chưa gửi lên server)."""
    # Không có EMAIL vì case này cố ý để trống ô Email.
    PASSWORD = MAT_KHAU_BAT_KY                 # chỉ nhập mật khẩu
    EXPECTED_EMAIL_ERROR = LOI_THIEU_EMAIL     # "Vui lòng nhập email"


class BoTrongMatKhau:
    """Để trống Mật khẩu → lỗi ngay dưới ô Mật khẩu."""
    # Không có PASSWORD vì case này cố ý để trống ô Mật khẩu.
    EMAIL = ADMIN_EMAIL                        # chỉ nhập email
    EXPECTED_PASSWORD_ERROR = LOI_THIEU_MAT_KHAU  # "Vui lòng nhập mật khẩu"


class BoTrongCaHai:
    """Không nhập gì → cả hai ô cùng báo lỗi."""
    # Không có EMAIL, PASSWORD vì case này không nhập gì.
    EXPECTED_EMAIL_ERROR = LOI_THIEU_EMAIL        # lỗi dưới ô Email
    EXPECTED_PASSWORD_ERROR = LOI_THIEU_MAT_KHAU  # lỗi dưới ô Mật khẩu
