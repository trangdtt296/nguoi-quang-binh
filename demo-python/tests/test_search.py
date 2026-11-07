"""
TEST TỰ ĐỘNG cho chức năng: Tìm kiếm (trang công khai /tim-kiem — không cần đăng nhập).

Giống tests/test_login.py: máy tự mở trình duyệt, tự gõ từ khóa, tự nhấn Enter,
tự kiểm tra kết quả. Code vẫn do NGƯỜI viết tay từng case.

Cách chạy (đứng trong thư mục demo-python):
    Cả file      : .venv\\Scripts\\python.exe -m pytest tests/test_search.py
    Một case     : .venv\\Scripts\\python.exe -m pytest tests/test_search.py::test_tim_khong_dau
    Trong VS Code: bấm nút ▶ ở bên trái dòng "def test_..." của case cần chạy.

Các lệnh cơ bản (goto, fill, click, expect, to_have_url...) được giải thích kỹ ở đầu
tests/test_login.py; file này giải thích lại ngắn gọn và giải thích kỹ các lệnh MỚI.
"""

# Lấy 2 thứ từ thư viện Playwright:
#   - Page   : một tab trình duyệt — mọi thao tác đều đi qua nó.
#   - expect : dùng để KIỂM TRA kết quả. expect thử lại liên tục tới khi đúng,
#              hết thời gian chờ (mặc định 10 giây, đặt trong conftest.py) mà vẫn sai thì FAIL.
from playwright.sync_api import Page, expect

# DỮ LIỆU TEST:
#   - test_data/common.py : dùng chung.
#         SEARCH_PAGE = địa chỉ trang tìm kiếm, TIMEOUT_MS = thời gian chờ tối đa (10 giây).
#   - test_data/search.py : riêng của file test này, mỗi test case một nhóm (class) cùng tên
#         (ví dụ test_tim_khong_dau dùng nhóm TimKhongDau).
from test_data.common import SEARCH_PAGE, TIMEOUT_MS
from test_data.search import (
    BamVaoKetQua,
    ChuaNhapTuKhoa,
    KhongCoKetQua,
    TimCoDau,
    TimKhongDau,
    TuKhoaQuaNgan,
)


# Hàm phụ: các case đều làm chung 3 bước "mở trang → gõ từ khóa → nhấn Enter".
# Viết một lần ở đây để mỗi test chỉ còn phần khác nhau là dữ liệu và kiểm tra.
# Tên hàm KHÔNG bắt đầu bằng "test_" nên pytest không coi nó là một test case.
# Tham số:
#   - page    : tab trình duyệt, test nào gọi hàm này thì truyền page của test đó vào.
#   - keyword : từ khóa cần gõ. ": str" là ghi chú kiểu dữ liệu (str = chuỗi chữ).
def tim_kiem(page: Page, keyword: str):
    # Bước 1: mở trang tìm kiếm (SEARCH_PAGE, ví dụ http://localhost:3000/tim-kiem).
    page.goto(SEARCH_PAGE)

    # Bước 2: gõ từ khóa vào ô có nhãn "Từ khóa tìm kiếm".
    # (Nhãn này không hiện trên màn hình nhưng trình đọc màn hình đọc được,
    #  nên Playwright vẫn tìm ô theo nhãn được — giống test đăng nhập.)
    # .fill(keyword) = xóa nội dung cũ trong ô rồi gõ từ khóa vào.
    page.get_by_label("Từ khóa tìm kiếm").fill(keyword)

    # Bước 3: nhấn phím Enter để gửi tìm kiếm — giống người dùng gõ xong rồi Enter.
    # .press("Enter") = nhấn một phím trên bàn phím khi đang đứng ở ô đó.
    page.get_by_label("Từ khóa tìm kiếm").press("Enter")

    # Bước 4: chờ trang chuyển sang địa chỉ có từ khóa, ví dụ /tim-kiem?q=son+doong
    # wait_for_url(...) = đứng chờ cho tới khi URL khớp mẫu. Đây là bước CHỜ, không phải
    #     bước kiểm tra kết quả; nhưng hết thời gian mà URL vẫn không khớp thì test cũng dừng với lỗi.
    # Mẫu "**/tim-kiem?q=*":
    #     "**" ở đầu = phần đầu địa chỉ bất kỳ (http://localhost:3000 hoặc môi trường khác),
    #     "*" ở cuối = từ khóa bất kỳ phía sau "q=".
    # timeout=TIMEOUT_MS = chờ tối đa 10 giây. Lệnh này KHÔNG dùng mặc định 10 giây
    #     của conftest.py (mặc định đó chỉ áp dụng cho expect), nên phải ghi rõ ở đây.
    page.wait_for_url("**/tim-kiem?q=*", timeout=TIMEOUT_MS)


def test_chua_nhap_tu_khoa(page: Page):
    # Dữ liệu: class ChuaNhapTuKhoa trong test_data/search.py (2 câu hướng dẫn mong đợi).
    data = ChuaNhapTuKhoa

    # Chỉ mở trang, không gõ gì (nên không gọi hàm tim_kiem).
    page.goto(SEARCH_PAGE)

    # Kiểm tra: trang hướng dẫn "Nhập từ khóa để bắt đầu" và có ghi "Không cần gõ dấu."
    # get_by_text(...)  = tìm phần tử có chứa đoạn chữ đó trên trang
    #                     (không phân biệt chữ hoa/thường).
    # to_be_visible()   = phần tử phải hiện ra và nhìn thấy được.
    expect(page.get_by_text(data.EXPECTED_TITLE)).to_be_visible()
    expect(page.get_by_text(data.EXPECTED_HINT)).to_be_visible()

    # Dừng 1,5 giây (1500 mili giây) chỉ để người xem kịp nhìn; test thật không cần.
    page.wait_for_timeout(1500)


def test_tim_co_dau(page: Page):
    # Dữ liệu: class TimCoDau (từ khóa "Sơn Đoòng" + kết quả mong đợi "Hang Sơn Đoòng").
    data = TimCoDau

    # Gọi hàm phụ ở trên: mở trang, gõ data.KEYWORD, nhấn Enter, chờ URL đổi.
    tim_kiem(page, data.KEYWORD)

    # Kiểm tra 1: có dòng "Tìm thấy ... kết quả".
    # Chỉ cần tìm đoạn chữ "Tìm thấy" vì con số phía sau thay đổi theo dữ liệu.
    expect(page.get_by_text("Tìm thấy")).to_be_visible()

    # Kiểm tra 2: trong kết quả có liên kết tới "Hang Sơn Đoòng".
    # get_by_role("link", name=...) = tìm một LIÊN KẾT (thẻ <a>) có chữ đó.
    expect(page.get_by_role("link", name=data.EXPECTED_RESULT)).to_be_visible()

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_tim_khong_dau(page: Page):
    # Dữ liệu: class TimKhongDau (từ khóa "son doong" + kết quả mong đợi "Hang Sơn Đoòng").
    data = TimKhongDau

    # Gõ "son doong" — không dấu, chữ thường — rồi nhấn Enter (qua hàm phụ tim_kiem).
    tim_kiem(page, data.KEYWORD)

    # Kiểm tra: vẫn ra liên kết "Hang Sơn Đoòng" có dấu.
    # Đây là lỗi vừa được sửa: trước đây server so khớp có phân biệt dấu nên không ra kết quả.
    expect(page.get_by_role("link", name=data.EXPECTED_RESULT)).to_be_visible()

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_bam_vao_ket_qua(page: Page):
    # Dữ liệu: class BamVaoKetQua (từ khóa, tên kết quả cần bấm, URL và tiêu đề mong đợi).
    data = BamVaoKetQua

    # Tìm "son doong" (qua hàm phụ tim_kiem).
    tim_kiem(page, data.KEYWORD)

    # Bấm vào liên kết kết quả "Hang Sơn Đoòng".
    page.get_by_role("link", name=data.RESULT).click()

    # Kiểm tra 1: chuyển tới đúng trang chi tiết /diem-den/hang-son-doong (data.EXPECTED_URL).
    # timeout=TIMEOUT_MS = chờ tối đa 10 giây; ghi rõ vì trang chi tiết phải tải từ máy chủ.
    expect(page).to_have_url(data.EXPECTED_URL, timeout=TIMEOUT_MS)

    # Kiểm tra 2: tiêu đề lớn của trang là tên điểm đến.
    # get_by_role("heading", level=1) = tìm TIÊU ĐỀ cấp 1 (thẻ <h1>, tiêu đề to nhất trang).
    # to_have_text(...)               = nội dung chữ phải đúng nguyên văn data.EXPECTED_HEADING.
    expect(page.get_by_role("heading", level=1)).to_have_text(data.EXPECTED_HEADING)

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_tu_khoa_qua_ngan(page: Page):
    # Dữ liệu: class TuKhoaQuaNgan (từ khóa "a" + 2 câu thông báo mong đợi).
    data = TuKhoaQuaNgan

    # Chỉ gõ 1 ký tự "a" rồi nhấn Enter (qua hàm phụ tim_kiem).
    tim_kiem(page, data.KEYWORD)

    # Kiểm tra 1: báo "Từ khóa quá ngắn" và "Vui lòng nhập ít nhất 2 ký tự."
    expect(page.get_by_text(data.EXPECTED_TITLE)).to_be_visible()
    expect(page.get_by_text(data.EXPECTED_HINT)).to_be_visible()

    # Kiểm tra 2: KHÔNG hiện dòng "Tìm thấy ... kết quả" (không tìm khi từ khóa quá ngắn).
    # to_have_count(0) = số phần tử có chữ "Tìm thấy" phải bằng 0, tức là không có trên trang.
    expect(page.get_by_text("Tìm thấy")).to_have_count(0)

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)


def test_khong_co_ket_qua(page: Page):
    # Dữ liệu: class KhongCoKetQua (từ khóa "xyzkhongcogi" + 2 câu thông báo mong đợi).
    data = KhongCoKetQua

    # Gõ một từ khóa chắc chắn không có trên trang (qua hàm phụ tim_kiem).
    tim_kiem(page, data.KEYWORD)

    # Kiểm tra 1: báo không tìm thấy, nhắc lại đúng từ khóa đã gõ, kèm gợi ý.
    expect(page.get_by_text(data.EXPECTED_TITLE)).to_be_visible()
    expect(page.get_by_text(data.EXPECTED_HINT)).to_be_visible()

    # Kiểm tra 2: có liên kết "Xem tất cả điểm đến" để người dùng đi tiếp, không bị kẹt.
    expect(page.get_by_role("link", name="Xem tất cả điểm đến")).to_be_visible()

    # Dừng 1,5 giây cho người xem kịp nhìn.
    page.wait_for_timeout(1500)
