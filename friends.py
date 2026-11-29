"""Hội bạn thân: chim cánh cụt (pet chính), heo và cú lười (bạn đồng hành) chơi với nhau từng đôi một.

Mỗi "cảnh" là một generator: yield <số giây> để chờ, hoặc yield ("until", điều_kiện, tối_đa_giây).
Trong lúc diễn cảnh, hai pet tham gia bị "khoá" (social=True) nên không tự chọn việc khác; kết thúc/hỏng cảnh thì
thả cả hai về hành vi bình thường. Câu thoại dùng {b} = tên người đối diện.
"""
import random
import re
import sys
import time

from PyQt5 import QtCore

import appfinder
import appreact
import winutil

NAMES = {"penguin": "Cánh Cụt", "pig": "Heo", "owl": "Cú", "octopus": "Bạch Tuộc"}
FLAGS = {"penguin": "friend_penguin", "pig": "friend", "owl": "friend_owl", "octopus": "friend_octopus"}          # khoá bật/tắt trong cài đặt của pet chính
NEEDS = {"flyshow": "owl", "wake": "owl", "argue": "penguin", "calm": "penguin", "diveseek": "octopus",
         "splash": "octopus", "heist": "octopus", "snatch": "octopus", "carry": "owl", "surf": "octopus",
         "slideride": "penguin", "rollride": "pig"}     # cảnh cần loài nào tham gia

FRIEND_MENU = [
    ("Chào nhau", "greet"), ("Ôm nhau", "hug"), ("Đập tay", "high_five"), ("Đuổi bắt", "chase"),
    ("Nhảy múa cùng nhau", "dance"), ("Tám chuyện", "chat"), ("Chia nhau đồ ăn", "share"),
    ("Ngủ chung", "nap"), ("Cõng nhau (leo lên đầu)", "ride"),
    ("Chơi bóng chung", "ball"), ("Trốn tìm cùng nhau", "hideseek"),
    ("Cú bay lượn cho bạn xem", "flyshow"), ("Đánh thức cú lười", "wake"),
    ("Cãi nhau rồi làm lành", "argue"),
    ("Trốn tìm dưới nước", "diveseek"), ("Tạt nước", "splash"), ("Cướp đồ ăn", "heist"),
    ("Cú gắp bay cùng", "carry"), ("Bạch tuộc cõng lướt nước", "surf"),
    ("Cánh cụt cõng trượt băng", "slideride"), ("Heo cõng lăn tròn", "rollride"),
]

READY_STATES = ("idle", "walk", "run", "sit", "look", "wave", "think", "stretch", "happy", "laugh", "peck")

GREET = {
    "penguin": ["{b} ơi! Mình tới chơi nè!", "Chào bạn {b}!", "{b} ơi, mình nhớ bạn quá!"],
    "pig": ["Ụt ịt! {b} ơi!", "Ủn ỉn! Bạn tới rồi!", "Mình đang đợi bạn nè!"],
    "owl": ["{b} ơi... mình tới chơi nè, từ từ thôi nha.", "Chào {b}... ngáp...", "Ú u~ {b} ơi!"],
}
REPLY = {
    "penguin": ["Chào {b}! Hôm nay vui không?", "Mình cũng nhớ bạn lắm!", "Hihi, gặp bạn là vui rồi!"],
    "pig": ["Ụt ịt! Vui lắm luôn!", "Ủn ỉn~ chơi cùng mình đi!", "Chào {b}! Ụt ịt!"],
    "owl": ["Ừ chào... mình đang buồn ngủ...", "Ú u, chào {b}!", "Chào... nhưng đừng bắt mình chạy nhé!"],
}
HUG = {
    "penguin": ["Ôm cái nào!", "Lại đây, mình ôm {b}!"],
    "pig": ["Ôm chặt nè~ ủn ỉn!", "{b} ấm quá!"],
    "owl": ["Ôm đi... êm ghê, mình ngủ luôn đây.", "Ú u~ ôm cái nào."],
}
CHASE_RUN = {"penguin": ["Bắt mình đi nè!", "Chạy thôi!"], "pig": ["Ụt ịt! Bắt mình đi!", "Bắt được thì mình chia đồ ăn!"],
             "owl": ["Bắt mình đi... mình bay!", "Chạy gì, bay luôn cho nhanh!"]}
CHASE_GO = {"penguin": ["Đứng lại đó nha!", "Mình đuổi tới nơi!"], "pig": ["Ủn ỉn! Chờ mình với!", "Đứng lại đóooo!"],
            "owl": ["Lười đuổi lắm... nhưng thôi!", "Mình bay tới bắt đây!"]}
CHASE_TIRED = {"penguin": ["Hộc hộc... mệt quá...", "Phù... mình chịu thua!"],
               "pig": ["Hộc hộc... Heo hết hơi rồi...", "Ụt ịt... chạy không nổi nữa..."],
               "owl": ["Hộc... bay mệt rồi...", "Ú u... để mình nằm một lát..."]}
CHASE_CAUGHT = {"penguin": ["Bắt được rồi nha!", "Hihi, tới lượt bạn!"], "pig": ["Bắt được rồi! Ụt ịt!", "Tới lượt bạn chạy nè!"],
                "owl": ["Bắt được rồi... giờ cho mình ngủ nhé?", "Tới lượt {b} chạy nè... mình nghỉ."]}
DANCE = {"penguin": ["Nhảy cùng mình nào!", "La la la~"], "pig": ["Ủn ỉn! Nhạc lên!", "Lắc lư lắc lư!"],
         "owl": ["Nhảy... một chút thôi nha...", "Lắc lư... hự..."]}
HIGH5 = {"penguin": ["Đập tay nào!", "Yeah!"], "pig": ["Ụt ịt! Yeah!!", "Đập tay cái bốp!"],
         "owl": ["Đập tay... nhẹ nhẹ thôi...", "Ú u! Bốp!"]}
NAP_ASK = {"penguin": ["Mình buồn ngủ rồi... ngủ chung nha?", "Mình với bạn cùng chợp mắt nhé?"],
           "pig": ["Ừm... ngủ chung thì ấm lắm~", "Ụt ịt... buồn ngủ ghê..."],
           "owl": ["Ngủ chung đi {b}! Mình chờ câu này cả ngày rồi!", "Ngủ thôi... zzz"]}
NAP_WAKE = {"penguin": ["Ngủ đã quá~", "Dậy rồi! Ngáp..."], "pig": ["Ụt ịt... dậy rồi!", "Ngủ ngon ghê, đói rồi nè!"],
            "owl": ["Ngáp... mới có chút xíu mà...", "Ú u... cho mình ngủ thêm..."]}
SHARE = {"penguin": ["Mình có đồ ăn nè, chia nhau nhé!", "{b} ơi, ăn chung nào!"],
         "pig": ["Ủn ỉn! Có đồ ăn kìa!", "Chia mình phần to nha!"],
         "owl": ["Có đồ ăn nè... ai đút cho mình không?", "Mình có đồ ăn... nhưng lười bóc..."]}
SHARE_END = {"penguin": ["Ngon nhỉ? Ăn chung vui hơn!", "Cảm ơn {b} nha!"],
             "pig": ["Ngon nhất quả đất! Ụt ịt!", "Ăn xong rồi, mình lại đói..."],
             "owl": ["Ăn xong rồi... buồn ngủ ghê.", "Cảm ơn {b}... giờ ngủ trưa nhé."]}
RIDE_ASK = {"penguin": ["{b} ơi, cho mình leo lên đầu bạn nhé?"], "pig": ["{b} ơi, ngồi lên đầu mình đi!"],
            "owl": ["{b} ơi... cho mình ké lên đầu bạn nhé, lười đi bộ lắm!"]}
RIDE_OK = {"penguin": ["Được thôi! Ngồi cho chắc nha!"], "pig": ["Được thôi! Ngồi cho chắc nha!"],
           "owl": ["Ừ, lên đi!"]}
RIDE_R = {"penguin": ["Cao quá! Nhìn được cả màn hình!", "{b} đi nhanh lên nào!", "Wheee! Thích quá!"],
          "pig": ["Ủn ỉn! Cao quá!", "Đi nhanh lên nào!"],
          "owl": ["Ú u~ êm quá, mình ngủ nhé...", "Cảm ơn {b}, đỡ phải đi bộ!", "Bay thì mệt, đi bộ thì mỏi, cưỡi là nhất!"]}
RIDE_C = {"penguin": ["Hự... bạn nặng đó nha!", "Mình lạch bạch hết tốc lực nè!", "Đừng ngủ gật trên đầu mình!"],
          "pig": ["Ụt ịt, bạn nặng ghê!", "Ủn ỉn, mình đi hết tốc lực rồi nè!", "Đừng ngủ trên đầu mình chứ!"],
          "owl": ["Ú u... mình cõng được là may rồi!"]}
RIDE_END = {"penguin": ["Xuống thôi! Cảm ơn {b}!"], "pig": ["Phù, mỏi cổ quá! Ụt ịt!"], "owl": ["Xuống thôi... cảm ơn {b}!"]}
GUARD = {"penguin": ["Suỵt... {b} đang ngủ, mình canh cho."], "pig": ["Suỵt... {b} đang ngủ ngon, mình ngồi canh."],
         "owl": ["Suỵt... {b} đang ngủ... mình cũng ngủ cạnh luôn."]}
GUARD_WAKE = {"penguin": ["Dậy rồi hả {b}?"], "pig": ["Dậy rồi hả? Ụt ịt, chào buổi sáng!"],
              "owl": ["Dậy rồi hả... mình ngủ gật bên cạnh..."]}
COMFORT_ASK = {"penguin": ["{b} ơi, có sao không?", "Bạn có đau không?"], "pig": ["{b} ơi, bạn ổn không?", "Ụt ịt, có sao không bạn?"],
               "owl": ["{b} ơi, có sao không... mình bay tới đây!"]}
COMFORT_ANS = {"penguin": ["Mình ổn... chỉ chóng mặt thôi!"], "pig": ["Mình không sao... ủn ỉn..."],
               "owl": ["Mình không sao... ú u..."]}
BALL_ASK = {"penguin": ["{b} ơi, chuyền bóng với mình nhé!", "Có bóng nè! Đá qua đá lại nha!"],
            "pig": ["Ụt ịt! Chơi bóng đi!", "Chuyền cho mình với!"],
            "owl": ["Chơi bóng hả... đá nhẹ nhẹ thôi nha.", "Bóng hả? Mình đứng yên, bóng tự tới nha!"]}
BALL_TALK = {"penguin": ["Bắt lấy nè!", "Chuyền đẹp chưa?", "Sút!", "{b} đỡ nha!"],
             "pig": ["Ụt ịt! Đỡ được rồi!", "Ủn ỉn! Chuyền lại nè!", "Húc bóng giỏi chưa?", "Bóng tới!"],
             "owl": ["Ú u, bóng tới...", "Lười đá... nhưng thôi!", "Ngáp... chuyền đi!"]}
BALL_END = {"penguin": ["Chơi bóng vui quá! Mình chuyền được {n} lần!"], "pig": ["Ụt ịt! {n} lần chuyền! Giỏi chưa?"],
            "owl": ["Mệt rồi... {n} lần chuyền... ngủ thôi."]}
HIDE_ASK = {"penguin": ["Mình trốn nha! {b} nhắm mắt đếm tới 5!", "Trốn tìm nhé! Đếm đi {b}!"],
            "pig": ["Ủn ỉn! Mình trốn nha! Bạn đếm đi!", "Trốn tìm! Bạn nhắm mắt lại nào!"],
            "owl": ["Trốn tìm hả... mình trốn gần thôi nha...", "Ú u, đếm đi {b}, mình lười chạy xa!"]}
HIDE_SEEK = {"penguin": ["Mình tìm nè! {b} ơi, ở đâu rồi?", "Hừm... {b} trốn kỹ ghê...", "{b} ơi, ra đi mà!"],
             "pig": ["{b} ơi! Trốn đâu rồi?", "Ủn ỉn... bạn đâu rồi?", "Heo ngửi thấy mùi gì đó... ở đâu nhỉ?"],
             "owl": ["{b} ơi... ra đi mà... mình lười tìm...", "Hự... ở đâu nhỉ..."]}
HIDE_FOUND = {"penguin": ["Tìm thấy {b} rồi!", "Ha! Bắt được rồi!"], "pig": ["Tìm thấy rồi! Ụt ịt!", "{b} đây rồi!"],
              "owl": ["Thấy rồi... cuối cùng cũng xong!"]}
HIDE_POP = {"penguin": ["Hú hú! Mình ở đây nè!", "Bị phát hiện rồi! Hihi!"], "pig": ["Ụt ịt! Hú! Bị bắt rồi!", "Ủn ỉn! Mình ở đây!"],
            "owl": ["Hú... bị bắt rồi... ngáp."]}
DRAG_WORRY = {"penguin": ["Ê! Đừng bắt bạn {b} của mình!", "{b} ơi! Cố lên!"],
              "pig": ["Ụt ịt! Thả {b} ra!", "{b} ơi!"], "owl": ["Ú! Đừng bắt {b}!"]}
FLY_ASK = {"penguin": ["{b} ơi, bay cho mình xem đi!"], "pig": ["{b} ơi, bay đi, Heo muốn xem!"]}
FLY_OK = ["Hự... được rồi, bay một lần thôi nhé!", "Ú u~ xem này!"]
FLY_CHEER = {"penguin": ["Wow! Bạn bay giỏi quá!", "Bay cao nữa đi!"], "pig": ["Ụt ịt! Bay đẹp quá!", "{b} giỏi quá!"]}
FLY_END = ["Hộc hộc... mệt rồi... ngủ đây.", "Xong rồi nha... đừng nhờ nữa!"]
WAKE_ASK = {"penguin": ["{b} ơi, dậy chơi đi!"], "pig": ["{b} ơi dậy đi! Ủn ỉn!"]}
WAKE_GRUMBLE = ["Hự... năm phút nữa...", "Đừng làm phiền... ú u...", "Mình mới ngủ có chút xíu..."]
WAKE_GIVEUP = {"penguin": ["Thôi được, để bạn ngủ vậy...", "Lười thật sự luôn..."], "pig": ["Ụt ịt... lười ghê!", "Thôi mình đi chơi một mình!"]}

# Các cuộc trò chuyện: ("penguin"|"pig"|"owl", câu nói). Chọn cuộc có đúng hai vai của hai bạn.
CHATS = [
    [("penguin", "Heo ơi, hôm nay bạn ăn gì chưa?"), ("pig", "Ăn rồi... nhưng mình vẫn đói! Ụt ịt."),
     ("penguin", "Bạn lúc nào cũng đói hết à?"), ("pig", "Đói là trạng thái tự nhiên của heo mà!")],
    [("pig", "Cánh Cụt ơi, bạn có lạnh không?"), ("penguin", "Không đâu, mình là chim vùng lạnh mà!"),
     ("pig", "Vậy mình ôm bạn cho ấm thêm nhé."), ("penguin", "Ừ! Hai đứa mình ấm áp ghê!")],
    [("penguin", "Bạn biết không, màn hình này là nhà mình đó."), ("pig", "Ủn ỉn, nhà mình luôn! Mình thích lấy cửa sổ làm sàn nhà."),
     ("penguin", "Cùng giữ nhà cho bạn chủ nhé!"), ("pig", "Hứa luôn!")],
    [("pig", "Mình nghĩ tới gà rán suốt từ sáng..."), ("penguin", "Mình thì nghĩ tới cá."),
     ("pig", "Cá nhạt lắm, gà rán ngon hơn!"), ("penguin", "Mỗi đứa một khẩu vị, nhưng đều ngon cả!")],
    [("penguin", "Dạo này bạn tròn hơn rồi đó nha!"), ("pig", "Hừ! Tròn mới là dễ thương!"),
     ("penguin", "Ừ, tròn dễ thương thiệt..."), ("pig", "Hihi, bạn cũng tròn xoe còn gì!")],
    [("pig", "Suỵt, mình kể bí mật nhé... mình hay lén ngửi biểu tượng desktop."), ("penguin", "Thật hả? Mình cũng lén đứng lên chúng!"),
     ("pig", "Hai đứa mình giống nhau ghê!"), ("penguin", "Bạn thân mà!")],
    [("penguin", "Bạn chủ đang làm việc chăm chỉ ghê."), ("pig", "Mình sẽ không làm ồn đâu... ụt ịt..."),
     ("penguin", "Giỏi lắm, im lặng nha!"), ("pig", "Nhưng im lặng thì đói lắm...")],
    [("pig", "Đố bạn: con gì mũm mĩm, màu hồng, thích ăn?"), ("penguin", "Bạn chứ ai!"),
     ("pig", "Đúng rồi! Giỏi quá, thưởng một miếng bánh!"), ("penguin", "Hahaha, mình ăn giùm bạn nhé!")],
    [("penguin", "Cú ơi, sao bạn ngủ hoài vậy?"), ("owl", "Ngủ là nghệ thuật... ú u..."),
     ("penguin", "Nhưng bạn biết bay mà, sao không bay chơi?"), ("owl", "Bay mệt lắm... đi bộ cũng mệt... nằm là nhất.")],
    [("owl", "Cánh Cụt ơi, bạn không biết bay hả?"), ("penguin", "Không, nhưng mình bơi giỏi lắm!"),
     ("owl", "Vậy mình bay, bạn bơi, mình ngủ..."), ("penguin", "Bạn lúc nào cũng quay về chuyện ngủ!")],
    [("penguin", "Cú ơi, mình rủ bạn chơi đuổi bắt nhé?"), ("owl", "Chơi thì chơi... nhưng mình đứng yên, bạn chạy tới đây."),
     ("penguin", "Thế đâu phải đuổi bắt!"), ("owl", "Ú u... thì đuổi bắt kiểu đứng yên.")],
    [("owl", "Từ trên cao mình thấy hết, kể cả hộp bánh trên bàn..."), ("penguin", "Thật hả? Bánh gì thế?"),
     ("owl", "Bánh quy... mà mình lười đi lấy."), ("penguin", "Để mình lấy, chia đôi nhé!")],
    [("pig", "Cú ơi, bạn cõng Heo bay đi!"), ("owl", "Heo nặng quá, cú lười bay thêm..."),
     ("pig", "Ụt ịt, bạn cũng tròn ú chứ bộ!"), ("owl", "Ú u... hai đứa mình tròn ngang nhau.")],
    [("owl", "Heo ơi, hôm nay bạn ăn gì?"), ("pig", "Gà rán! Còn bạn?"),
     ("owl", "Mình chưa ăn... lười đi kiếm."), ("pig", "Mình chia nửa cho! Ủn ỉn!")],
    [("pig", "Cú ơi, dậy chơi đi, Heo chán!"), ("owl", "Năm phút nữa thôi..."),
     ("pig", "Bạn nói câu đó từ sáng rồi!"), ("owl", "Thế thì năm phút nữa tiếp...")],
    [("owl", "Hai đứa mình thi xem ai ngủ lâu hơn nhé?"), ("pig", "Ủn ỉn! Heo thắng chắc!"),
     ("owl", "Thua cũng được, miễn được ngủ..."), ("pig", "Bạn lười thật sự luôn!")],
]


# ---- Cánh Cụt PHẪN NỘ: lời thoại cáu kỉnh (vẫn thương bạn, chỉ hay cáu) ----
GREET["penguin"] = ["Hứ! {b} tới làm gì đấy?!", "Ê {b}! Đến muộn rồi đấy!", "Ừ chào... đừng có làm mình bực nhé!"]
REPLY["penguin"] = ["Hừ! Chào thì chào, đừng nhìn mình!", "Hôm nay mình đang rất, RẤT bực đấy!", "Gì? Muốn gì hả?!"]
HUG["penguin"] = ["Ôm thì ôm... đừng kể ai nhé, hừ!", "Lại đây... không phải mình thích đâu, tại lạnh!"]
CHASE_RUN["penguin"] = ["Có giỏi thì bắt mình đi!", "Chạy thì chạy, hứ!"]
CHASE_GO["penguin"] = ["Đứng lại! Mình sẽ không tha đâu!", "Đừng hòng chạy thoát!"]
CHASE_TIRED["penguin"] = ["Hộc... hộc... CHẠY GÌ NHANH THẾ!", "Hứ! Mình... mình chưa thua đâu... hộc..."]
CHASE_CAUGHT["penguin"] = ["Bắt được rồi! Hứ hứ!", "Thấy chưa! Tới lượt bạn chạy!"]
DANCE["penguin"] = ["Nhảy thì nhảy! Nhưng nhảy cho ra hồn!", "Hứ, nhạc dở thế... thôi nhảy!"]
HIGH5["penguin"] = ["Đập mạnh vào! Hứ!", "BỐP! Đau tay chưa?!"]
NAP_ASK["penguin"] = ["Mình ngủ đây! Ai làm ồn là mình phẫn nộ đấy!", "Ngủ chung thì ngủ... im lặng!"]
NAP_WAKE["penguin"] = ["Ai... ai đánh thức mình?! ... à thôi hết rồi, hừ.", "Dậy rồi! Đừng có nhìn mình!"]
SHARE["penguin"] = ["Ăn chung thì ăn! Đừng giành phần mình!", "Đồ ăn của mình! ... thôi chia {b} một nửa."]
SHARE_END["penguin"] = ["Hừ... cũng được... ngon đấy.", "Lần sau đừng có giành nữa nhé!"]
RIDE_ASK["penguin"] = ["{b}! Cúi đầu xuống! Mình leo lên!", "Cho mình ngồi lên đầu! Không được cãi!"]
RIDE_OK["penguin"] = ["Lên thì lên! Nặng là mình phẫn nộ đấy!"]
RIDE_R["penguin"] = ["Đi nhanh lên! Chậm quá!", "Cao quá... hừ, cũng đẹp đấy!", "Đừng có rung lắc! Mình bực đấy!"]
RIDE_C["penguin"] = ["Hự! Nặng quá! Mình đang RẤT bực!", "Đừng có ngủ gật trên đầu mình!"]
RIDE_END["penguin"] = ["Xuống đây! Hừ... cảm ơn... tí xíu thôi nhé!"]
GUARD["penguin"] = ["Suỵt!!! {b} đang ngủ! Ai làm ồn là mình xử lý!"]
GUARD_WAKE["penguin"] = ["Dậy rồi hả?! Hừ, mình canh mỏi cả chân!"]
COMFORT_ASK["penguin"] = ["Ê! {b}! Có sao không?! Ai làm đấy?! Mình xử lý!", "Ai dám làm {b} ngã?!"]
COMFORT_ANS["penguin"] = ["Mình không sao! Hừ!"]
BALL_ASK["penguin"] = ["Chơi bóng! Thua là mình phẫn nộ đấy!", "Chuyền cho đàng hoàng vào nhé!"]
BALL_TALK["penguin"] = ["Đỡ đi!", "SÚT!!!", "Hứ! Chuyền cái kiểu gì thế!", "Bóng đâu rồi?!"]
BALL_END["penguin"] = ["Hừ! {n} lần chuyền! Lần sau phải hơn nhé!"]
HIDE_ASK["penguin"] = ["Mình trốn! Đếm cho đàng hoàng, không gian lận!", "Trốn tìm! Đếm tới 5, không được nhìn lén!"]
HIDE_SEEK["penguin"] = ["{b}! Ra đây ngay! Mình biết bạn trốn đâu đó!", "Hừ! Trốn kỹ thế... tìm ra là mình phẫn nộ!"]
HIDE_FOUND["penguin"] = ["Thấy rồi! Đồ trốn nhát!", "Bắt được! Hừ!"]
HIDE_POP["penguin"] = ["Hứ! Sao tìm lâu thế hả?!", "Bị phát hiện rồi! Chán thật!"]
DRAG_WORRY["penguin"] = ["Ê! Thả {b} ra ngay! Mình phẫn nộ rồi đấy!", "Ai dám bắt {b}?! Mình đánh đấy!"]
FLY_ASK["penguin"] = ["Cú! Bay lên xem nào, đừng có lười!"]
FLY_CHEER["penguin"] = ["Hừ... bay cũng... cũng đẹp đấy!", "Bay cao nữa đi! Nhanh lên!"]
WAKE_ASK["penguin"] = ["CÚ! DẬY ĐI!", "Cú! Mặt trời lên đến đỉnh đầu rồi! Dậy!"]
WAKE_GIVEUP["penguin"] = ["Hứ! LƯỜI QUÁ ĐI! Mình bực rồi đấy!"]

ARGUE_START = {"penguin": ["{b}! Mình có chuyện cần nói với bạn đấy!", "Này {b}! Ai cho bạn làm thế hả?!",
                           "{b}! Bạn dám lấy đồ ăn của mình hả?!"]}
ARGUE_REPLY = {"pig": ["Ụt ịt?! Mình có làm gì đâu!", "Heo không biết gì hết!", "Ủn ỉn! Bạn nhầm rồi!"],
               "owl": ["Ú u... mình đang ngủ mà...", "Hự... mình lười lắm, đâu có làm gì...", "Ngáp... bạn nói gì cơ?"]}
ARGUE_ESC = {"penguin": ["MÌNH PHẪN NỘ! PHẪN NỘ!!", "Bạn... bạn... HỨ!!!", "ĐỪNG CÓ CHỐI! MÌNH THẤY HẾT!"]}
ARGUE_SORRY = {"pig": ["Ụt ịt... xin lỗi mà... chia bạn miếng gà rán nè!", "Ủn ỉn... Heo xin lỗi... đừng giận nữa!"],
               "owl": ["Ú u... xin lỗi, đừng giận nữa nhé...", "Hự... thôi mình xin lỗi, cho mình ngủ nhé..."]}
ARGUE_END = {"penguin": ["Hừ... thôi được, tha cho lần này!", "Lần sau mà thế nữa là mình PHẪN NỘ gấp đôi đấy!"]}
CALM_ASK = {"pig": ["Ụt ịt... bình tĩnh nào {b}, mình chia bánh nè!", "Ủn ỉn, {b} ơi, hít thở sâu nào!"],
            "owl": ["Ú u... {b} ơi, nguôi giận đi... ngủ một chút là hết.", "Hự... {b} bình tĩnh nào... mình ngồi cạnh đây."]}
CALM_ANS = {"penguin": ["Hừ... thôi được... nhưng mình vẫn bực!", "Hít... thở... hừ... đỡ hơn rồi."]}

_PEN_LINES = {
    "Heo ơi, hôm nay bạn ăn gì chưa?": "Heo! Hôm nay bạn ăn gì rồi hả?! Có phần mình không?!",
    "Bạn lúc nào cũng đói hết à?": "Bạn lúc nào cũng đói là sao hả?! Hứ!",
    "Không đâu, mình là chim vùng lạnh mà!": "Không! Mình là chim vùng lạnh, đừng hỏi linh tinh!",
    "Ừ! Hai đứa mình ấm áp ghê!": "Hừ... thôi được... ấm thật đấy.",
    "Bạn biết không, màn hình này là nhà mình đó.": "Này! Màn hình này là NHÀ MÌNH, đừng có làm bẩn!",
    "Cùng giữ nhà cho bạn chủ nhé!": "Cùng canh nhà! Ai lạ vào là mình phẫn nộ!",
    "Mình thì nghĩ tới cá.": "Mình thì nghĩ tới cá! Ai ăn cá của mình là xong đời!",
    "Mỗi đứa một khẩu vị, nhưng đều ngon cả!": "Hừ, mỗi đứa một khẩu vị! Đừng có chê cá!",
    "Dạo này bạn tròn hơn rồi đó nha!": "Dạo này bạn tròn ra rồi đó nha! Hừ!",
    "Ừ, tròn dễ thương thiệt...": "Hừ... ừ thì... tròn cũng dễ thương...",
    "Thật hả? Mình cũng lén đứng lên chúng!": "Hả?! Mình cũng lén đứng lên chúng! Đừng có kể ai!",
    "Bạn thân mà!": "Hừ, bạn thân... gì chứ!",
    "Bạn chủ đang làm việc chăm chỉ ghê.": "Bạn chủ làm việc mà bị ồn là mình phẫn nộ đấy!",
    "Giỏi lắm, im lặng nha!": "Im lặng! Không là mình xử lý đấy!",
    "Bạn chứ ai!": "Bạn chứ ai! Hứ!",
    "Hahaha, mình ăn giùm bạn nhé!": "Hừ hừ... bánh đó mình ăn!",
    "Cú ơi, sao bạn ngủ hoài vậy?": "Cú! Sao bạn ngủ hoài thế hả?! Dậy đi!",
    "Nhưng bạn biết bay mà, sao không bay chơi?": "Bạn biết bay mà! Sao lười thế?! Mình phẫn nộ đấy!",
    "Không, nhưng mình bơi giỏi lắm!": "Không bay được! Nhưng mình bơi giỏi hơn bạn! Hứ!",
    "Bạn lúc nào cũng quay về chuyện ngủ!": "Bạn lúc nào cũng nói chuyện ngủ! Bực quá!",
    "Cú ơi, mình rủ bạn chơi đuổi bắt nhé?": "Cú! Chơi đuổi bắt! Không được lười!",
    "Thế đâu phải đuổi bắt!": "Thế mà gọi là đuổi bắt hả?! Hứ!",
    "Thật hả? Bánh gì thế?": "Thật hả?! Bánh gì?! Sao không nói sớm!",
    "Để mình lấy, chia đôi nhé!": "Để mình lấy! Chia đôi... nhưng mình lấy phần to!",
}
CHATS = [[(w, _PEN_LINES.get(t, t) if w == "penguin" else t) for w, t in d] for d in CHATS]


# ---- Bạch Tuộc THAM LAM: lời thoại gom xu / giành đồ ăn ----
GREET["octopus"] = ["{b} ơi! Có xu không? ... à, chào bạn!", "Chào {b}! Hôm nay nhặt được xu nào chưa?", "Hihi! {b}! Cho mình xem đồ của bạn với!"]
REPLY["octopus"] = ["Chào chào! Bạn có gì hay ho không?", "Ừ chào! Đừng đụng vào kho báu của mình nhé!", "Hihi, gặp bạn là vui... có xu thì càng vui!"]
HUG["octopus"] = ["Ôm nào! Tám tay ôm chặt luôn!", "Ôm bạn thì phải trả xu... đùa thôi!"]
CHASE_RUN["octopus"] = ["Bắt mình đi! Xu của mình đây này!", "Phụt mực! Chạy thôi!"]
CHASE_GO["octopus"] = ["Đứng lại! Trả xu đây!", "Tám tay đuổi bạn nè!"]
CHASE_TIRED["octopus"] = ["Hộc... mệt quá... đuổi hoài không được xu...", "Ục ục... chịu thua!"]
CHASE_CAUGHT["octopus"] = ["Bắt được rồi! Nộp xu đây!", "Hihi! Tới lượt bạn chạy nè!"]
DANCE["octopus"] = ["Nhảy thì nhảy! Tám tay múa tám kiểu!", "La la la~ xu rơi lách cách!"]
HIGH5["octopus"] = ["Đập tay nào! Tám cái cùng lúc!", "Bốp bốp bốp! Tám phát liền!"]
NAP_ASK["octopus"] = ["Ngủ chung nhé... mình ôm kho báu ngủ cạnh bạn!", "Ngủ thôi... đừng lấy xu của mình nhé!"]
NAP_WAKE["octopus"] = ["Xu của mình đâu?! ... à còn đây, ngáp.", "Dậy rồi! Kiểm kê xu cái đã!"]
SHARE["octopus"] = ["Có đồ ăn nè! Mình lấy phần to nhé?", "Chia nhau nhé... nhưng mình chia phần!"]
SHARE_END["octopus"] = ["Ngon! Mình còn muốn thêm nữa!", "Ăn xong rồi... phần còn lại cho mình nhé?"]
RIDE_ASK["octopus"] = ["{b} ơi, cho mình ngồi lên đầu nhé, tính nửa xu thôi!", "Cho mình leo lên đi, mình trả bằng xu!"]
RIDE_OK["octopus"] = ["Lên đi! Nhớ trả xu đấy!", "Ngồi cho chắc, tám tay bám chặt vào!"]
RIDE_R["octopus"] = ["Cao quá! Nhìn thấy xu từ xa!", "Đi nhanh lên! Xu rơi kìa!", "Tám tay bám chặt, không rơi đâu!"]
RIDE_C["octopus"] = ["Hự! Bạn nặng như kho báu vậy!", "Tính tiền cõng đấy nhé!"]
RIDE_END["octopus"] = ["Xuống thôi! Cảm ơn... mình nợ bạn một xu!"]
GUARD["octopus"] = ["Suỵt... {b} ngủ, mình canh giùm... tính phí canh nhé!"]
GUARD_WAKE["octopus"] = ["Dậy rồi hả {b}? Mình canh không lấy xu!... lần này thôi."]
COMFORT_ASK["octopus"] = ["{b} ơi! Có sao không?! Mình có xu mua thuốc!", "Ối {b}! Đau chỗ nào, mình ôm cho!"]
COMFORT_ANS["octopus"] = ["Mình không sao... cảm ơn bạn!"]
BALL_ASK["octopus"] = ["Chơi bóng! Thắng thì có xu không?", "Bóng này cũng là của mình nhé!"]
BALL_TALK["octopus"] = ["Bóng tới! Tám tay đỡ!", "Của mình! À, của bạn... chuyền!", "Hihi, bóng lăn kìa!"]
BALL_END["octopus"] = ["{n} lần chuyền! Mỗi lần một xu nhé!"]
HIDE_ASK["octopus"] = ["Mình trốn nha! {b} đếm tới 5!", "Trốn tìm! Mình trốn kỹ lắm!"]
HIDE_SEEK["octopus"] = ["{b} ơi, ra đi! Mình thấy xu của bạn rồi!", "Ở đâu nhỉ... có mùi xu quanh đây!"]
HIDE_FOUND["octopus"] = ["Thấy rồi! Nộp xu!", "Bắt được {b} rồi!"]
HIDE_POP["octopus"] = ["Hú! Bị phát hiện rồi hihi!", "Phụt! Mình đây!"]
DRAG_WORRY["octopus"] = ["Ê! Thả {b} ra!", "Ai bắt {b} thế?! Mình phun mực bây giờ!"]
FLY_ASK["octopus"] = ["Cú ơi bay lên xem có xu rơi không!"]
FLY_CHEER["octopus"] = ["Wow! Bay cao quá! Có thấy xu không?", "Cú giỏi quá! Bay thêm vòng nữa!"]
WAKE_ASK["octopus"] = ["Cú ơi dậy đi! Có xu rơi kìa!", "Cú! Dậy mau, mình chia xu cho!"]
WAKE_GIVEUP["octopus"] = ["Thôi, để cú ngủ... mình nhặt xu một mình!"]
ARGUE_REPLY["octopus"] = ["Hả? Mình đâu có lấy gì!", "Hihi... chỉ mượn thôi mà!", "Mình không biết gì hết nha!"]
ARGUE_SORRY["octopus"] = ["Xin lỗi mà... mình trả lại một xu nhé!", "Thôi đừng giận... mình chia bạn nửa kho báu... nửa cái xu."]
CALM_ASK["octopus"] = ["{b} ơi bình tĩnh... mình cho bạn một xu!", "Đừng giận nữa! Mình ôm bạn bằng tám tay!"]

HDIVE_ASK = {"octopus": ["Mình lặn nha! {b} nhắm mắt đếm tới 5!", "Ục ục! Trốn dưới nước đó, đố bạn tìm được!"]}
HDIVE_SEEK = {"penguin": ["Hứ! Bong bóng ở đâu ra thế?!", "Mình thấy bong bóng! Bạch Tuộc! Lên đây ngay!"],
              "pig": ["Ụt ịt... có bong bóng! Bạn ở đâu?!", "Ủn ỉn! Mình ngửi thấy mùi mực!"],
              "owl": ["Ú u... bong bóng kìa... lười chạy tới lắm..."]}
HDIVE_POP = {"octopus": ["Bùm! Mình đây! Phụt mực!", "Hihi! Bị phát hiện rồi! Ướt chưa?!"]}
HDIVE_FOUND = {"penguin": ["Thấy rồi! Ướt hết cả mình! Hứ!"], "pig": ["Tìm thấy rồi! Ụt ịt! Ướt quá!"],
               "owl": ["Ú u... ướt hết rồi... nhưng thấy rồi."]}
SPLASH_ASK = {"octopus": ["{b} ơi, mình tắm cho bạn nhé!", "Hihi... đứng yên đó nha!"]}
SPLASH_POP = {"octopus": ["Bùm! Tạt nước!", "Hihi! Ướt chưa?!"]}
SPLASH_REPLY = {"penguin": ["AI LÀM ƯỚT MÌNH?! PHẪN NỘ!!!", "Hứ!! Ướt hết rồi!!! Bạch Tuộc!!!"],
                "pig": ["Ụt ịt! Ướt hết rồi! Heo lạnh!", "Ủn ỉn! Tạt Heo hả?!"],
                "owl": ["Ú u... ướt rồi... mình lười lau lắm..."]}
HEIST_SNEAK = {"octopus": ["Hihi... mình chỉ đứng chơi thôi...", "Ơ, đồ ăn kìa... mình không có ý gì đâu."]}
HEIST_WIN = {"octopus": ["Của mình! Cảm ơn nhé!", "Hihi! Nhanh tay lẹ mắt! Tám tay mà!"]}
HEIST_VICTIM = {"penguin": ["Ê!!! ĐÓ LÀ CỦA MÌNH!!! PHẪN NỘ!!!", "Trả đây! Bạch Tuộc!!!"],
                "pig": ["Ụt ịt!!! Đồ ăn của Heo!!!", "Ủn ỉn! Trả lại đây!"],
                "owl": ["Ú u... đồ ăn của mình... lười đuổi lắm..."]}
HEIST_ESCAPE = {"octopus": ["Phụt mực! Tạm biệt nhé!", "Bùm! Lặn mất!"]}
HEIST_DONE = {"octopus": ["Ngon thật! Lần sau mình lại... mượn nhé, hihi."]}

CHATS += [
    [("octopus", "Cánh Cụt ơi, bạn có xu nào không dùng không?"), ("penguin", "Không! Xu của mình, đừng có hỏi!"),
     ("octopus", "Cho mượn thôi mà, mình trả bằng lời cảm ơn!"), ("penguin", "Không có xu nào hết! Hứ!")],
    [("penguin", "Bạch Tuộc! Ai lấy con cá của mình?!"), ("octopus", "Ơ... mình chỉ giữ hộ thôi mà..."),
     ("penguin", "TRẢ ĐÂY! Mình phẫn nộ đấy!"), ("octopus", "Được rồi... trả nửa con thôi nhé!")],
    [("octopus", "Bạn biết không, bạn bơi giỏi hơn mình đó."), ("penguin", "Hứ! Biết rồi! Nói gì thế?"),
     ("octopus", "Dạy mình bơi nhanh để gom được nhiều xu hơn nhé?"), ("penguin", "Hừ... thôi được, nhưng phải chia mình phần!")],
    [("penguin", "Tám cái tay mà lười chơi với mình!"), ("octopus", "Tay bận gom xu, không rảnh!"),
     ("penguin", "Ê! Bỏ xu xuống chơi bóng đi!"), ("octopus", "Chơi thì được... nhưng thắng thì có xu nhé?")],
    [("pig", "Bạch Tuộc ơi, bạn có ăn gà rán không?"), ("octopus", "Có! Nhưng phải là phần của bạn nhé!"),
     ("pig", "Ụt ịt! Sao lại lấy phần Heo?!"), ("octopus", "Phần bạn lúc nào cũng to hơn mà!")],
    [("octopus", "Heo ơi, mình đổi một xu lấy nửa cái bánh nhé?"), ("pig", "Ủn ỉn! Nửa cái bánh đâu có rẻ vậy!"),
     ("octopus", "Hai xu! Ba xu! Mình còn nhiều xu lắm!"), ("pig", "Thôi được, bán cho bạn một miếng bé xíu!")],
    [("pig", "Bạch tuộc có tám cái tay, chắc ăn nhanh lắm!"), ("octopus", "Ăn thì chậm, gom thì nhanh!"),
     ("pig", "Gom gì? Gom đồ ăn của Heo hả?"), ("octopus", "Hihi... chỉ giữ hộ thôi mà!")],
    [("octopus", "Hai đứa mình làm ăn chung nhé? Heo lo ăn, mình lo giữ."), ("pig", "Ụt ịt! Heo lo ăn, bạn lo giữ... để bạn ăn luôn?"),
     ("octopus", "Sao bạn biết kế hoạch của mình?!"), ("pig", "Heo thông minh lắm đó!")],
    [("octopus", "Cú ơi, kho báu của mình có bao nhiêu xu rồi nhỉ?"), ("owl", "Ngáp... mình không đếm... lười..."),
     ("octopus", "Để mình đếm cho! Một, hai, ba..."), ("owl", "Ú u... đếm xong gọi mình dậy nhé...")],
    [("owl", "Bạch Tuộc ơi, bạn gom xu mệt không?"), ("octopus", "Không mệt! Có xu là có sức!"),
     ("owl", "Mình thì thấy ngủ sướng hơn xu..."), ("octopus", "Ngủ không ra xu đâu Cú ơi!")],
    [("octopus", "Cú bay trên cao thấy xu rơi chỗ nào không?"), ("owl", "Có... một cái ở góc trái... mà lười chỉ..."),
     ("octopus", "Chỉ giùm đi, chia bạn một xu!"), ("owl", "Ú u... thế thì góc trái đó!")],
    [("owl", "Mình đưa bạn một giấc ngủ nhé?"), ("octopus", "Mình cần xu chứ không cần ngủ!"),
     ("owl", "Hự... giấc ngủ cũng là kho báu mà..."), ("octopus", "Hmm... để mình nghĩ lại...")],
]


# ---- cú gắp bạn bay cùng / bạch tuộc cõng lướt nước ----
CARRY_ASK = {"owl": ["Ú u... nắm chặt nhé, mình gắp bạn bay đây!", "Lười bay một mình... bay cùng mình nhé?"]}
CARRY_X = {"penguin": ["Ê!!! THẢ MÌNH XUỐNG!!! PHẪN NỘ!!!", "Cao quá! Hứ! Nhưng... cũng đẹp đấy!"],
           "pig": ["Ụt ịt!!! Heo sợ độ cao!", "Ủn ỉn! Đừng làm rơi Heo nhé!", "Cú ơi bay chậm thôi!"],
           "octopus": ["Ối! Đừng làm rơi xu của mình!", "Hihi, bay cao thế này thấy cả kho báu!", "Cú ơi, nắm chặt chân vào!"]}
CARRY_O = {"owl": ["Hộc... nặng quá... ú u...", "Gắp thì gắp... mỏi chân ghê...", "Sắp tới rồi... cố lên mình ơi..."]}
CARRY_END_X = {"penguin": ["Hừ... xuống rồi... cũng vui đấy!"], "pig": ["Ụt ịt... đất liền thơm quá!"],
               "octopus": ["Phù! Kiểm tra xu... đủ cả!"]}
CARRY_END_O = {"owl": ["Mệt quá... cho mình ngủ nhé..."]}
SURF_ASK = {"penguin": ["Bạch Tuộc! Cho mình ngồi lên lưng đi, mau!"], "pig": ["Bạch Tuộc ơi, cho Heo cưỡi với!"],
            "owl": ["Bạch Tuộc ơi, cho mình ké lên lưng... lười đi bộ..."]}
SURF_OK = {"octopus": ["Được thôi! Một chuyến một xu nhé!", "Lên đi! Bám chắc, mình lặn nửa người nè!"]}
SURF_R = {"penguin": ["Wow! Lướt trên nước! Hừ... đẹp đấy!", "Nhanh lên nào!"],
          "pig": ["Ụt ịt! Ướt chân Heo rồi!", "Ủn ỉn! Vui quá!"],
          "owl": ["Ú u~ êm quá... mình ngủ nhé...", "Lướt thế này đỡ phải bay!"]}
SURF_O = {"octopus": ["Bám chắc nha! Lướt thôi!", "Nước mát thế này, lái êm ru!", "Nhớ trả xu đấy nhé!"]}
SURF_END_O = {"octopus": ["Tới nơi! Thanh toán đi!"]}
SURF_END_X = {"penguin": ["Hứ! Một xu thôi đấy nhé!"], "pig": ["Ụt ịt! Heo trả bằng... một miếng bánh!"],
              "owl": ["Ú u... mình trả xu sau nhé..."]}

BSL_ASK = {"penguin": ["{b}, cho mình ngồi lên lưng rồi trượt băng nhé!"], "pig": ["{b} ơi, cho Heo cưỡi lên lưng trượt băng với!"],
           "owl": ["{b}... cho mình nằm lên lưng bạn trượt nhé..."], "octopus": ["{b} ơi, cho mình lên lưng, trượt băng tính nửa xu thôi!"]}
BSL_OK = {"penguin": ["Lên đi! Bám chắc, mình lao đây!"]}
BSL_R = {"penguin": ["Vút vút! Nhanh quá!", "Tuyết bay tung tóe!", "Bám chắc nha, mình không rơi đâu!"]}
BSL_C = {"penguin": ["Hự! Nặng thật đó! Vẫn trượt tốt!", "Nằm sấp trượt là nhất!", "Giữ thăng bằng nha!"]}
BSL_END = {"penguin": ["Tới nơi rồi! Vui quá!", "Trượt đã quá, cảm ơn nhé!"]}
BRL_ASK = {"penguin": ["{b}, cuộn tròn rồi cõng mình lăn đi!"], "pig": ["Heo cõng {b} lăn nha, leo lên đi!"],
           "owl": ["{b}... cho mình ngồi lên rồi lăn thử nhé..."], "octopus": ["{b} ơi, cho mình ngồi lên, lăn tính nửa xu thôi!"]}
BRL_OK = {"penguin": ["Ụt ịt! Ngồi lên lưng Heo đi, lăn thôi!"]}
BRL_R = {"penguin": ["Wheee! Lăn nhanh quá!", "Chóng mặt nhưng vui!", "Bám chắc nha!"]}
BRL_C = {"penguin": ["Ụt ịt! Lăn lăn lăn~", "Heo là quả bóng hồng đây!", "Bám vào, đừng rơi nha!"]}
BRL_END = {"penguin": ["Tới nơi rồi! Vui quá ụt ịt!", "Lăn xong rồi, cảm ơn nhé!"]}

SCENE_KEYS = [
    (("cong luot bang", "cong truot bang", "cong luot tuyet", "cong truot tuyet", "truot bang chung", "truot tuyet chung",
      "cuoi canh cut"), "slideride"),
    (("cong lan", "cong cuon", "lan chung", "lan cung", "cuoi heo lan", "cong heo lan"), "rollride"),
    (("xep chong", "xep thap", "xep len nhau", "chong len nhau", "xep hinh thap", "bon ban xep", "xep 4 tang",
      "xep bon tang"), "tower"),
    (("om nhau", "hai ban om", "om heo", "om cu", "om ban"), "hug"),
    (("duoi bat", "duoi nhau"), "chase"),
    (("nhay cung", "nhay chung", "nhay voi nhau", "hai ban nhay"), "dance"),
    (("ngu chung", "ngu cung", "ngu voi nhau", "hai ban ngu"), "nap"),
    (("tam su", "tam chuyen", "tro chuyen voi nhau", "noi chuyen voi nhau", "hai ban noi chuyen", "hai ban tro chuyen"), "chat"),
    (("dap tay", "cham tay"), "high_five"),
    (("cong heo", "cong cu", "cong ban", "cong nhau", "cuoi len dau", "leo len dau", "ngoi len dau"), "ride"),
    (("an chung", "chia do an", "chia nhau"), "share"),
    (("chao nhau", "hai ban chao"), "greet"),
    (("hai ban choi bong", "choi bong chung", "choi bong cung", "da bong chung", "chuyen bong", "choi bong voi heo",
      "choi bong voi cu", "choi bong voi nhau"), "ball"),
    (("hai ban tron tim", "tron tim cung", "tron tim chung", "tron tim voi nhau", "tron tim voi heo", "tron tim voi cu"), "hideseek"),
    (("bay vong", "bay luon", "bieu dien bay", "trinh dien bay", "bay cho xem", "cu bay cho"), "flyshow"),
    (("danh thuc cu", "goi cu day", "cu day di", "day di cu"), "wake"),
    (("cai nhau", "gay nhau", "lam lanh", "cai lon"), "argue"),
    (("gap bay", "cu gap", "cho bay cung", "bay cung", "bay cung cu"), "carry"),
    (("luot nuoc", "lan tren nuoc", "cong luot", "cong len lung", "cuoi bach tuoc"), "surf"),
    (("tron tim duoi nuoc", "tron tim nuoc", "ngup lan tron tim", "lan tron tim"), "diveseek"),
    (("tat nuoc", "xit nuoc", "tam cho"), "splash"),
    (("cuop do an", "chom do an", "cuop do", "an cuop"), "heist"),
]
PET_PREFIX = re.compile(r"^(ban\s+)?(canh cut|heo|cu|bach tuoc)\b")
PET_ANY = re.compile(r"\b(cho|goi|nho|bao|dung)\s+(ban\s+)?(canh cut|heo|cu|bach tuoc)\b")
NAME_WORD = {"canh cut": "penguin", "heo": "pig", "cu": "owl", "bach tuoc": "octopus"}


def pick(pool, who):
    return random.choice(pool.get(who) or pool["penguin"])


class Friends:
    def __init__(self, penguin, companions, foods):
        self.main = penguin
        self.members = [penguin] + list(companions)
        self.foods = foods
        self.enabled = {p.species: bool(penguin.cfg.get(FLAGS[p.species], True)) for p in self.members}
        self.hidden = False
        for p in self.members:
            p.friends = self
            p.friend = None
        self.scene = None
        self.gathering = None
        self.queue = None            # (tên cảnh, người khởi xướng, bạn chơi cùng, hạn chót) - cảnh người dùng yêu cầu
        self.coop_ball = False       # đang chơi bóng chung: đá bóng về phía bạn
        self.next_t = time.time() + 6
        self.next_watch = 0.0
        self.last_end = 0.0
        self.dragged = {id(p): 0.0 for p in self.members}
        self.meet_t = 0.0
        self.calm_seen = 0.0
        self.last_app_t = 0.0
        self.next_sep = 0.0
        self.sep_cd = {}
        self.app_seen = {}
        self.last_snatch = 0.0
        self.last_calm = 0.0
        self.timer = QtCore.QTimer(interval=60)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.sync()
        act = self.active()
        if len(act) > 1:
            self.queue = ("greet", act[0], act[1], time.time() + 25)

    # ------------------------------------------------------------------ bật/tắt, đồng bộ
    def active(self):
        return [p for p in self.members if self.enabled[p.species]]

    def companions(self):
        return [p for p in self.members if p is not self.main]

    # Phân vai theo tính năng; nếu bạn phụ trách vắng, dùng một bạn đang có mặt.
    ROLES = {"macro": "penguin", "cleanup": "pig", "remind": "owl", "greed": "octopus", "swim": "octopus",
             "money": "octopus"}

    def role(self, name):
        sp = self.ROLES.get(name)
        active = self.active()
        return next((p for p in active if p.species == sp), active[0] if active else self.main)

    def notifier(self):
        return self.role("remind")

    def set_enabled(self, pet, on):
        was = self.enabled[pet.species]
        if was == on:
            return
        self.enabled[pet.species] = bool(on)
        self.main.cfg[FLAGS[pet.species]] = bool(on)
        self.main.save_cfg()
        if self.scene and pet in self.scene["pets"]:
            self._end(self.scene)
        self.sync()
        if on and not was:
            other = next((p for p in self.active() if p is not pet), None)
            if other is not None:
                pet.px = other.px + random.choice((-1, 1)) * 230 * pet.u
                pet.y = other.y - 300 * pet.u
            pet.on = None
            pet._set("fall", 99)
            pet.say(random.choice(["Mình tới chơi nè!", "Tới rồi!"]), 3, priority=True, sound="happy")
            if other is not None:
                self.queue = ("greet", other, pet, time.time() + 25)

    def toggle_hidden(self):
        self.hidden = not self.hidden
        self.sync()

    def sync(self):
        for c in self.members:
            c.hidden_by_user = self.hidden or not self.enabled[c.species]
            if c.hidden_by_user:
                c.hide()
            elif not c.auto_hidden:
                c.show()

    def save(self):
        for c in self.companions():
            c.save_all()

    def shutdown(self):
        self.save()
        for c in self.companions():
            c.ball_close()

    def build_menu(self, m, src):
        others = [p for p in self.active() if p is not src]
        if not others:
            return
        top = m.addMenu("Chơi cùng bạn bè")
        if self.tower_team() is not None:
            top.addAction("Bốn bạn xếp tháp lướt nước", lambda: self.start_tower(src))
            top.addSeparator()
        for q in others:
            sm = top.addMenu("Với " + NAMES[q.species])
            for label, key in FRIEND_MENU:
                if key in NEEDS and NEEDS[key] not in (src.species, q.species):
                    continue
                sm.addAction(label, lambda _=False, k=key, qq=q: self.start(k, src, qq))

    def add_settings(self, sm):
        for c in self.members:
            a = sm.addAction(f"Có bạn {NAMES[c.species]} cùng chơi")
            a.setCheckable(True)
            a.setChecked(self.enabled[c.species])
            a.triggered.connect(lambda chk, cc=c: self.set_enabled(cc, bool(chk)))

    # ------------------------------------------------------------------ tiện ích
    # ------------------------------------------------------------------ phản ứng khi bạn mở app / trang web
    def app_react(self, key, hwnd, title):
        """Bạn vừa chuyển sang Facebook / YouTube / ChatGPT / Claude / Teams / SoundCloud / thư mục...: vài bạn lên tiếng
        và làm điệu bộ riêng (nối tiếp nhau, cách ~1,7 giây để bong bóng không chồng)."""
        spec = appreact.REACT.get(key)
        if spec is None:
            return False
        now = time.time()
        if now - self.last_app_t < 12 or now - self.app_seen.get(key, 0) < 90:
            return False
        pets = [p for p in self.active() if p.isVisible() and not p.hidden_by_user and not p.auto_hidden
                and not p.focus_until and not p.dragging and p.state not in ("drag", "climb", "hang", "sleep")]
        if not pets:
            return False
        self.last_app_t = now
        self.app_seen[key] = now
        random.shuffle(pets)
        n = len(pets) if spec.get("group") else min(2, len(pets))
        for i, p in enumerate(pets[:n]):
            QtCore.QTimer.singleShot(int(i * 3400), lambda p=p, first=(i == 0): self._app_do(p, key, spec, hwnd, first))
        return True

    def _app_do(self, p, key, spec, hwnd, first):
        if self.main.focus_quiet:
            return
        lines = spec["lines"].get(p.species) or []
        if lines and p.isVisible() and not p.hidden_by_user:
            p.say(random.choice(lines), 3.3, sound="click")
        if (p.social or p.on is None or p.state not in ("idle", "walk", "run", "sit", "look", "wave", "think", "stretch",
                                                        "happy", "laugh", "peck")):
            return
        kind, secs, fx = spec["act"]
        p.vx = 0.0
        p._set(kind, secs)
        if fx:
            p.emit(fx, 3)
        if first and spec.get("jump") and isinstance(hwnd, int):
            p.pending_jump = hwnd                         # một bạn nhảy / bay / lặn lên cửa sổ đó xem

    # ------------------------------------------------------------------ đừng đứng chồng lên nhau
    IDLE_LIKE = ("idle", "sit", "look", "wave", "think", "stretch", "happy", "laugh", "peck")

    def _solo(self, p):
        """Pet đang tự do (không trong cảnh chung / không bận chơi bóng, ăn, mở app...)."""
        return (not p.social and p.ride_on is None and p.hang_on is None and p.surf is None and p.goto is None
                and not p.foods and p.ball is None and not p.errand and p.seek is None and not p.dragging
                and p.on is not None and not self.main.owner_play.guide.controls(p))

    def _separate(self, now):
        """Hai pet đứng quá sát nhau trên cùng một bề mặt (không phải đang chơi chung) thì một bạn đứng yên sẽ bước sang
        bên một chút để không che mất nhau."""
        act = [p for p in self.active() if p.isVisible() and not p.hidden_by_user]
        for i, p in enumerate(act):
            for q in act[i + 1:]:
                if p.on is None or p.on != q.on or not (self._solo(p) and self._solo(q)):
                    continue
                need = self.gap(p, q, 0.95)
                if abs(q.px - p.px) >= need:
                    continue
                cands = [m for m in (p, q) if m.state in self.IDLE_LIKE and self.sep_cd.get(id(m), 0) <= now]
                if not cands:
                    continue
                mover = random.choice(cands)
                other = q if mover is p else p
                seg = mover._seg_here()
                if seg is None:
                    continue
                for side in ((1, -1) if mover.px >= other.px else (-1, 1)):
                    tx = other.px + side * (need + 16 * mover.u)
                    if seg.x0 + 30 <= tx <= seg.x1 - 30:
                        self.sep_cd[id(mover)] = now + 4.0
                        mover.start_goto(tx, run=False, tol=12, timeout=6)
                        break
                return

    def gap_mult(self):
        """Hệ số khoảng nghỉ giữa các lần các bạn tự chơi với nhau (cài đặt 'Tần suất các bạn chơi với nhau')."""
        try:
            return float(self.main.cfg.get("social_gap", 0.5))
        except (TypeError, ValueError):
            return 0.5

    def ready(self, p):
        return (p.isVisible() and not p.hidden_by_user and not p.auto_hidden and p.on is not None
                and p.state in READY_STATES and not p.errand and p.ball is None and not p.foods
                and p.seek is None and not p.focus_until and not p.dragging and p.ride_on is None
                and not p.social and not self.main.owner_play.guide.controls(p))

    def ready_user(self, p):
        """Rộng rãi hơn ready(): dùng khi NGƯỜI DÙNG yêu cầu (đang ngủ/chơi bóng/nghịch... thì bỏ dở để làm theo)."""
        return (p.isVisible() and not p.hidden_by_user and not p.auto_hidden and p.on is not None
                and p.state not in ("drag", "climb", "cling", "hiding", "peek", "fly", "fall", "jump")
                and not p.errand and p.seek is None and not p.focus_until and not p.dragging
                and p.ride_on is None and not p.social and not self.main.owner_play.guide.controls(p))

    def _prep(self, p):
        """Dọn việc đang làm dở của pet để vào cảnh."""
        if p.ball is not None and p.ball_owner is None:
            p.ball_close()
        p.ball = p.ball_owner = None
        p.follow_until = 0.0
        p.climb_goal = None
        p.goto = None
        p.exercise_until = 0.0
        if p.state == "sleep":
            p.wake(force=True)
        p.vx = 0.0
        p._set("idle", 0.3)

    def same_surface(self, a, b):
        if a.on is None or a.on != b.on:
            return False
        seg = a._seg_here()                      # sàn quá hẹp (biểu tượng desktop) thì không đủ chỗ chơi chung
        return seg is not None and (seg.x1 - seg.x0) >= 5 * a.sw

    def rx(self, p):
        return {"penguin": 14.2, "pig": 15.2, "owl": 15.0, "octopus": 15.0}[p.species] + p.fat_extra

    def gap(self, p, q, f=1.0):
        return (self.rx(p) + self.rx(q)) * (p.n + q.n) / 2.0 * 0.95 * f

    def say(self, p, text, dur=3.2, sound="click"):
        p.say(text, dur, priority=True, sound=sound, ambient=True)
        return dur

    def line(self, p, q, pool, dur=3.0, sound="click", **fmt):
        """p nói một câu lấy từ `pool` (theo loài của p), {b} = tên của q."""
        text = pick(pool, p.species).replace("{b}", NAMES[q.species])
        if fmt:
            text = text.format(**fmt)
        p.say(text, dur, priority=True, sound=sound, ambient=True)
        return text

    def face(self, p, q):
        p.face = p.dir = 1 if q.px > p.px else -1

    def face_each(self, p, q):
        self.face(p, q)
        self.face(q, p)

    def stand(self, *ps, sec=99.0):
        for p in ps:
            p.goto = None
            p.vx = 0.0
            if p.on is not None:
                p._set("idle", sec)

    def go_near(self, mover, target, f=1.0, run=False):
        """Đi (hoặc bay, nếu là cú ở xa) tới đứng cạnh `target`. Trả về dict theo dõi goto."""
        seg = target._seg_here()
        side = 1 if mover.px < target.px else -1
        tx = target.px - side * self.gap(mover, target, f)
        if seg is not None:
            tx = max(seg.x0 + 24, min(seg.x1 - 24, tx))
        return mover.start_goto(tx, run=run, tol=12, timeout=26)

    def until(self, cond, timeout=15.0):
        return ("until", cond, timeout)

    def arrive(self, g):
        return self.until(lambda: g["finished"], 28)

    def fly(self, p, goal):
        if p.state == "fly":
            p.fly_goal = goal
        else:
            p.start_fly(goal)

    # ------------------------------------------------------------------ khởi động cảnh
    def start(self, name, src=None, partner=None):
        self.gathering = None
        if self.scene:                                  # người dùng muốn trò mới: dừng trò đang chơi
            self._end(self.scene)
        act = self.active()
        if len(act) < 2 or (src is not None and src not in act):
            return False
        if src is None:
            src = random.choice([p for p in act if self.ready_user(p)] or act)
        if partner is None or partner is src or not self.enabled[partner.species]:
            cand = [p for p in act if p is not src and self.ready_user(p)] or [p for p in act if p is not src]
            same = [p for p in cand if self.same_surface(src, p)]
            partner = random.choice(same or cand)
        if not (self.ready_user(src) and self.ready_user(partner)):
            self.queue = (name, src, partner, time.time() + 25)        # đang nhảy/leo/rơi... thì chờ một lát rồi làm
            src.say("Chờ mình một chút nha!", 2, priority=True)
            return True
        if not self.same_surface(src, partner):
            self._meet_up(src, partner)
            self.queue = (name, src, partner, time.time() + 25)
            return True
        self._run(name, src, partner)
        return True

    def _run(self, name, A, B, extra=()):
        if name in NEEDS and NEEDS[name] not in (A.species, B.species):
            name = "greet"
        gen = getattr(self, "s_" + name)(A, B, *extra)
        pets = (A, B) + tuple(extra)
        if name not in ("guard", "wake", "comfort", "calm"):
            for p in pets:
                self._prep(p)
        self.scene = dict(name=name, gen=gen, wait_until=0.0, cond=None, deadline=0.0, pets=pets,
                          t0=time.time(), air=0.0, hidden=[], limit=150 if name != "tower" else 200)
        for p in pets:
            p.social = True
        A.friend, B.friend = B, A

    def tower_team(self):
        """Các tầng từ dưới lên, nếu cả bốn bạn đang có mặt."""
        by = {p.species: p for p in self.active()}
        order = ("octopus", "pig", "penguin", "owl")
        if all(species in by for species in order):
            return tuple(by[species] for species in order)
        return None

    def start_tower(self, src=None):
        """Xếp bốn bạn thành tháp để bạch tuộc đưa cả nhóm lướt nước."""
        team = self.tower_team()
        if team is None:
            if src is not None:
                src.say("Phải đủ bốn bạn mới xếp tháp được!", 3, priority=True)
            return False
        self.gathering = None
        if self.scene:
            self._end(self.scene)
        if not all(self.ready_user(p) for p in team):
            self.queue = ("tower", team[0], team[1], time.time() + 30)
            if src is not None:
                src.say("Chờ mình một chút nha!", 2, priority=True)
            return True
        if not all(self.same_surface(team[0], p) for p in team[1:]):
            for p in team[1:]:
                if not self.same_surface(team[0], p):
                    self._meet_up(team[0], p)
            self.queue = ("tower", team[0], team[1], time.time() + 30)
            return True
        self._run("tower", team[0], team[1], extra=team[2:])
        return True

    def _meet_up(self, a, b):
        """Hai bạn đang ở hai chỗ khác nhau: cú bay tới, các bạn khác nhảy xuống sàn."""
        if time.time() - self.meet_t < 8:
            return
        self.meet_t = time.time()
        for p, q in ((a, b), (b, a)):
            if p.can_fly and p.on is not None and q.on is not None and p.on != q.on:
                seg = q._seg_here()
                if seg is not None and (seg.x1 - seg.x0) >= 5 * p.sw:
                    x = max(seg.x0 + 30, min(seg.x1 - 30, q.px + random.choice((-1, 1)) * 150 * p.u))
                    p.start_fly(dict(x=x, key=q.on, y=None, tol=18, until=time.time() + 14, finished=False, done=False))
                    p.say("Mình bay tới nè!", 2.5, priority=True, ambient=True)
                    return
        for p in (a, b):
            if p.on is not None and not (isinstance(p.on, tuple) and p.on[0] == "g"):
                p.drop_key = p.on
                p.on = None
                p.vx = 0.0
                p._set("fall", 99)
                p.say("Xuống chơi với bạn nào!", 2.5, priority=True, ambient=True)

    def call_group(self):
        """Gọi các pet đang hiện đến vùng sàn gần con trỏ."""
        self.main.owner_play.guide.stop()
        if self.scene:
            self._end(self.scene)
        self.queue = None
        x, y = winutil.cursor_pos()
        pets = sorted((p for p in self.active() if p.isVisible()), key=lambda p: p.px)
        if not pets:
            return
        spacing = max(p.sw * 0.75 for p in pets)
        ground, center = pets[0].landing_near(x, y, ground_only=True)
        if ground is None:
            return
        for pet in pets:
            pet.goto = None
            pet.follow_until = 0.0
        room = min((ground.x1 - ground.x0) * 0.40, spacing * (len(pets) - 1) / 2)
        center = max(ground.x0 + room + 24, min(ground.x1 - room - 24, center))
        slots = [center + (2 * i / max(1, len(pets) - 1) - 1) * room for i in range(len(pets))]
        self.gathering = dict(deadline=time.time() + 36, y=ground.y,
                              routes={p: [slot, 0] for p, slot in zip(pets, slots)})

    def _gather_tick(self, now):
        group = self.gathering
        if now >= group["deadline"]:
            self.gathering = None
            return
        moving = False
        active = self.active()
        for p, route in group["routes"].items():
            if p not in active or not p.isVisible() or p.dragging or self.main.owner_play.guide.controls(p):
                continue
            x, tries = route
            dest, tx = p.landing_near(x, group["y"], ground_only=True)
            if dest is None or tries >= 4:
                continue
            if p.on == dest.key and abs(p.px - tx) <= 22 * p.u and p.state not in ("fly", "roll", "slide", "surf"):
                p.vx = 0.0
                p._set("idle", 0.8)
                continue
            moving = True
            if (p.state in ("fly", "roll", "curl", "slide", "surf", "dive_in", "swim", "dive_out", "climb")
                    or p.goto is not None or p.errand or p.on is None):
                continue
            here = p._seg_here()
            if here is None:
                continue
            route[1] += 1
            p._wake_for()
            p.follow_until = 0.0
            if p.can_fly:
                p.start_fly(dict(x=tx, key=dest.key, left=dest.left, y=None, tol=12, until=now + 16,
                                 finished=False, done=False))
            elif p.sp.get("swim"):
                if here.key == dest.key:
                    p.start_surf((tx,))
                else:
                    p.dive_to(tx, quiet=True, target=dest)
            elif tries and here.key != dest.key:
                safe, _ = p.landing_near(p.px, dest.y, ground_only=True)
                p._jump_to(safe or dest)
            elif tries:
                p.start_goto(tx, run=True, timeout=10)
            else:
                if here.key != dest.key and here.x0 <= tx <= here.x1:
                    tx = here.x0 - 36 * p.u if p.px - here.x0 < here.x1 - p.px else here.x1 + 36 * p.u
                direction = 1 if tx > p.px else -1
                duration = max(5, abs(tx - p.px) / (100 * p.u) + 2)
                goal = dict(x=tx, run=True, tol=14, until=now + duration, finished=False, done=False)
                if p.species == "pig":
                    p.roll(dur=duration, direction=direction, goto=goal, quiet=True)
                else:
                    p.start_slide(v0=300 * p.cfg["speed"], dur=duration, direction=direction, goto=goal, quiet=True)
        if not moving:
            self.gathering = None

    def pause_for_focus(self):
        if self.scene is not None:
            self._end(self.scene)
        self.queue = None
        for pet in self.members:
            pet.pending_jump = None
            pet.bubbles.clear()
            pet.cur_bubble = None

    # ------------------------------------------------------------------ vòng lặp
    def _visit_dreams(self, pets):
        if self.scene or self.queue or self.main.focus_quiet:
            return
        for sleeper in pets:
            if (sleeper.state != "sleep" or sleeper.dream_at is None or sleeper.cur_bubble is not None
                    or sleeper.focus_quiet or sleeper.on is None or not sleeper.isVisible()
                    or not .5 <= sleeper.t - sleeper.dream_at < 7):
                continue
            floor = sleeper._seg_here()
            if floor is None:
                continue
            if getattr(sleeper, "dream_visit_id", None) != sleeper.dream_at:
                sleeper.dream_visit_id = sleeper.dream_at
                sleeper.dream_visitors = {}
            for pet in pets:
                if (pet is sleeper or not pet.isVisible() or pet.auto_hidden or pet.focus_quiet
                        or pet.state not in ("idle", "walk", "sit", "look") or pet._seg_here() != floor
                        or pet.goto or pet.social or pet.dragging or pet.errand or pet.seek
                        or pet.foods or pet.ball or self.main.owner_play.busy(pet)):
                    continue
                visit = sleeper.dream_visitors.get(pet.species)
                distance = abs(pet.px - sleeper.px)
                if visit == "seen" or distance > 185 * pet.u:
                    continue
                if distance <= 70 * pet.u:
                    pet.face = 1 if sleeper.px >= pet.px else -1
                    pet._set("look", 1.8)
                    if sleeper.dream_touch_at is None or sleeper.t - sleeper.dream_touch_at > .7:
                        sleeper.dream_touch_at = sleeper.t
                        pet.emit("star", 2)
                    sleeper.dream_visitors[pet.species] = "seen"
                elif visit is None and sleeper.t - sleeper.dream_at < 4:
                    side = 1 if pet.px > sleeper.px else -1
                    target = max(floor.x0 + 8, min(sleeper.px + side * 52 * pet.u, floor.x1 - 8))
                    pet.start_goto(target, tol=8 * pet.u, timeout=2.5)
                    sleeper.dream_visitors[pet.species] = "approaching"

    def tick(self):
        want_ms = 60 if (self.gathering or self.scene or self.queue) else 250
        if self.timer.interval() != want_ms:
            self.timer.setInterval(want_ms)
        now = time.time()
        if self.gathering:
            self._gather_tick(now)
            return
        pets = self.active()
        if len(pets) < 2:
            return
        self._visit_dreams(pets)
        if now >= self.next_sep:
            self.next_sep = now + 0.7
            self._separate(now)
        s = self.scene
        if s:
            if not self._scene_ok(s):
                self._end(s)
                return
            if now < s["wait_until"]:
                return
            if s["cond"] is not None:
                try:
                    done = s["cond"]()
                except Exception:
                    done = True
                if not done and now < s["deadline"]:
                    return
                s["cond"] = None
            try:
                item = next(s["gen"])
            except StopIteration:
                self._end(s)
                return
            except Exception:
                sys.excepthook(*sys.exc_info())
                self._end(s)
                return
            if isinstance(item, tuple):
                s["cond"], s["deadline"] = item[1], now + item[2]
            else:
                s["wait_until"] = now + float(item)
            return

        # ---- không có cảnh nào đang diễn ----
        if self.queue:
            name, src, partner, until = self.queue
            if name == "tower":
                team = self.tower_team()
                if now > until or team is None:
                    self.queue = None
                elif all(self.ready_user(p) for p in team):
                    if all(self.same_surface(team[0], p) for p in team[1:]):
                        self.queue = None
                        self._run("tower", team[0], team[1], extra=team[2:])
                    else:
                        for p in team[1:]:
                            if not self.same_surface(team[0], p):
                                self._meet_up(team[0], p)
                return
            if now > until or not (self.enabled[src.species] and self.enabled[partner.species]):
                self.queue = None
            elif self.ready_user(src) and self.ready_user(partner):
                if self.same_surface(src, partner):
                    self.queue = None
                    self._run(name, src, partner)
                else:
                    self._meet_up(src, partner)
            return
        if self.main.focus_quiet:
            return
        if now >= self.next_watch:
            self.next_watch = now + 1.0
            if self._watch(now):
                return
        if now >= self.next_t:
            ready = [p for p in self.active() if self.ready(p)]
            if len(ready) < 2:
                return
            team = self.tower_team()
            if (team and all(self.ready(p) for p in team) and random.random() < 0.18
                    and all(self.same_surface(team[0], p) for p in team[1:])):
                self.next_t = now + random.uniform(60, 120)
                self._run("tower", team[0], team[1], extra=team[2:])
                return
            pairs = [(a, b) for i, a in enumerate(ready) for b in ready[i + 1:]]
            same = [pr for pr in pairs if self.same_surface(*pr)]
            if not same:
                self._meet_up(*random.choice(pairs))
                self.next_t = now + 8
                return
            A, B = random.choice(same)
            if random.random() < 0.5:
                A, B = B, A
            self.next_t = now + random.uniform(25, 60) * self.gap_mult()
            pool = [("chat", 2.4), ("greet", 1.0), ("hug", 1.0), ("chase", 1.2), ("dance", 1.1),
                    ("high_five", 0.9), ("ride", 0.8), ("nap", 0.5), ("share", 1.0), ("ball", 1.1),
                    ("hideseek", 0.9)]
            if "owl" in (A.species, B.species):
                pool += [("flyshow", 2.0), ("ride", 1.2), ("nap", 1.0)]
            if "penguin" in (A.species, B.species):
                pool += [("argue", 1.5), ("slideride", 1.6)]
            if "pig" in (A.species, B.species):
                pool += [("rollride", 1.6)]
            if "octopus" in (A.species, B.species):
                pool += [("diveseek", 2.0), ("splash", 1.6), ("heist", 1.5), ("surf", 1.8)]
            if "owl" in (A.species, B.species):
                pool += [("carry", 1.8)]
            if min(A.st["hunger"], B.st["hunger"]) < 55:
                pool.append(("share", 2.0))
            if min(A.st["energy"], B.st["energy"]) < 45:
                pool.append(("nap", 2.0))
            names, weights = zip(*pool)
            self._run(random.choices(names, weights)[0], A, B)

    def _scene_ok(self, s):
        for p in s["pets"]:
            if p.hidden_by_user or p.dragging or p.state in ("drag", "climb", "cling", "hiding", "peek"):
                return False
            if not p.isVisible() and p not in s["hidden"]:       # (con đang trốn thì cố tình bị ẩn)
                return False
            if p.errand or p.seek is not None or (p.ball is not None and s["name"] != "ball"):
                return False
            if p.on is None and p.state not in ("fly", "hang", "roll") and p.ride_on is None:  # đang nhảy/rơi: cho phép một lúc ngắn
                s["air"] += 0.06
                if s["air"] > 4.0:
                    return False
            else:
                s["air"] = 0.0
        if s["name"] not in ("nap", "guard", "wake") and any(p.state == "sleep" for p in s["pets"]):
            return False
        if time.time() - s["t0"] > s["limit"]:
            return False
        return True

    def _end(self, s):
        self.scene = None
        self.last_end = time.time()
        self.next_t = max(self.next_t, self.last_end + random.uniform(20, 45) * self.gap_mult())
        try:
            s["gen"].close()
        except Exception:
            pass
        self.coop_ball = False
        owner = next((p for p in s["pets"] if p.ball is not None and p.ball_owner is None), None)
        for p in s["pets"]:
            if p.ball_owner is not None:
                p.ball = p.ball_owner = None
        if s["name"] == "ball" and owner is not None:
            owner.ball_close()
        for p in s["hidden"]:                         # đang trốn mà cảnh hỏng/dừng thì hiện ra lại
            if not p.hidden_by_user and not p.auto_hidden:
                p.show()
        for p in s["pets"]:
            if p.dive is not None:                      # đang lặn dưới nước mà cảnh dừng: cho trồi lên
                p.dive["hold"] = False
                p.dive["release"] = True
            p.social = False
            p.goto = None
            p.friend = None
            if s["name"] == "tower":
                p.tower_compression = 0.0
                p.tower_balance = None
            if p.state == "fly":
                p.land()
            if p.state == "slide":
                p.vx = 0.0
                p._set("idle", 0.5)
            if p.state in ("curl", "roll"):
                p.roll_ang = 0.0
                p._set("idle", 0.5)
            if p.ride_on is not None:
                p.ride_on = None
                p.on = None
                p.vx = p.vy = 0.0
                p._set("fall", 99)
            if p.hang_on is not None:                           # đang bị cú gắp mà cảnh dừng: thả rơi xuống
                p.hang_on = None
                p.on = None
                p.vx = p.vy = 0.0
                p._set("fall", 99)
            if p.surf is not None:                              # đang lướt nước: trồi lên
                p.surf["goals"] = []
                p.surf["phase"], p.surf["t"] = "out", 0.0
            if s["name"] == "nap" and p.state == "sleep":
                p.focus_until = 0.0
                p.wake(force=True)
            elif p.state in ("idle", "walk", "run", "sit", "look", "happy", "wave", "laugh", "dance", "think"):
                p._set("idle", 0.4)

    def _watch(self, now):
        """Phản ứng tức thời: bạn bị kéo, chóng mặt, hoặc đang ngủ."""
        act = self.active()
        for p in act:
            if p.dragging and now - self.dragged[id(p)] > 25:
                for q in act:
                    if q is not p and self.ready(q):
                        self.dragged[id(p)] = now
                        self.line(q, p, DRAG_WORRY, 3.2, "alert")
                        q._set("surprised", 1.2)
                        return True
        for o in act:                                        # bạch tuộc tham lam: thấy bạn có đồ ăn là rình giật
            if (o.species == "octopus" and self.ready(o) and now - self.last_snatch > 120 and random.random() < 0.3):
                for q in act:
                    if (q is not o and q.foods and q.on == o.on and o.on is not None
                            and any(f["rest"] and f["on"] == o.on for f in q.foods)):
                        self.last_snatch = now
                        self._run("snatch", o, q)
                        return True
        for p in act:                                        # cánh cụt vừa nổi cơn thịnh nộ: có bạn chạy tới dỗ
            if (p.species == "penguin" and p.tantrum_at != self.calm_seen and now - p.tantrum_at < 5
                    and now - self.last_calm > 60 and random.random() < 0.5):
                self.calm_seen = p.tantrum_at
                for q in act:
                    if q is not p and self.ready(q) and q.on == p.on and p.on is not None:
                        self.last_calm = now
                        self._run("calm", q, p)
                        return True
        for p in act:
            for q in act:
                if q is p or not self.ready(q) or p.on is None or q.on != p.on:
                    continue
                if p.state == "dizzy":
                    self._run("comfort", q, p)
                    return True
                if p.state == "sleep" and not p.focus_until and now - self.last_end > 20 and random.random() < 0.05:
                    if p.species == "owl" and q.species != "owl" and random.random() < 0.6:
                        self._run("wake", q, p)
                    elif not p.auto_sleep:
                        self._run("guard", q, p)
                    else:
                        continue
                    return True
        return False

    # ------------------------------------------------------------------ lệnh gõ / giọng nói
    def route(self, text, src, *, confirm_expense=None):
        """Trả về True nếu lệnh liên quan tới bạn bè (Heo/Cú) hoặc các trò chơi chung."""
        t = appfinder.norm(text)
        if not t:
            return False
        m = PET_PREFIX.match(t)
        m2 = PET_ANY.search(t)
        if m or m2:
            name = (m or m2).group(2 if m else 3)
            species = NAME_WORD[name]
            target = next((p for p in self.members if p.species == species), None)
            if target is not None:
                if m:
                    k = (1 if t.startswith("ban ") else 0) + len(name.split())
                    parts = text.strip().split(None, k)
                    rest = parts[-1] if len(parts) > k else ""
                else:
                    rest = re.sub(r"(?i)\b(bạn\s+)?(cánh cụt|canh cut|heo|cú|cu|bạch tuộc|bach tuoc)\b", " ", text, count=1).strip()
                if not self.enabled[species]:
                    src.say(f"Bạn {NAMES[species]} đang nghỉ, bật lại trong Cài đặt nhé!", 3, priority=True)
                    return True
                if rest and rest != text.strip():
                    target.run_command(rest, confirm_expense=confirm_expense)
                else:
                    target.say(random.choice(["Gọi mình hả?", "Mình đây!"]), 3, priority=True, sound="happy")
                return True
        for keys, scene in SCENE_KEYS:
            if any(k in t for k in keys):
                if scene == "tower":
                    self.start_tower(src)
                    return True
                partner = None
                for w, species in NAME_WORD.items():
                    if re.search(r"\b" + w + r"\b", t):
                        partner = next((p for p in self.active() if p.species == species), None)
                self.start(scene, src, partner)
                return True
        return False

    # ================================================================== CÁC CẢNH
    def s_greet(self, A, B):
        g = self.go_near(A, B, 1.15)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, GREET, 3.0, "happy")
        A._set("wave", 2.2)
        yield 1.4
        self.line(B, A, REPLY, 3.0, "happy")
        B._set("wave", 2.2)
        A.emit("heart", 1)
        B.emit("heart", 2)
        yield 2.6
        self.stand(A, B, sec=3)
        yield 1.0

    def s_hug(self, A, B):
        g = self.go_near(A, B, 0.9)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, HUG, 2.8, "happy")
        A._set("happy", 3.2)
        B._set("happy", 3.2)
        for _ in range(3):
            A.emit("heart", 1)
            B.emit("heart", 1)
            yield 0.9
        self.line(B, A, HUG, 2.6, "happy")
        yield 1.6

    def s_high_five(self, A, B):
        g = self.go_near(A, B, 1.5)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, HIGH5, 2.2)
        yield 0.9
        for p in (A, B):
            p.vy = -650 * p.u
            p.vx = 0.0
            p.on = None
            p.squash = -0.2
            p._set("jump", 2.5)
        yield 0.35
        for p in (A, B):
            p.emit("star", 3)
        self.line(B, A, HIGH5, 2.2, "happy")
        yield 1.6

    def s_dance(self, A, B):
        g = self.go_near(A, B, 1.1)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, DANCE, 2.6, "happy")
        yield 0.6
        A._set("dance", 7.0)
        B._set("dance", 7.0)
        self.line(B, A, DANCE, 2.6, "happy")
        for _ in range(6):
            A.emit("note", 1)
            B.emit("note", 1)
            yield 1.1
        self.stand(A, B, sec=3)
        A._set("laugh", 2.0)
        B._set("laugh", 2.0)
        yield 2.0

    def s_chat(self, A, B):
        roles = {A.species, B.species}
        pool = [d for d in CHATS if {w for w, _ in d} == roles] or CHATS[:1]
        dialog = random.choice(pool)
        g = self.go_near(A, B, 1.15)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        yield 0.4
        for who, text in dialog:
            p = A if A.species == who else B
            q = B if p is A else A
            self.face_each(p, q)
            p._set("idle", 99)
            self.say(p, text, 3.8, "click")
            if text.endswith("!"):
                p._set("happy", 1.2)
            else:
                q._set("look", 1.2)
            yield 2.2 + 0.055 * len(text)
        A.emit("heart", 1)
        B.emit("heart", 1)
        yield 1.0

    def s_chase(self, A, B):
        g = self.go_near(A, B, 1.0)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.say(A, "Chạm bạn rồi! Giờ bạn đuổi mình nhé!" if A.species == "penguin" else "Chạm rồi! Đuổi mình đi!", 2.6)
        yield 1.8
        for rnd in range(4):
            runner, chaser = (A, B) if rnd % 2 == 0 else (B, A)
            seg = runner._seg_here() or chaser._seg_here()
            if seg is None:
                return
            self.line(runner, chaser, CHASE_RUN, 2.0)
            self.line(chaser, runner, CHASE_GO, 2.0)
            t0 = time.time()
            hold = {}
            hold["c"] = chaser.start_goto(runner.px, run=True, tol=self.gap(runner, chaser, 1.0), timeout=9)
            hold["r"] = runner.start_goto(self._flee_x(runner, chaser, seg), run=True, tol=14, timeout=9)

            def cond(runner=runner, chaser=chaser, seg=seg, hold=hold, t0=t0):
                if hold["c"]["finished"]:
                    hold["c"] = chaser.start_goto(runner.px, run=True, tol=self.gap(runner, chaser, 1.0), timeout=9)
                hold["c"]["x"] = runner.px
                if hold["r"]["finished"]:
                    hold["r"] = runner.start_goto(self._flee_x(runner, chaser, seg), run=True, tol=14, timeout=9)
                near = abs(runner.px - chaser.px) <= self.gap(runner, chaser, 1.12)
                return near or time.time() - t0 > 7.5

            yield self.until(cond, 10)
            for p in (A, B):                       # cú đang bay thì hạ cánh trước khi đứng lại
                if p.state == "fly":
                    p.land()
            yield 0.6
            caught = abs(runner.px - chaser.px) <= self.gap(runner, chaser, 1.3)
            self.stand(A, B, sec=2.5)
            if caught:
                self.line(chaser, runner, CHASE_CAUGHT, 2.2, "happy")
                runner._set("laugh", 1.6)
                chaser._set("happy", 1.6)
            else:
                self.line(chaser, runner, CHASE_TIRED, 2.2, "yawn")
                chaser._set("sit", 2.0)
            yield 2.3
        self.stand(A, B, sec=3)
        A._set("laugh", 2.0)
        B._set("laugh", 2.0)
        A.emit("heart", 1)
        B.emit("heart", 1)
        yield 2.0

    def _flee_x(self, runner, chaser, seg):
        u = runner.u
        sgn = 1 if runner.px >= chaser.px else -1
        for _ in range(2):
            tx = runner.px + sgn * random.uniform(300, 560) * u
            tx = max(seg.x0 + 30, min(seg.x1 - 30, tx))
            if abs(tx - runner.px) > 150 * u:
                return tx
            sgn = -sgn
        return max(seg.x0 + 30, min(seg.x1 - 30, runner.px - sgn * 300 * u))

    def s_nap(self, A, B):
        g = self.go_near(A, B, 0.95)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, NAP_ASK, 3.0, "yawn")
        yield 2.6
        B._set("sit", 1.5)
        A._set("sit", 1.5)
        yield 1.4
        dur = random.uniform(28, 45)
        for p in (A, B):
            p.focus_until = time.time() + dur + 8
            p.auto_sleep = False
            p._set("sleep", 9999)
        yield dur
        for p in (A, B):
            p.focus_until = 0.0
            p.wake(force=True)
        self.line(A, B, NAP_WAKE, 3.0, "yawn")
        yield 1.6
        self.line(B, A, NAP_WAKE, 3.0, "yawn")
        yield 2.0

    def s_share(self, A, B):
        g = self.go_near(A, B, 1.9)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, SHARE, 3.0, "happy")
        yield 1.6
        key = random.choice([k for k in self.foods if k not in ("fish", "coin")] or list(self.foods))
        mx = (A.px + B.px) / 2.0
        for p, dx in ((A, -1), (B, 1)):
            p.social = False                        # cho phép chạy tới ăn
            p.drop_food(key, at=(mx + dx * 40 * p.u, p.y - 260 * p.u))
        self.line(B, A, SHARE, 2.6, "happy")
        yield self.until(lambda: not A.foods and not B.foods and A.state not in ("eat",) and B.state not in ("eat",), 25)
        A.social = B.social = True
        yield 1.0
        self.stand(A, B, sec=4)
        self.face_each(A, B)
        self.line(A, B, SHARE_END, 3.0, "happy")
        A.emit("heart", 1)
        yield 1.8
        self.line(B, A, SHARE_END, 3.0, "happy")
        B.emit("heart", 1)
        yield 2.0

    def _backride(self, C, X, mode):
        """C (cánh cụt / heo) cõng X trên lưng rồi trượt băng ('slide') hoặc lăn tròn ('roll') qua vài chặng."""
        slide = mode == "slide"
        ASK, OK, RR, RC, END = ((BSL_ASK, BSL_OK, BSL_R, BSL_C, BSL_END) if slide
                                else (BRL_ASK, BRL_OK, BRL_R, BRL_C, BRL_END))
        g = self.go_near(X, C, 0.7)
        yield self.arrive(g)
        self.stand(X, C)
        self.face_each(X, C)
        self.line(X, C, ASK, 3.0)
        yield 2.2
        self.line(C, X, OK, 3.0, "happy")
        yield 1.6
        X.vy = -640 * X.u
        X.vx = (C.px - X.px) / 0.55
        X.on = None
        X._set("jump", 1.5)
        yield 0.55
        X.ride_on = C
        X.ride_dx = 0.0
        X._set("sit", 3.0)
        X.raise_()
        yield 0.6
        n_talk = 0
        for leg in range(3):
            seg = C._seg_here()
            if seg is None or X.ride_on is not C:
                break
            mid = (seg.x0 + seg.x1) / 2
            d = 1 if C.px < mid else -1
            tx = C.px + d * random.uniform(380, 700) * C.u
            tx = max(seg.x0 + 70, min(seg.x1 - 70, tx))
            if abs(tx - C.px) < 160 * C.u:
                break
            gg = dict(x=tx, run=False, tol=18.0, until=time.time() + 14, finished=False, done=False)
            dist = abs(tx - C.px)
            if slide:
                C.start_slide(dur=min(6.0, dist / (200 * C.u * C.cfg["speed"]) + 1.2), v0=300 * C.cfg["speed"],
                              direction=1 if tx > C.px else -1, goto=gg, quiet=True)
                started = C.state == "slide"
            else:
                C.roll(dur=min(7.0, dist / (190 * C.u * C.cfg["speed"]) + 1.5),
                       direction=1 if tx > C.px else -1, goto=gg, quiet=True)
                started = C.state in ("curl", "roll")
            if not started:
                break
            if n_talk < 4:
                p, q = (X, C) if n_talk % 2 == 0 else (C, X)
                self.line(p, q, RR if p is X else RC, 2.8)
                n_talk += 1
            X.raise_()
            yield self.until(lambda gg=gg: gg["finished"], 14)
            self.stand(C, sec=2.0)
            X._set("happy", 1.4)
            yield 1.6
        self.stand(C)
        self.line(X, C, END, 3.0, "happy")
        yield 1.8
        X.ride_on = None
        X.on = None
        X.vy = -300 * X.u
        X.vx = random.choice((-1, 1)) * 90 * X.u
        X._set("jump", 1.2)
        yield 1.4
        self.line(C, X, END, 3.0, "happy")
        yield 2.0

    def s_slideride(self, A, B):
        C = A if A.species == "penguin" else B
        yield from self._backride(C, B if C is A else A, "slide")

    def s_rollride(self, A, B):
        C = A if A.species == "pig" else B
        yield from self._backride(C, B if C is A else A, "roll")

    def s_ride(self, A, B):
        order = {"owl": 0, "penguin": 1, "octopus": 2, "pig": 3}
        rider = min((A, B), key=lambda p: order[p.species])
        carrier = B if rider is A else A
        g = self.go_near(rider, carrier, 0.7)
        yield self.arrive(g)
        self.stand(rider, carrier)
        self.face_each(rider, carrier)
        self.line(rider, carrier, RIDE_ASK, 3.0)
        yield 2.2
        self.line(carrier, rider, RIDE_OK, 3.0, "happy")
        yield 1.6
        rider.vy = -640 * rider.u
        rider.vx = (carrier.px - rider.px) / 0.55
        rider.on = None
        rider._set("jump", 1.5)
        yield 0.55
        rider.ride_on = carrier
        rider.ride_dx = 0.0
        rider._set("sit", 3.0)
        rider.raise_()
        t_end = time.time() + random.uniform(16, 24)
        n_talk = 0
        while time.time() < t_end:
            seg = carrier._seg_here()
            if seg is None:
                break
            tx = carrier.px + random.choice((-1, 1)) * random.uniform(160, 340) * carrier.u
            tx = max(seg.x0 + 40, min(seg.x1 - 40, tx))
            gg = carrier.start_goto(tx, run=False, tol=16, timeout=9)
            rider.face = carrier.face
            if n_talk < 5 and random.random() < 0.8:
                p, q = (rider, carrier) if n_talk % 2 == 0 else (carrier, rider)
                self.line(p, q, RIDE_R if p is rider else RIDE_C, 3.0)
                n_talk += 1
                if p is rider:
                    rider._set("wave", 1.6)
            rider.raise_()
            yield self.until(lambda gg=gg: gg["finished"], 10)
            self.stand(carrier, sec=2.0)
            rider._set("happy", 1.4)
            yield 1.6
        self.stand(carrier)
        self.line(rider, carrier, RIDE_END, 3.0, "happy")
        yield 1.8
        rider.ride_on = None
        rider.on = None
        rider.vy = -300 * rider.u
        rider.vx = random.choice((-1, 1)) * 90 * rider.u
        rider._set("jump", 1.2)
        yield 1.4
        self.line(carrier, rider, RIDE_END, 3.0, "happy")
        yield 2.0

    # ---- cảnh phản ứng ----
    def s_guard(self, A, B):
        """A (đang thức) canh cho B (đang ngủ)."""
        g = self.go_near(A, B, 1.4)
        yield self.arrive(g)
        self.stand(A)
        self.face(A, B)
        self.line(A, B, GUARD, 3.4)
        yield 3.0
        A._set("sit", 999)
        yield self.until(lambda: B.state != "sleep", 90)
        if B.state != "sleep":
            A._set("happy", 2.0)
            self.line(A, B, GUARD_WAKE, 3.0, "happy")
            yield 2.5
        self.stand(A, sec=2)

    def s_comfort(self, A, B):
        """A chạy tới an ủi B (đang chóng mặt)."""
        g = self.go_near(A, B, 1.0, run=True)
        yield self.arrive(g)
        self.stand(A)
        self.face(A, B)
        self.line(A, B, COMFORT_ASK, 3.0, "alert")
        yield 2.4
        self.line(B, A, COMFORT_ANS, 3.0)
        A.emit("heart", 2)
        yield 2.6

    # ---- chơi bóng chung / trốn tìm / lăn đua ----
    def s_ball(self, A, B):
        g = self.go_near(A, B, 3.4)
        yield self.arrive(g)
        self.stand(A, B)
        self.face_each(A, B)
        self.line(A, B, BALL_ASK, 3.0, "happy")
        yield 1.8
        A.coop_spawn_ball((A.px + B.px) / 2.0)
        ball = A.ball
        B.ball = ball
        B.ball_owner = A
        self.coop_ball = True
        A.social = B.social = False                      # thả ra để hai bạn tự chạy theo bóng
        t_end = time.time() + 38
        next_talk = time.time() + 6
        while time.time() < t_end and A.ball is ball:
            if time.time() >= next_talk:
                next_talk = time.time() + random.uniform(6, 9)
                p = random.choice((A, B))
                self.line(p, B if p is A else A, BALL_TALK, 2.2)
            yield 0.5
        kicks = ball.get("kicks", 0)
        self.coop_ball = False
        B.ball = B.ball_owner = None
        A.ball_close()
        A.social = B.social = True
        self.stand(A, B, sec=3)
        self.face_each(A, B)
        yield 0.8
        self.line(A, B, BALL_END, 3.4, "happy", n=kicks)
        A._set("happy", 2.2)
        B._set("happy", 2.2)
        A.emit("heart", 1)
        B.emit("heart", 1)
        yield 3.6

    def s_hideseek(self, A, B):
        for rnd in range(2):
            Hd, S = (A, B) if rnd == 0 else (B, A)
            seg = Hd._seg_here()
            if seg is None:
                return
            g = self.go_near(Hd, S, 1.4)
            yield self.arrive(g)
            self.stand(Hd, S)
            self.face_each(Hd, S)
            self.line(Hd, S, HIDE_ASK, 3.2, "happy")
            yield 1.8
            away = -1 if S.px > Hd.px else 1               # người trốn chạy ra xa người tìm
            S.face = S.dir = -away                           # người tìm quay mặt đi, đếm số
            S._set("sit", 99)
            hide_x = Hd.px + away * random.uniform(420, 650) * Hd.u
            hide_x = max(seg.x0 + 50, min(seg.x1 - 50, hide_x))
            if abs(hide_x - S.px) < 300 * Hd.u:              # sát mép quá thì chạy về phía bên kia
                hide_x = max(seg.x0 + 50, min(seg.x1 - 50, S.px - away * random.uniform(420, 650) * Hd.u))
            gH = Hd.start_goto(hide_x, run=True, tol=14, timeout=18)
            self.say(S, "Một... hai... ba...", 1.8, "click")
            yield 1.9
            self.say(S, "Bốn... năm!", 1.6, "click")
            yield self.until(lambda gH=gH: gH["finished"], 22)
            Hd.emit("puff", 3)                               # biến mất
            self.scene["hidden"].append(Hd)
            Hd.vx = 0.0
            Hd._set("idle", 99)
            Hd.hide()
            self.face(S, Hd)
            self.say(S, "Mình tới tìm nè!", 2.4, "happy")
            S._set("idle", 99)
            yield 1.6
            for _ in range(2):                               # đi loanh quanh tìm
                wx = S.px + random.choice((-1, 1)) * random.uniform(180, 340) * S.u
                wx = max(seg.x0 + 80, min(seg.x1 - 80, wx))
                gS = S.start_goto(wx, run=False, tol=22, timeout=10)
                yield self.arrive(gS)
                S.vx = 0.0
                S._set("look", 1.6)
                self.line(S, Hd, HIDE_SEEK, 2.6)
                yield 2.7
            gS = S.start_goto(hide_x - (1 if S.px < hide_x else -1) * 70 * S.u, run=True, tol=26, timeout=14)
            yield self.arrive(gS)
            S.vx = 0.0
            self.face(S, Hd)
            S._set("surprised", 1.0)
            yield 0.9
            self.scene["hidden"].remove(Hd)                  # hiện ra
            Hd.show()
            Hd.emit("star", 3)
            Hd._set("happy", 2.4)
            self.face(Hd, S)
            self.line(Hd, S, HIDE_POP, 2.8, "happy")
            yield 1.6
            self.line(S, Hd, HIDE_FOUND, 2.8, "happy")
            S._set("happy", 2.2)
            S.emit("heart", 1)
            yield 3.0
        self.stand(A, B, sec=3)
        A._set("laugh", 2.0)
        B._set("laugh", 2.0)
        yield 2.2

    # ---- cảnh riêng của cú lười ----
    def s_flyshow(self, A, B):
        """Cú bay lượn trên cao cho bạn xem, bạn reo hò bên dưới."""
        O = A if A.species == "owl" else B
        X = B if O is A else A
        g = self.go_near(O, X, 2.4)
        yield self.arrive(g)
        self.stand(O, X)
        self.face_each(O, X)
        self.line(X, O, FLY_ASK, 3.0, "happy")
        yield 2.2
        self.say(O, random.choice(FLY_OK), 2.6, "click")
        yield 1.6
        seg = X._seg_here()
        if seg is None:
            return
        top = O.vbounds[1] + O.sh
        for i in range(3):
            hx = max(seg.x0 + 60, min(seg.x1 - 60, X.px + random.uniform(-380, 380) * O.u))
            hy = max(top, X.y - random.uniform(190, 330) * O.u)
            goal = dict(x=hx, y=hy, tol=24, until=time.time() + 9, finished=False, done=False)
            self.fly(O, goal)
            yield self.until(lambda goal=goal: goal["finished"], 11)
            X._set("happy", 1.4)
            X.emit("star", 2)
            self.face(X, O)
            self.line(X, O, FLY_CHEER, 2.4, "happy")
            O.emit("star", 2)
            yield 1.6
        side = 1 if O.px < X.px else -1
        lx = max(seg.x0 + 30, min(seg.x1 - 30, X.px - side * self.gap(O, X, 1.4)))
        goal = dict(x=lx, y=None, key=X.on, tol=16, until=time.time() + 12, finished=False, done=False)
        self.fly(O, goal)
        yield self.until(lambda: goal["finished"], 14)
        self.stand(O, X, sec=4)
        self.face_each(O, X)
        self.say(O, random.choice(FLY_END), 3.2, "yawn")
        O._set("sit", 5)
        X._set("laugh", 2.0)
        yield 3.2

    def s_wake(self, A, B):
        """A (đang thức) gọi B (cú lười, đang ngủ) dậy chơi; cú càu nhàu rồi ngủ tiếp."""
        g = self.go_near(A, B, 1.2)
        yield self.arrive(g)
        self.stand(A)
        self.face(A, B)
        for i in range(2):
            self.line(A, B, WAKE_ASK, 2.8, "click")
            A._set("wave", 1.6)
            yield 2.4
            if i == 0:
                B.wake(force=True)
                self.say(B, random.choice(WAKE_GRUMBLE), 2.8, "yawn")
                yield 2.6
        B.wake(force=True)
        self.say(B, random.choice(WAKE_GRUMBLE), 2.8, "yawn")
        yield 2.6
        B.auto_sleep = False
        B._set("sleep", 9999)                                # cú ngủ tiếp
        yield 1.0
        self.line(A, B, WAKE_GIVEUP, 3.0)
        A._set("sit", 3.0)
        yield 3.2

    def _tower_positions(self, team):
        """Chọn các đích riêng quanh chỗ xếp tháp trên cùng một đoạn bề mặt."""
        octopus, pig, penguin, owl = team
        segments = [p._seg_here() for p in team]
        if any(seg is None for seg in segments):
            return None
        margin = max(30, max(p.sw * 0.4 + 8 for p in team))
        left = max(seg.x0 for seg in segments) + margin
        right = min(seg.x1 for seg in segments) - margin
        if right <= left:
            return None

        center = sum(p.px for p in team) / len(team)
        spacing = min(self.gap(octopus, pig, 0.9), (right - left) / 5)
        side = 1 if pig.px <= penguin.px else -1
        offsets = (0, -side * spacing, side * spacing, (2 if owl.px >= center else -2) * spacing)
        lo, hi = left - min(offsets), right - max(offsets)
        center = max(lo, min(hi, center))
        candidates = [max(lo, min(hi, center + step * spacing)) for step in (0, -1, 1, -2, 2)]

        def score(x):
            # Ưu tiên một đoạn tiếp cận nhìn thấy được cho cả bốn, kể cả khi cả nhóm đã tụ lại.
            nearest = min(abs(x + offset - p.px) / p.u for p, offset in zip(team, offsets))
            return min(nearest, 75), -abs(x - center)

        anchor = max(candidates, key=score)
        return tuple(anchor + offset for offset in offsets)

    def _tower_impact(self, carriers, strength=0.16):
        for depth, carrier in enumerate(reversed(carriers)):
            carrier.tower_compression = max(carrier.tower_compression, strength * 0.68 ** depth)

    def s_tower(self, octopus, pig, penguin, owl):
        """Bạch tuộc lặn nửa người và chở heo, cánh cụt, cú theo thứ tự từ dưới lên."""
        team = (octopus, pig, penguin, owl)
        positions = self._tower_positions(team)
        if positions is None or not octopus.start_surf((positions[0],)):
            return
        surface = octopus.on
        travel = max(abs(x - p.px) / (85 * p.u * min(1, p.cfg["speed"])) for p, x in zip(team, positions))
        timeout = max(12, travel + 5)
        now = time.time()
        approaches = [dict(x=x, y=None, key=surface, run=False, tol=max(12, 10 * p.u),
                           until=now + timeout, finished=False, done=False)
                      for p, x in zip(team[1:], positions[1:])]
        pig.roll(dur=timeout, direction=1 if positions[1] > pig.px else -1, goto=approaches[0], quiet=True)
        penguin.start_slide(v0=300 * penguin.cfg["speed"], direction=1 if positions[2] > penguin.px else -1,
                            dur=timeout, goto=approaches[1], quiet=True)
        owl.start_fly(approaches[2])
        yield self.until(lambda: octopus.surf is None and all(g["finished"] for g in approaches), timeout + 1)
        if (octopus.surf is not None or abs(octopus.px - positions[0]) > 16 * octopus.u
                or not all(g["done"] for g in approaches) or any(p.on != surface for p in team)):
            return
        self.stand(*team)
        self.say(octopus, "Lên nào! Mình đưa cả hội lướt nước!", 2.6, "happy")

        for level, (rider, carrier) in enumerate(((pig, octopus), (penguin, pig)), 1):
            gravity = 1800 * rider.u
            rise = max(0, rider.y - carrier.y + carrier._ride_height())
            flight = max(0.58, (2 * rise / gravity) ** 0.5 + 0.18)
            rider.vy = -rise / flight - gravity * flight / 2
            rider.vx = (carrier.px - rider.px) / flight
            rider.on = None
            rider._set("jump", flight + 0.6)

            def at_carrier_height():
                return rider.vy >= 0 and rider.y >= carrier.y - carrier._ride_height()

            yield self.until(at_carrier_height, flight + 0.55)
            if not at_carrier_height() or abs(rider.px - carrier.px) > max(24, 24 * rider.u):
                return
            self._tower_impact(team[:level])
            if carrier is octopus:
                octopus.emit_ripple()
                octopus.emit_splash(3 if octopus.focus_quiet else 7)
            rider.ride_on = carrier
            rider.ride_dx = 0.0
            rider._set("sit", 3.0)
            rider._ride_follow(0)
            rider.raise_()
            yield 0.38

        landing_side = 1 if owl.px <= penguin.px else -1
        goal = dict(x=penguin.px, y=penguin.y - penguin._ride_height(), tol=max(3, 3 * owl.u),
                    until=time.time() + 8, finished=False, done=False)
        self.fly(owl, goal)
        yield self.until(lambda: goal["finished"], 9)
        if not goal["done"]:
            return
        owl.fly_goal = None
        self._tower_impact(team[:-1], strength=0.085)
        duration = 0.86
        delay = 0.055
        started = time.monotonic()
        for level, pet in enumerate(team):
            pet.tower_balance = (started + level * delay, duration, landing_side * (1.65 + 0.85 * level))
        owl.ride_on = penguin
        owl.ride_dx = 0.0
        owl._set("tower_flap", 99)
        owl._ride_follow(0)
        for pet in team:
            pet.raise_()
        yield duration + (len(team) - 1) * delay
        for pet in team:
            pet.tower_balance = None
            pet.emit("heart", 1)

        seg = octopus._seg_here()
        if seg is None:
            return
        left = max(seg.x0 + 35, octopus.px - 520 * octopus.u)
        right = min(seg.x1 - 35, octopus.px + 520 * octopus.u)
        first, second = (right, left) if right - octopus.px >= octopus.px - left else (left, right)
        if not octopus.start_surf((first, second, first)):
            return
        yield self.until(lambda: octopus.surf is None, 35)
        if octopus.surf is not None:
            return

        self.say(octopus, "Cập bến rồi!", 2.0, "happy")
        for i, rider in enumerate((owl, penguin, pig)):
            rider.ride_on = None
            rider.on = None
            rider.vy = -220 * rider.u
            side = -octopus.face if i == 1 else octopus.face
            rider.vx = side * (110 + i * 60) * rider.u
            rider._set("jump", 1.2)
            yield 0.32
        yield 1.4

    # ---- cánh cụt phẫn nộ: cãi nhau rồi làm lành / bạn tới dỗ ----
    def s_argue(self, A, B):
        P = A if A.species == "penguin" else B
        X = B if P is A else A
        g = self.go_near(P, X, 1.2, run=True)
        yield self.arrive(g)
        self.stand(P, X)
        self.face_each(P, X)
        self.line(P, X, ARGUE_START, 3.0, "alert")
        P._set("angry", 2.4)
        yield 2.6
        self.line(X, P, ARGUE_REPLY, 3.0)
        yield 2.4
        self.line(P, X, ARGUE_ESC, 3.0, "alert")
        P.tantrum()
        X._set("surprised", 1.4)
        yield 3.6
        self.line(X, P, ARGUE_SORRY, 3.4)
        X._set("sit", 3.0)
        yield 3.0
        P.bump_anger(-30)
        self.line(P, X, ARGUE_END, 3.4, "click")
        P._set("sit", 2.5)
        P.emit("heart", 1)
        X.emit("heart", 2)
        yield 3.4

    def s_calm(self, A, B):
        """A (bạn) chạy tới dỗ B (cánh cụt đang nổi giận)."""
        g = self.go_near(A, B, 1.1, run=True)
        yield self.arrive(g)
        self.stand(A)
        self.face(A, B)
        self.line(A, B, CALM_ASK, 3.2, "click")
        yield 3.0
        B.bump_anger(-30)
        self.say(B, random.choice(CALM_ANS["penguin"]), 3.0, "click")
        B._set("sit", 2.5)
        A.emit("heart", 2)
        yield 3.0

    # ---- bạch tuộc: nước và tham lam ----
    def _transfer_food(self, f, src, dst):
        if f in src.foods:
            src.foods.remove(f)
        dst.foods.append(f)
        f["wait"] = 0.0

    def s_diveseek(self, A, B):
        """Trốn tìm dưới nước: bạch tuộc lặn và bơi ngầm đi trốn (chỉ để lại bong bóng), bạn đi tìm; tìm tới nơi thì
        bạch tuộc trồi lên phụt mực, tạt nước ướt người."""
        O = A if A.species == "octopus" else B
        X = B if O is A else A
        for rnd in range(2):
            seg = O._seg_here()
            if seg is None:
                return
            g = self.go_near(O, X, 1.4)
            yield self.arrive(g)
            self.stand(O, X)
            self.face_each(O, X)
            self.line(O, X, HDIVE_ASK, 3.2, "happy")
            yield 1.8
            away = -1 if X.px > O.px else 1
            X.face = X.dir = -away
            X._set("sit", 99)
            hide_x = O.px + away * random.uniform(420, 700) * O.u
            hide_x = max(seg.x0 + 50, min(seg.x1 - 50, hide_x))
            if abs(hide_x - X.px) < 300 * O.u:
                hide_x = max(seg.x0 + 50, min(seg.x1 - 50, X.px - away * random.uniform(420, 700) * O.u))
            d = O.dive_to(hide_x, hold=True, max_t=20, ink=True)
            if d is None:
                return
            self.say(X, "Một... hai... ba...", 1.8, "click")
            yield 1.9
            self.say(X, "Bốn... năm!", 1.6, "click")
            yield self.until(lambda d=d: d["arrived"], 18)
            self.face(X, O)
            self.say(X, "Mình tới tìm nè!", 2.4, "happy")
            X._set("idle", 99)
            yield 1.6
            for _ in range(2):                                  # đi loanh quanh nghe ngóng bong bóng
                wx = X.px + random.choice((-1, 1)) * random.uniform(180, 340) * X.u
                wx = max(seg.x0 + 80, min(seg.x1 - 80, wx))
                gS = X.start_goto(wx, run=False, tol=22, timeout=10)
                yield self.arrive(gS)
                X.vx = 0.0
                X._set("look", 1.6)
                self.line(X, O, HDIVE_SEEK, 2.8)
                yield 2.9
            gS = X.start_goto(hide_x - (1 if X.px < hide_x else -1) * 90 * X.u, run=True, tol=30, timeout=14)
            yield self.arrive(gS)
            X.vx = 0.0
            self.face(X, O)
            X._set("surprised", 0.8)
            yield 0.7
            d["release"] = True                                 # bạch tuộc phụt lên
            yield 0.55
            X.get_wet()
            O.emit("ink", 2)
            yield self.until(lambda: O.dive is None, 6)
            self.face_each(O, X)
            self.line(O, X, HDIVE_POP, 2.8, "happy")
            O._set("laugh", 2.0)
            yield 2.0
            self.line(X, O, HDIVE_FOUND, 2.8, "alert")
            yield 3.0
        self.stand(O, X, sec=3)
        yield 1.0

    def s_splash(self, A, B):
        """Bạch tuộc lặn, bơi ngầm tới chân bạn rồi bùm một cái tạt nước ướt sũng."""
        O = A if A.species == "octopus" else B
        X = B if O is A else A
        g = self.go_near(O, X, 2.6)
        yield self.arrive(g)
        self.stand(O, X)
        self.face_each(O, X)
        self.line(O, X, SPLASH_ASK, 2.8, "happy")
        yield 2.2
        d = O.dive_to(X.px, hold=True, max_t=14)
        if d is None:
            return
        yield self.until(lambda: d["arrived"], 14)
        yield 0.5
        d["release"] = True
        yield 0.5
        X.get_wet()
        if X.species == "penguin":
            X.tantrum()
        yield self.until(lambda: O.dive is None, 6)
        self.line(O, X, SPLASH_POP, 2.6, "happy")
        O._set("laugh", 2.0)
        yield 2.2
        self.line(X, O, SPLASH_REPLY, 3.0, "alert")
        yield 3.2

    def _heist_tail(self, O, X):
        """O vừa giật được món ăn của X: ăn hết, khoe, rồi lặn chạy trốn; X tức giận đuổi theo."""
        O.social = False                                  # để O tự chạy tới ăn món vừa giật được
        self.line(X, O, HEIST_VICTIM, 3.0, "alert")
        X._set("surprised", 1.0)
        yield self.until(lambda: not O.foods and O.state != "eat", 14)
        O.social = True
        O.earn_coin(2)
        O.emit("star", 3)
        self.line(O, X, HEIST_WIN, 2.6, "happy")
        if X.species == "penguin":
            X.tantrum()
        else:
            X._set("angry", 1.6)
        yield 2.4
        seg = O._seg_here()
        if seg is not None:
            far = O.px + random.choice((-1, 1)) * random.uniform(380, 620) * O.u
            far = max(seg.x0 + 60, min(seg.x1 - 60, far))
            O.dive_to(far, hold=False, max_t=6, ink=True)
            self.line(O, X, HEIST_ESCAPE, 2.2)
            X.start_goto(O.px, run=True, tol=30, timeout=5)
            yield 4.5
        self.stand(X, sec=3)
        X._set("sit", 2.5)
        yield self.until(lambda: O.dive is None, 10)
        self.face(O, X)
        self.line(O, X, HEIST_DONE, 3.0, "happy")
        yield 3.0

    def s_heist(self, A, B):
        """Bạn thả đồ ăn xuống, bạch tuộc nhanh tay giật mất."""
        O = A if A.species == "octopus" else B
        X = B if O is A else A
        g = self.go_near(O, X, 3.2)
        yield self.arrive(g)
        self.stand(O, X)
        self.face_each(O, X)
        self.line(O, X, HEIST_SNEAK, 2.6)
        yield 2.2
        key = random.choice([k for k in self.foods if k not in ("fish", "coin")] or list(self.foods))
        side = 1 if X.px > O.px else -1
        X.drop_food(key, at=(O.px + side * 70 * O.u, X.y - 240 * X.u))
        yield self.until(lambda: bool(X.foods), 2)
        f = X.foods[-1] if X.foods else None
        if f is None:
            return
        self._transfer_food(f, X, O)
        yield from self._heist_tail(O, X)

    def s_snatch(self, A, B):
        """Bạn đang có đồ ăn (do người dùng thả): bạch tuộc rình rồi giật."""
        O = A if A.species == "octopus" else B
        X = B if O is A else A
        cand = [f for f in X.foods if f["rest"] and f["on"] == O.on]
        if not cand:
            return
        self.line(O, X, HEIST_SNEAK, 2.4)
        yield 1.6
        cand = [f for f in X.foods if f["rest"] and f["on"] == O.on]
        if not cand:
            return
        f = min(cand, key=lambda q: abs(q["x"] - O.px))
        self._transfer_food(f, X, O)
        yield from self._heist_tail(O, X)

    # ---- cú gắp bạn bay cùng ----
    def s_carry(self, A, B):
        """Cú đáp xuống, dùng móng gắp bạn lên rồi bay vòng quanh màn hình, cuối cùng thả bạn xuống nhẹ nhàng."""
        O = A if A.species == "owl" else B
        X = B if O is A else A
        g = self.go_near(O, X, 1.2)
        yield self.arrive(g)
        self.stand(O, X)
        self.face_each(O, X)
        self.line(O, X, CARRY_ASK, 3.0)
        yield 2.2
        self.line(X, O, CARRY_X, 2.6, "alert")
        yield 2.0
        seg = X._seg_here()
        if seg is None:
            return
        up = 35.4 * O.n
        goal = dict(x=X.px, y=X.y - up, tol=12, until=time.time() + 10, finished=False, done=False, speed=260)
        self.fly(O, goal)
        yield self.until(lambda: goal["finished"], 12)
        X.goto = None
        X.hang_on = O                                        # gắp lên!
        X._set("hang", 99)
        X.emit("puff", 2)
        yield 0.6
        top = O.vbounds[1] + O.sh
        for i in range(3):                                   # bay vòng vòng với tải nặng (chậm hơn bình thường)
            tx = random.uniform(seg.x0 + 140, seg.x1 - 140)
            ty = max(top + up, seg.y - up - random.uniform(160, 260) * O.u)
            goal = dict(x=tx, y=ty, tol=16, until=time.time() + 14, finished=False, done=False, speed=215)
            self.fly(O, goal)
            if i == 0:
                self.line(X, O, CARRY_X, 2.8, "alert")
            elif i == 1:
                self.line(O, X, CARRY_O, 2.8, "yawn")
            yield self.until(lambda goal=goal: goal["finished"], 16)
            yield 0.6
        lx = random.uniform(seg.x0 + 140, seg.x1 - 140)
        goal = dict(x=lx, y=seg.y - up, tol=10, until=time.time() + 14, finished=False, done=False, speed=215)
        self.fly(O, goal)
        yield self.until(lambda: goal["finished"], 16)
        X.hang_on = None                                     # thả bạn xuống đất
        X.on, X.on_left, X.y = seg.key, seg.left, seg.y
        X.px = lx
        X.squash = 0.3
        X._set("idle", 1.5)
        X.emit("star", 3)
        side = 1 if O.px < X.px else -1
        goal2 = dict(x=max(seg.x0 + 30, min(seg.x1 - 30, lx - side * self.gap(O, X, 1.4))), y=None, key=seg.key, tol=16,
                     until=time.time() + 12, finished=False, done=False)
        self.fly(O, goal2)
        yield self.until(lambda: goal2["finished"], 14)
        self.stand(O, X, sec=4)
        self.face_each(O, X)
        self.line(X, O, CARRY_END_X, 3.0, "happy")
        yield 2.4
        self.line(O, X, CARRY_END_O, 3.0, "yawn")
        O._set("sit", 4)
        yield 3.0

    # ---- bạch tuộc cõng bạn lướt nửa người trên mặt nước ----
    def s_surf(self, A, B):
        O = A if A.species == "octopus" else B
        X = B if O is A else A
        g = self.go_near(X, O, 0.7)
        yield self.arrive(g)
        self.stand(O, X)
        self.face_each(O, X)
        self.line(X, O, SURF_ASK, 3.0)
        yield 2.2
        self.line(O, X, SURF_OK, 3.0, "happy")
        yield 1.8
        X.vy = -640 * X.u
        X.vx = (O.px - X.px) / 0.55
        X.on = None
        X._set("jump", 1.5)
        yield 0.55
        X.ride_on = O
        X.ride_dx = 0.0
        X._set("sit", 3.0)
        X.raise_()
        yield 0.6
        seg = O._seg_here()
        if seg is None:
            return
        goals, cur = [], O.px
        for i in range(3):                                   # ba chặng lướt, đổi hướng mỗi chặng
            d = (1 if i % 2 == 0 else -1) * (1 if cur < (seg.x0 + seg.x1) / 2 else -1)
            nxt = max(seg.x0 + 80, min(seg.x1 - 80, cur + d * random.uniform(380, 700) * O.u))
            goals.append(nxt)
            cur = nxt
        self.say(O, "Bám chắc! Mình lặn nửa người lướt đi nè!", 3.0, "happy")
        if not O.start_surf(goals):
            return
        n = 0
        while O.surf is not None:
            yield 3.2
            if O.surf is None:
                break
            p, q, pool = (X, O, SURF_R) if n % 2 == 0 else (O, X, SURF_O)
            self.line(p, q, pool, 2.8)
            X.raise_()
            n += 1
        yield 0.6
        self.line(O, X, SURF_END_O, 3.0, "happy")
        yield 1.8
        X.ride_on = None
        X.on = None
        X.vy = -300 * X.u
        X.vx = random.choice((-1, 1)) * 90 * X.u
        X._set("jump", 1.2)
        yield 1.4
        self.line(X, O, SURF_END_X, 3.0, "happy")
        yield 2.4
