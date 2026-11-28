"""Nhận ra ứng dụng / trang web bạn vừa mở (Facebook, YouTube, ChatGPT, Claude, Teams, SoundCloud, thư mục...)
và cho các pet phản ứng: mỗi bạn một câu nói + một điệu bộ riêng theo tính cách."""

BROWSERS = ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "coccoc.exe", "vivaldi.exe", "browser.exe")


def identify(title, proc, cls=""):
    """title đã hạ chữ thường. -> khoá ứng dụng hoặc None."""
    t = title or ""
    p = (proc or "").lower()
    web = p in BROWSERS
    if p == "explorer.exe" and cls == "CabinetWClass":
        return "folder"
    if p in ("teams.exe", "ms-teams.exe", "msteams.exe") or "microsoft teams" in t:
        return "teams"
    if p in ("zoom.exe",) or "zoom meeting" in t or "meet -" in t or "google meet" in t:
        return "zoom"
    if p == "spotify.exe" or "spotify" in t or "youtube music" in t:
        return "spotify"
    if "soundcloud" in t:
        return "soundcloud"
    if web or p in ("claude.exe", ""):
        if "chatgpt" in t:
            return "chatgpt"
        if "claude" in t:
            return "claude"
    if p == "claude.exe":
        return "claude"
    if "netflix" in t:
        return "netflix"
    if "tiktok" in t:
        return "tiktok"
    if "youtube" in t:
        return "youtube"
    if "facebook" in t or "messenger" in t:
        return "facebook"
    if "gmail" in t or "hộp thư đến" in t or "inbox" in t and web:
        return "gmail"
    if "github" in t:
        return "github"
    if p == "zalo.exe" or (web and "zalo" in t):
        return "zalo"
    if any(k in t for k in ("shopee", "lazada", "tiki", "tiktok shop", "sendo")):
        return "shopping"
    if p in ("code.exe", "cursor.exe", "devenv.exe", "pycharm64.exe") or "visual studio" in t:
        return "vscode"
    if p in ("winword.exe", "excel.exe", "powerpnt.exe") or any(k in t for k in ("google docs", "google sheets", "google slides")):
        return "office"
    return None


# act = (trạng thái, số giây, hiệu ứng); group=True: cả hội cùng phản ứng; jump=True: một bạn nhảy/bay/lặn lên cửa sổ đó
REACT = {
    "facebook": dict(act=("sit", 8, None), lines={
        "penguin": ["Lướt Facebook hoài! Việc đâu hả?!", "Hứ! Đừng lướt lâu quá nha!"],
        "pig": ["Ụt ịt! Có ai đăng món ăn ngon không?", "Facebook! Cho Heo xem ảnh đồ ăn với!"],
        "owl": ["Ú u... lướt tin tức hả... mình ngủ nhé.", "Ngáp... đừng cãi nhau trên mạng nha."],
        "octopus": ["Nhớ bấm like... mỗi like một xu nhé!", "Facebook có bán hàng không? Mình muốn săn giá rẻ!"]}),
    "youtube": dict(act=("sit", 12, None), group=True, lines={
        "penguin": ["Xem YouTube hả?! Bỏ qua quảng cáo mau!", "Hứ! Quảng cáo nữa là mình phẫn nộ đấy!"],
        "pig": ["Ụt ịt! Có video nấu ăn không? Cho Heo xem!", "Xem gì thế? Chia Heo một góc nhé!"],
        "owl": ["Ú u... xem video là ngủ gật mất.", "Bật nhạc nền êm êm cho mình ngủ nhé..."],
        "octopus": ["Video có kho báu không? Cho mình coi!", "Kênh nào thế? Có xu thưởng không?"]}),
    "chatgpt": dict(act=("think", 5, None), lines={
        "penguin": ["Hứ! AI thông minh hơn mình à?! Hỏi nó đi!", "Hỏi ChatGPT đi, nhưng mình vẫn giỏi hơn!"],
        "pig": ["Ụt ịt! Hỏi nó công thức gà rán đi!", "Cho Heo hỏi ké: món nào ngon nhất?"],
        "owl": ["Ú u... cứ hỏi đi, mình ngủ trước nhé.", "AI trả lời hộ rồi thì mình đỡ phải nghĩ..."],
        "octopus": ["AI có giữ xu hộ không nhỉ? Hỏi thử xem!", "Hỏi nó cách kiếm thêm xu giùm mình!"]}),
    "claude": dict(act=("think", 5, "heart"), lines={
        "penguin": ["Claude à? Hừ... bạn này giỏi đấy!", "Hỏi Claude đi! Nhưng đừng quên mình nhé!"],
        "pig": ["Ụt ịt! Claude biết nấu ăn không?", "Cho Heo hỏi ké một câu!"],
        "owl": ["Ú u... có Claude làm việc giỏi, mình nghỉ nhé.", "Có Claude giúp thì mình yên tâm ngủ..."],
        "octopus": ["Claude có bán xu không?", "Bạn này lịch sự thật! Mình quý!"]}),
    "teams": dict(act=("sit", 20, None), group=True, jump=True, lines={
        "penguin": ["Suỵt... họp! Mình im lặng đây!", "Họp hả? Ai làm ồn là mình phẫn nộ!"],
        "pig": ["Ụt ịt... họp lâu thì nhớ ăn nhẹ nhé.", "Suỵt... Heo ngồi yên."],
        "owl": ["Ú u... họp... mình ngủ gật nhé... suỵt.", "Họp dài thì cứ gật gù, mình đồng cảm."],
        "octopus": ["Họp có chia xu không? Suỵt...", "Mình ngồi im, ghi nhớ giùm bạn!"]}),
    "zoom": dict(act=("sit", 20, None), group=True, lines={
        "penguin": ["Họp Zoom hả? Mình im lặng!", "Suỵt! Bật mic đúng lúc nhé!"],
        "pig": ["Ụt ịt... họp Zoom... đừng tắt mic lúc Heo ăn nhé.", "Suỵt... Heo ngồi yên."],
        "owl": ["Ú u... họp... ngáp... suỵt.", "Nhớ tắt mic khi ngáp nhé!"],
        "octopus": ["Họp có hoa hồng không? Suỵt...", "Mình ngồi canh giờ họp giùm!"]}),
    "soundcloud": dict(act=("dance", 10, "note"), group=True, lines={
        "penguin": ["Nhạc đây rồi! Hứ... nhảy thôi!", "SoundCloud! Mở to lên!"],
        "pig": ["Ụt ịt! Nhạc hay quá, nhảy thôi!", "Lắc lư theo nhạc nào!"],
        "owl": ["Ú u... nhạc êm quá... mình lắc lư chút.", "Nhạc nhẹ nhàng thế này ngủ ngon lắm..."],
        "octopus": ["Tám tay nhảy theo nhạc nè!", "Nhạc hay quá, thưởng mình xu nhé!"]}),
    "spotify": dict(act=("dance", 10, "note"), group=True, lines={
        "penguin": ["Spotify! Bật bài hay hay vào!", "Hứ! Nhạc dở là mình phẫn nộ đấy!"],
        "pig": ["Ụt ịt! Nhạc lên, Heo nhảy!", "Bài này hay! Lắc lư nào!"],
        "owl": ["Ú u... nhạc êm... mình gật gù.", "Cho mình nghe bài ru ngủ nhé..."],
        "octopus": ["Nhạc vào là tám tay cùng múa!", "Bài này đáng một xu!"]}),
    "folder": dict(act=("look", 3, None), jump=True, lines={
        "penguin": ["Mở thư mục hả? Đừng làm lộn xộn đấy!", "Hứ! Sắp xếp file cho gọn nhé!"],
        "pig": ["Ụt ịt! Trong thư mục có đồ ăn không?", "Mở thư mục... có file nào ăn được không?"],
        "owl": ["Ú u... lục tìm file hả... để mình bay lên xem.", "Thư mục nhiều thế... mình lười tìm giùm."],
        "octopus": ["Thư mục! Chắc có kho báu giấu trong đó!", "Cho mình lục thử xem có xu không!"]}),
    "gmail": dict(act=("think", 4, None), lines={
        "penguin": ["Thư mới hả?! Đừng để mình bực vì spam nhé!", "Hứ! Trả lời thư nhanh lên!"],
        "pig": ["Ụt ịt! Có thư mời ăn tiệc không?", "Gmail! Có phiếu giảm giá đồ ăn không?"],
        "owl": ["Ú u... thư hả... để mai trả lời nhé...", "Ngáp... thư nào gấp thì gọi mình dậy."],
        "octopus": ["Thư có chuyển xu không? Mở thử đi!", "Gmail! Nhớ lưu thư quan trọng vào kho!"]}),
    "github": dict(act=("sit", 8, None), lines={
        "penguin": ["GitHub hả? Ít bug thôi đấy!", "Hứ! Commit đàng hoàng vào!"],
        "pig": ["Ụt ịt! Code có chạy được... không ăn được thôi!", "GitHub! Có repo nấu ăn không?"],
        "owl": ["Ú u... code... mình ngủ canh bug nhé.", "Merge xong gọi mình dậy..."],
        "octopus": ["Repo nào nhiều sao thế? Mình muốn gom!", "Mỗi sao là một xu nhé!"]}),
    "zalo": dict(act=("look", 3, None), lines={
        "penguin": ["Zalo hả? Ai nhắn mà bạn cười thế?!", "Hứ! Trả lời tin nhắn rồi làm việc tiếp!"],
        "pig": ["Ụt ịt! Có ai rủ đi ăn không?", "Zalo! Cho Heo xem hình món ăn nào!"],
        "owl": ["Ú u... nhắn tin hả... đừng ồn nhé.", "Ngáp... nhắn lâu thế..."],
        "octopus": ["Tin nhắn gì thế? Có ai chuyển khoản không?", "Zalo! Có nhóm chia xu không?"]}),
    "shopping": dict(act=("happy", 4, "star"), group=True, lines={
        "penguin": ["Mua sắm hả?! Đừng tiêu hoang đấy!", "Hứ! Giá thế mà dám bán?!"],
        "pig": ["Ụt ịt! Mua đồ ăn vặt đi!", "Có combo đồ ăn không?"],
        "owl": ["Ú u... mua gì cũng được, đừng đánh thức mình.", "Ngáp... nhớ xem đánh giá nhé."],
        "octopus": ["Săn sale thôi! Mình mê nhất khoản này!", "Giảm giá! Tám tay cùng giành!"]}),
    "vscode": dict(act=("sit", 10, None), lines={
        "penguin": ["Đang code hả? Ít bug thôi nhé!", "Hứ! Code đàng hoàng vào!"],
        "pig": ["Ụt ịt! Code xong thì đi ăn nhé!", "Heo ngồi canh bug cho bạn!"],
        "owl": ["Ú u... code... mình ngủ canh bug nhé.", "Lưu file thường xuyên đó..."],
        "octopus": ["Code xong có thưởng xu không?", "Mỗi bug sửa được là một xu!"]}),
    "office": dict(act=("sit", 8, None), lines={
        "penguin": ["Làm văn bản hả? Chăm chỉ lên!", "Hứ! Lưu file đi trước khi mất!"],
        "pig": ["Ụt ịt! Làm việc xong nhớ nghỉ ăn!", "Bạn chăm chỉ ghê, Heo thương!"],
        "owl": ["Ú u... làm việc đi, mình nghỉ nhé.", "Ngáp... nhớ nghỉ mắt đó."],
        "octopus": ["Bảng tính hả? Đếm xu giùm mình nhé!", "Số liệu ơi, về kho của mình!"]}),
    "tiktok": dict(act=("dance", 6, "note"), lines={
        "penguin": ["TikTok hả?! Lướt hoài là mình phẫn nộ!", "Hứ! Xem một lúc thôi!"],
        "pig": ["Ụt ịt! Có video ăn uống không?", "TikTok! Heo nhảy theo được!"],
        "owl": ["Ú u... video ngắn... mình ngủ gật mất.", "Đừng lướt thâu đêm nhé..."],
        "octopus": ["Video bán hàng hả? Mình muốn xem giá!", "Tám tay nhảy theo trend!"]}),
    "netflix": dict(act=("sit", 15, None), group=True, lines={
        "penguin": ["Netflix hả? Mình xem cùng! Đừng spoil!", "Hứ! Phim hay thì mình mới bình tĩnh!"],
        "pig": ["Ụt ịt! Xem phim phải có bắp rang!", "Phim hay không? Cho Heo ngồi cạnh!"],
        "owl": ["Ú u... xem phim... mình ngủ gật cùng bạn.", "Phim dài thì mình ngủ trước nhé."],
        "octopus": ["Phim có cảnh kho báu không? Mình xem!", "Xem phim nhớ chia mình bắp rang!"]}),
}
