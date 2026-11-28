"""Bảng tra theo loài: hình, lời thoại, âm thanh, file cài đặt/trạng thái."""
from config import *  # noqa: F401,F403
from messages import *  # noqa: F401,F403

SPRITES = {"penguin": pixelpenguin, "pig": pixelpig, "owl": pixelowl, "octopus": pixeloctopus}
MSGS = {"penguin": MSG_PEN, "pig": MSG_PIG, "owl": MSG_OWL, "octopus": MSG_OCT}
SOUNDSETS = {"penguin": SOUNDS, "pig": SOUNDS_PIG, "owl": SOUNDS_OWL, "octopus": SOUNDS_OCT}
SETTING_FILES = {"penguin": SETTINGS_FILE, "pig": SETTINGS_PIG, "owl": SETTINGS_OWL, "octopus": SETTINGS_OCT}
STATE_FILES = {"penguin": STATE_FILE, "pig": STATE_PIG, "owl": STATE_OWL, "octopus": STATE_OCT}
ROLE_OF = {"open_ledger": "money", "spend_today": "money", "spend_month": "money", "budget_left": "money",
           "ledger_undo": "money", "quick_expense_dialog": "money", "report_week": "money", "report_month": "money",
           "list_recurring": "money", "tell_coins": "greed", "do_dive": "swim", "do_ink": "swim", "show_reminders": "remind", "clear_reminders": "remind", "show_notices": "remind", "mute_notices": "remind",
           "unmute_notices": "remind", "cleanup_downloads": "cleanup", "undo_cleanup": "cleanup"}
COMP_SETTINGS = {"pig": PIG_SETTINGS, "owl": OWL_SETTINGS, "octopus": OCT_SETTINGS}
COMP_STATES = {"pig": PIG_STATE, "owl": OWL_STATE, "octopus": OCT_STATE}
START_DX = {"penguin": 0, "pig": 220, "owl": -260, "octopus": 470}
