# Checkpoint Codex — 2026-11-25

## Mục tiêu và yêu cầu

Cập nhật PenguinPet trên Windows với cảnh thời tiết giả lập **Mưa, Tuyết, Gió và Nắng**. Yêu cầu ban đầu của người dùng là triển khai các ý tưởng thời tiết, thêm phản ứng riêng của pet và hiệu ứng trên các vật thể desktop, gồm vũng nước, tuyết đọng, cá trồi lên và người tuyết. Yêu cầu bổ sung là coi **shortcut desktop** là vật thể để thời tiết và pet tương tác. Người dùng yêu cầu tạm dừng phát triển và lưu checkpoint, giữ nguyên toàn bộ mã đang làm.

## Đã lưu trong mã nguồn

- Thêm bốn cảnh thời tiết khoảng 30 giây, nút nặn người tuyết và nút tắt cảnh trong **Bảng điều khiển → Tổng quan → Thời tiết desktop**.
- Hạt mưa hoặc tuyết va với bề mặt phía trên trước. Vũng nước, tuyết và người tuyết bám tọa độ tương đối của sàn, mép cửa sổ hoặc shortcut phù hợp. Vũng nước có cá nhảy, tuyết có dấu lăn hoặc trượt, nắng làm tuyết và người tuyết tan thành nước. Mưa có khoảng chờ trước khi tự chuyển sang nắng.
- Cảnh có phản ứng theo từng pet như Heo tìm chỗ trú hoặc lăn để nặn tuyết, Cánh Cụt trượt, Cú che bạn hoặc đuổi lá và Bạch Tuộc lướt nước. Pet có thể ghé shortcut bám nước/tuyết để phủi. Lá có thể mắc trên mép cửa sổ hoặc shortcut rồi bung ra khi điểm bám dịch chuyển.
- Thêm kiểm thử hồi quy cho va chạm với cửa sổ, mốc cá nhảy, hiệu ứng theo vị trí shortcut và pet phủi, người tuyết tan và cửa sổ hiệu ứng không nhận thao tác chuột.

## File của đợt thay đổi thời tiết

| File | Thao tác | Mục đích |
|---|---|---|
| `desktop_weather.py` | Tạo | Bộ mô phỏng, cửa sổ vẽ, bề mặt, shortcut, đạo cụ và phản ứng thời tiết. |
| `pet.py` | Sửa | Tạo bộ thời tiết trên pet chính và dọn cảnh khi thoát ứng dụng. |
| `panel_ui.py` | Sửa | Thêm các nút, trạng thái và thao tác nặn/tắt trong Tổng quan. |
| `tests/test_smoke.py` | Sửa | Thêm ba kiểm thử thời tiết. |
| `README.md` | Sửa | Thêm cách dùng thời tiết và mô tả module. |
| `CODEX_PROGRESS.md` | Tạo | Lưu yêu cầu, trạng thái và hướng tiếp tục. |

Đợt này không xóa file. Các thay đổi cũ của PenguinPet vẫn nằm nguyên trong thư mục.

## Quyết định kỹ thuật

- Thời tiết là cảnh mô phỏng bật thủ công, chạy cục bộ bằng PyQt5. Lớp phủ không lấy tiêu điểm và cho thao tác chuột đi qua.
- Dùng chung bề mặt và danh sách biểu tượng Windows hiện có. Hiệu ứng shortcut là lớp vẽ tại vị trí biểu tượng, không đổi shortcut thật. Tôn trọng thiết lập tương tác với biểu tượng desktop.
- Ưu tiên điều khiển của người dùng và cảnh đang diễn. Giờ tập trung giảm lượng hạt và tạm ngưng phản ứng tự phát của pet.
- Giữ lại hiệu ứng đọng sau khi chuyển cảnh để có thể tan dần. Nút tắt dọn cảnh ngay.

## Dở dang và kiểm thử

Đã khởi chạy bộ `unittest` đầy đủ, build PyInstaller vào thư mục tạm và dựng ảnh kiểm tra thời tiết. Tại thời điểm ghi checkpoint ban đầu, chưa thu kết quả cuối của các tiến trình này. Chưa cài bản thời tiết và chưa đồng bộ `dist` hay bộ cài với bản thời tiết. Bản cài gần nhất đã xác nhận trước đợt này là bản sửa Bạch Tuộc lặn nửa người và Heo lăn theo chuột, vượt 66 bài kiểm thử.

Chưa có lỗi thời tiết đã xác nhận tại thời điểm ghi checkpoint ban đầu. Cần kiểm tra kết quả thực tế trước khi kết luận. Hai điểm cần thử là Cánh Cụt có trượt tới vũng khi vũng ở xa hay không và pet có tiếp tục chơi với vũng trong khoảng mưa đã tạnh trước khi nắng lên hay không. Chưa sửa tiếp các điểm này sau yêu cầu tạm dừng.

## Việc còn lại theo ưu tiên

1. Thu kết quả của bộ kiểm thử/build đã chạy hoặc chạy lại `\.venv\Scripts\python.exe -B -X faulthandler -m unittest discover -s tests -v` từ `E:\PenguinPet` nếu phiên đã đóng. Xem ảnh kiểm tra và xác minh cảnh bật/tắt, mưa trên mép cửa sổ, tuyết/người tuyết, lá vướng và hiệu ứng bám shortcut.
2. Chỉ sửa lỗi được xác nhận và hoàn tất các tương tác đã yêu cầu. Kiểm tra tránh giành quyền điều khiển của người dùng và tôn trọng phiên tập trung.
3. Build lại nếu mã thay đổi. Chạy `PenguinPet.exe --selftest` với thư mục dữ liệu tạm, xác minh bộ cài đóng gói đúng bản. Sau khi người dùng cho tiếp tục, cập nhật bản đã cài, bản portable và bộ cài trên ổ E, giữ nguyên dữ liệu hiện có.

**Bước đầu tiên khi khôi phục:** đọc checkpoint này, xem `desktop_weather.py` và kiểm tra log/kết quả các tiến trình đã ghi bên dưới. Chưa tiếp tục phát triển cho đến khi người dùng yêu cầu.

## Kết quả ghi nhận khi tạm dừng

- **Git:** không thấy `.git` ở `E:\PenguinPet` hoặc `E:\`. Lệnh `git` không có trong `PATH` và không tìm thấy ở hai vị trí cài đặt Git mặc định. Không có `git status` hoặc `git diff` để lưu từ môi trường này.
- **Kiểm thử:** `unittest` (tiến trình `89980`) đã hoàn tất với mã thoát `0`, **69/69 bài đạt** trong 97,580 giây. Ba bài mới đều đạt. Các tình huống tương tác trực tiếp trên desktop nêu ở phần dở dang vẫn cần thử.
- **Build PyInstaller:** tiến trình `78130` đang chạy. Thư mục staging là `%TEMP%\PenguinPet-weather-20261125-000628`. Nếu hoàn tất, chương trình sẽ nằm ở `dist\PenguinPet\PenguinPet.exe` bên trong staging. Đây chưa phải bản đang cài trên máy.
- **Ảnh kiểm tra:** đã xuất thành công `%TEMP%\PenguinPet-weather-preview-20261125-000629\weather.png`. Đây là cảnh tổng hợp để kiểm tra hình vẽ, chưa thay thế việc thử trực tiếp trên desktop Windows.
- Hai tiến trình nền nêu trên đã được khởi chạy trước yêu cầu tạm dừng. Không khởi chạy build, kiểm thử, phát triển tính năng hay cài đặt mới sau yêu cầu đó.

## Cập nhật checkpoint khi tiếp tục — 2026-11-25

Người dùng yêu cầu tạm dừng ngay do hạn mức Codex sắp hết. Không phát triển tính năng mới, không cài đặt hoặc đồng bộ bản mới sau yêu cầu này.

### Đối chiếu trạng thái thực tế

- Đã đọc lại file checkpoint và xác nhận `desktop_weather.py`, `pet.py`, `panel_ui.py`, `tests/test_smoke.py`, `README.md` còn hiện diện. Thay đổi thời tiết được mô tả ở trên vẫn nằm trong mã nguồn.
- Build PyInstaller đã hoàn tất kể từ lần checkpoint trước. Có executable tại `C:\Users\ACER\AppData\Local\Temp\PenguinPet-weather-20261125-000628\dist\PenguinPet\PenguinPet.exe`. Chưa chạy selftest trên executable này và chưa xác minh bộ cài.
- Đã mở ảnh preview `C:\Users\ACER\AppData\Local\Temp\PenguinPet-weather-preview-20261125-000629\weather.png`. Ảnh dựng được, cho thấy hạt mưa, biểu tượng shortcut, vũng nước, tuyết và người tuyết. Chưa thử tương tác thời tiết trên desktop Windows thật.
- Kết quả kiểm thử gần nhất vẫn là **69/69 đạt**, tiến trình unittest đã kết thúc mã `0` theo ghi nhận trước đó. Không chạy lại vì chưa có dấu hiệu mã nguồn thay đổi sau checkpoint.
- Chưa có lỗi runtime thời tiết được xác nhận. Các điểm cần xác minh chức năng còn lại gồm Cánh Cụt có trượt tới vũng nước xa không và pet có tiếp tục chơi ở vũng nước sau khi mưa tạnh, trước khi nắng bắt đầu không. Cần thử thêm bề mặt cửa sổ, tuyết, lá mắc và shortcut trên desktop.
- Không tìm thấy Git repository ở `E:\PenguinPet` hoặc `E:\` theo lần kiểm tra đã lưu. Không có `git status` hay `git diff`.

### Công việc còn lại theo thứ tự

1. Chạy `--selftest` trên executable staging với thư mục dữ liệu tạm; kiểm tra mã thoát và log.
2. Xác minh tương tác thời tiết trên Windows thật nếu môi trường cho phép, nhất là hai trường hợp còn nghi vấn ở trên và shortcut/cửa sổ.
3. Chỉ sửa nếu xác nhận được lỗi; chạy lại kiểm thử liên quan và toàn bộ unittest khi có sửa mã.
4. Build lại nếu mã thay đổi, kiểm tra bộ cài đóng gói đúng build.
5. Cập nhật bản cài, bản portable và bộ cài trên ổ E có sao lưu an toàn, giữ nguyên dữ liệu hiện có.

**Bước tiếp theo khi khôi phục:** kiểm tra `PenguinPet.exe --selftest` trong staging build hiện có tại đường dẫn ở trên. Không build lại hoặc chạy lại 69 bài kiểm thử khi không cần thiết. Sau selftest mới tiếp tục xác minh tương tác và quy trình cài đặt.
### Tiến độ tiếp tục — selftest executable staging

- Đã chạy executable staging bằng `--selftest` với `PENGUINPET_DATA=C:\Users\ACER\AppData\Local\Temp\PenguinPet-selftest-weather-20261125` và nền Qt offscreen. Kết quả mã thoát **0**; thư viện cơ bản OK, đọc Windows notifications OK, dựng đủ 4 pet và chạy 4 giây OK (`frozen=True`). `stderr.log` rỗng. Dữ liệu test nằm riêng trong thư mục tạm.
- Không chạy lại bộ unittest đã đạt. Chưa thay đổi mã nguồn trong bước này.
### Tiến độ tiếp tục — sửa lỗi tương tác mưa

- Sửa `desktop_weather.py`: Cánh Cụt nay nhận đích `goto` khi trượt đến vũng trên cùng bề mặt, thời lượng trượt tăng theo khoảng cách. Trong khoảng 10 giây sau khi mưa tạnh, trước lúc nắng lên, pet vẫn phản ứng với vũng còn lại. Bạch Tuộc lướt nước, Cánh Cụt trượt có đích, Heo lăn tới, Cú vẫy cánh/hiệu ứng nước.
- Sửa `tests/test_smoke.py`: thêm hai test hồi quy cho vũng xa và tương tác trong thời gian chờ nắng.
- Hai test mục tiêu đạt (**2/2**). Một lệnh lọc `-k` ban đầu không khớp chuỗi nên chạy 0 test; đã chạy lại bằng chuỗi con `rain` và xác nhận 2 test chạy, mã thoát 0.
- Đang chạy toàn bộ unittest lại do mã nguồn vừa thay đổi. Sau đó cần build staging mới, selftest, kiểm tra đóng gói và cập nhật bản cài/portable theo thứ tự.
### Tiến độ tiếp tục — toàn bộ kiểm thử

- Toàn bộ unittest sau khi sửa đã đạt **71/71** trong 101.988 giây, mã thoát `0`, gồm hai test hồi quy mới. Selftest executable staging cũ cũng đạt như ghi phía trên, nhưng executable cũ chưa có hai sửa lỗi mới.
- Không có lỗi kiểm thử đang mở. Tương tác GUI desktop thật vẫn cần xác nhận sau cài đặt.
- Bước tiếp theo: build executable mới từ mã hiện tại vào staging riêng, chạy selftest, xác minh gói cài, rồi cập nhật bản cài và portable. Không dùng executable staging cũ làm bản phát hành.
### Tiến độ tiếp tục — build mới

- Build PyInstaller từ mã đã đạt 71/71 hoàn tất thành công. Executable mới: `C:\Users\ACER\AppData\Local\Temp\PenguinPet-weather-resume-20261125\dist\PenguinPet\PenguinPet.exe`.
- Log build có cảnh báo `Hidden import "sip" not found!`, giống cảnh báo phụ thuộc thường gặp khi PyInstaller dò module; cần xác nhận bằng selftest mới. Build vẫn báo hoàn tất thành công.
- Bước tiếp theo: chạy selftest trên đúng executable mới, rồi xác minh installer payload trước khi cài.
### Tiến độ tiếp tục — xác minh build

- Executable staging mới đã vượt `--selftest`: mã thoát **0**, thư viện và Windows notifications OK, dựng/ chạy 4 pet OK (`frozen=True`); stderr rỗng.
- SHA-256 executable mới: `B8935757F9FBEF0CCD95C964D433FED32CF031DE7FFF9571769701CAC810CED7`.
- Xác định bản cài hiện hành ở `%LOCALAPPDATA%\Programs\PenguinPet` và bản portable ở `E:\PenguinPet\dist\PenguinPet`. Cả hai có executable cũ. Bộ cài nâng cấp tự sao chép và khôi phục thư mục `data`.
- Tạo gói cập nhật sẽ không nhúng dữ liệu `data` hiện có. Bộ cài sẽ giữ dữ liệu đã có ở đích theo logic nâng cấp sẵn có. Tiếp theo tạo setup trong staging, thử cài vào thư mục tạm rồi mới cập nhật bản thật.
### Tiến độ tiếp tục — thử bộ cài

- Tạo setup một file trong staging, gói không chứa thư mục dữ liệu người dùng. Cài thử bằng `--silent --no-shortcuts --no-launch` vào thư mục Temp mới đạt mã thoát **0**. Executable bung ra có SHA-256 giống build đã selftest (`B8935757…CED7`).
- Spec PyInstaller được tạo trong thư mục dự án với đường dẫn payload Temp trong lúc build; đã lưu bản spec sinh tự động trong staging và chỉnh `PenguinPetSetup.spec` để trỏ lại payload ổ E dùng lâu dài, tránh giữ tham chiếu Temp.
- Bước tiếp theo: sao lưu bản cài, portable, setup và payload cũ; cập nhật phiên bản mới và xác minh hash/selftest cùng dữ liệu được giữ nguyên.
### Tiến độ tiếp tục — cập nhật bản cài và portable

- Đã sao lưu bản cài cũ, toàn bộ thư mục `_internal`, thư mục `data` cài đặt, portable cũ, setup cũ và payload ZIP cũ tại `E:\PenguinPet\dist\previous-release-20261125-weather`.
- Cài bản mới bằng setup đã smoke-test. Hash executable cài đặt khớp staging: `B8935757F9FBEF0CCD95C964D433FED32CF031DE7FFF9571769701CAC810CED7`.
- So khớp hash cả **9 tệp dữ liệu hiện có** sau nâng cấp, đều còn nguyên.
- Cập nhật portable. Hash portable cũng khớp build mới. Cập nhật `dist\PenguinPetSetup.exe` và `installer_payload\PenguinPet.zip`.
- Bước xác minh cuối: chạy selftest trên cả executable đã cài và portable, kiểm tra payload không chứa dữ liệu riêng, sau đó ghi kết quả cuối vào checkpoint.
### Tiến độ tiếp tục — selftest bản đã cập nhật

- Bản cài thực tế và bản portable đều vượt `--selftest`: mã thoát `0`, nạp thư viện và Windows notifications, dựng/chạy đủ bốn pet; stderr rỗng. Dữ liệu test tách biệt trong Temp.
- Lệnh kiểm tra nội dung ZIP chưa chạy ở lần đầu do PowerShell chưa nạp `System.IO.Compression.FileSystem`; đây là lỗi của lệnh kiểm tra, không phải bộ cài. Sẽ nạp assembly và kiểm tra lại. Smoke test trước đó xác nhận setup cài vào thư mục mới không tạo thư mục data từ payload.
## Kết quả hoàn tất đợt tiếp tục — 2026-11-25

### Thay đổi mã trong đợt tiếp tục

| File | Thao tác | Mục đích |
|---|---|---|
| `desktop_weather.py` | Sửa | Cánh Cụt trượt có đích tới vũng xa trên cùng bề mặt. Pet tiếp tục tương tác với vũng trong khoảng 10 giây sau mưa và trước khi nắng bắt đầu; dùng hành động theo loài. |
| `tests/test_smoke.py` | Sửa | Thêm test cho vũng xa và phản ứng trong khoảng chờ nắng. |
| `PenguinPetSetup.spec` | PyInstaller tạo lại; đường dẫn payload được chỉnh về ổ E | Bỏ tham chiếu tới ZIP tạm để spec không trỏ vào thư mục Temp. Bản spec sinh ra trước khi chỉnh được lưu trong thư mục staging. |
| `CODEX_PROGRESS.md` | Cập nhật | Nhật ký checkpoint và xác minh phát hành. |

Không có file mã nào bị xóa. Không có Git repository, nên không có `git status`/`git diff`.

### Xác minh và phát hành

- **Unittest:** 71/71 đạt, mã thoát `0`, gồm cả hai test mới.
- **Build:** PyInstaller hoàn tất. Log có cảnh báo dò hidden import `sip` không tìm thấy, nhưng executable đã vượt selftest và chạy đóng gói bình thường.
- **Selftest staging:** đạt, mã thoát `0`, thư viện cơ bản và Windows notifications OK, dựng/chạy 4 pet OK.
- **Smoke test bộ cài:** cài vào thư mục Temp thành công, mã thoát `0`, executable bung ra cùng hash build. Payload không tạo thư mục data mới.
- **Cài thực tế:** đã cập nhật `%LOCALAPPDATA%\Programs\PenguinPet`. Selftest đạt. Hash exe `B8935757F9FBEF0CCD95C964D433FED32CF031DE7FFF9571769701CAC810CED7`.
- **Portable:** đã cập nhật `E:\PenguinPet\dist\PenguinPet`. Selftest đạt, hash exe khớp bản cài và staging.
- **Bộ cài:** đã cập nhật `E:\PenguinPet\dist\PenguinPetSetup.exe` cùng payload `E:\PenguinPet\installer_payload\PenguinPet.zip`. ZIP có 226 mục, có `PenguinPet.exe`, không chứa mục `data`.
- **Dữ liệu người dùng:** hash của cả 9 tệp trong thư mục data cài đặt khớp trước/sau nâng cấp. Portable data không bị đụng tới.
- **Sao lưu:** bản cài cũ, data cũ, portable cũ, setup và ZIP cũ ở `E:\PenguinPet\dist\previous-release-20261125-weather`.
- **Kiểm tra GUI trực tiếp:** chưa thực hiện được. Kỹ năng `computer-use` đã đọc theo yêu cầu, nhưng node_repl dừng lúc khởi tạo với `windows sandbox failed: permission path cannot be represented losslessly`. Không dùng công cụ điều khiển desktop khác. Vì vậy tương tác cửa sổ/shortcut thật vẫn chưa được xác nhận; test code và selftest đều đạt.

### Việc còn lại

1. Khi môi trường Windows Computer Use hoạt động, mở ứng dụng đã cài và thử bật/tắt mưa/tuyết/gió/nắng, tương tác pet với vũng, cửa sổ và shortcut thực tế.
2. Nếu tương tác trực tiếp có lỗi, tái hiện rồi sửa, thêm test hồi quy, chạy lại unittest, build và cập nhật cả hai bản.

**Trạng thái hiện tại:** code thời tiết đã được kiểm thử, build, cài và đồng bộ portable/setup. Chỉ còn xác minh GUI thời tiết thực tế trên desktop. Bản cài không được tự mở sau cập nhật; hiện không có tiến trình PenguinPet chạy.
# Kích thước thân pet

- Cân lại dáng mũm mĩm của bốn pet. `pet_food.py` dùng cùng bề ngang thân chuẩn và `pixeloctopus.py` giữ hai trục của bạch tuộc theo cùng tỷ lệ. Bạch tuộc thay đổi cân đối theo mức cân nặng. Đã xác nhận gói cài có nội dung mới và mở lại Pets.

- `pet_food.py` chuẩn hóa phần thân đứng của bốn pet theo cùng chiều rộng và chiều cao ở mỗi mức kích thước. `panel_ui.py` dùng tỷ lệ thân chung trên trang chủ. Kiểm thử giữ đường chân khi đứng và khi bạch tuộc đi/chạy, toàn bộ 77 kiểm thử đạt. Đã đóng gói, cài và mở lại Pets.

# Ăn shortcut trên desktop

- Sửa cú đứng lại khi shortcut vỡ. `pet_apps.py` bỏ nhánh tự bay đến mép cửa sổ và cho cú rơi xuyên vị trí shortcut vừa vỡ; cú tiếp tục nhai khi chạm mặt đỡ. Kiểm thử riêng đạt và gói đã được cài.

- `pet_apps.py` cho pet tự chọn biểu tượng có thể tiếp cận khi đói hoặc chán, kể cả khi chưa có món ưa thích. Pet ưu tiên biểu tượng đã đánh dấu, bỏ qua biểu tượng đang hồi phục hoặc đang được pet khác nhắm tới và nghỉ 70–115 giây giữa các lượt tự tìm. Bốn kiểm thử shortcut đạt. Bản Windows đã được cài và mở lại.

- Sửa chiều đọc ảnh Explorer trong `widgets.py` để mảnh vỡ dùng đúng vùng ảnh nguồn và giữ RGB cả tại mép cắt. Tách hai mảng chéo cho heo và ba mảng có nêm giữa cho cú, cánh cụt, bạch tuộc. Kiểm thử ghép lại mảnh khớp ảnh nguồn mẫu, đối chiếu màu và vị trí các pixel giữ lại trên bốn shortcut Windows thật, ba kiểm thử shortcut đạt. Đã đóng gói, cài và mở lại Pets.

- Lệnh **Ăn shortcut** trong menu chuột phải bắt đầu tìm đường ngay khi chọn và chuyển thẳng sang động tác cắn khi đến nơi. Hành vi ăn tự động vẫn có nhịp quan sát. Ba kiểm thử shortcut đạt, bản Windows đã được cài và mở lại.

- Thêm chi tiết ăn cho từng pet trong `pet.py`, `pixelowl.py` và `pixeloctopus.py`. Heo phồng má và xoa bụng, cú lau mỏ bằng lá, cánh cụt có vụn dính mỏ, bạch tuộc đưa mảnh shortcut bằng xúc tu. `pet_apps.py` và `pet.py` nối lại động tác nhai sau khi tiếp đất mà chỉ tính khẩu phần một lần. Bộ kiểm thử đạt 75/75 sau thay đổi này.
- Trau chuốt lớp vẽ trong `widgets.py`. Lấy hình từ lớp desktop của Explorer, giới hạn vết nứt theo viền biểu tượng và lấy màu vụn từ hình shortcut. Đã thử trên Windows với lớp phủ đặt trước biểu tượng và xác nhận dữ liệu lấy từ Explorer giữ nguyên. Hai kiểm thử shortcut đạt sau sửa lớp vẽ. Đã đóng gói, cài và mở lại Pets. Chưa quan sát trọn chuỗi ăn trong bản cài trên desktop.

- Cập nhật theo bốn ảnh mẫu. `widgets.py` cho toàn biểu tượng nứt zíc zắc và tách thành hai hoặc ba mảng lấy họa tiết shortcut, kèm vụn rơi và hồi từng ô pixel. `pet_apps.py` và `pet.py` giữ tư thế cắn tới nhịp vỡ rồi đồng bộ biểu cảm giật mình với cú rơi. Kiểm thử qua menu đạt, bản cài Windows đã được cập nhật và mở lại. Chưa quan sát trực tiếp hoạt ảnh trên desktop thật.

- Thêm mục **Ăn shortcut** vào menu chuột phải của từng pet trong `pet_menu.py`. Mục **Ăn ngay** ưu tiên shortcut pet đang đứng. Kiểm thử smoke đã gọi hiệu ứng qua chính menu này. Đã đóng gói, cài và mở lại Pets.

- Mục tiêu là dựng nhịp cắn theo bốn ảnh mẫu, giữ ảnh nền lộ qua phần bị cắn và cho pet rơi khi shortcut vỡ.
- `pet_apps.py` và `pet.py` điều khiển động tác cúi, cắn, giật mình, nhai mảnh pixel và biểu cảm hài lòng. Lớp pet được đưa lên trên lớp hiệu ứng khi tạo hoặc di chuyển hiệu ứng.
- `widgets.py` vẽ vết nứt, các mảng giữ màu shortcut và vụn rơi xuống. Sau 0,24 giây, hiệu ứng báo mất điểm tựa để pet rơi theo trọng lực, còn vùng khuyết hồi lại dần.
- `tests/test_smoke.py` kiểm tra các khung động tác, thời điểm mất điểm tựa, lần xếp lớp khi shortcut di chuyển, hồi phục và chỉ số ăn. Bộ kiểm thử đạt 74/74.
- Sau phản hồi vết cắn khó thấy, `widgets.py` vẽ vết nứt trước nhịp vỡ, khoét gần nửa chiều cao vùng giữa biểu tượng, thêm cạnh pixel và giữ vùng khuyết 1,5 giây tính từ đầu hiệu ứng trước khi hồi dần.
- Kiểm thử dựng hình xác nhận pixel ảnh nền lộ trong vùng khuyết, mép dưới biểu tượng vẫn nguyên và pet mất điểm tựa vào nhịp vỡ. Bộ kiểm thử đạt 74/74. PyInstaller đóng gói thành công, bản cài Windows đã được cập nhật và mở lại. Bước xác minh còn lại là quan sát một lần cắn trên desktop thật.


# Khung sprite không còn chạm mép (2026-11-26)

- **Vấn đề:** khung vẽ gốc 66×46 làm đỉnh các động tác nhảy, vươn, giật mình, xoay, rơi và kéo bị cắt phẳng tới 4 hàng pixel; động tác kéo còn chạm đáy khung. Ở Bạch Tuộc, phần chóp đầu bị cắt còn "cuộn vòng" (chỉ số âm của numpy) xuống hàng cuối, thành một chấm tím lẻ dưới thân.
- **Sửa:** `pixelpenguin.py` thêm `LOGICAL_H=46`, `PAD_T=5`, `PAD_B=3` (khung 66×54, `GROUND` dời theo). Mọi toạ độ khác tính theo `GROUND/top/bottom` nên dời đồng loạt. Nhiễu lông được sinh theo khung logic rồi đệm, và `pixelowl.py` bù pha họa tiết chấm bụng, nên từng pixel còn lại giống hệt bản gốc (đã so toàn bộ khung ở 4 mức béo). `pixelpig/owl/octopus` import thêm 3 hằng số.
- **Đường ống hiển thị:** `pet_food._build_frames` tính canvas theo khung đã đệm nhưng giữ chiều cao logic (`sprite_logic_h` = `sh` cũ), mốc mặt đất (`sprite_baseline`) và phần dư dưới chân (`sprite_margin`). `pet.py` dùng khung logic để tính hệ số phóng đại `n` (không để `n` tụt), vẽ ảnh bù `sprite_margin` (ảnh `curl` bù `PAD_B`) và đo viền xếp chồng từ mặt đất. Hai test chân đổi sang `sprite_baseline`.
- **Kết quả:** không động tác nào của 4 pet chạm mép khung (kiểm cả khung gốc và ảnh hiển thị, 4 mức béo). Kích thước hiển thị gần như không đổi: diện tích idle Cánh Cụt 11937 và Bạch Tuộc 11142 giống hệt trước, Heo +0,7% và Cú +0,6%. 78/78 test đạt.
- **Điều chỉnh bỏ:** các chỉnh `rx0/ry` trước đó trong `pixelpenguin/pixelowl/pixeloctopus` đã hoàn tác, vì `_build_frames` chuẩn hoá thân về cùng chiều rộng 32n nên chúng chỉ làm Cánh Cụt nhỏ đi ~7% khi chạy thật.
- **Phát hành:** build vào `%TEMP%\PenguinPet-edges-20261126`, selftest đạt. Đã cập nhật bản cài, bản portable, `dist\PenguinPetSetup.exe` và `installer_payload\PenguinPet.zip` (không chứa data). Hash exe `777CC6F2D6095958B542FB094DD59363B8008929572548A334BAE5B64343FC15`. Dữ liệu 9 tệp của bản cài và portable không đổi. Sao lưu bản cũ ở `dist\previous-release-20261126-edges`. Bộ cài mới ~104 MB (trước ~72 MB do cách nén ZIP). Pets đã được mở lại.

# Đầu Cú tròn hơn, Bạch Tuộc cao ngang các bạn (2026-11-26)

- `pixelowl.py`: vòm đầu Cú đổi từ elip 14.8×11.3 (đỉnh phẳng, vai vuông giữa hai tai) sang 14.3×12.6, giữ nguyên đỉnh đầu, vị trí mắt, tai và mặt.
- `pixeloctopus.py`: `ry_all` 18.7→20.2 (ngồi 16.6→17.7), chỉ nâng đỉnh đầu (đáy và bốn chân giữ nguyên), mặt/tay vẫn neo theo đỉnh nên không bị kéo dãn; chóp xoăn hạ 1 hàng để tổng chiều cao không vượt Cú.
- `pixelpenguin.py`: `PAD_T` 5→9 để đầu Bạch Tuộc cao hơn vẫn không chạm mép khung ở các động tác nhảy/vươn.
- **Số đo khi chạy thật** (n=3, idle, mức béo 0): cao × diện tích — Cánh Cụt 123 × 11937, Heo 123 × 12135, Cú 126 × 12110, Bạch Tuộc 129 × 11790 (trước: 123 × 11142, thân tròn thấp hơn ~12%). Không động tác nào chạm mép ở cả khung gốc lẫn ảnh hiển thị. 78/78 test đạt (`test_four_pet_tower_surfs_and_flaps` thỉnh thoảng thất bại khi chạy cả bộ, chạy riêng 3/3 đạt, chưa tìm ra nguyên nhân).
- **Còn tồn tại:** ở mức béo tối đa Bạch Tuộc co nhỏ (cao ~103 so với ~123 của ba bạn) vì nó co giãn đồng đều theo bề ngang thân.
- **Phát hành:** exe hash `3272211FA7903712DA87407BD2BDDF252E688C7704AD0DDB5EB3A92BFE6FE259`, cập nhật bản cài, portable, `PenguinPetSetup.exe`, payload. Selftest đạt cả hai. Sao lưu ở `dist\previous-release-20261126-shape`. Settings và sổ chi tiêu không đổi; bốn `state*.json` thay đổi do đồng hồ sống của pet trong lúc chạy trước khi bộ cài tắt nó. Đã mở lại Pets.

# Cú thân bé + đầu tròn; Bạch Tuộc tay dài và xúc tu thật hơn (2026-11-26)

- `pixelowl.py`: đầu là vòm tròn đầy 15.0×13.6 (trước 14.8×11.3), thân dưới gọn hơn (`rx0` 15.0→14.0, ngồi 16.2→15.2). Thêm `BODY_SCALE = 0.94`.
- `pet_food._build_frames`: nhân hệ số `BODY_SCALE` của loài (mặc định 1.0) vào chuẩn thân 32n×38n. Lý do: thân luôn bị chuẩn hoá khi chạy thật, nên chỉnh hình thân trong ảnh gốc bị co giãn bù lại mất. Test `test_pet_body_dimensions...` nhân thêm hệ số này.
- `pixeloctopus.py`: hai tay dài hơn (`Lc` 10.5→15.5, ngắn dần theo độ béo để không vượt khung), bốn xúc tu dưới dài và thon dần (đáy thân nâng 7.4→9.2, `ry_all` 20.2→20.8), tỏe ra, uốn chữ S, đầu cuộn lên, hàng giác hút; hai xúc tu trong chụm, hai xúc tu ngoài tỏe để có khe giữa các xúc tu.
- Khi chạy thật (n=3, idle, béo 0), cao × rộng × diện tích: Cánh Cụt 123×136×11937, Heo 123×135×12135, Cú 118×127×10598 (nhỏ hơn có chủ ý), Bạch Tuộc 132×144×12600 (rộng hơn vì tay/xúc tu dài). Không động tác nào chạm mép khung (gốc và hiển thị, 4 mức béo). 78/78 test đạt.
- Phát hành: exe hash `1C0208EDB497F9512F31A2D9DED937B49B19421636C949F40EE1919C3FE7D08C`, đã cập nhật bản cài, portable, `PenguinPetSetup.exe`, payload; selftest đạt cả hai; dữ liệu bản cài và portable giữ nguyên 9/9 tệp. Sao lưu ở `dist\previous-release-20261126-owl-octopus`. Đã mở lại Pets.

# Làm lại ngoại hình Bạch Tuộc và Cú theo ảnh mẫu (2026-11-26)

- **Ảnh mẫu:** hai ảnh người dùng gửi (phóng ~2.5 lần). Đã giảm về lưới gốc, trích bảng màu (k-means) và số đo từng hàng để dựng lại. Không có bản vẽ cũ nào trong sao lưu trùng ảnh mẫu.
- `pixeloctopus.py` (viết lại phần vẽ): đầu siêu elip tròn rộng (`SUPER`=2.5, rộng 33 như ảnh mẫu), mặt tròn sáng lớn, mắt hạt đen to có điểm sáng, má hồng, miệng chữ v nhỏ, hai tay phình ép sát thân (mép lượn sóng ba nhịp, viền tối, chấm lấp lánh), hai cục xúc tu to phía trước có khe tối giữa, chóp xoăn tròn. Giữ nguyên toàn bộ tham số biểu cảm/động tác (mắt xu vàng, sầu, giận, cười...). Tay buông xuôi thì ép sát (góc hiệu dụng giảm), giơ lên thì xoè đủ góc; tay ngắn dần theo độ béo để không vượt khung. `BODY_SCALE`=1.06.
- `pixelowl.py`: bảng màu theo ảnh mẫu; tai tam giác nhọn ở góc đầu; mắt vòng vàng mảnh + đồng tử đen to; cánh là "mái chèo" tròn đầy (siêu elip) có vằn lông thay cho kiểu ngón xoè; thân/đầu giữ dáng chibi; `BODY_SCALE` trả về 1.0.
- **Số đo khi chạy thật** (n=3, idle, béo 0), diện tích: Cánh Cụt 11937, Heo 12135, Cú 11785 (127×126), Bạch Tuộc 12123 (134×121). Không động tác nào chạm mép khung ở cả khung gốc và ảnh hiển thị. 78/78 test đạt (lần chạy đầu `test_four_pet_tower_surfs_and_flaps` thất bại, chạy riêng 4/4 và chạy lại cả bộ đều đạt: bài này thất thường).
- **Còn tồn tại:** ở mức béo tối đa Bạch Tuộc co nhỏ hơn các bạn (co giãn đồng đều theo bề ngang thân); ảnh mẫu chỉ có tư thế đứng nên các tư thế khác (ngủ, ăn, giơ tay...) là tự suy ra từ thiết kế mới.
- **Phát hành:** exe `22F4EE1E9D2D7EE7FA66D8C4AA43E2C2875047B7E16409FB71360B6C05C13FD2`; cập nhật bản cài, portable, `PenguinPetSetup.exe`, payload; selftest đạt cả hai; dữ liệu 9/9 tệp giữ nguyên. Sao lưu ở `dist\previous-release-20261126-redesign`. Đã mở lại Pets.

# Tách lớp thân và chi của Cú, Bạch Tuộc; dựng lại cử chỉ (2026-11-26)

- **Vấn đề:** ảnh mẫu là một tấm phẳng, các chi bị cắt bằng đa giác vẽ tay rồi xoay ngược trên ảnh đã thu nhỏ, phần thân khuyết sau chi vá bằng một hình elip. Hậu quả: cánh/tay xoay thành khối rách mép, vệt vá lệch màu, chân nhân đôi khi nhảy/kéo, "fly" gần như không vỗ cánh.
- **Lớp riêng:** `rig_build.py` tách ảnh mẫu thành PNG riêng trong `assets/rig/<loài>/` (thân 4 biến thể mắt, cánh/tay, chân/xúc tu, má hồng của Bạch Tuộc). Chồng các lớp ra đúng ảnh mẫu (có test). Vùng cắt "mọc" thêm vài px để gom vạch mỏng do cắt ngang ô pixel; thân khuất sau chi và đáy thân Bạch Tuộc được vá bằng màu lấy từ ảnh. Quầng alpha mờ của ảnh mẫu được bỏ để viền sắc nét.
- **Bộ dựng:** `pet_rig.py`. Mỗi chi là chuỗi ba cung tròn (xoay quanh khớp, giãn, uốn), tính ngược từ khung hình về ảnh nguồn gấp 3 lần nên mép sắc nét. Thân giữ cách biến dạng cũ (nhún, nghiêng, gật đầu, há mỏ). `reference_animation.py` chỉ còn chuyển tiếp. `_build_frames` không còn vẽ lại mọi khung bằng bộ vẽ thủ tục (dựng nhanh hơn: ~1,05 s Cú, ~1,7 s Bạch Tuộc, trước 1,65 s và 2,56 s).
- **Cử chỉ (`rig_poses.py`):** Cú: cánh giương thì xoè dài, vỗ có đầu cánh cong theo nhịp, cánh phải quét ngang mặt khi lau mỏ, chân co sau bụng khi bay, động tác mới `fly_carry` duỗi chân gắp bạn (chọn khi có bạn có `hang_on` là Cú). Bạch Tuộc: tay mềm uốn chữ S đổi pha theo khung (vẫy, nhảy, lướt nước), khép trước ngực khi tham lam, vắt ngang ngực giữ shortcut, hai cụm xúc tu nhấc và cuộn khi bước, buông thõng khi rơi.
- **Sửa kèm theo:** điểm neo chi tiết ăn shortcut theo vị trí thật của mỏ/miệng (`MOUTH_V`; trước đó dùng 0,49 × chiều cao nên lá của Cú rơi xuống bụng); khung vẽ nới theo loài (`CANVAS_SPAN`: Cú 2,1, Bạch Tuộc 2,4 lần chiều cao) và cửa sổ pet không hẹp hơn khung, vì tay Bạch Tuộc từng chạm mép khung khi béo; gia cố closure `cleanup` trong `pet_apps._bite_shortcut` (thỉnh thoảng báo NameError khi tín hiệu destroyed tới muộn).
- **Kiểm thử:** 95/95 đạt (thêm `tests/test_rig.py`, 17 bài), `pet.py --selftest` đạt. Chưa đóng gói, chưa cài; bản đang cài và `dist` vẫn là bản trước. Chưa quan sát trực tiếp trên desktop.
- **Còn tồn tại:** cánh/tay xoay có mép bậc thang kiểu pixel art; ảnh mẫu chỉ có góc nhìn trước nên phần thân lộ ra sau chi là suy ra từ màu thân; chi tiết ăn shortcut vẽ chồng (miếng vụn, xúc tu giữ) dựa theo toạ độ pixel cũ nên có thể cần tinh chỉnh khi xem trên desktop thật.

# Tập tính riêng của Cú và Bạch Tuộc, mắt xu, rà soát cả 4 pet (2026-11-26)

- **Giữ tính cách người dùng đặt:** Cú lười biếng, Bạch Tuộc tham lam (Cánh Cụt phẫn nộ, Heo háu ăn giữ nguyên). Mọi hành vi thêm vào đều củng cố tính cách đó, không thêm hành vi hăng hái cho Cú hay bỏ xu của Bạch Tuộc.
- **Mắt Bạch Tuộc khi nhặt xu:** trước đây chỉ là chấm vàng nhỏ đè lên mắt đen và 4 khung `greedy` gần như giống nhau. Giờ `pet_rig._coin_eye` đo vị trí hai mắt thật từ lớp thân (`_find_eyes`), che hẳn mắt đen rồi vẽ đồng xu vàng to xoay qua 4 khung (đầy, hẹp, mỏng như cạnh xu, hẹp) kèm tia lấp lánh; đang nhìn xu thì không nháy mắt.
- **Mi mắt lim dim (`eyes="half"`):** trước đó không vẽ gì ở bộ dựng từ ảnh mẫu. Giờ có mi rủ che nửa trên mắt, dùng màu mặt đo từ ảnh (Cú có vòng vàng quanh mắt nên mi rộng hơn). Dùng cho Cú ngủ gật, rỉa lông và lau mỏ, Bạch Tuộc giữ shortcut.
- **Cú lười, đúng chất cú:** `nod` (ngủ gật khi ngồi, đầu gục dần rồi giật mình ngẩng, cánh xoè một nhịp), `preen` (quay đầu rỉa lông, cánh gập vào ngực, đổi bên), `tilt` (nghiêng đầu tò mò, tham số `tilt` mới của thân). Trọng số chọn: ngủ gật cao nhất (cao hơn nữa khi mệt), vẫn không chạy.
- **Bạch Tuộc tham lam:** hành vi `count` ngồi đếm kho xu (dùng động tác `greedy` có mắt xu; đếm đúng `coins`, hết xu thì than; thích đếm hơn khi có xu), và khi ngủ da đổi sắc chậm (`_dream_tint`, dải màu lam-tím-hồng) như loài thật đổi màu theo trạng thái.
- **Cách cài:** biến thể động tác qua `Pet._quirk(anim, state, dur)`; trạng thái vẫn là idle/sit/look nên `friends`, `desktop_weather`, đồ ăn xử lý như đang rảnh; đổi trạng thái thì tự bỏ biến thể.
- **Rà soát cả bốn pet:** dựng ảnh mọi động tác của Cánh Cụt và Heo (không thấy lỗi cắt, lem, lệch), kiểm tra mép khung ở 4 mức béo cho cả bốn loài (không chạm), ép từng pet qua 28 trạng thái, 400 lần chọn hành động tự phát và các lệnh tương tác (vẽ thật bằng grab): không lỗi. Thử tải sống 60 giây với các cảnh chơi chung (chào, giành đồ, cãi nhau), thả xu và đồ ăn: 0 lỗi.
- **Kiểm thử:** 103/103 đạt (thêm lớp `TestSpeciesQuirks` trong `tests/test_rig.py`). Chưa đóng gói, chưa cài; chưa quan sát trên desktop thật.

## Phát hành bản có bộ khung lớp, tập tính riêng và mắt xu (2026-11-26)

- Build vào `%TEMP%\PenguinPet-quirks-20261126`, selftest đạt (mã thoát 0, stderr rỗng). Hash exe `4E4879F3DFB3507DFB03E67149B2FE682B2C73D650D5DE317EA2FE1910952008`.
- Đã cập nhật: bản cài `%LOCALAPPDATA%\Programs\PenguinPet`, bản portable `dist\PenguinPet`, `dist\PenguinPetSetup.exe` và `installer_payload\PenguinPet.zip` (261 mục, có `assets/rig`, không có `data`). Cả bốn khớp hash với bản build; selftest đạt trên bản cài và portable. Dữ liệu 9/9 tệp của bản cài và portable giữ nguyên từng byte (tắt Pets trước khi cài nên các `state*.json` không đổi).
- Sao lưu bản trước ở `dist\previous-release-20261126-quirks` (`installed`, `portable`, `PenguinPetSetup.exe`, `PenguinPet.zip`). Muốn quay lại: tắt Pets rồi chép thư mục `installed` đó đè lên `%LOCALAPPDATA%\Programs\PenguinPet`.
- Đã mở lại Pets sau khi cài. Chưa quan sát trực tiếp các hành vi mới (ngủ gật, rỉa lông, nghiêng đầu, đếm xu, mắt xu, đổi sắc khi ngủ) trên desktop thật.

# Cú gọn hơn và cánh bay uy lực, xúc tu Bạch Tuộc, ngủ đáng yêu (2026-11-27)

- **Cú bớt béo:** so cạnh Heo và Cánh Cụt thấy thân Cú không rộng hơn nhưng hai cánh mái chèo rất dày (~38 px mỗi cánh, flipper của hai bạn ~14 px) nên cả con tròn bè. Cánh xếp nay mảnh lại (`WING_SLIM` = 0,78, thu về phía sát thân quanh mép trong `t_in` nên không lộ khe), giương ra thì trở lại cỡ thật. Bề rộng idle 136 -> 119 px (Heo 124, Cánh Cụt 136), hàng 60% và 75% chiều cao 113 và 108 px (Heo 124 và 108).
- **Cánh Cú khi bay:** dài và to hơn hẳn (`stretch` 1,35 + 0,25k, `widen` 1,30, biên độ vỗ lớn hơn, đầu cánh cong theo nhịp mạnh hơn); khung bay rộng ~229 px (trước 218). `CANVAS_SPAN` Cú 2,1 -> 2,3.
- **Bốn xúc tu dưới của Bạch Tuộc:** vẽ lại pixel-art (trước là hai "túi" cắt chéo, mép cứng). Bốn xúc tu ngắn, mũm mĩm, đầu mút tròn cuộn móc ra ngoài, xếp hàng dọc đáy như ảnh mẫu, vẽ sẵn dáng uốn chữ S; mỗi sợi là một chi riêng (`tentacle`, `tentacle2` cho mỗi bên) với 6 đoạn cung, lắc lệch pha. Sóng lắc ở xúc tu nối tiếp sóng của tay trên (cùng nhịp, trễ pha; tay vung mạnh thì xúc tu lắc mạnh theo), tay cũng thon và đung đưa mềm khi nghỉ (`taper`). Đứng yên và ngồi 4 khung, bước và chạy 6 khung cho chuyển động liền mạch.
- **Ngủ đáng yêu hơn:** mắt nhắm cong "◡" kèm sợi mi (che hẳn vòng vàng của Cú và mắt đen của Bạch Tuộc), má hồng cho Cú; Cú phồng tròn, đầu gục nghiêng, cánh ôm bụng, giấu chân; Bạch Tuộc xẹp mềm như quả thạch; thở qua 4 khung với biên độ thấy rõ; bong bóng mũi phồng dần theo nhịp thở rồi vỡ lấp lánh (`sleep_bubble`, `_draw_sleep_bubble`).
- **Màu da Bạch Tuộc khi ngủ tự nhiên hơn:** bỏ 12 nấc màu rời rạc; nay là dải màu mềm trôi chéo qua thân (các điểm dừng tím-hồng-lam, mỗi điểm một nhịp, độ đậm thấp) cộng 8 đốm sắc tố sáng lên rồi mờ đi lệch pha nhau; màu không rơi vào xanh lục làm da xám (có test).
- **Kiểm thử:** 113/113 đạt (thêm `TestBodyShapes`, kiểm tra ngủ, đổi màu liên tục, bốn xúc tu). `test_four_pet_tower_surfs_and_flaps` thỉnh thoảng thất bại khi chạy cả bộ nhưng đạt khi chạy riêng (lỗi chập chờn có sẵn, không do đợt này). Chưa đóng gói, chưa cài: bản đang cài vẫn là bản 2026-11-26.

## Phát hành bản Cú gọn, xúc tu Bạch Tuộc mới, ngủ đáng yêu (2026-11-27)

- Build vào `%TEMP%\PenguinPet-tentacles-20261127`, selftest đạt (mã thoát 0, stderr rỗng). Hash exe `890600A7C8CDB0B78DAEDFFF7C4F985E2D0C2BDC542539E7BBBDB278C0D0DE23`.
- Đã cập nhật bản cài `%LOCALAPPDATA%\Programs\PenguinPet`, bản portable `dist\PenguinPet`, `dist\PenguinPetSetup.exe` và `installer_payload\PenguinPet.zip` (263 mục, có `assets/rig` kể cả `tentacle2_*`, không có `data`). Cả bốn khớp hash với bản build; selftest đạt trên bản cài và portable. Dữ liệu 9/9 tệp của bản cài và portable giữ nguyên từng byte.
- Sao lưu bản trước ở `dist\previous-release-20261127-tentacles` (`installed`, `portable`, `PenguinPetSetup.exe`, `PenguinPet.zip`). Muốn quay lại: tắt Pets rồi chép thư mục `installed` đó đè lên `%LOCALAPPDATA%\Programs\PenguinPet`.
- Đã mở lại Pets sau khi cài. Chưa quan sát trực tiếp trên desktop thật.

# Họ xúc tu Bạch Tuộc, thân Cú khi dang cánh, ngủ như Heo và Cánh Cụt, dọn pixel lỗi (2026-11-27)

- **Bạch Tuộc cùng một họ xúc tu:** vẽ lại cả hai tay và các xúc tu dưới bằng cùng một bộ vẽ (`soft_strand_layer`, mũm mĩm, thon dần, đầu cuộn móc ra ngoài, cùng bóng và giác hút) để tay và "chân" không còn tách biệt. Dưới đáy chỉ còn 2 xúc tu to chính (`tentacle`) kèm 2 xúc tu nhỏ bên cạnh (`tentacle2`) đi theo cử động của xúc tu chính (cùng góc xoay, cùng độ nhấc, chỉ lệch pha lắc nhẹ); ngắn, mũm mĩm. Cả dải đáy thân trên ảnh mẫu bị cắt bỏ và thay bằng phần vá sạch nên hết đường răng cưa dưới cằm. Tay giơ lên cuộn cong hơn. Chiều cao ô ảnh `IDLE_HEIGHT` 40 -> 39 vì xúc tu ngoe nguẩy thò thêm ~2 px.
- **Cú dang cánh:** sườn thân lộ ra khi cánh nhấc lên chỉ còn ~5% mỗi bên (trước ~17%) nên thân gọn như Cánh Cụt (bài kiểm tra so bề rộng thân với Cánh Cụt ở khung happy, stretch, fly).
- **Lỗi mắt khi thu hẹp thân:** đường viền sườn mới lọt vào vùng dò mắt làm khung mắt đo to bất thường, phủ kem lên cả mặt ở khung `stretch`. Vùng dò nay chỉ quanh hàng mắt (`EYE_ROW`), có test.
- **Mắt nhắm sạch:** nháy mắt, mắt cười, ngủ đều vẽ bằng cung cong (`_closed_eye`) thay cho ô "nhắm mắt" của ảnh mẫu (có viền vuông mờ và vạch lạ quanh mắt).
- **Ngủ và nghỉ giống Heo và Cánh Cụt:** Cú và Bạch Tuộc bỏ bảng ngủ riêng (đang dẹp bẹt, cánh ôm bụng, giấu chân), dùng chung bảng `sleep` của hai bạn: ngồi gọn, đầu cúi, thở nhẹ, mắt vạch ngắn, má hồng nhỏ, chân vẫn thấy. Bỏ bong bóng mũi (hai bạn kia không có). Giữ màu da Bạch Tuộc đổi sắc mềm khi ngủ (đã yêu cầu trước đó).
- **Dọn pixel lỗi:** (1) lớp cánh Cú dựng lại viền tối dọc mép đã cắt khỏi thân (`_repaint_edge`), hết điểm kem lẻ loi; (2) quét từng khung (`clean_pixels`): bỏ điểm cô lập, cụm nhỏ rời, gai 1 px, lấp lỗ 1 px; bộ dò trên mọi khung của hai loài không còn báo lỗi; (3) mắt nhắm như trên; (4) đáy thân Bạch Tuộc như trên.
- **Kiểm thử:** 116/116 đạt (thêm các bài: không pixel lỗi ở mọi khung, mắt nhỏ và cân đối, mắt nhắm sạch, thân Cú gọn khi dang cánh, ngủ giống Heo, họ xúc tu cùng bảng màu). Chưa đóng gói, chưa cài: bản đang cài vẫn là bản 2026-11-27 trước đó.

## Phát hành bản họ xúc tu, thân Cú gọn, ngủ như Heo và Cánh Cụt, dọn pixel lỗi (2026-11-27)

- Build vào `%TEMP%\PenguinPet-family-20261127`, selftest đạt (mã thoát 0, stderr rỗng). Hash exe `818402B6DC7C54CEF9DFC3F3CC605F3663AFE07C7AFF3204C10AF64BBAFB95C0`.
- Đã cập nhật bản cài `%LOCALAPPDATA%\Programs\PenguinPet`, bản portable `dist\PenguinPet`, `dist\PenguinPetSetup.exe` và `installer_payload\PenguinPet.zip` (263 mục, có `assets/rig`, không có `data`). Cả bốn khớp hash với bản build; selftest đạt trên bản cài và portable. Dữ liệu 9/9 tệp của bản cài và portable giữ nguyên từng byte.
- Sao lưu bản trước ở `dist\previous-release-20261127-family` (`installed`, `portable`, `PenguinPetSetup.exe`, `PenguinPet.zip`). Muốn quay lại: tắt Pets rồi chép thư mục `installed` đó đè lên `%LOCALAPPDATA%\Programs\PenguinPet`.
- Đã mở lại Pets sau khi cài. Chưa quan sát trực tiếp trên desktop thật.

# Xúc tu mũm mĩm cong có giác mút rõ, biểu cảm Cú và Bạch Tuộc như Heo và Cánh Cụt (2026-11-27)

- **Xúc tu:** dày hơn (tay r0 4,0; xúc tu chính 4,4; xúc tu nhỏ 2,8), dáng uốn và móc cuộn vẽ sẵn mạnh hơn, giác mút thành các đĩa tròn sáng có viền bóng nửa dưới như cái chén hút, xếp so le hai bên đường giữa dọc thân (thưa hơn bản thử đầu vì dày quá thì dồn thành vệt rối); xúc tu nhỏ nằm sau xúc tu chính.
- **Biểu cảm** (`pet_rig`: `_wide_eye`, `_x_eye`, `_brow`, `_tear`, `_blush`, `_mouth`, `_hot`): đối chiếu với Heo và Cánh Cụt thì Cú và Bạch Tuộc thiếu nhiều. Đã làm cùng bộ từ vựng: mắt to khi ngạc nhiên; mắt chữ X khi chóng mặt (trước đây nét X chìm vào đồng tử đen nên không thấy); lông mày nhướn kèm giọt lệ khi buồn; mi cắt chéo kèm nét mày đậm khi giận; nháy một mắt khi wink; mặt đỏ ửng khi ăn cay (`hot`); miệng há có lòng đỏ sẫm và lưỡi hồng khi há to (ăn, cười, ngạc nhiên); má hồng luôn có ở Cú (ảnh mẫu không có), phồng to khi vui. Hàm dưới chỉ hạ nhẹ (hệ số 0,10, trước 0,19) vì lòng miệng đã vẽ riêng.
- **Kiểm thử:** 117/117 đạt (thêm kiểm tra mọi biểu cảm đổi hẳn vùng mặt, ăn cay đỏ mặt, cười há miệng có lòng đỏ, cú có má hồng). Chưa đóng gói, chưa cài: bản đang cài vẫn là bản "họ xúc tu" trước đó.
- **Chờ người dùng:** yêu cầu "tham khảo nét vẽ này về bạch tuộc, làm càng giống càng tốt" đến mà không kèm ảnh; cần người dùng gửi lại ảnh tham khảo.

## Phát hành bản xúc tu mũm mĩm có giác mút và biểu cảm như Heo, Cánh Cụt (2026-11-27)

- Build vào `%TEMP%\PenguinPet-expr-20261127`, selftest đạt (mã thoát 0, stderr rỗng). Hash exe `1BAAB367172FDAF7948ED98E3E6A6DB86FC2AAA148C6D9267EF893E312F3158D`.
- Đã cập nhật bản cài `%LOCALAPPDATA%\Programs\PenguinPet`, bản portable `dist\PenguinPet`, `dist\PenguinPetSetup.exe` và `installer_payload\PenguinPet.zip` (263 mục, không có `data`). Cả bốn khớp hash với bản build; selftest đạt trên bản cài và portable. Dữ liệu 9/9 tệp của bản cài và portable giữ nguyên từng byte.
- Sao lưu bản trước ở `dist\previous-release-20261127-expressions` (`installed`, `portable`, `PenguinPetSetup.exe`, `PenguinPet.zip`). Muốn quay lại: tắt Pets rồi chép thư mục `installed` đó đè lên `%LOCALAPPDATA%\Programs\PenguinPet`.
- Đã mở lại Pets sau khi cài. Chưa quan sát trực tiếp trên desktop thật.
- Vẫn chờ người dùng gửi lại ảnh tham khảo nét vẽ Bạch Tuộc (tin nhắn trước không kèm ảnh).

## Phát hành bản tương tác Cú / Bạch Tuộc, xúc tu dưới nằm dưới thân, gợn sóng nước (2026-11-27)

- **Bạch tuộc:** xúc tu dưới nay nằm DƯỚI lớp thân (z: tentacle2, tentacle, body, arm), dài xuống thò rõ khỏi thân, cong hơn (TENTACLE_REST x ~1,5, sóng x1,25); bóng đổ theo khối trụ mịn, giác mút là vòng sáng có tâm tối (3 cái đều đặn), thêm `despeckle` lọc điểm lẻ cho tay / xúc tu / cánh.
- **Nước:** gợn sóng lan quanh thân; lặn nửa người (`half_sink` = 26% chiều cao hình thật) vẫn hở mắt, miệng và hai tay.
- **Cú:** cánh bình thường dài, rộng hơn; màu lông nhạt hơn (pha trắng 24%, giữ viền, mỏ, mắt, má); kích thước thân, ngồi, ngủ tương đương heo và cánh cụt (chênh vài %).
- **Tương tác mới:** cú bấm vào thì nghiêng đầu / gật gù, vuốt lâu thì ngủ, bị thả giữa trời thì xoè cánh lượn xuống (`glide_down`), có thói quen tự rỉa lông / ngủ gật, menu Rỉa lông / Ngủ gật / Nghiêng đầu. Bạch tuộc bấm vào thì đòi xu (mắt xu), chọc ≥3 lần hoặc bị lắc thì phun mực rồi lặn trốn, vuốt thì tính phí, thói quen đếm xu, menu "Ngồi đếm xu".
- **Kiểm thử:** 126/126 đạt (bài tháp bốn pet từng không ổn định chạy riêng đạt). Build ở `%TEMP%\PenguinPet-shape2-20261127`, hash exe `0126AC5F3A71FF72A505DCFA98A17667990254B6E66CB48A7B6065BB1E2A4735`; bản cài, portable, `PenguinPetSetup.exe`, payload đã đồng bộ; dữ liệu 9/9 tệp giữ nguyên; selftest đạt. Sao lưu bản trước ở `dist\previous-release-20261127-shape2-20261127`.
- Chưa quan sát trực tiếp trên desktop thật. Vẫn chờ ảnh tham khảo nét vẽ Bạch Tuộc.

## Phát hành bản theo ảnh mẫu bạch tuộc (2026-11-27)

- Xúc tu dưới nằm TRÊN lớp thân (gốc hạ thấp để không che miệng), giác mút đổi thành chấm sáng lấp lánh như ảnh mẫu, thêm vệt tím sẫm ở khe (O_SH). Kiểm thử 126/126 đạt. Hash exe C8620E1297EA92E3C1FC20348072B9904B96B7E1248EDD02264E580A755DF0D6. Sao lưu bản trước ở `dist\previous-release-20261127-ref-20261127`; dữ liệu 9/9 tệp giữ nguyên.

## Phát hành bản viền lại nét xúc tu và cánh cú (2026-11-27)

- Viền tối vẽ lại liền mạch quanh tay / xúc tu bạch tuộc (2px) và cánh cú (1px, mảnh, cắt gai đầu lông) sau khi uốn cong, nên không còn mất nét khi đứng và hoạt động (mép bạch tuộc có viền tối ~100% mọi khung). Kiểm thử 126/126. Hash exe 9943705A09B83D1E7CF32A5BF711CC17A69266C8F5584762DA89AE438EA32D5A. Sao lưu ở `dist\previous-release-20261127-outline-20261127`.

## Phát hành bản nước dữ dội, xúc tu dài hơn, cánh cú sắc nét (2026-11-27)

- Nước quanh bạch tuộc: 6 vòng gợn sóng lan nhanh và rộng hơn, bọt / mào sóng / vệt nước luôn ở mức mạnh (sàn 0,5), thêm 16 giọt nước tung lên rồi rơi. Xúc tu dưới dài thêm một chút, cong hơn. Cánh cú: ép màu về 8 màu median-cut để hết nhoè. Kiểm thử 126/126. Hash exe 4B35A03EC6E89E5A27146A0B9871025ECE9DD97E6C160FB07C68176FBBD57EEF. Sao lưu ở `dist\previous-release-20261127-water-20261127`.

## Phát hành bản bỏ câu cá, dáng ngủ đỡ bẹt, tay bạch tuộc liên kết, viền cánh cú nhạt (2026-11-27)

- Xoá hành động câu cá (trò chơi, menu, bảng điều khiển, lệnh gõ, tự động, hoạt ảnh, lời thoại); món cá và cá nhảy trong vũng mưa giữ nguyên. Rig: ngồi nén 10,5% (trước 13,5%), nén thân 3%, ngủ cúi đầu một nửa nên cú cao ~87% lúc đứng như heo. Tay bạch tuộc phình thêm 22% khi giơ, xúc tu dưới choãi ra 14 độ nối với tay. Viền cánh cú nâu trung tính (128,90,60), nét sẫm của cánh nhạt dần. Kiểm thử 127/127. Hash exe 3763324A2EF4D81CB03FBBCD65511911D63324FA26951A2A1A7EF3612869FC9A. Sao lưu `dist\previous-release-20261127-posture-20261127`.

## Phát hành bản cú cùng màu cánh, cao bằng heo / cánh cụt, bạch tuộc nâng cao xúc tu dài hơn (2026-11-27)

- Cú: màu nâu thân nhân hệ số kênh để khớp trung bình màu cánh (_scaled_layers); sprite cao hơn 2,4% giữ bề ngang (ASPECT owl 1,024, IDLE_HEIGHT 42) nên thân chính cao 123 như heo / cánh cụt (tính tai cao hơn 3 điểm ảnh); ngủ cúi đầu hệ số 0,38. Bạch tuộc: ASPECT 1,08, IDLE_HEIGHT 42 (thân nâng cao), xúc tu dưới dài tới 0,975 chiều cao, uốn chữ S rõ hơn (wave 2,4, curl 5,0, đầu mút thon hơn). Kiểm thử 127/127. Hash exe 7DF8D84AB73FEF23DB2291C17D51CCA6B222C90E5F9DCD20D52FA47FB3B93950. Sao lưu `dist\previous-release-20261127-height-20261127`.

## Phát hành bản viền bạch tuộc nhạt, lộ miệng, đầu gọn; thân cú tròn khi dang cánh, chân khi bay (2026-11-27)

- Bạch tuộc: viền vẽ lại 1px (trước 2px), màu viền (92,44,128) nhạt hơn gốc (52,16,82) cho mọi lớp; gốc xúc tu dưới dịch ra ngoài (x 0,335 / 0,225) nên không che miệng; đầu thu hẹp 9% ở nửa trên (HEAD_NARROW), bề ngang thân giữ nguyên. Cú: đường viền sườn chỗ vá lớp cánh vẽ lại đơn điệu (hết gãy khúc), dải nâu bên hông ngắn lại; chân khi bay chỉ gập nhẹ (dy -0,012) nên vẫn lộ. Kiểm thử 127/127 (lần chạy cuối của bộ rig 49/49). Hash exe 7E004C57C4A5A042987C8905344C1FC6A918A3EF59104498E70D64D83C7C0D93. Sao lưu `dist\previous-release-20261127-outline2-20261127`.

## Phát hành bản xúc tu dưới gần nhau, loe ra khi ngủ / nghỉ (2026-11-27)

- Gốc và đầu mút xúc tu dưới dịch vào gần nhau (gốc x 0,35 / 0,235; đầu mút 0,315 / 0,185) nhưng vẫn lộ miệng. Ngồi / ngủ / nghỉ: xúc tu dưới loe ra hai bên (REST_FLARE 32 độ, dịch ra 1,2%, dài thêm 6%). Kiểm thử: 126/127, bài lỗi duy nhất `test_logic test_timer_vs_reminder` phụ thuộc giờ (câu 'lúc 15h thứ sáu' vào chiều thứ Sáu sau 15h bị coi là đã qua), không liên quan thay đổi này, cần sửa riêng. Hash exe 7254158266A5723EE10B9181BD7A627989FEA71CABC6CB840EF5ABCA1DC53284. Sao lưu `dist\previous-release-20261127-flare-20261127`.

## Phát hành bản gốc xúc tu gần giữa, dài, cong, loe ra (2026-11-27)

- Gốc xúc tu dưới dịch vào gần giữa (chính x 0,38 y 0,875; nhỏ x 0,27 y 0,89), đầu mút kéo ra hai bên (0,245 / 0,125), sóng chữ S và móc cuộn lớn hơn, dáng cong nghỉ x1,4. Loe ra: bình thường IDLE_FLARE 16 độ, ngồi / ngủ / nghỉ REST_FLARE 40 độ (nâng nhẹ để không chạm đáy khung). ASPECT bạch tuộc 1,05, IDLE_HEIGHT 41, CANVAS_SPAN 2,45. Miệng vẫn lộ ở mọi tư thế. Kiểm thử 126/127, chỉ lỗi bài phụ thuộc giờ `test_timer_vs_reminder` như đã ghi. Hash exe 8D93EC85418C22802573519AD221B0B30C037A5543421CE4B6DCB47E9107A059. Sao lưu `dist\previous-release-20261127-flare2-20261127`.

## Phát hành bạch tuộc dựng lại theo ảnh tham khảo mới (2026-11-27)

- Ảnh mẫu mới: `make_octopus_reference.py` tách nền đen, cắt sát, sinh biến thể liếc mắt (tấm 4 ô 899x816). Bố cục xác định rõ: thân + mặt; HAI tay (lớp `arm`, hai múi bên hông); HAI chi dưới (lớp `tentacle`, mỗi bên một cụm gồm hai múi = bốn xúc tu tối giản). Tầng: body < tentacle < arm < blush. Tay và xúc tu ép về bảng màu 18+2 màu (hết nhoè, giữ chấm sáng), viền 1px màu nhạt hơn; cắt gai / lấp khuyết mép sau mỗi lần xoay. Bỏ hẳn xúc tu mềm vẽ tay và `tentacle2`. Cử động viết lại (`octopus_gestures`, `leg_bends`): tay xoay quanh vai không kéo dãn, cụm xúc tu nhấc / nhún / trải ra khi ngồi - ngủ. Sprite cao ~89% lúc ngồi / ngủ như heo (không bẹt). Sóng nước: 5 vòng, lan tối đa ~1,4 lần nửa vũng; giọt nước và vệt đuôi thu hẹp, chỉ quanh thân. Kiểm thử 128 bài, chỉ lỗi `test_timer_vs_reminder` (phụ thuộc giờ) và bài tháp chập chờn (đạt khi chạy riêng). Hash exe CF660F7852AF1D5AB01D7D1C3DA465603B2E0CC82A3DB78DCB19629C2FAC17EA. Sao lưu `dist\previous-release-20261127-newoctopus-20261127`.

## Phát hành bạch tuộc: thân nằm trước chi, xúc tu vẽ đầy đủ và mềm hơn (2026-11-27)

- Tầng (sau -> trước): tentacle (cụm xúc tu dưới) -> arm (tay) -> body (thân + mặt) -> blush. Điểm cắt theo ảnh mẫu: vành viền sẫm dưới mái vòm (y~0,51) và vành đáy dưới cằm (y~0,78) thuộc THÂN; tay cắt ở x<0,262 / y>0,535, cụm xúc tu dưới cắt ở y>0,795 và x<0,497; tay không cắt đè vào dải đáy xúc tu (sửa lỗi nối dài tay chui xuống đáy). Mỗi chi được vẽ nối dài vào dưới thân (`_extend_limb`: inward / up / inward_rows / up_cols) nên uốn không bị cụt. Cử động mềm hơn: tay và cụm xúc tu 5 đoạn cung (`fit_bends` giữ tổng độ cong); tay giơ tối đa ~46° quanh vai (ARM_MAX, tiệm cận) vì xoay hơn sẽ lộ gốc tay khuất. Kiểm thử 128 bài, chỉ lỗi `test_timer_vs_reminder` (phụ thuộc giờ). Hash exe 664638CEBFAB2DC82BDEBE00DE8AFBF3BBC125AC57A3CBA902F7658678ACDF22. Sao lưu `dist\previous-release-20261127-softbody-20261127`.

## Phát hành: xúc tu bạch tuộc nhiều khớp, tầng lớp mới; cú có khối 3D (2026-11-27)

- Bạch tuộc: tầng (sau -> trước) 4 xúc tu dưới -> thân -> 2 xúc tu trên (tay) -> má hồng. Cắt lại theo viền thật: mép dưới của tay là đường chéo, cụm xúc tu dưới (gồm xúc tu ngoài bị tay che) nằm dưới / bên phải đường chéo; phần khuất của cụm xúc tu dưới được vẽ nối dài (`_extend_limb`: up / outward, màu trung vị) và miếng vá sườn thân chỉ ở vùng tay (`patch_hole`). Mỗi chi 7 khớp (`joint_bends`): sóng chữ S chạy dọc, cuộn dần về đầu mút; tay xoè 7 độ, cụm xúc tu choãi 6 độ ở dáng nghỉ. Cú: tạo khối 3D như heo / cánh cụt (`_form_ellipse` + `_shade_form`: dải bóng elip chiếu sáng trên-trái cho thân, cánh, bụng), bóng đổ của cánh lên thân, bụng vẽ lại bằng các hàng vảy lông xếp so le có vệt sáng (`_owl_belly`) thay cho chấm ô vuông. Kiểm thử 127/128 (chỉ `test_timer_vs_reminder` phụ thuộc giờ). Hash exe 9B6548D403D5AF52370B09C2DC738CA65802FE219924DF715E865671FEF8A29F. Sao lưu `dist\previous-release-20261127-depth-20261127`.

## Phát hành: bạch tuộc thân tròn / tay mạnh hơn / giơ tay khi lặn, cú dễ thương (2026-11-27)

- Bạch tuộc: miếng vá sườn thân đi theo đường cong tròn tới vành đáy (hết bậc thang); bù khuyết cho tay và xúc tu dưới bằng `_close_mask` (`close=11`, các chấm sáng bị loại nhầm khỏi mặt nạ chi); tay biên độ lớn hơn (ARM_MAX 70, amp 0,34 / 0,18); khi lặn / lướt (anim `surf`) hai tay giơ lên SURF_ARMS 74 độ; 4 xúc tu dưới ngoe nguẩy hơn (amp nghỉ 0,18, bò 0,27 - 0,33, vui 0,36). Sóng nước giữ nguyên phạm vi quanh thân. Cú: bỏ miệng (chỉ còn mỏ) và nét lông mày (giận chỉ còn mi cắt chéo); mắt to tròn bóng (`_cute_eye`: viền hổ phách mảnh, đồng tử lớn, hai điểm sáng); bụng vảy bông to tông hồng đào, hồng nhẹ dần về đáy. Kiểm thử 127/128 (`test_timer_vs_reminder` phụ thuộc giờ; bài tháp chập chờn đạt khi chạy riêng). Hash exe 4BD9412F285714E3E64044C1DD747C6477203E64AFEAB5D6E91B608AD85A6B04. Sao lưu `dist\previous-release-20261127-cute-20261127`.

## Phát hành: bụng cú chấm giọt chân thật, mắt cú bầu dục (2026-11-27)

- Bụng cú trở lại kiểu chấm: chấm hình giọt hơi dài theo chiều dọc, xếp so le lệch nhẹ (`np.random.default_rng(11)`, cố định), to dần và đậm dần về đáy, bỏ sót ~10%, mờ ở mép; tông ấm nhẹ 7%. Mắt cú to nhưng bầu dục đứng (rx = 0,88 rb, ry = 1,20 rb), viền hổ phách mảnh, hai điểm sáng. Kiểm thử 127/128 (`test_timer_vs_reminder` phụ thuộc giờ). Hash exe 3078A496BCFF47B6691251B9303223B376166AE5D673B1D5BE0E8D87B45BED96. Sao lưu `dist\previous-release-20261127-dots-20261127`.

## Phát hành: cú theo ảnh tham khảo mới; tay bạch tuộc khi lặn nửa người (2026-11-27)

- Cú: bảng màu theo ảnh (lông nâu cam 214,153,106; cánh 186,122,78; kem 251,225,198; chấm bụng 208,146,97 một ô vuông, lưới đều so le; rìa bụng chuyển dần sang be 231,178,133 theo bậc); mắt viền hổ phách vuông bo góc có bốn nấc cam, đồng tử đen vuông bo góc, điểm sáng trắng góc trên-trái; khôi phục mỏ sau khi vẽ mắt. Bạch tuộc lặn nửa người (`surf`): hai tay trúc xuống, ngập một phần, vươn dài 1,3 lần, đầu mút ngoắc chéo lên trồi khỏi mặt nước (SURF_ARMS 34 độ, 7 khớp). Kiểm thử 127/128 (`test_timer_vs_reminder` phụ thuộc giờ). Hash exe DB4AF56F0D7F94E5F5E80B94B755DE890CE47B4398DCC204917BABF74F798BED. Sao lưu `dist\previous-release-20261127-owlref-20261127`.

## Phát hành: sửa viền / 3D Cú, cất - hạ - dang cánh Cú, xúc tu Bạch Tuộc linh hoạt (2026-11-27)

- **Cú:** bỏ động tác nghiêng đầu (	ilt) và rỉa lông (preen) cùng menu, tự động, lời thoại, test. Viền thân mảnh ~1 điểm ảnh (_thin_outline); thân dưới tròn (_round_lower_body), bụng hết vệt lốm đốm; bóng 3D theo hai khối đầu + thân (_shade_form hai elip, đổi sắc nâu đỏ / pha kem như heo), rãnh bóng dưới cằm; cánh bóng theo hướng sáng trên màn hình ở mọi tư thế (_shade_wing). Cánh xoè có lông vũ chi tiết (_feathers, detail): vạch ngăn, đầu lông so le tròn, hàng lông phủ; viền sẫm hơn. Động tác mới 	akeoff / landing / spread (menu "Dang cánh"); cất cánh dùng 	akeoff_until, hạ cánh gắn quirk landing. Hiệu ứng riêng cất / hạ / dang cánh (_burst_fx: vạch gió hình cung rc, lá, chấm sáng dot); đang bay vẫn dùng _wing_fx cũ.
- **Bạch Tuộc:** bỏ chấm quanh miệng, nâng miệng 3,8% (OCT_MOUTH_SHIFT); lặn sâu hơn (half_sink 0,30); xúc tu trên khi lặn dáng chữ U, lấp ló nửa chìm nửa nổi, ngoe nguẩy từng khung (8 khung). Xúc tu hoạt động linh hoạt hơn: 10 khớp (SOFT_SEGMENTS), lively_bends (duỗi / cuộn, hai sóng lệch tần, móc đầu mút đổi hướng), các anim ít khung được lặp lên 6 khung (_more_frames). Lấp lỗ khuyết kín và khe hẹp ở xúc tu (_fill_enclosed, ill_slits).
- **Kiểm thử:** 129 bài, chỉ lỗi 	est_timer_vs_reminder (phụ thuộc giờ). Bài sóng nước hạ ngưỡng 8 -> 5 vì điểm lấp lánh đầu mút tay. Build ở %TEMP%\PenguinPet-fly3d-20261127, selftest đạt, hash exe CF991BAFEB8425FCBCCB6D19B3A17BF12CFC076D3838F09D0A0BAAF8512EB22C; bản cài, portable, PenguinPetSetup.exe, payload đã đồng bộ; dữ liệu 9/9 tệp giữ nguyên. Sao lưu bản trước dist\previous-release-20261127-fly3d-20261127. Chưa quan sát trực tiếp trên desktop thật.
## Phát hành: cánh quạt lông vũ của Cú, hiệu ứng cất / hạ cánh đáng yêu, bụng 3D và tròn (2026-11-28)

- **Cánh Cú:** khi dang ra / bay dùng cánh quạt vẽ riêng (_build_fan, theo ảnh mẫu của người dùng): dải lông mép trước sáng có hàng lông phủ, chín lông dài xoè như nan quạt (hai tông sáng - sẫm, đầu tròn, viền sẫm, càng về mép sau càng ngắn và sẫm), ba hàng lông phủ hình vảy gần gốc. Cánh nằm SAU thân (ehind chứa wing) nên bụng lộ trọn; góc buông tối đa 42° dưới ngang, buông thì co ngắn. Cánh xếp lại giữ kiểu cũ. Bỏ _feathers cũ.
- **Hiệu ứng cất / hạ / dang cánh:** bỏ vạch gió cong; thay bằng mây bụi tròn nhỏ xoè ra hai bên chân, lông vũ bé xíu rụng đung đưa (eather), sao vàng lấp lánh, thỉnh thoảng một chiếc lá. Đang bay vẫn dùng _wing_fx cũ.
- **Bụng Cú:** thân dưới tròn hơn (_round_lower_body start .60, ext .24); chấm lông xếp theo mặt cầu (dày dần, nhỏ dần về mép), bóng 4 nấc từ lõi sáng tới rìa tối kèm vòng tối sát viền, đổi sắc như heo / cánh cụt.
- **Tốc độ dựng khung:** _drop_small_blobs dựng lại từ lõi bằng numpy, _fill_enclosed không dùng floodfill, ill_slits chỉ xử lý vùng chứa hình.
- **Kiểm thử:** 129 bài đạt (test cánh / thân / chân gắp bạn được viết lại cho khớp cánh quạt nằm sau thân). Build ở %TEMP%\PenguinPet-wing3-20261128, selftest đạt, hash exe D89A30130FC767166E2B4EB49D6902C20B123B79425914CA425F13169086A4A0; bản cài, portable, PenguinPetSetup.exe, payload đã đồng bộ, dữ liệu 9/9 tệp giữ nguyên. Sao lưu bản trước dist\previous-release-20261128-wing3. Chưa quan sát trực tiếp trên desktop thật.
## Phát hành: Cú làm lại theo ảnh tham khảo mới (2026-11-28)

- Cú dựng lại từ 10 ảnh mẫu (tools/owl_refs, tools/owl_art.py): thân, cánh khép, màu lông cam hơn; cánh xoè theo 7 giai đoạn ảnh (13, 18, 12, 16, 11, 14, 17), cất cánh / hạ cánh 8 khung, dang cánh 12 khung, bay 8 khung; hiệu ứng bay giữ nguyên. Kiểm thử 129 bài đạt, selftest đạt, hash exe BA51B177B2C62F0B21035D95B84363A3A7BC3F4C81B63DFB2AE19B96429C2EFB. Bản cài, portable, PenguinPetSetup.exe, payload đã đồng bộ; dữ liệu bản cài giữ nguyên. Sao lưu bản trước dist\previous-release-20261128-newowl, ảnh/lớp cú cũ ở E:\PenguinPet_backup_owl_20261128. Chưa quan sát trực tiếp trên desktop thật.

## Phát hành: cú mũm mĩm, thân chính cùng khuôn heo / cánh cụt (2026-11-28)

- Thân cú (đầu + thân, bỏ tai / cánh) nới theo mặt nạ thân chung của heo (rig_build.fatten_to_mold, FX 1,12 trong tools/owl_art.py); cánh nằm trước thân như tay heo. Kiểm thử 129 bài đạt, selftest đạt. Sao lưu bản trước dist\previous-release-20261128-chubby.

## Phát hành: sửa cánh cú, lấp khe thân bạch tuộc, bo góc tay, bổ sung thoại (2026-11-28)

- Cú: đa giác cắt cánh nới theo hệ số nới ngang (rig_build._widen_spec), dò đồng tử bằng cụm liền kề. Bạch tuộc: lấp khe hẹp bên sườn thân (fill_row_gaps), bo góc nối tay (round_corner). Thêm thoại cho cú và bạch tuộc (messages._more). Selftest đạt. Sao lưu bản trước dist\previous-release-20261128-fixes.

## Phát hành: khôi phục thân cú đã duyệt, chỉ cắt lại cánh (2026-11-28)

- Lỗi: dòng mold=True bị nuốt vào comment khi thêm xscale nên thân cú mất bước nới theo khuôn. Đã sửa; thân và chân cú giống hệt bản đã duyệt (so từng điểm ảnh), chỉ lớp cánh được cắt lại theo đa giác nới ngang (rig_build._widen_spec chỉ áp cho cánh, điểm ảnh rơi vào khe vai giao cho cánh). Sao lưu bản trước dist\previous-release-20261128-bodyfix.

## Phát hành: cắt lại đỉnh cánh cú ở vai (2026-11-28)

- Đỉnh cánh cắt theo đúng viền bậc thang trong ảnh mẫu (polygon_fx), cánh phủ lại đầu nhọn của miếng vá thân ở vai (shoulder_cover); thân và chân giữ nguyên từng điểm ảnh so với bản đã duyệt. Sao lưu bản trước dist\previous-release-20261128-shoulder.
