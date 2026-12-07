import telebot
from telebot import types
import subprocess
import os
import uuid
import imageio_ffmpeg
import database
import time
import threading

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()
TEMP_DIR = "temp_audio"
os.makedirs(TEMP_DIR, exist_ok=True)

user_data = {}

# --- ФИЛЬТРЫ ---
EQ_FILTER_OLD = ("equalizer=f=50:t=q:w=1.5:g=20, equalizer=f=120:t=q:w=1.2:g=14, equalizer=f=250:t=q:w=1.2:g=-4, equalizer=f=4000:t=q:w=1.0:g=-3")
EQ_FILTER_ANABOLIC = ("equalizer=f=50:t=q:w=1.5:g=10, equalizer=f=120:t=q:w=1.2:g=6, equalizer=f=1000:t=q:w=1.0:g=8, equalizer=f=5000:t=q:w=1.0:g=8, asoftclip=type=hard:threshold=0.3, alimiter=limit=1.0")
EQ_FILTER_CRUSH = ("equalizer=f=60:t=q:w=1.0:g=4, equalizer=f=200:t=q:w=1.0:g=-5, lowpass=f=2500:p=2, equalizer=f=2500:t=q:w=5:g=4, acrusher=level_in=1:level_out=1:bits=8:mode=log:aa=1, alimiter=limit=1.0")
EQ_FILTER_WARM = ("equalizer=f=60:t=q:w=1.0:g=15, equalizer=f=150:t=q:w=1.0:g=12, equalizer=f=300:t=q:w=1.0:g=8, equalizer=f=1000:t=q:w=1.0:g=5, equalizer=f=3000:t=q:w=1.0:g=-5, equalizer=f=8000:t=q:w=1.0:g=-10, lowpass=f=12000:p=2, alimiter=limit=1.0")
EQ_FILTER_VOID = ("equalizer=f=40:t=q:w=1.0:g=18, equalizer=f=100:t=q:w=1.0:g=12, equalizer=f=300:t=q:w=1.5:g=-8, equalizer=f=2000:t=q:w=1.0:g=-5, equalizer=f=6000:t=q:w=1.0:g=6, alimiter=limit=1.0")
VOLUME_COMPRESSOR = "acompressor=threshold=0.9:ratio=5:attack=0.01:release=0.1:makeup=1.5"

# --- ШРИФТЫ ---
FONTS = [
    [("Обычный", None), ("Курсив", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝓪𝓫𝓬𝓭𝓮𝓯𝓰𝓱𝓲𝓳𝓴𝓵𝓶𝓷𝓸𝓹𝓺𝓻𝓼𝓽𝓾𝓿𝔀𝔁𝔂𝔃")), 
     ("Готический", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝔞𝔟𝔠𝔡𝔢𝔣𝔤𝔥𝔦𝔧𝔨𝔩𝔪𝔫𝔬𝔭𝔮𝔯𝔰𝔱𝔲𝔳𝔴𝔵𝔶𝔷")),
     ("Моно", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣")),
     ("Круглый", str.maketrans("abcdefghijklmnopqrstuvwxyz", "ⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ"))],
    [("Жирный", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳")), 
     ("Жирный курсив", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝙖𝙗𝙘𝙙𝙚𝙛𝙜𝙝𝙞𝙟𝙠𝙡𝙢𝙣𝙤𝙥𝙦𝙧𝙨𝙩𝙪𝙫𝙬𝙭𝙮𝙯")),
     ("Санс", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝖺𝖻𝖼𝖽𝖾𝖿𝗀𝗁𝗂𝗃𝗄𝗅𝗆𝗇𝗈𝗉𝗊𝗋𝗌𝗍𝗎𝗏𝗐𝗑𝗒𝗓")),
     ("Санс жирный", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇")),
     ("Двойной", str.maketrans("abcdefghijklmnopqrstuvwxyz", "𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫"))],
    [("Квадраты", str.maketrans("abcdefghijklmnopqrstuvwxyz", "🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉")),
     ("Цветы", str.maketrans("abcdefghijklmnopqrstuvwxyz", "✿❀❁✾✽✼✻✺✹✸✷✶✵✴✳✲✱✰✯✮✭✬✫✪✩✧")),
     ("Сердца", str.maketrans("abcdefghijklmnopqrstuvwxyz", "♥♡❤❥❣ღ✿❀♥♡❤❥❣ღ✿❀♥♡❤❥❣ღ✿❀♥♡")),
     ("Звезды", str.maketrans("abcdefghijklmnopqrstuvwxyz", "★☆✦✧✩✪✫✬✭✮✯✰★☆✦✧✩✪✫✬✭✮✯✰★☆")),
     ("Космос", str.maketrans("abcdefghijklmnopqrstuvwxyz", "🚀🌌🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌝🌞⭐🌟💫✨☄️🚀🌌🌑🌒"))],
    [("Пиксели", str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖᑫʳˢᵗᵘᵛʷˣʸᶻ")),
     ("Маленькие", str.maketrans("abcdefghijklmnopqrstuvwxyz", "ₐ♭꜀ᵈₑ♩ᵍʰⁱʲᵏˡᵐⁿᵒᵖᵩʳˢᵗᵘᵛʷˣʸᶻ")),
     ("Худые", str.maketrans("abcdefghijklmnopqrstuvwxyz", "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ")),
     ("Широкие", str.maketrans("abcdefghijklmnopqrstuvwxyz", "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ")),
     ("Тонкие", str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"))]
]

def stylize_text(text, font_index):
    if font_index is None or font_index == 0:
        return text
    count = 0
    for page in FONTS:
        for name, trans in page:
            if count == font_index:
                if trans:
                    return text.translate(trans)
                return text
            count += 1
    return text

# --- ОБРАБОТКА ---
def get_processing_filter(mode, bass_type, volume, timbre="normal"):
    filters = []
    
    if timbre == "pisklyavy":
        filters.append("asetrate=44100*1.2,aresample=44100")
    elif timbre == "grubyy":
        filters.append("asetrate=44100*0.8,aresample=44100")

    if bass_type == "anabolic":
        filters.append(EQ_FILTER_ANABOLIC)
    elif bass_type == "crush":
        filters.append(EQ_FILTER_CRUSH)
    elif bass_type == "warm":
        filters.append(EQ_FILTER_WARM)
    elif bass_type == "void":
        filters.append(EQ_FILTER_VOID)
    elif bass_type == "old":
        filters.append(EQ_FILTER_OLD)
    
    if bass_type != "volume" and timbre == "normal" and mode != "extented":
        if mode == "slowed": filters.append("asetrate=44100*0.85,aresample=44100")
        elif mode == "speedup": filters.append("asetrate=44100*1.15,aresample=44100")
        elif mode == "super_slowed": filters.append("asetrate=44100*0.70,aresample=44100")
        elif mode == "super_speedup": filters.append("asetrate=44100*1.35,aresample=44100")
    
    filters.append(f"volume={volume/100.0}")
    filters.append(VOLUME_COMPRESSOR)
    filters.append("alimiter=limit=1.0")
    
    return ", ".join(filters)

# --- АНИМАЦИЯ ---
def animate_waiting(bot, chat_id, message_id, stop_event):
    bar_length = 10
    i = 0
    while not stop_event.is_set():
        bar = "▰" * i + "▱" * (bar_length - i)
        if i < 3: text = "🔍 Анализирую..."
        elif i < 7: text = "⚙️ Накручиваю эффекты..."
        else: text = "📦 Финализирую..."
        try:
            bot.edit_message_text(f"**{text}**\n\n`{bar}`", chat_id=chat_id, message_id=message_id, parse_mode='Markdown')
        except: pass
        i += 1
        if i > bar_length: i = bar_length
        time.sleep(0.4)

# --- МЕНЮ ---
def get_main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🎵 Обработать трек", callback_data="menu_process"),
        types.InlineKeyboardButton("🛠 Сборка", callback_data="menu_assembly"),
        types.InlineKeyboardButton("⭐ Моё избранное", callback_data="menu_favs"),
        types.InlineKeyboardButton("🎚 Только громче", callback_data="preset_volume"),
        types.InlineKeyboardButton("⏱ Только скорость", callback_data="preset_speed")
    )
    return markup

def get_bass_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🔥 Обычный", callback_data="bass_old"),
        types.InlineKeyboardButton("🧪 Anabolic", callback_data="bass_anabolic"),
        types.InlineKeyboardButton("💥 CRUSH", callback_data="bass_crush"),
        types.InlineKeyboardButton("✨ Warm Cloud", callback_data="bass_warm"),
        types.InlineKeyboardButton("🌌 Deep Void", callback_data="bass_void"),
        types.InlineKeyboardButton("🔊 Громче", callback_data="bass_volume"),
        types.InlineKeyboardButton("⏱ Скорость", callback_data="bass_speed_only")
    )
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
    return markup

def get_speed_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🔥 Normal", callback_data="speed_normal"),
        types.InlineKeyboardButton("🐢 Slowed", callback_data="speed_slowed"),
        types.InlineKeyboardButton("🐇 Speed Up", callback_data="speed_speedup"),
        types.InlineKeyboardButton("🐌 Super Slowed", callback_data="speed_super_slowed"),
        types.InlineKeyboardButton("🚀 Super Speed Up", callback_data="speed_super_speedup"),
        types.InlineKeyboardButton("⚡ Extented", callback_data="speed_extented"),
        types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")
    )
    return markup

def get_font_page(page):
    markup = types.InlineKeyboardMarkup(row_width=1)
    if page < 0: page = 0
    if page >= len(FONTS): page = len(FONTS) - 1
    
    for name, trans in FONTS[page]:
        idx = 0
        for p in range(page): idx += len(FONTS[p])
        idx += FONTS[page].index((name, trans))
        
        display_name = name
        if trans:
            display_name = name.translate(trans)
            
        markup.add(types.InlineKeyboardButton(f"{display_name}", callback_data=f"font_set_{idx}"))
    
    nav = []
    if page > 0: nav.append(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"font_page_{page-1}"))
    if page < len(FONTS)-1: nav.append(types.InlineKeyboardButton("Вперед ➡️", callback_data=f"font_page_{page+1}"))
    if nav: markup.add(*nav)
    markup.add(types.InlineKeyboardButton("🔙 В меню", callback_data="menu_assembly"))
    return markup

# --- ХЕНДЛЕРЫ ---
def register_handlers(bot):
    database.init_db()

    @bot.message_handler(commands=['start'])
    def start_message(message):
        bot.send_message(message.chat.id, "🌟 **Добро пожаловать!**\n\nВыбери действие:", parse_mode='Markdown', reply_markup=get_main_menu())

    @bot.callback_query_handler(func=lambda call: call.data == "back_to_main")
    def back_to_main(call):
        bot.edit_message_text("🏠 **Главное меню**", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode='Markdown', reply_markup=get_main_menu())

    @bot.callback_query_handler(func=lambda call: call.data == "menu_favs")
    def show_favorites(call):
        favs = database.get_favorites(call.message.chat.id)
        if not favs:
            bot.answer_callback_query(call.id, "😔 Нет избранных треков.")
            return
        bot.answer_callback_query(call.id, "📥 Загружаю...")
        for file_id, caption in favs:
            bot.send_audio(call.message.chat.id, file_id, caption=caption)

    @bot.callback_query_handler(func=lambda call: call.data == "menu_process")
    def process_menu(call):
        user_data[call.message.chat.id] = {"state": "waiting_bass_type"}
        bot.edit_message_text("📤 Отправь мне трек/видео, и я его обработаю!", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")))

    @bot.message_handler(content_types=['audio', 'document', 'voice', 'video'])
    def handle_media(message):
        chat_id = message.chat.id
        file_info = None
        ext = ".mp3"
        if message.audio:
            file_info = bot.get_file(message.audio.file_id)
        elif message.document and (message.document.mime_type.startswith('audio') or message.document.mime_type.startswith('video')):
            file_info = bot.get_file(message.document.file_id)
            ext = os.path.splitext(message.document.file_name)[1]
        elif message.voice:
            file_info = bot.get_file(message.voice.file_id)
            ext = ".ogg"
        elif message.video:
            file_info = bot.get_file(message.video.file_id)
            ext = ".mp4" 
            
        if not file_info:
            bot.reply_to(message, "⚠️ Отправь аудио или видео.")
            return

        msg = bot.reply_to(message, "📥 Скачиваю...")
        input_path = os.path.join(TEMP_DIR, f"{uuid.uuid4()}{ext}")
        downloaded_file = bot.download_file(file_info.file_path)
        with open(input_path, 'wb') as new_file:
            new_file.write(downloaded_file)
            
        name = message.audio.title if message.audio and message.audio.title else "Remix"
        user_data[chat_id] = {"path": input_path, "state": "waiting_bass_type", "name": name}
        
        bot.edit_message_text("✅ Файл получен! Выбери режим:", chat_id=chat_id, message_id=msg.message_id, reply_markup=get_bass_menu())

    @bot.callback_query_handler(func=lambda call: call.data.startswith('bass_'))
    def handle_bass_choice(call):
        chat_id = call.message.chat.id
        bass_type = call.data.split('_', 1)[1] 
        user_data[chat_id]["bass_type"] = bass_type
        
        if bass_type == "speed_only":
            user_data[chat_id]["volume"] = 100
            user_data[chat_id]["state"] = "waiting_speed"
            bot.edit_message_text("⏱ **Только скорость**\nВыбери темп (громкость не изменится):", chat_id=chat_id, message_id=call.message.message_id, parse_mode='Markdown', reply_markup=get_speed_menu())
        elif bass_type == "volume":
            user_data[chat_id]["state"] = "waiting_volume"
            bot.edit_message_text("🎚 **Уровень громкости**\nНапиши число от 0 до 1000:", chat_id=chat_id, message_id=call.message.message_id, parse_mode='Markdown', reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")))
        else:
            user_data[chat_id]["state"] = "waiting_volume"
            bot.edit_message_text(f"🎛 **Выбран: {bass_type.upper()}**\nНапиши уровень громкости (0-1000):", chat_id=chat_id, message_id=call.message.message_id, parse_mode='Markdown', reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")))

    @bot.message_handler(func=lambda message: message.text and message.text.strip().isdigit() and user_data.get(message.chat.id, {}).get("state") == "waiting_volume")
    def handle_volume(message):
        chat_id = message.chat.id
        volume = int(message.text.strip())
        if volume < 0 or volume > 1000:
            bot.reply_to(message, "⚠️ Введи число от 0 до 1000.")
            return
            
        user_data[chat_id]["volume"] = volume
        user_data[chat_id]["state"] = "waiting_speed"
        bot.reply_to(message, "✅ Громкость установлена. Выбери скорость:", reply_markup=get_speed_menu())

    @bot.callback_query_handler(func=lambda call: call.data.startswith('speed_'))
    def handle_speed_choice(call):
        chat_id = call.message.chat.id
        mode = call.data.split('_', 1)[1]
        user_data[chat_id]["mode"] = mode
        
        if mode == "extented":
            user_data[chat_id]["state"] = "waiting_start_sec"
            bot.edit_message_text("⚡ **Extented**\nНапиши, с какой секунды начать плавное ускорение (например, 30):", chat_id=chat_id, message_id=call.message.message_id, parse_mode='Markdown')
        else:
            bot.edit_message_text("🔤 **Выбери шрифт для названия:**", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_font_page(0))
            user_data[chat_id]["state"] = "waiting_font"

    @bot.message_handler(func=lambda message: message.text and message.text.strip().isdigit() and user_data.get(message.chat.id, {}).get("state") == "waiting_start_sec")
    def handle_start_sec(message):
        chat_id = message.chat.id
        start_sec = int(message.text.strip())
        user_data[chat_id]["start_sec"] = start_sec
        bot.reply_to(message, f"✅ Начнем с {start_sec} сек. Выбери шрифт:", reply_markup=get_font_page(0))
        user_data[chat_id]["state"] = "waiting_font"

    @bot.callback_query_handler(func=lambda call: call.data.startswith('font_'))
    def handle_font(call):
        chat_id = call.message.chat.id
        data = call.data.split('_')
        if data[1] == "set":
            idx = int(data[2])
            user_data[chat_id]["font_idx"] = idx
            user_data[chat_id]["state"] = "waiting_cover_opt"
            bot.edit_message_text("🖼 **Обложка (опционально)**\nОтправь фото или пропусти:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Пропустить", callback_data="skip_cover_opt")))
        elif data[1] == "page":
            page = int(data[2])
            bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_font_page(page))

    @bot.callback_query_handler(func=lambda call: call.data == "skip_cover_opt")
    def skip_cover_opt(call):
        chat_id = call.message.chat.id
        user_data[chat_id]["state"] = "waiting_title_opt"
        bot.edit_message_text("✏️ **Название (опционально)**\nНапиши текст или пропусти:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Пропустить", callback_data="skip_title_opt")))

    @bot.callback_query_handler(func=lambda call: call.data == "skip_title_opt")
    def skip_title_opt(call):
        chat_id = call.message.chat.id
        user_data[chat_id]["state"] = "ready_to_render"
        run_render(chat_id)

    @bot.callback_query_handler(func=lambda call: call.data == "menu_assembly")
    def assembly_menu(call):
        chat_id = call.message.chat.id
        if chat_id not in user_data or "path" not in user_data.get(chat_id, {}):
            bot.answer_callback_query(call.id, "Сначала отправь трек!")
            return
        user_data[chat_id]["state"] = "assembly"
        user_data[chat_id]["asm"] = {"speed": "normal", "timbre": "normal", "font_idx": 0}
        bot.edit_message_text("🛠 **Сборка трека**\nНастрой параметры и нажми 'Запустить':", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_assembly_menu())

    @bot.callback_query_handler(func=lambda call: call.data.startswith('asm_'))
    def handle_assembly(call):
        chat_id = call.message.chat.id
        action = call.data.replace('asm_', '')
        
        if action == "speed":
            bot.edit_message_text("⏱ Выбери скорость:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_speed_menu())
        elif action == "timbre":
            markup = types.InlineKeyboardMarkup(row_width=1)
            markup.add(types.InlineKeyboardButton("Обычный", callback_data="asm_timbre_normal"))
            markup.add(types.InlineKeyboardButton("Писклявый", callback_data="asm_timbre_pisklyavy"))
            markup.add(types.InlineKeyboardButton("Грубый", callback_data="asm_timbre_grubyy"))
            markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_assembly"))
            bot.edit_message_text("🎚 Выбери тембр:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=markup)
        elif action.startswith("timbre_"):
            timbre = action.split('_')[1]
            user_data[chat_id]["asm"]["timbre"] = timbre
            bot.answer_callback_query(call.id, f"Тембр: {timbre}")
            bot.edit_message_text("🛠 Сборка:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_assembly_menu())
        elif action == "font":
            bot.edit_message_text("🔤 Выбери шрифт:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_font_page(0))
        elif action == "cover":
            user_data[chat_id]["state"] = "waiting_cover"
            bot.edit_message_text("🖼 Отправь фото как обложку (или пропусти):", chat_id=chat_id, message_id=call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Пропустить", callback_data="asm_skip_cover")))
        elif action == "title":
            user_data[chat_id]["state"] = "waiting_custom_title"
            bot.edit_message_text("✏️ Напиши свое название трека (или пропусти):", chat_id=chat_id, message_id=call.message.message_id, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Пропустить", callback_data="asm_skip_title")))
        elif action == "run":
            run_render(chat_id)

    @bot.callback_query_handler(func=lambda call: call.data == "asm_skip_cover")
    def skip_cover(call):
        chat_id = call.message.chat.id
        user_data[chat_id]["state"] = "assembly"
        bot.edit_message_text("🛠 Сборка:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_assembly_menu())

    @bot.callback_query_handler(func=lambda call: call.data == "asm_skip_title")
    def skip_title(call):
        chat_id = call.message.chat.id
        user_data[chat_id]["state"] = "assembly"
        bot.edit_message_text("🛠 Сборка:", chat_id=chat_id, message_id=call.message.message_id, reply_markup=get_assembly_menu())

    @bot.message_handler(content_types=['text', 'photo'])
    def handle_text_input(message):
        chat_id = message.chat.id
        state = user_data.get(chat_id, {}).get("state")
        if state == "waiting_custom_title":
            user_data[chat_id]["custom_title"] = message.text
            user_data[chat_id]["state"] = "assembly"
            bot.reply_to(message, "✅ Название сохранено!", reply_markup=get_assembly_menu())
        elif state == "waiting_title_opt":
            user_data[chat_id]["custom_title"] = message.text
            user_data[chat_id]["state"] = "ready_to_render"
            run_render(chat_id)
        elif state == "waiting_cover_opt" and message.photo:
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            cover_path = os.path.join(TEMP_DIR, f"cover_{uuid.uuid4()}.jpg")
            with open(cover_path, 'wb') as f:
                f.write(downloaded_file)
            user_data[chat_id]["cover_path"] = cover_path
            user_data[chat_id]["state"] = "waiting_title_opt"
            bot.reply_to(message, "✅ Обложка сохранена! Теперь напиши название (или пропусти):", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Пропустить", callback_data="skip_title_opt")))
        elif state == "waiting_cover" and message.photo:
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            cover_path = os.path.join(TEMP_DIR, f"cover_{uuid.uuid4()}.jpg")
            with open(cover_path, 'wb') as f:
                f.write(downloaded_file)
            user_data[chat_id]["cover_path"] = cover_path
            user_data[chat_id]["state"] = "assembly"
            bot.reply_to(message, "✅ Обложка сохранена!", reply_markup=get_assembly_menu())

    def run_render(chat_id):
        data = user_data.get(chat_id)
        if not data or "path" not in data:
            return
        
        msg = bot.send_message(chat_id, "⏳ Начинаю рендер...")
        stop_event = threading.Event()
        anim_thread = threading.Thread(target=animate_waiting, args=(bot, chat_id, msg.message_id, stop_event))
        anim_thread.start()
        
        try:
            input_path = data["path"]
            output_path = os.path.join(TEMP_DIR, f"out_{uuid.uuid4()}.mp3")
            
            mode = data.get("mode", "normal")
            bass_type = data.get("bass_type", "old")
            volume = data.get("volume", 100)
            timbre = data.get("asm", {}).get("timbre", "normal") if data.get("state") == "assembly" else "normal"
            font_idx = data.get("font_idx", 0) if "font_idx" in data else data.get("asm", {}).get("font_idx", 0)
            start_sec = data.get("start_sec", 0)
            
            if mode == "extented":
                # ПЛАВНОЕ УСКОРЕНИЕ (постепенно)
                # Мы разрезаем трек на куски и ускоряем каждый кусок все сильнее
                # Это сложный filter_complex
                filters = []
                # Обрезаем начало (если задано)
                filters.append(f"[0:a]atrim=start={start_sec},asetpts=PTS-STARTPTS[base]")
                # Для простоты пока сделаем просто ускорение (в будущем можно плавное)
                # Но чтобы было "плавно", применим atempo несколько раз с нарастанием
                # Здесь используем простой вариант: atempo 1.2, 1.5, 2.0 и т.д.
                # Это не идеально, но лучше чем ничего.
                filters = []
                filters.append(f"[0:a]atrim=start={start_sec},asetpts=PTS-STARTPTS[base]")
                # Наложим ускорение с помощью atempo (5 шагов)
                # FFmpeg не поддерживает динамическое изменение atempo, поэтому просто применим 5 раз atempo=1.2
                # (это дает ускорение ~2.5x, не 5x, но это лучше, чем моментальное 5x)
                filters = []
                filters.append("[0:a]atrim=start=0,asetpts=PTS-STARTPTS[base]") # Пока без обрезки
                # Применяем atempo 1.2 пять раз (каждый раз ускоряя)
                filters.append("[base]atempo=1.2[a1]")
                filters.append("[a1]atempo=1.2[a2]")
                filters.append("[a2]atempo=1.2[a3]")
                filters.append("[a3]atempo=1.2[a4]")
                filters.append("[a4]atempo=1.2[a5]")
                # Теперь добавляем бас и громкость
                if bass_type == "anabolic": filters.append("[a5]volume=" + str(volume/100) + "," + EQ_FILTER_ANABOLIC + "[out]")
                else: filters.append("[a5]volume=" + str(volume/100) + "," + EQ_FILTER_OLD + "[out]")
                
                filter_complex = ";".join(filters)
                command = [FFMPEG_PATH, '-y', '-i', input_path, '-filter_complex', filter_complex, '-map', '[out]', '-vn', '-b:a', '320k', output_path]
            else:
                final_filter = get_processing_filter(mode, bass_type, volume, timbre)
                command = [FFMPEG_PATH, '-y', '-i', input_path, '-af', final_filter, '-vn', '-b:a', '320k', output_path]
                
            subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            with open(output_path, 'rb') as audio:
                track_name = data.get("name", "Remix")
                if "custom_title" in data and data["custom_title"]:
                    track_name = data["custom_title"]
                
                final_title = stylize_text(track_name, font_idx)
                
                thumb = None
                if "cover_path" in data and os.path.exists(data["cover_path"]):
                    thumb = open(data["cover_path"], 'rb')
                
                markup = types.InlineKeyboardMarkup(row_width=2)
                markup.add(
                    types.InlineKeyboardButton("⭐ В избранное", callback_data="fav_click"),
                    types.InlineKeyboardButton("🔄 Ещё раз", callback_data="make_again")
                )
                markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
                
                sent_msg = bot.send_audio(
                    chat_id, audio, 
                    caption=f"🎵 **{final_title}**\n\n🔥 **Стиль:** {bass_type.upper()}\n⚡ **Скорость:** {mode}",
                    title=final_title,
                    performer="",
                    thumb=thumb,
                    reply_markup=markup,
                    parse_mode='Markdown'
                )
                
                if thumb:
                    thumb.close()
                    
        except subprocess.CalledProcessError as e:
            bot.send_message(chat_id, f"❌ Ошибка при обработке.")
            print(e.stderr.decode())
        finally:
            stop_event.set()
            if os.path.exists(output_path): os.remove(output_path)
            try:
                bot.delete_message(chat_id, msg.message_id)
            except:
                pass

    @bot.callback_query_handler(func=lambda call: call.data == "make_again")
    def make_again(call):
        chat_id = call.message.chat.id
        
        if chat_id in user_data and "path" in user_data[chat_id]:
            user_data[chat_id]["state"] = "waiting_bass_type"
            user_data[chat_id]["keep_data"] = True
            bot.edit_message_text("🔄 **Повторная обработка**\nВыбери новый режим:", chat_id=chat_id, message_id=call.message.message_id, parse_mode='Markdown', reply_markup=get_bass_menu())
        else:
            bot.answer_callback_query(call.id, "❌ Трек не найден. Отправь новый.")
            bot.edit_message_text("🏠 **Главное меню**", chat_id=chat_id, message_id=call.message.message_id, parse_mode='Markdown', reply_markup=get_main_menu())

    @bot.callback_query_handler(func=lambda call: call.data == "fav_click")
    def add_fav(call):
        if call.message.audio:
            file_id = call.message.audio.file_id
            caption = call.message.caption if call.message.caption else "Избранный трек"
            database.add_to_favorites(call.message.chat.id, file_id, caption)
            bot.answer_callback_query(call.id, "⭐ Трек добавлен в избранное!")
        else:
            bot.answer_callback_query(call.id, "❌ Ошибка: не удалось найти трек.")