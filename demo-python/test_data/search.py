"""
Dữ liệu test cho: tests/test_search.py (chức năng Tìm kiếm — trang công khai /tim-kiem).

Mỗi test case là một nhóm (class) bên dưới, tên nhóm trùng với tên test:
    test_tim_khong_dau  →  class TimKhongDau
Trong test dùng:  TimKhongDau.KEYWORD, TimKhongDau.EXPECTED_RESULT ...

"class" ở đây chỉ dùng như một cái hộp có tên để gom dữ liệu của một case lại với nhau.
Dòng mô tả trong ba dấu nháy ngay dưới "class ..." là lời giải thích case đó.

Quy ước đặt tên trong mỗi nhóm:
    KEYWORD      = từ khóa gõ vào ô tìm kiếm.
    RESULT       = kết quả sẽ bấm vào.
    EXPECTED_... = kết quả MONG ĐỢI, dùng để kiểm tra (expected = mong đợi).

Dữ liệu dùng chung cho mọi file test (địa chỉ web, thời gian chờ) nằm ở common.py.
"""
# Lấy địa chỉ web gốc (ví dụ http://localhost:3000) từ common.py.
from test_data.common import WEB_URL

# ---------- Dùng lại ở nhiều case trong file này ----------

# Nội dung có sẵn trong database dev để tìm thử.
# Nếu database đổi tên / xóa điểm đến này thì các case tìm kiếm sẽ FAIL — sửa ở đây.
DIEM_DEN = "Hang Sơn Đoòng"                                  # tên điểm đến hiển thị trên trang
TRANG_CHI_TIET = WEB_URL + "/diem-den/hang-son-doong"        # địa chỉ trang chi tiết của điểm đến đó


# ---------- Từng test case ----------

class ChuaNhapTuKhoa:
    """Mới mở trang, chưa gõ gì → hướng dẫn cách tìm."""
    EXPECTED_TITLE = "Nhập từ khóa để bắt đầu"    # dòng hướng dẫn chính
    EXPECTED_HINT = "Không cần gõ dấu."           # dòng gợi ý bên dưới


class TimCoDau:
    """Gõ đúng tên có dấu → ra đúng điểm đến."""
    KEYWORD = "Sơn Đoòng"                         # từ khóa có dấu
    EXPECTED_RESULT = DIEM_DEN                    # phải thấy liên kết "Hang Sơn Đoòng"


class TimKhongDau:
    """Gõ không dấu, chữ thường → vẫn ra đúng điểm đến có dấu."""
    KEYWORD = "son doong"                         # từ khóa không dấu, chữ thường
    EXPECTED_RESULT = DIEM_DEN                    # vẫn phải thấy "Hang Sơn Đoòng"


class BamVaoKetQua:
    """Bấm vào kết quả → mở đúng trang chi tiết."""
    KEYWORD = "son doong"                         # từ khóa để tìm ra điểm đến
    RESULT = DIEM_DEN                             # liên kết sẽ bấm vào
    EXPECTED_URL = TRANG_CHI_TIET                 # địa chỉ trang phải chuyển tới
    EXPECTED_HEADING = DIEM_DEN                   # tiêu đề lớn (h1) của trang chi tiết


class TuKhoaQuaNgan:
    """Chỉ gõ 1 ký tự → báo từ khóa quá ngắn, không tìm."""
    KEYWORD = "a"                                 # chỉ 1 ký tự (tối thiểu là 2)
    EXPECTED_TITLE = "Từ khóa quá ngắn"           # dòng thông báo chính
    EXPECTED_HINT = "Vui lòng nhập ít nhất 2 ký tự."  # dòng hướng dẫn bên dưới


class KhongCoKetQua:
    """Gõ từ khóa không có trên trang → báo không tìm thấy và gợi ý."""
    KEYWORD = "xyzkhongcogi"                      # từ khóa chắc chắn không có
    # Dùng dấu nháy đơn ' ... ' bao ngoài vì bên trong câu có dấu nháy kép " ... ".
    EXPECTED_TITLE = 'Không tìm thấy kết quả nào cho "xyzkhongcogi"'
    EXPECTED_HINT = "Thử từ khóa ngắn hơn, hoặc duyệt theo chuyên mục."
