# Demo automation test: Đăng nhập (Playwright + Python)

Demo cho người mới: máy tự mở trình duyệt, tự nhập, tự bấm và tự kiểm tra kết quả.

| File | Nội dung |
|---|---|
| `tests/test_login.py` | **Phần 1:** một test case tự động do người viết code tay (đăng nhập thành công) |
| `tests/test_search.py` | Trang công khai **Tìm kiếm**: 6 test case viết tay (có dấu, không dấu, bấm kết quả, từ khóa quá ngắn, không có kết quả) |
| `tests/test_login_ai.py` | **Phần 2:** bộ test case do AI sinh (tạo lúc demo) |
| `test_data/common.py` | Dữ liệu dùng chung cho mọi file test (trang login, tài khoản đọc từ `.env`, thời gian chờ) |
| `test_data/search.py` | Dữ liệu của `tests/test_search.py` |
| `test_data/login.py` | Dữ liệu của `tests/test_login.py` — mỗi file test có đúng một file data, mỗi case một nhóm |
| `conftest.py` | Đọc `.env`, cấu hình trình duyệt, bật hiệu ứng demo |
| `pytest.ini` | Mở trình duyệt thật, chạy chậm 0,8 giây mỗi thao tác, chụp ảnh khi fail |

## Chuẩn bị (một lần)

```powershell
cd demo-python
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
copy .env.example .env      # rồi điền ADMIN_EMAIL, ADMIN_PASSWORD
```

## Trước khi chạy: bật web và API

```powershell
cd server; npm run dev      # cửa sổ 1, cổng 5000
cd web;    npm run dev      # cửa sổ 2, cổng 3000
```

## Chạy demo

```powershell
cd demo-python

# Bản PASS
.\.venv\Scripts\python.exe -m pytest tests/test_login.py

# Bản FAIL (cố tình dùng mật khẩu sai)
$env:DEMO_FAIL="1"; .\.venv\Scripts\python.exe -m pytest tests/test_login.py; Remove-Item Env:DEMO_FAIL

# Màn hình Tìm kiếm (không cần đăng nhập, chạy bao nhiêu lần cũng được)
.\.venv\Scripts\python.exe -m pytest tests/test_search.py

# Xuất báo cáo HTML
.\.venv\Scripts\python.exe -m pytest --html=report.html --self-contained-html
```

Ảnh chụp màn hình lúc fail nằm ở `test-results/`.

## Hiệu ứng cho buổi demo (`demo_effects.py`)

Không phải một phần của test, chỉ giúp người xem dễ theo dõi:

- Con trỏ chuột giả trượt tới từng ô / nút trước khi thao tác, nháy vòng tròn đỏ khi click.
- API đăng nhập bị làm chậm 1,5 giây để kịp thấy nút "Đang đăng nhập" xoay.

Tắt hết: `$env:DEMO_EFFECTS="0"`. Bỏ làm chậm API: `$env:DEMO_API_DELAY_MS="0"`.

> **Lưu ý:** server khóa đăng nhập sau **5 lần sai trong 15 phút** (theo IP). Chạy bản FAIL một lần là đủ.
> Nếu bị khóa, đợi 15 phút hoặc khởi động lại server (`npm run dev`).
