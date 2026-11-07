"""
Cấu hình chung cho mọi test: đọc .env, thời gian chờ, kích thước cửa sổ, hiệu ứng demo.

"conftest.py" là tên file đặc biệt của pytest: pytest tự đọc file này TRƯỚC khi chạy test,
không cần file test nào import nó. Mọi thứ khai báo ở đây áp dụng cho tất cả test trong
thư mục demo-python.
"""
# Thư viện có sẵn của Python, ở đây dùng os.path để ghép đường dẫn tới file .env.
import os

# pytest: công cụ chạy test. Ở file này dùng @pytest.fixture để khai báo "fixture"
# (một thứ được chuẩn bị sẵn và tự đưa vào test, ví dụ "page").
import pytest

# load_dotenv: đọc file .env (chứa email, mật khẩu, địa chỉ web...) và nạp vào biến môi trường,
# để code đọc lại được bằng os.getenv("TEN_BIEN").
from dotenv import load_dotenv

# demo_effects.py (cùng thư mục): con trỏ chuột giả + làm chậm API cho dễ xem.
# "as demo_effects_module" = đặt tên khác khi dùng trong file này, để không trùng với
# hàm demo_effects khai báo ở cuối file.
import demo_effects as demo_effects_module

# expect: dùng ở đây để đặt thời gian chờ mặc định cho mọi lệnh kiểm tra.
from playwright.sync_api import expect

# Chờ tối đa 10 giây (10_000 mili giây) cho mỗi lần kiểm tra expect(...) trong mọi file test.
# Mặc định của Playwright là 5 giây. Web chạy ở chế độ dev biên dịch trang lần đầu khá lâu,
# 5 giây dễ báo FAIL dù web không có lỗi.
# Dấu "_" trong 10_000 chỉ để dễ đọc số, Python hiểu là 10000.
# Lưu ý: chỉ áp dụng cho expect; các lệnh chờ khác như page.wait_for_url vẫn phải tự ghi timeout.
expect.set_options(timeout=10_000)

# Nạp file .env nằm cùng thư mục với conftest.py (tức là demo-python/.env).
#   __file__                    = đường dẫn của chính file này (.../demo-python/conftest.py)
#   os.path.dirname(__file__)   = thư mục chứa file này (.../demo-python)
#   os.path.join(thư mục, ".env") = ghép thành .../demo-python/.env
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


# "@pytest.fixture" đặt ngay trên một hàm = biến hàm đó thành fixture.
# scope="session" = chỉ chạy MỘT lần cho cả lượt chạy test, không chạy lại cho từng test.
#
# "browser_context_args" là fixture có sẵn của plugin pytest-playwright: nó chứa các thiết lập
# dùng khi mở trình duyệt (kích thước cửa sổ, ngôn ngữ...). Khai báo lại hàm cùng tên ở đây
# là để GHI ĐÈ, thêm thiết lập của mình vào.
# Tham số browser_context_args = các thiết lập mặc định của plugin.
@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # Cửa sổ trình duyệt rộng 1280, cao 800 điểm ảnh — đủ to để người xem nhìn rõ trên máy chiếu.
    # {**browser_context_args, "viewport": ...} = chép lại toàn bộ thiết lập mặc định,
    # rồi thêm (hoặc thay) mục "viewport" (kích thước vùng hiển thị trang web).
    return {**browser_context_args, "viewport": {"width": 1280, "height": 800}}


# autouse=True = fixture này TỰ ĐỘNG chạy cho mọi test, test không cần khai báo nó.
# Tham số "request" là fixture có sẵn của pytest, cho biết thông tin về test đang chạy.
@pytest.fixture(autouse=True)
def demo_effects(request):
    """Con trỏ chuột giả + làm chậm API đăng nhập cho dễ xem. Xem demo_effects.py."""
    # Chỉ bật hiệu ứng khi thỏa CẢ HAI điều kiện ("and" = và):
    #   - demo_effects_module.enabled()       : hiệu ứng đang bật (không đặt DEMO_EFFECTS=0).
    #   - "page" in request.fixturenames      : test đang chạy có dùng tab trình duyệt "page".
    if demo_effects_module.enabled() and "page" in request.fixturenames:
        # Sửa các lệnh click / fill... để con trỏ giả trượt tới phần tử trước khi thao tác.
        demo_effects_module.patch_locator()
        # request.getfixturevalue("page") = lấy đúng tab "page" mà test đang dùng,
        # rồi gắn con trỏ giả + làm chậm API đăng nhập vào tab đó.
        demo_effects_module.install(request.getfixturevalue("page"))
    # "yield" chia fixture làm 2 phần: phần TRÊN yield chạy trước test, phần DƯỚI yield
    # chạy sau khi test xong. Ở đây không cần dọn dẹp gì nên dưới yield để trống.
    yield
