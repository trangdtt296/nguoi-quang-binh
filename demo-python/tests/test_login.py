"""
TEST TỰ ĐỘNG cho chức năng: Đăng nhập trang quản trị.

"Tự động" nghĩa là: chạy lệnh xong, máy tự mở trình duyệt, tự gõ, tự bấm, tự kiểm tra.
Nhưng code này vẫn do NGƯỜI viết từng dòng — trước khi có AI, mỗi test case đều phải
viết tay như thế này: đọc giao diện, nghĩ ra các bước, rồi dịch từng bước thành code.

Cách chạy (đứng trong thư mục demo-python):
    Cả file      : .venv\\Scripts\\python.exe -m pytest tests/test_login.py
    Một case     : .venv\\Scripts\\python.exe -m pytest tests/test_login.py::test_sai_mat_khau
    Trong VS Code: bấm nút ▶ ở bên trái dòng "def test_..." của case cần chạy.

(Đoạn nằm giữa hai cặp ba dấu nháy kép như thế này gọi là "docstring": lời mô tả cho
cả file, Python không chạy đoạn này. Các dòng bắt đầu bằng dấu # là chú thích, cũng không chạy.)
"""

# "import os" = lấy thư viện "os" có sẵn của Python. Ở file này chỉ dùng os.getenv(...)
# để đọc biến môi trường DEMO_FAIL (xem test_dang_nhap_thanh_cong bên dưới).
import os

# "from A import B, C" = từ thư viện A, lấy riêng B và C ra dùng.
# Ở đây lấy 2 thứ từ thư viện Playwright (thư viện điều khiển trình duyệt):
#   - Page   : đại diện cho một tab trình duyệt — mọi thao tác (mở trang, gõ, bấm) đều đi qua nó.
#   - expect : dùng để KIỂM TRA kết quả. Nếu điều kiện sai, test sẽ FAIL.
# "sync_api" = kiểu viết tuần tự: dòng trên chạy xong mới tới dòng dưới (dễ đọc nhất).
from playwright.sync_api import Page, expect

# DỮ LIỆU TEST — code test chỉ mô tả CÁC BƯỚC, còn dùng dữ liệu nào thì xem trong 2 file:
#   - test_data/common.py : dùng chung cho mọi file test.
#         ADMIN_PAGE = địa chỉ trang quản trị, LOGIN_PAGE = địa chỉ trang đăng nhập,
#         TIMEOUT_MS = thời gian chờ tối đa (10 000 mili giây = 10 giây).
#   - test_data/login.py  : riêng của file test này, mỗi test case một nhóm cùng tên
#         (ví dụ test_sai_mat_khau dùng nhóm SaiMatKhau).
# "test_data.common" nghĩa là file common.py nằm trong thư mục test_data.
# Dấu ngoặc ( ... ) cho phép liệt kê nhiều tên trên nhiều dòng cho dễ đọc.
from test_data.common import ADMIN_PAGE, LOGIN_PAGE, TIMEOUT_MS
from test_data.login import (
    BoTrongCaHai,
    BoTrongEmail,
    BoTrongMatKhau,
    DangNhapThanhCong,
    EmailKhongTonTai,
    SaiMatKhau,
)

# Vị trí các đoạn chữ báo lỗi trên form đăng nhập, viết theo cú pháp "CSS selector"
# (cách chỉ ra một phần tử trên trang; xem bằng F12 → Inspect trên trình duyệt):
#   - "form [role=alert]"      : phần tử có thuộc tính role="alert" nằm BÊN TRONG thẻ <form>.
#                                Đây là khung lỗi chung ở đầu form (ví dụ "Email hoặc mật khẩu không đúng").
#   - "#login-email-error"     : dấu # nghĩa là tìm theo id. Đây là dòng lỗi ngay dưới ô Email.
#   - "#login-password-error"  : dòng lỗi ngay dưới ô Mật khẩu.
# Đặt tên viết HOA (FORM_ERROR...) là quy ước của Python cho giá trị cố định, không đổi khi chạy.
# Gom về đây để nếu giao diện đổi id thì chỉ sửa một chỗ.
FORM_ERROR = "form [role=alert]"
EMAIL_ERROR = "#login-email-error"
PASSWORD_ERROR = "#login-password-error"


# "def ten_ham(...):" = khai báo một hàm. Các dòng thụt vào bên dưới là nội dung của hàm.
# Mỗi hàm có tên bắt đầu bằng "test_" là MỘT test case. pytest tự tìm và chạy các hàm này.
# Tham số "page" do pytest tự truyền vào (gọi là "fixture"), mình không phải tự tạo:
# đó là một tab trình duyệt mới tinh, đã mở sẵn (do plugin pytest-playwright cung cấp).
# Mỗi test được một tab MỚI, nên các test không ảnh hưởng lẫn nhau.
# ": Page" chỉ là ghi chú kiểu dữ liệu, giúp VS Code gợi ý lệnh; bỏ đi test vẫn chạy.
def test_dang_nhap_thanh_cong(page: Page):
    # Đặt tên ngắn "data" cho nhóm dữ liệu của case này (class DangNhapThanhCong trong
    # test_data/login.py). Từ đây viết data.EMAIL thay cho DangNhapThanhCong.EMAIL.
    data = DangNhapThanhCong

    # Chọn mật khẩu sẽ dùng:
    #   - Bình thường: dùng mật khẩu đúng (data.PASSWORD)                  → test PASS.
    #   - Nếu chạy kèm DEMO_FAIL=1: dùng mật khẩu sai (data.WRONG_PASSWORD) → test FAIL,
    #     để xem fail trông thế nào.
    # Cách đọc dòng dưới: "password = A if <điều kiện> else B"
    #   → nếu điều kiện đúng thì password = A, ngược lại password = B.
    # os.getenv("DEMO_FAIL") = đọc biến môi trường DEMO_FAIL; không có thì ra None (rỗng).
    # Bật DEMO_FAIL trong PowerShell trước khi chạy test:  $env:DEMO_FAIL = "1"
    # Tắt lại:                                             Remove-Item Env:DEMO_FAIL
    password = data.WRONG_PASSWORD if os.getenv("DEMO_FAIL") == "1" else data.PASSWORD

    # ---------------- CÁC BƯỚC THAO TÁC (máy làm thay người) ----------------

    # Bước 1: mở trang đăng nhập (LOGIN_PAGE, ví dụ http://localhost:3000/admin/login).
    # Giống như mình gõ URL vào thanh địa chỉ rồi Enter.
    # page.goto(...) tự chờ trang tải xong rồi mới chạy dòng tiếp theo.
    page.goto(LOGIN_PAGE)

    # Bước 2: gõ email.
    # get_by_label("Email") = tìm ô nhập có nhãn chữ "Email" trên màn hình (tìm theo chữ người dùng nhìn thấy).
    # .fill(...)           = xóa nội dung cũ trong ô rồi gõ email vào.
    # data.EMAIL           = email lấy từ test_data/login.py (giá trị thật nằm trong file .env).
    page.get_by_label("Email").fill(data.EMAIL)

    # Bước 3: gõ mật khẩu vào ô có nhãn "Mật khẩu".
    # "password" là biến đã chọn ở trên (đúng hoặc sai tùy DEMO_FAIL).
    page.get_by_label("Mật khẩu").fill(password)

    # Bước 4: bấm nút đăng nhập.
    # get_by_role("button", name="Đăng nhập") = tìm phần tử là NÚT BẤM có chữ "Đăng nhập".
    #     "role" là loại phần tử: "button" = nút bấm, "link" = liên kết, "heading" = tiêu đề...
    # .click()                                = bấm chuột vào nút đó.
    page.get_by_role("button", name="Đăng nhập").click()

    # ---------------- KIỂM TRA KẾT QUẢ (phần quan trọng nhất của test) ----------------
    # Không có phần kiểm tra thì máy chỉ "bấm cho vui" — test không biết đúng hay sai.
    #
    # Cách expect(...) hoạt động: nó KHÔNG kiểm tra một lần rồi thôi, mà thử lại liên tục
    # cho tới khi điều kiện đúng (thì đi tiếp ngay) hoặc hết thời gian chờ (thì FAIL).
    # Thời gian chờ mặc định của dự án là 10 giây, đặt trong conftest.py.

    # Kiểm tra 1: địa chỉ trang phải chuyển sang trang quản trị (ADMIN_PAGE).
    # expect(page).to_have_url(...) = địa chỉ trên thanh URL phải đúng bằng ADMIN_PAGE.
    # timeout=TIMEOUT_MS            = chờ tối đa 10 giây (giá trị đặt ở test_data/common.py).
    # Hết thời gian mà vẫn ở trang login → test FAIL và báo URL thực tế là gì.
    expect(page).to_have_url(ADMIN_PAGE, timeout=TIMEOUT_MS)

    # Kiểm tra 2: trên màn hình phải thấy nút "Đăng xuất" (data.EXPECTED_BUTTON).
    # Nút này chỉ có khi đã đăng nhập thành công → chắc chắn đã vào được trang quản trị,
    # chứ không chỉ đổi URL rồi bị chuyển ngược về trang đăng nhập.
    # .to_be_visible() = phần tử phải hiện ra và nhìn thấy được trên màn hình.
    expect(page.get_by_role("button", name=data.EXPECTED_BUTTON)).to_be_visible()

    # Dừng 2 giây (2000 mili giây) để người xem kịp nhìn màn hình kết quả.
    # Dòng này chỉ phục vụ buổi demo — test thật thì không cần.
    page.wait_for_timeout(2000)

    # Chạy hết tới đây mà không có kiểm tra nào sai → pytest báo PASSED.


# =====================================================================================
# CÁC TEST CASE NHẬP SAI — kiểm tra hệ thống CHẶN lại và BÁO LỖI ĐÚNG NỘI DUNG
# =====================================================================================
# Lưu ý: server chỉ cho đăng nhập sai 5 lần / 15 phút. Hai case "sai mật khẩu" và
# "email không tồn tại" mỗi lần chạy tốn 1 lượt. Ba case "bỏ trống" thì form tự chặn,
# không gửi gì lên server nên không tốn lượt.
#
# Các lệnh goto / get_by_label / fill / get_by_role / click / expect đã giải thích
# chi tiết ở test_dang_nhap_thanh_cong phía trên; bên dưới chỉ giải thích lệnh MỚI.


def test_sai_mat_khau(page: Page):
    # Dữ liệu của case này: class SaiMatKhau trong test_data/login.py
    # (email đúng của admin, mật khẩu sai "MatKhauSai@123").
    data = SaiMatKhau

    # Bước 1–4: mở trang, nhập email đúng + mật khẩu sai, bấm Đăng nhập.
    page.goto(LOGIN_PAGE)
    page.get_by_label("Email").fill(data.EMAIL)
    page.get_by_label("Mật khẩu").fill(data.PASSWORD)
    page.get_by_role("button", name="Đăng nhập").click()

    # Kiểm tra 1: khung lỗi ở đầu form hiện ĐÚNG câu "Email hoặc mật khẩu không đúng".
    # page.locator(FORM_ERROR) = tìm phần tử theo CSS selector "form [role=alert]" (khai báo ở đầu file).
    # to_have_text(...)        = so khớp nguyên văn nội dung chữ; sai một chữ cũng FAIL.
    # data.EXPECTED_ERROR      = câu lỗi mong đợi, lấy từ test_data/login.py.
    # timeout=TIMEOUT_MS       = chờ tối đa 10 giây cho câu lỗi xuất hiện (giá trị đặt ở test_data/common.py).
    #     Câu lỗi chỉ hiện sau khi máy chủ kiểm tra xong email/mật khẩu, việc này mất một lúc.
    #     conftest.py đã đặt mặc định 10 giây cho mọi expect, nên ở đây ghi thêm timeout
    #     để người đọc thấy rõ: bước này phải chờ máy chủ trả lời.
    #     Câu lỗi hiện sớm thì test chạy tiếp ngay, không phải chờ hết 10 giây.
    expect(page.locator(FORM_ERROR)).to_have_text(data.EXPECTED_ERROR, timeout=TIMEOUT_MS)

    # Kiểm tra 2: vẫn ở trang đăng nhập, không chuyển sang trang quản trị.
    # Không ghi timeout → dùng mặc định 10 giây của conftest.py.
    expect(page).to_have_url(LOGIN_PAGE)

    # Kiểm tra 3: ô Mật khẩu bị xóa trắng để nhập lại, còn ô Email giữ nguyên.
    # to_have_value(...) = kiểm tra nội dung đang nằm trong ô nhập.
    # to_have_value("")  = hai dấu nháy liền nhau là chuỗi rỗng → ô phải trống.
    expect(page.get_by_label("Mật khẩu")).to_have_value("")
    expect(page.get_by_label("Email")).to_have_value(data.EMAIL)

    # Dừng 1,5 giây (1500 mili giây) chỉ để người xem kịp nhìn; test thật không cần.
    page.wait_for_timeout(1500)


def test_email_khong_ton_tai(page: Page):
    # Dữ liệu: class EmailKhongTonTai trong test_data/login.py
    # (email chưa từng đăng ký + một mật khẩu bất kỳ).
    data = EmailKhongTonTai

    # Bước 1–4: mở trang, nhập email chưa từng đăng ký + mật khẩu bất kỳ, bấm Đăng nhập.
    page.goto(LOGIN_PAGE)
    page.get_by_label("Email").fill(data.EMAIL)
    page.get_by_label("Mật khẩu").fill(data.PASSWORD)
    page.get_by_role("button", name="Đăng nhập").click()

    # Kiểm tra 1: báo CÙNG câu lỗi như sai mật khẩu (không tiết lộ email có tồn tại hay không).
    # Cùng cách kiểm tra với test_sai_mat_khau: khung lỗi đầu form (FORM_ERROR) phải đúng
    # nguyên văn data.EXPECTED_ERROR; chờ tối đa TIMEOUT_MS (10 giây) vì phải chờ máy chủ trả lời.
    expect(page.locator(FORM_ERROR)).to_have_text(data.EXPECTED_ERROR, timeout=TIMEOUT_MS)

    # Kiểm tra 2: vẫn ở trang đăng nhập.
    expect(page).to_have_url(LOGIN_PAGE)

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_bo_trong_email(page: Page):
    # Dữ liệu: class BoTrongEmail (chỉ có mật khẩu và câu lỗi mong đợi, không có email).
    data = BoTrongEmail

    # Bước 1–3: mở trang, chỉ nhập mật khẩu (KHÔNG gõ gì vào ô Email), bấm Đăng nhập.
    page.goto(LOGIN_PAGE)
    page.get_by_label("Mật khẩu").fill(data.PASSWORD)
    page.get_by_role("button", name="Đăng nhập").click()

    # Kiểm tra 1: ngay dưới ô Email hiện đúng câu "Vui lòng nhập email".
    # EMAIL_ERROR = "#login-email-error" (dòng lỗi dưới ô Email, khai báo ở đầu file).
    # Không cần ghi timeout: lỗi này do form tự báo ngay trên trình duyệt, không chờ máy chủ.
    expect(page.locator(EMAIL_ERROR)).to_have_text(data.EXPECTED_EMAIL_ERROR)

    # Kiểm tra 2: ô Mật khẩu đã nhập rồi nên KHÔNG được báo lỗi.
    # to_have_count(0) = số phần tử tìm thấy phải bằng 0, tức là dòng lỗi này không có trên trang.
    expect(page.locator(PASSWORD_ERROR)).to_have_count(0)

    # Kiểm tra 3: vẫn ở trang đăng nhập.
    expect(page).to_have_url(LOGIN_PAGE)

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_bo_trong_mat_khau(page: Page):
    # Dữ liệu: class BoTrongMatKhau (chỉ có email và câu lỗi mong đợi, không có mật khẩu).
    data = BoTrongMatKhau

    # Bước 1–3: mở trang, chỉ nhập email (KHÔNG gõ gì vào ô Mật khẩu), bấm Đăng nhập.
    page.goto(LOGIN_PAGE)
    page.get_by_label("Email").fill(data.EMAIL)
    page.get_by_role("button", name="Đăng nhập").click()

    # Kiểm tra 1: dưới ô Mật khẩu (PASSWORD_ERROR) hiện đúng câu "Vui lòng nhập mật khẩu".
    expect(page.locator(PASSWORD_ERROR)).to_have_text(data.EXPECTED_PASSWORD_ERROR)

    # Kiểm tra 2: ô Email đã nhập nên dòng lỗi dưới ô Email không được xuất hiện (số lượng = 0).
    expect(page.locator(EMAIL_ERROR)).to_have_count(0)

    # Kiểm tra 3: vẫn ở trang đăng nhập.
    expect(page).to_have_url(LOGIN_PAGE)

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_bo_trong_ca_hai(page: Page):
    # Dữ liệu: class BoTrongCaHai (chỉ có 2 câu lỗi mong đợi, không có email/mật khẩu).
    data = BoTrongCaHai

    # Bước 1–2: mở trang, không nhập gì, bấm Đăng nhập luôn.
    page.goto(LOGIN_PAGE)
    page.get_by_role("button", name="Đăng nhập").click()

    # Kiểm tra 1: dưới ô Email hiện đúng câu "Vui lòng nhập email".
    expect(page.locator(EMAIL_ERROR)).to_have_text(data.EXPECTED_EMAIL_ERROR)

    # Kiểm tra 2: dưới ô Mật khẩu hiện đúng câu "Vui lòng nhập mật khẩu".
    expect(page.locator(PASSWORD_ERROR)).to_have_text(data.EXPECTED_PASSWORD_ERROR)

    # Kiểm tra 3: vẫn ở trang đăng nhập.
    expect(page).to_have_url(LOGIN_PAGE)

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)
