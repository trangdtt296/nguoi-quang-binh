---
description: Viết spec Playwright (Python) cho bộ test case của một chức năng rồi chạy và báo pass/fail/blocked/pending/chưa chạy
argument-hint: <mã chức năng, ví dụ AD-AUTH | nhiều mã cách nhau bởi dấu cách | all> [--no-write để chỉ chạy lại spec có sẵn]
---

Tự động hóa và chạy bộ test case: **$ARGUMENTS**

## Bước làm

1. **Kiểm tra đầu vào.** Đọc `qa/features.json` và `qa/cases/<mã>.json`.
   - Mã sai: liệt kê mã hợp lệ rồi dừng.
   - Chưa có file case: dừng và đề nghị chạy `/test-case <mã>` trước. Không tự sinh case ở đây.
   - `all`: mọi mã đã có file case.
2. **Chuẩn bị môi trường** (chỉ làm phần còn thiếu, trong `qa/`, PowerShell):
   - Chưa có `qa/.venv`: `python -m venv .venv` rồi `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
   - Chưa có trình duyệt: `.\.venv\Scripts\python.exe -m playwright install chromium`.
   - Chưa có `qa/.env`: báo người dùng sao chép từ `qa/.env.example` và điền. Vẫn chạy tiếp được, case thiếu điều kiện sẽ tự thành BLOCKED.
   - Thử gọi `QA_WEB_URL` và `QA_API_URL` (mặc định localhost:3000 và localhost:5000). Không chạy thì nói rõ: toàn bộ case sẽ BLOCKED, và hướng dẫn chạy `npm run dev` ở `web/` và `server/`. **Không tự khởi động server** nếu người dùng chưa đồng ý.
3. **Viết hoặc cập nhật spec Python** (bỏ qua nếu có `--no-write`):
   - **Mỗi màn hình (mã) đúng một file spec**: `qa/e2e/test_<mã viết thường, "-" thành "_">.py`, ví dụ AD-AUTH → `qa/e2e/test_ad_auth.py`. Không tách một mã ra nhiều file.
   - **Dữ liệu test**: mỗi file spec đúng một file data `qa/test_data/<cùng tên, bỏ test_>.py` (ví dụ `test_data/ad_auth.py`): câu báo lỗi đúng từng chữ, dữ liệu nhập, giới hạn độ dài. Dữ liệu dùng chung nhiều màn hình (trang, vai trò, mật khẩu tài khoản [QA]) để ở `qa/test_data/common.py`. Tài khoản thật chỉ lấy từ `support.env.env` (đọc `qa/.env`), không ghi vào file data.
   - Đọc lại source trong `sources` để lấy selector đúng. Ưu tiên `get_by_role`, `get_by_label`, `get_by_text` theo chữ tiếng Việt hiển thị thật. Không dùng class CSS.
   - **Mỗi case một hàm test, tên bắt đầu bằng đúng id**, dấu `-` viết thành `_`: `def test_AD_AUTH_001_dang_nhap_thanh_cong(page): …`. Reporter dựa vào id này để ghi kết quả. Không gộp nhiều case vào một hàm. Case cần thử nhiều giá trị (giá trị biên) dùng `@pytest.mark.parametrize`; reporter gộp lại, một lần fail là case fail.
   - Giữ nguyên test của các case đã có; chỉ thêm, sửa test cho case mới hoặc case đã đổi.
   - Case `automation: "manual"`: `@pytest.mark.skip(reason="PENDING: <lý do>")` với hàm rỗng → **Pending**.
   - Case làm tốn hạn mức đăng nhập sai: `@pytest.mark.rate_limited(attempts=<số lần sai>)` → **Blocked** nếu chưa bật `QA_ALLOW_RATE_LIMITED=1`; tự xếp chạy cuối và tự Blocked khi hết lượt. Mọi lần bấm gửi form đăng nhập đi qua `submit_login(page, hành_động_bấm)`: gặp 429 thì case thành Blocked thay vì Fail.
   - Thiếu điều kiện khác (cần Cloudinary, cần dữ liệu mẫu…): gọi `blocked("lý do cụ thể")` → **Blocked**. Không để test fail vì môi trường thiếu.
   - Lỗi thật của web phải để **fail**. Không nới assertion cho test qua, không bọc try/except nuốt lỗi.
   - Dùng sẵn trong `qa/support/fixtures.py` (fixture tự có, chỉ cần khai báo tên tham số):
     - `page`: tab mới, chưa đăng nhập. `admin_page`: tab đã đặt token super_admin (đang ở trang đăng nhập, case tự `goto` trang cần test). `admin_session`: phiên super_admin (`.user`, token). `admin_api`: gọi API quản trị; `admin_api.create()` tự xóa khi case xong. `need_api`: khai báo khi case cần API mà không dùng fixture admin.
     - Hàm: `blocked()`, `submit_login()`, `api_login()`, `sign_in_page()`, `set_tokens()`, `get_tokens()`, `qa_name("Bài viết")` (tiền tố `[QA]`), `qa_email()`.
     - `expect` import từ `playwright.sync_api`; thời gian chờ mặc định 10 giây đã đặt sẵn.
   - Mỗi case tự chuẩn bị dữ liệu mình cần và không phụ thuộc thứ tự chạy. Không sửa hay xóa dữ liệu không do test tạo ra.
4. **Kiểm tra cú pháp**: `.\.venv\Scripts\python.exe -m pytest e2e/test_<mã>.py --collect-only -q` trong `qa/`, sửa hết lỗi import / cú pháp.
5. **Chạy**: trong `qa/`, `.\.venv\Scripts\python.exe -m pytest e2e/test_<mã>.py` (nhiều mã thì liệt kê nhiều file). Reporter tự ghi `qa/results/<mã>.json`, dựng lại `qa/report/index.html` và in bảng tổng kết. Chạy lẻ một case: thêm `-k AD_AUTH_006`. Muốn chạy cả case tốn hạn mức: đặt `$env:QA_ALLOW_RATE_LIMITED="1"` và hỏi người dùng trước, vì sẽ khóa đăng nhập của IP này tới 15 phút.
6. **Với mỗi case fail**: đọc lỗi trong `qa/results/<mã>.json`, ảnh chụp các tab (`failed-tab-*.png`) và trace trong `qa/test-results/`, rồi phân loại:
   - **Spec sai** (selector sai, chờ chưa đủ, hiểu sai hành vi): sửa spec và chạy lại riêng case đó bằng `-k <id viết bằng _>`. Tối đa 2 vòng.
   - **Lỗi thật của web**: giữ fail, ghi vào báo cáo cho người dùng kèm file:dòng nghi ngờ. **Không sửa code web trong lệnh này** trừ khi người dùng yêu cầu.
7. **Cập nhật link web của báo cáo.** Reporter đã dựng lại `qa/report/artifact.html`. Đọc `url` trong `qa/artifact.json`. Nếu trong cuộc trò chuyện này chưa đọc hay đăng artifact đó, gọi công cụ Artifact với `action: "read"` và `url` đó trước. Sau đó đăng file bằng công cụ Artifact, truyền đúng `url` để giữ nguyên link (không truyền `icon`). Không bao giờ đăng thành artifact mới. Nếu chạy lại riêng case fail ở bước 6 thì chỉ đăng một lần, sau lần chạy cuối.
8. **Báo cáo** cho người dùng:
   - Bảng `Mã | Tổng | Pass | Fail | Blocked | Pending | Chưa chạy` (reporter in sẵn ở cuối lần chạy).
   - Danh sách case fail kèm một dòng nguyên nhân, tách rõ lỗi web với lỗi môi trường.
   - Lý do blocked gộp theo nhóm (ví dụ "12 case: server không chạy").
   - Link xem kết quả: `<url trong qa/artifact.json>#<mã>-cases` (SRS: `#<mã>-srs`). Bản trên máy: `qa/report/index.html#<mã>-cases`.

## Trạng thái

| Trạng thái | Khi nào |
|---|---|
| Pass | Test chạy xong, mọi kỳ vọng đúng |
| Fail | Kỳ vọng sai, lỗi hoặc quá thời gian |
| Blocked | Gọi `blocked()` vì thiếu điều kiện: server tắt, thiếu tài khoản, thiếu cấu hình, chưa cho phép tốn hạn mức |
| Pending | `@pytest.mark.skip(reason="PENDING: …")`: case kiểm tra tay, hoặc tạm hoãn vì lỗi đã biết |
| Chưa chạy | Case có trong `qa/cases` nhưng chưa có kết quả nào |
