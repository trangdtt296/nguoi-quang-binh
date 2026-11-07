"""
Dữ liệu DÙNG CHUNG cho mọi file test.
Đổi môi trường (dev, staging...) hay đổi tài khoản thì chỉ sửa ở đây (hoặc trong .env).

Tên viết HOA (WEB_URL, LOGIN_PAGE...) là quy ước của Python cho giá trị cố định,
không thay đổi trong lúc test chạy.
"""
# Thư viện có sẵn của Python, ở đây dùng os.getenv(...) để đọc giá trị trong file .env.
import os

# Địa chỉ web cần test. Lấy từ .env để đổi môi trường không phải sửa code.
#   os.getenv("WEB_URL", "http://localhost:3000")
#       = đọc biến WEB_URL trong .env; nếu .env không có biến này thì dùng giá trị
#         đứng sau dấu phẩy (http://localhost:3000 — web chạy trên máy mình).
#   .rstrip("/")
#       = bỏ dấu "/" ở cuối nếu có (ví dụ "http://localhost:3000/" → "http://localhost:3000"),
#         để khi ghép thêm "/admin" không bị thành "...3000//admin".
WEB_URL = os.getenv("WEB_URL", "http://localhost:3000").rstrip("/")

# Các trang hay dùng. Dấu "+" nối hai chuỗi chữ lại với nhau:
#   WEB_URL + "/admin/login" → "http://localhost:3000/admin/login"
LOGIN_PAGE = WEB_URL + "/admin/login"   # trang đăng nhập
ADMIN_PAGE = WEB_URL + "/admin"         # trang quản trị (vào được khi đã đăng nhập)

# Tài khoản quản trị hợp lệ. Giá trị thật nằm trong .env — KHÔNG ghi thẳng vào đây
# vì file này được đẩy lên GitHub, ai đọc repo cũng sẽ thấy mật khẩu.
# os.getenv("ADMIN_EMAIL", "") = đọc biến ADMIN_EMAIL; không có thì dùng chuỗi rỗng "".
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

# Thời gian chờ tối đa cho kết quả xuất hiện, tính bằng mili giây (1000 mili giây = 1 giây).
# 10_000 = 10 giây. Dấu "_" chỉ để dễ đọc số, Python hiểu là 10000.
# Dùng trong các file test qua tham số timeout=TIMEOUT_MS.
TIMEOUT_MS = 10_000

# Trang tìm kiếm (trang công khai, không cần đăng nhập) → "http://localhost:3000/tim-kiem".
SEARCH_PAGE = WEB_URL + "/tim-kiem"
