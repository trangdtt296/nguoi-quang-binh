"""
Dữ liệu test: mỗi FILE TEST có một file dữ liệu riêng trong thư mục này
(tests/test_login.py → test_data/login.py, tests/test_search.py → test_data/search.py),
dữ liệu dùng chung cho mọi file test nằm ở test_data/common.py.

Tách dữ liệu ra khỏi code test để:
  - Đổi dữ liệu (email, mật khẩu, trang cần mở...) không phải sửa code test.
  - Nhìn vào một file là biết các test case dùng những dữ liệu gì.

Email / mật khẩu THẬT vẫn để trong file .env (không commit lên GitHub);
file data chỉ đọc lại từ .env chứ không ghi thẳng giá trị vào.

Vì sao có file __init__.py này: thư mục có file __init__.py thì Python coi thư mục đó
là một "gói" (package), nhờ vậy file test viết được "from test_data.common import ...".
Code trong file này tự chạy MỘT lần, ngay lần đầu có file nào import test_data.
"""
# Thư viện có sẵn của Python, dùng os.path để tìm đường dẫn tới file .env.
import os

# load_dotenv: đọc file .env và nạp vào biến môi trường.
from dotenv import load_dotenv

# Nạp file demo-python/.env vào biến môi trường, để các file data đọc được bằng os.getenv(...).
#   __file__                                   = .../demo-python/test_data/__init__.py
#   os.path.dirname(__file__)                  = .../demo-python/test_data
#   os.path.dirname(os.path.dirname(__file__)) = .../demo-python   (lùi thêm một cấp thư mục)
#   os.path.join(..., ".env")                  = .../demo-python/.env
# conftest.py cũng nạp file .env này; nạp thêm ở đây để thư mục test_data tự dùng được,
# không phụ thuộc conftest.py. Nạp hai lần không sao: load_dotenv mặc định KHÔNG ghi đè
# biến đã có.
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
