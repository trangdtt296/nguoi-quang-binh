"""
Hiệu ứng cho buổi demo — KHÔNG phải một phần của test.

1. Vẽ con trỏ chuột giả lên trang: Playwright điều khiển trình duyệt bằng lệnh nội bộ
   nên không có con trỏ thật. Con trỏ giả đi theo sự kiện chuột và nháy vòng tròn khi click.
2. Trước mỗi lần click / nhập, cho con trỏ trượt từ từ tới phần tử để người xem nhìn theo.
3. Làm chậm API đăng nhập (mặc định 1,5 giây) để kịp thấy nút "Đang đăng nhập" xoay —
   API local trả lời quá nhanh, mắt không kịp thấy.

Tắt toàn bộ: đặt DEMO_EFFECTS=0. Đổi độ trễ API: DEMO_API_DELAY_MS=0 (hoặc số khác).
Ví dụ trong PowerShell, trước khi chạy pytest:   $env:DEMO_EFFECTS = "0"

File này được gọi từ fixture demo_effects trong conftest.py.
"""
# os  : đọc biến môi trường DEMO_EFFECTS, DEMO_API_DELAY_MS.
# time: dùng time.sleep(...) để dừng chờ khi làm chậm API.
import os
import time

# Locator: đại diện cho một phần tử cần tìm trên trang (kết quả của get_by_label, get_by_role...).
# Page   : một tab trình duyệt.
from playwright.sync_api import Locator, Page

# Đoạn mã JavaScript (ngôn ngữ chạy bên trong trình duyệt) vẽ con trỏ chuột giả.
# Toàn bộ nằm trong chuỗi ba dấu nháy """ ... """ của Python; Python không chạy đoạn này,
# mà gửi nguyên văn cho trình duyệt chạy (xem hàm install bên dưới).
# Các dòng bắt đầu bằng // là chú thích của JavaScript.
CURSOR_SCRIPT = """
(() => {
  // Nếu trang này đã có con trỏ giả rồi thì thôi, không vẽ thêm cái thứ hai.
  if (window.__demoCursor) return;
  window.__demoCursor = true;

  // Phần định dạng (CSS) cho con trỏ và vòng tròn khi click:
  //   #demo-cursor : con trỏ, luôn nằm trên cùng (z-index rất lớn), không chặn chuột
  //                  (pointer-events: none), ban đầu đặt ngoài màn hình.
  //   .demo-ripple : vòng tròn đỏ, phóng to rồi mờ dần trong 0,6 giây.
  const style = document.createElement('style');
  style.textContent = `
    #demo-cursor { position: fixed; left: 0; top: 0; width: 26px; height: 26px; z-index: 2147483647;
      pointer-events: none; transform: translate(-100px, -100px); }
    .demo-ripple { position: fixed; z-index: 2147483646; pointer-events: none; width: 44px; height: 44px;
      margin: -22px 0 0 -22px; border-radius: 50%; border: 3px solid #ef4444;
      animation: demo-ripple .6s ease-out forwards; }
    @keyframes demo-ripple { from { transform: scale(.3); opacity: 1 } to { transform: scale(1.4); opacity: 0 } }
  `;

  // Tạo con trỏ: một hình mũi tên màu đen viền trắng (vẽ bằng SVG).
  const cursor = document.createElement('div');
  cursor.id = 'demo-cursor';
  cursor.innerHTML = `<svg viewBox="0 0 24 24" width="26" height="26">
    <path d="M3 2l7 19 2.6-7.4L20 11z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>`;

  // Gắn định dạng và con trỏ vào trang. Nếu trang chưa sẵn sàng thì chờ tải xong rồi mới gắn.
  const mount = () => document.documentElement.append(style, cursor);
  if (document.documentElement) mount(); else document.addEventListener('DOMContentLoaded', mount);

  // Mỗi khi chuột di chuyển: dời con trỏ giả tới đúng vị trí chuột.
  addEventListener('mousemove', (e) => {
    cursor.style.transform = `translate(${e.clientX - 3}px, ${e.clientY - 2}px)`;
  }, true);

  // Mỗi khi nhấn chuột: vẽ một vòng tròn đỏ tại chỗ nhấn, 0,7 giây sau thì xóa đi.
  addEventListener('mousedown', (e) => {
    const ripple = document.createElement('div');
    ripple.className = 'demo-ripple';
    ripple.style.left = e.clientX + 'px';
    ripple.style.top = e.clientY + 'px';
    document.documentElement.append(ripple);
    setTimeout(() => ripple.remove(), 700);
  }, true);
})();
"""


# Kiểm tra hiệu ứng demo có đang bật không.
# "-> bool" là ghi chú: hàm trả về đúng/sai (True/False).
# os.getenv("DEMO_EFFECTS", "1") = đọc biến DEMO_EFFECTS, không có thì coi như "1" (bật).
# != "0" = khác "0" → bật. Chỉ khi đặt DEMO_EFFECTS=0 thì mới tắt.
def enabled() -> bool:
    return os.getenv("DEMO_EFFECTS", "1") != "0"


# "-> None" là ghi chú: hàm không trả về giá trị gì, chỉ thực hiện việc.
def install(page: Page) -> None:
    """Gắn con trỏ giả và làm chậm API đăng nhập cho một trang."""
    # add_init_script(...) = mỗi lần tab này mở một trang mới, trình duyệt tự chạy
    # đoạn JavaScript CURSOR_SCRIPT trước tiên → trang nào cũng có con trỏ giả.
    page.add_init_script(CURSOR_SCRIPT)

    # Độ trễ thêm cho API đăng nhập, tính bằng mili giây. Đọc từ biến DEMO_API_DELAY_MS,
    # không có thì dùng 1500 (1,5 giây). int(...) = đổi chuỗi chữ "1500" thành số 1500.
    delay_ms = int(os.getenv("DEMO_API_DELAY_MS", "1500"))

    # Chỉ làm chậm khi độ trễ lớn hơn 0 (đặt DEMO_API_DELAY_MS=0 là tắt phần này).
    if delay_ms > 0:
        # Hàm xử lý mỗi yêu cầu đăng nhập bị chặn lại:
        #   time.sleep(delay_ms / 1000) = dừng chờ (đổi mili giây sang giây, ví dụ 1500 → 1,5 giây).
        #   route.continue_()           = sau đó cho yêu cầu đi tiếp lên máy chủ như bình thường.
        def slow_login(route):
            time.sleep(delay_ms / 1000)
            route.continue_()

        # page.route(mẫu địa chỉ, hàm) = chặn mọi yêu cầu mạng có địa chỉ khớp mẫu
        # và giao cho hàm slow_login xử lý.
        # "**/auth/login" = mọi địa chỉ kết thúc bằng /auth/login (API đăng nhập).
        page.route("**/auth/login", slow_login)


# Dấu "_" ở đầu tên hàm là quy ước: hàm dùng nội bộ trong file này, file khác không nên gọi.
def _glide_to(locator: Locator) -> None:
    """Trượt con trỏ từ vị trí hiện tại tới giữa phần tử."""
    # try / except: thử chạy phần trong "try"; nếu gặp lỗi thì chạy phần "except" thay vì dừng test.
    try:
        # Cuộn trang cho phần tử hiện ra trong màn hình (chờ tối đa 5 giây).
        locator.scroll_into_view_if_needed(timeout=5000)
        # Lấy vị trí và kích thước của phần tử: x, y (góc trên bên trái), width (rộng), height (cao).
        box = locator.bounding_box(timeout=5000)
    except Exception:
        return  # không tìm thấy phần tử: để lệnh click/fill thật báo lỗi như bình thường
    # bounding_box có thể trả về None (phần tử không hiển thị) → khi đó bỏ qua, không trượt.
    if box:
        # Di chuột tới điểm GIỮA phần tử: x + rộng/2, y + cao/2.
        # steps=30 = chia đường đi thành 30 bước nhỏ → con trỏ trượt mượt thay vì nhảy thẳng tới.
        locator.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=30)


def patch_locator() -> None:
    """Mọi lệnh click / fill / check đều trượt con trỏ tới trước khi thao tác."""
    # Cách làm: thay các lệnh click, fill... của Playwright bằng phiên bản mới
    # "trượt con trỏ tới phần tử trước, rồi mới gọi lệnh gốc".
    # Code trong file test không cần đổi gì, vẫn viết .click(), .fill() như bình thường.

    # Nếu đã thay rồi (đánh dấu bằng _demo_patched) thì thôi, tránh thay chồng nhiều lần
    # vì fixture trong conftest.py gọi hàm này trước MỖI test.
    if getattr(Locator, "_demo_patched", False):
        return

    # Lặp qua từng tên lệnh cần thay.
    for name in ("click", "fill", "check", "uncheck", "select_option", "hover"):
        # Giữ lại lệnh gốc của Playwright, ví dụ Locator.click ban đầu.
        original = getattr(Locator, name)

        # Lệnh mới: trượt con trỏ tới phần tử (_glide_to), rồi gọi lệnh gốc với đúng các tham số cũ.
        #   self              = phần tử đang được thao tác.
        #   *args, **kwargs   = mọi tham số người gọi truyền vào (ví dụ chữ cần fill), chuyển nguyên cho lệnh gốc.
        #   __original=original : "ghim" lệnh gốc của VÒNG LẶP NÀY vào hàm. Nếu không ghim,
        #                         mọi lệnh mới đều dùng lệnh gốc của vòng lặp cuối cùng (hover).
        def wrapper(self, *args, __original=original, **kwargs):
            _glide_to(self)
            return __original(self, *args, **kwargs)

        # Gắn lệnh mới vào Locator, thay cho lệnh gốc cùng tên.
        setattr(Locator, name, wrapper)

    # Đánh dấu đã thay xong.
    Locator._demo_patched = True
