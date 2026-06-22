from telegram import ReplyKeyboardMarkup


def main_keyboard():
    return ReplyKeyboardMarkup(
        [
            ["/add 2700 150 80 330 72.4"],
            ["/today", "/week", "/history"],
            ["/backup", "/export", "/whoami"],
        ],
        resize_keyboard=True,
    )
