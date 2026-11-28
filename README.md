# Pets (Cánh Cụt · Heo · Cú · Bạch Tuộc)

Bốn pet pixel sống trên màn hình Windows: đi trên cửa sổ, bay, ngụp lặn, chơi với nhau và giúp bạn vài việc
(macro mở app, nhắc việc, thông báo trình duyệt, dọn Downloads, sổ chi tiêu).

## Cài đặt và chạy
Hướng dẫn cài đặt đầy đủ (bộ cài, bản portable, chạy từ mã nguồn, khắc phục sự cố) nằm ở **[INSTALL.md](INSTALL.md)**. Tóm tắt:
- **Cài như một chương trình:** chạy `dist\PenguinPetSetup.exe` (tạo bằng `build_installer.bat`). Bộ cài chép chương trình vào
  `%LOCALAPPDATA%\Programs\PenguinPet`, tạo lối tắt **Pets** trên Desktop (phím Ctrl+Alt+B) và Start Menu, đăng ký gỡ cài đặt
  (Settings → Apps). Cài lại/nâng cấp thì dữ liệu của bạn được giữ nguyên. Tuỳ chọn: `--silent`, `--target DIR`, `--no-launch`.
- **Từ mã nguồn:** bấm đúp `start_pet.bat` (dùng `.venv`).
- **Mở menu mà không cần chuột phải:** bấm vào biểu tượng ở khay hệ thống, hoặc Ctrl+Alt+M, hoặc mở lại chương trình
  (lối tắt Desktop) → hiện **Bảng điều khiển** (sổ chi tiêu, nhắc việc, macro, các trò chơi chung, bật/tắt các bạn, Cài đặt).
- **Phím tắt:** Ctrl+Alt+P ẩn/hiện, Ctrl+Alt+O gõ lệnh, Ctrl+Alt+M Bảng điều khiển (đổi được trong *Cài đặt → Phím tắt*).
- **Phiên tập trung:** trong Bảng điều khiển → Tổng quan, chọn số phút làm việc, số phút nghỉ và macro muốn mở nếu cần. Pet giảm tiếng động, các cảnh tự chơi và phản ứng ứng dụng trong giờ làm. Hẹn giờ và nhắc việc đã đặt vẫn hoạt động. Phiên kết thúc sau một lượt làm việc và nghỉ.
- **Tìm và gõ lệnh:** Bảng điều khiển và Ctrl+Alt+O tìm ứng dụng, macro, lệnh, mục Đọc sau, web và Windows. Gõ tiếng Việt có dấu hoặc không dấu, dùng ↑/↓ để chọn một kết quả, rồi Enter để mở. Enter khi chưa chọn kết quả gửi nguyên câu cho pet. Lịch sử lưu 20 lệnh gần nhất của phiên hiện tại. Lệnh thu chi hiện bản xem trước để xác nhận trước khi ghi sổ.
- **Đọc sau:** Khi đang xem trang, mở Ctrl+Alt+O và chọn **Lưu trang**. Kiểm tra địa chỉ mà trình duyệt cung cấp hoặc dán URL, rồi đặt giờ nhắc và mốc video YouTube nếu cần. Mở lại trang trong mục **Đọc sau**. Danh sách và giờ nhắc lưu tại `data/reading_list.json`.
- **Gọi cả nhóm:** Chọn **Gọi các bạn lại đây** trong Bảng điều khiển hoặc gõ `gọi cả nhóm lại đây`. Mỗi pet tự tìm đường đến điểm gặp trên sàn gần con trỏ.
- **Chỉ đóng gói (không cài):** `build_exe.bat` → `dist\PenguinPet\PenguinPet.exe`; kiểm tra bằng `PenguinPet.exe --selftest`.

- **Tương tác với chủ.** Bật mục này trong Bảng điều khiển. Giữ chuột trái trên pet khoảng 2 giây để hiện dấu xanh, rồi rê ngang để dẫn pet. Khi pet được chọn, có thể lăn chuột ở bất kỳ đâu để đổi tầng. Cú tự bay lên và gắp các bạn lên tầng trên. Nếu phía trên trống, Cú bay lên một đoạn rồi hạ xuống, hoặc hạ sớm khi lăn xuống. Khi đi xuống bề mặt thấp hơn, Heo lăn, Cánh Cụt trượt và Bạch Tuộc nhờ Cú, Heo hoặc Cánh Cụt đưa xuống. Giữ chuột phải và kéo để nhấc pet. Bấm phải nhanh mở menu. Bấm nhẹ chuột trái vào pet đang chọn hoặc chọn **Dừng dẫn đường** để kết thúc. Chế độ tắt khi khởi động.
- **Thói quen và giấc mơ.** Cánh Cụt ghi nhớ những lần bạn vuốt hoặc bấm sau khi nó trượt, còn Heo ghi nhớ những lần bạn mở trò bóng. Khi ngủ, pet có thể hiện một giấc mơ pixel kèm món đồ bạn từng thả cho nó chơi.
- **Tập tính riêng (giữ nguyên tính cách).** Cú lười: hay ngồi gà gật (đầu gục dần rồi giật mình ngẩng lên), mắt lim dim; không bao giờ chạy, thà ngồi hay ngủ. Bạch Tuộc tham lam: thỉnh thoảng ngồi đếm lại kho xu (đếm đúng số xu đang có), mắt thành đồng xu vàng xoay khi nhặt xu, và khi ngủ thì da đổi sắc chậm như đang mơ. Các hành vi này là biến thể động tác của trạng thái sẵn có (`_quirk` trong `pet.py`) nên các cảnh chung, thời tiết và đồ ăn vẫn coi pet là đang rảnh.
- **Cất cánh, hạ cánh, dang cánh (Cú).** Khi rời bề mặt, Cú xoè cánh dần (đứng yên → hạ chếch → xoè ngang → xoè hết cỡ) rồi mới vỗ cánh bay; khi đáp thì cánh thu dần và khép lại. Menu của Cú có **Dang cánh**. Cánh xoè dùng đúng 7 giai đoạn trong ảnh tham khảo (khép nhẹ, hạ chếch, xoè chéo, xoè ngang, xoè rộng, giơ chéo, giơ cao); cất cánh và hạ cánh đi qua đủ các giai đoạn, bay thì vỗ qua lại giữa chúng. Cất cánh, hạ cánh và dang cánh có hiệu ứng riêng (mây bụi, lông vũ rụng, sao vàng, lá); khi đang bay dùng hiệu ứng sao vàng, lá, mây, vạch gió.
- **Thời tiết desktop.** Trong Bảng điều khiển, bật **Mưa**, **Tuyết**, **Gió** hoặc **Nắng** để xem cảnh mô phỏng và phản ứng của từng pet. Vũng nước, cá nhảy, tuyết và người tuyết xuất hiện trên sàn hoặc mép cửa sổ. Kéo cửa sổ để đổi chỗ trú hoặc giải phóng lá mắc lại. Khi bật tương tác với biểu tượng desktop, shortcut có thể đọng nước, bám tuyết hoặc giữ lại một chiếc lá để pet ghé qua phủi. Chọn **Nặn người tuyết** khi tuyết đã đọng và **Tắt thời tiết** để dọn cảnh ngay.

## Dữ liệu
Mọi dữ liệu nằm trong thư mục `data\` (cài đặt và trạng thái từng pet, sổ chi tiêu `expenses.json`, nhắc việc
`reminders.json`). Đặt biến môi trường `PENGUINPET_DATA` để dùng thư mục khác.

## Kiểm tra tự động
```
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
- `tests\test_logic.py`: nhận lệnh, sổ chi tiêu, nhắc việc, nhận diện app (nhanh, không mở cửa sổ).
- `tests\test_smoke.py`: dựng cả bốn pet ở chế độ test (dữ liệu tạm, không phím tắt) và chạy vài hành động.
- `tests\test_rig.py`: bộ khung có lớp của Cú và Bạch Tuộc (chồng lớp ra đúng ảnh mẫu, mọi động tác không chạm mép khung ở cả bốn mức béo, cử chỉ từng chi, neo miệng).

## Lớp ảnh của Cú và Bạch Tuộc
Hai pet này dựng từ ảnh mẫu `assets\*-idle-reference.png`, tách thành các lớp riêng nằm ở `assets\rig\<loài>\` (mỗi lớp là một PNG cùng cỡ một ô ảnh mẫu, chồng lên nhau là ra đúng ảnh gốc):
- **Cú** (dựng từ 10 ảnh tham khảo trong `tools\owl_refs\` bằng `python tools\owl_art.py`): `body_*` (thân + đầu, 4 biến thể mắt: mở, nhắm, nhìn trái, nhìn phải; thân chính cùng khuôn với heo và cánh cụt), `wing_l/r` (cánh khép), `foot_l/r` (chân), `stage_<tên>_{l,r}` (cánh ở các giai đoạn xoè, dán nguyên mảnh lên khung, chọn theo `rig_poses.OWL_STAGES`). Thân phía sau cánh được vá sẵn nên cánh nhấc lên không lộ lỗ. Lông cam hơn nâu (`TINT` trong `owl_art.py`).
- **Bạch Tuộc** (dựng từ ảnh tham khảo `octopus-idle-reference.png`, tạo bằng `make_octopus_reference.py`): `body_*` (thân tròn gồm mái vòm, mặt, vành đáy), `arm_l/r` (HAI xúc tu trên, hai múi bên hông), `tentacle_l/r` (BỐN xúc tu dưới gom thành HAI cụm, mỗi bên một cụm hai múi; phần bị tay che được vẽ đủ), `blush` (má hồng, đè lên cả tay). Tầng từ sau ra trước: xúc tu dưới, thân, xúc tu trên, má hồng. Mỗi chi có 7 khớp (`rig_poses.joint_bends`) nên uốn lượn; khi lặn nửa người hai tay giơ khỏi mặt nước (`SURF_ARMS`). Cú chỉ có mỏ (không miệng, không lông mày), mắt to tròn viền hổ phách.
- **Ngủ và nghỉ:** Cú và Bạch Tuộc dùng chung bảng khung ngủ với Heo và Cánh Cụt (tư thế ngồi gọn, đầu cúi, thở nhẹ), mắt nhắm là vạch ngắn cong, có má hồng nhỏ. Mắt nhắm khi nháy và mắt cười cũng vẽ bằng cung sạch. Mọi khung đều qua bước quét pixel lỗi (`clean_pixels` trong `pet_rig.py`).
- `rig_build.py` tách lớp từ ảnh mẫu (`python rig_build.py` dựng lại; vùng cắt khai báo trong `SPECS`). `pet_rig.py` ghép lớp thành khung hình: mỗi chi xoay quanh khớp, giãn theo trục rồi uốn theo ba đoạn cung. `rig_poses.py` là bảng cử chỉ riêng từng loài: cánh Cú khép hoặc ở một giai đoạn xoè (`owl_stage`), lau mỏ, chân giữ nguyên khi bay và duỗi ra khi gắp bạn (`fly_carry`); tay và xúc tu Bạch Tuộc uốn lượn, cuộn, vắt ngang ngực khi giữ shortcut, nhấc và cuộn khi bước.
- Muốn chỉnh hình một lớp: mở PNG trong `assets\rig\` bằng trình vẽ, giữ nguyên kích thước rồi lưu (đừng chạy lại `rig_build.py` sau đó vì sẽ ghi đè).

## Cấu trúc mã
| File | Việc |
|---|---|
| `pet.py` | lớp `Pet` (vòng lặp, vật lý, AI, vẽ) và `main()` |
| `pet_fly.py` · `pet_water.py` | bay (cú) · ngụp lặn, lướt nước (bạch tuộc) |
| `pet_food.py` · `pet_games.py` · `pet_climb.py` | ăn uống/béo · trò chơi · leo trèo |
| `pet_apps.py` · `pet_assist.py` · `pet_ledger.py` | tương tác app · trợ thủ · sổ chi tiêu |
| `pet_mood.py` · `pet_menu.py` | nóng nảy/tham lam · menu |
| `friends.py` | các bạn chơi với nhau (các "cảnh"), phân vai trợ thủ, phản ứng khi mở app |
| `config.py` · `messages.py` · `registry.py` · `widgets.py` · `common.py` | dữ liệu dùng chung |
| `pixel*.py` | vẽ pixel các bạn · `appreact.py` | nhận diện app và lời thoại |
| `rig_build.py` · `pet_rig.py` · `rig_poses.py` | tách lớp, ghép lớp và cử chỉ từng chi của Cú và Bạch Tuộc |
| `tools\owl_art.py` | dựng ảnh mẫu, lớp và các giai đoạn cánh của Cú từ ảnh tham khảo |
| `assistant.py` · `ledger.py` · `ledger_ui.py` · `settings_ui.py` | logic và cửa sổ phụ |
| `commands.py` · `appfinder.py` · `winutil.py` | hiểu lệnh · tìm app · tiện ích Windows |
| `desktop_weather.py` | mô phỏng thời tiết, hiệu ứng bám bề mặt và phản ứng của pet |
