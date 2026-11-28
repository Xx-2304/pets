# Hướng dẫn cài đặt Pets

Pets chạy trên **Windows 10/11 (64-bit)**. Có ba cách cài, chọn một.

## Cách 1 — Bộ cài `PenguinPetSetup.exe` (dễ nhất, không cần Python)

1. Mở trang **Releases** của repo, tải `PenguinPetSetup.exe`.
2. Bấm đúp để chạy. Nếu Windows SmartScreen cảnh báo, chọn **More info → Run anyway** (bộ cài chưa ký số).
3. Bộ cài chép chương trình vào `%LOCALAPPDATA%\Programs\PenguinPet`, tạo lối tắt **Pets** trên Desktop và Start Menu,
   đăng ký gỡ cài đặt tại **Settings → Apps** rồi mở pet.
4. Cài lại hoặc nâng cấp lên bản mới: chạy bộ cài mới, dữ liệu của bạn được giữ nguyên.

Tuỳ chọn dòng lệnh: `PenguinPetSetup.exe --silent --target "D:\Pets" --no-launch`

Gỡ cài đặt: **Settings → Apps → Pets → Uninstall** (dữ liệu trong `data\` nằm cạnh chương trình; xoá thư mục cài nếu muốn xoá hẳn).

## Cách 2 — Bản portable (không cài vào hệ thống)

1. Tải `PenguinPet-portable.zip` ở trang **Releases**, giải nén vào thư mục bất kỳ.
2. Chạy `PenguinPet.exe`. Mọi dữ liệu nằm trong `data\` ngay cạnh tệp này; xoá thư mục là gỡ sạch.
3. Kiểm tra nhanh: `PenguinPet.exe --selftest` (kết quả ghi vào `data\selftest.txt`).

## Cách 3 — Chạy từ mã nguồn

Cần Python 3.11 trở lên (64-bit).

```bat
git clone https://github.com/Xx-2304/pets.git
cd pets
py -3 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
start_pet.bat
```

Chạy kiểm thử (mất vài phút): `.venv\Scripts\python.exe -B -m unittest discover -s tests`

### Tự đóng gói

```bat
.venv\Scripts\pip install pyinstaller
build_exe.bat          rem  -> dist\PenguinPet\PenguinPet.exe (portable)
build_installer.bat    rem  -> dist\PenguinPetSetup.exe (bộ cài một tệp, nhúng chương trình + dữ liệu hiện tại)
```

`build_installer.bat` nhúng cả thư mục `data\` hiện có vào bộ cài. Muốn bộ cài sạch cho người khác, xoá hoặc đổi tên `data\` trước khi chạy.

## Sử dụng nhanh

- Mở lần đầu: bốn pet (Cánh Cụt, Heo, Cú, Bạch Tuộc) xuất hiện trên màn hình. Bấm biểu tượng ở khay hệ thống, hoặc **Ctrl+Alt+M**, để mở **Bảng điều khiển**.
- **Ctrl+Alt+P** ẩn/hiện pet, **Ctrl+Alt+O** gõ lệnh, **Ctrl+Alt+M** Bảng điều khiển (đổi được trong *Cài đặt → Phím tắt*).
- Bấm chuột phải nhanh vào pet để mở menu (làm trò, nói chuyện, cho ăn, chơi với app). Cú có thêm *Ngủ gật*, *Dang cánh*; Bạch Tuộc có *Ngụp lặn*, *Phun mực*, *Đếm xu*.
- Chi tiết các tính năng: xem [README.md](README.md).

## Khắc phục sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Pet không hiện | Bấm **Ctrl+Alt+P**; hoặc mở lại lối tắt **Pets** để hiện Bảng điều khiển. |
| Phím tắt không ăn | Đổi tổ hợp khác trong *Cài đặt → Phím tắt* (có thể trùng ứng dụng khác). |
| SmartScreen chặn | **More info → Run anyway**, hoặc chạy từ mã nguồn (Cách 3). |
| Antivirus báo nhầm `.exe` | Bản dựng bằng PyInstaller hay bị báo nhầm; thêm vào danh sách cho phép hoặc tự đóng gói từ mã nguồn. |
| Muốn dùng thư mục dữ liệu khác | Đặt biến môi trường `PENGUINPET_DATA` trỏ tới thư mục đó. |
