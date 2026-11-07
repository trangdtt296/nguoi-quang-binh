# Kiểm thử — Người Quảng Bình

Bộ test case theo từng chức năng, spec Playwright (Python + pytest) để chạy tự động, và trang báo cáo.

```
qa/
├── features.json          danh mục chức năng và mã (HOME, DEST, AD-AUTH…)
├── srs/<mã>.json          tài liệu yêu cầu (SRS) của từng chức năng: mục đích, yêu cầu <mã>-FR-xx,
│                          màn hình <mã>-SC-xx và từng thành phần hiển thị trên đó (loại, dữ liệu,
│                          bắt buộc, quy tắc), thông báo, phân quyền, API, vấn đề mở
├── cases/<mã>.json        test case của từng chức năng
├── e2e/test_<mã>.py       spec tự động — MỖI MÀN HÌNH MỘT FILE (AD-AUTH → test_ad_auth.py),
│                          mỗi case một hàm test, tên bắt đầu bằng id: test_AD_AUTH_006_…
├── test_data/             dữ liệu test: mỗi file spec đúng một file data (ad_auth.py), dùng chung ở common.py
├── results/<mã>.json      kết quả lần chạy gần nhất của từng case (reporter tự ghi)
├── report/index.html      trang báo cáo (tự dựng, mở thẳng bằng trình duyệt): menu chức năng bên trái,
│                          mỗi chức năng có 2 mục Yêu cầu (SRS) và Bộ test case; link #<mã>-srs, #<mã>-cases
├── report/artifact.html   cùng nội dung, bản để đăng lên link web
├── artifact.json          link web của báo cáo — /test-case và /test-run tự cập nhật sau mỗi lần chạy
├── support/               fixture (đăng nhập, gọi API, blocked, hạn mức) và reporter ghi results/
├── conftest.py, pytest.ini, requirements.txt
└── scripts/               dựng báo cáo (Node, không cần cài gói)
```

## Dùng trong Claude Code

| Lệnh | Việc |
|---|---|
| `/test-case AD-AUTH` | Đọc source chức năng, sinh hoặc cập nhật `cases/AD-AUTH.json` |
| `/test-case all` | Sinh cho mọi chức năng chưa có test case |
| `/test-run AD-AUTH` | Viết hoặc cập nhật spec, chạy, báo pass/fail/blocked/pending/chưa chạy |
| `/test-run AD-AUTH --no-write` | Chỉ chạy lại spec có sẵn |

## Chạy tay

```powershell
cd qa
python -m venv .venv                                   # một lần
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
copy .env.example .env                                 # điền địa chỉ web/API và tài khoản test

.\.venv\Scripts\Activate.ps1                          # bật môi trường ảo, sau đó gõ pytest
pytest e2e/test_ad_auth.py                             # chạy cả màn hình AD-AUTH
pytest e2e/test_ad_auth.py -k AD_AUTH_006              # chạy lẻ một case
pytest e2e/test_ad_auth.py --headed --slowmo 500       # mở trình duyệt để xem
$env:QA_ALLOW_RATE_LIMITED="1"; pytest e2e/test_ad_auth.py -m rate_limited   # chạy cả case tốn hạn mức
npm run report                                         # dựng lại báo cáo từ cases + results
```

Kết thúc mỗi lần chạy, reporter ghi `results/<mã>.json`, dựng lại `report/` và in bảng tổng kết. Case fail có ảnh chụp các tab và trace trong `test-results/` (mở trace: `.venv\Scripts\python.exe -m playwright show-trace <file>.zip`).

Trước khi chạy cần bật web (`web/`, cổng 3000) và API (`server/`, cổng 5000).

## Trạng thái

| | |
|---|---|
| **Pass** | Chạy xong, mọi kỳ vọng đúng |
| **Fail** | Kỳ vọng sai, lỗi hoặc quá thời gian |
| **Blocked** | Thiếu điều kiện để chạy: server tắt, thiếu tài khoản trong `.env`, thiếu cấu hình (Cloudinary), hoặc case tốn hạn mức mà chưa bật `QA_ALLOW_RATE_LIMITED=1` |
| **Pending** | Có spec nhưng tạm hoãn (`@pytest.mark.skip(reason="PENDING: …")`): case kiểm tra tay, hoặc lỗi đã biết |
| **Chưa chạy** | Có case nhưng chưa có kết quả |

## Lưu ý

- Server khóa đăng nhập **5 lần sai / 15 phút / IP**. Khi bị khóa, cả đăng nhập đúng cũng bị chặn, kéo theo mọi case quản trị bị BLOCKED. Vì vậy case đăng nhập sai (đánh dấu `@pytest.mark.rate_limited(attempts=N)`) chỉ chạy khi bật `QA_ALLOW_RATE_LIMITED=1`, luôn được xếp chạy cuối, và tự thành BLOCKED khi hết lượt (spec đọc số lượt còn lại từ header `RateLimit` của server). Bộ AD-AUTH cần 8 lượt: chạy 5, khởi động lại API, chạy nốt phần còn lại. Form liên hệ cũng giới hạn 5 tin/giờ.
- Case quản trị tạo dữ liệu có tiền tố `[QA]` và tự xóa (mềm) khi xong; bản ghi vẫn nằm trong Thùng rác. Không chạy trên database production.
