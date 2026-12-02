import os
import time
import threading
from flask import Flask
import telebot
from telebot import types
from megacenter import get_balance, get_services, place_order, check_order_status

# جلب الإعدادات من متغيرات البيئة في Render
BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0")) # ضع رقم الآيدي الخاص بك في تيليجرام

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# تخزين مؤقت لحالات المستخدمين أثناء الشحن
user_states = {}

# خادم ويب بسيط لإبقاء البوت نشطاً على Render
@app.route('/')
def home():
    return "بوت ♕☜متجر بن فضل☞♕ يعمل بنجاح!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# القائمة الرئيسية
def main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_order = types.KeyboardButton("🎮 شحن لعبة / تطبيق")
    btn_status = types.KeyboardButton("🔍 استعلام عن طلب")
    btn_services = types.KeyboardButton("📋 قائمة الخدمات")
    markup.add(btn_order, btn_status, btn_services)
    
    # زر الرصيد يظهر للمدير فقط
    if user_id == ADMIN_ID:
        btn_balance = types.KeyboardButton("💰 رصيدي في ميجا سنتر")
        markup.add(btn_balance)
    return markup

# رسالة الترحيب
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_states.pop(message.chat.id, None)
    welcome_text = (
        f"أهلاً بك في **♕☜متجر بن فضل☞♕** 👑\n\n"
        f"نقدم لك أسرع خدمات شحن الألعاب والتطبيقات والبطاقات الرقمية بشكل مباشر ومؤتمت.\n"
        f"اختر الخدمة المطلوبة من القائمة بالأسفل 👇"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=main_menu(message.from_user.id))

# زر رصيد المدير
@bot.message_handler(func=lambda m: m.text == "💰 رصيدي في ميجا سنتر")
def handle_balance(message):
    if message.from_user.id != ADMIN_ID:
        return
    wait_msg = bot.reply_to(message, "⏳ جاري جلب الرصيد...")
    res = get_balance()
    if res.get("status"):
        bot.edit_message_text(f"💰 رصيدك الحالي في ميجا سنتر:\n**{res.get('balance')}**", message.chat.id, wait_msg.message_id, parse_mode="Markdown")
    else:
        bot.edit_message_text(f"❌ خطأ: {res.get('message')} (كود: {res.get('code')})", message.chat.id, wait_msg.message_id)

# زر قائمة الخدمات (يعرض أول 15 خدمة كمثال لتجنب طول الرسالة)
@bot.message_handler(func=lambda m: m.text == "📋 قائمة الخدمات")
def handle_services(message):
    wait_msg = bot.reply_to(message, "⏳ جاري تحديث قائمة الخدمات...")
    res = get_services()
    if res.get("status") and "ServiceList" in res:
        services = res["ServiceList"][:20] # عرض أول 20 خدمة
        text = "📋 **أبرز الخدمات المتوفرة (رقم الخدمة | الاسم | السعر):**\n\n"
        for srv in services:
            text += f"🔹 `{srv.get('ServiceApiID')}` | {srv.get('ServiceName')} | **{srv.get('Price')}$**\n"
        text += "\n💡 انسخ **رقم الخدمة** واستخدمه في قسم الشحن."
        bot.edit_message_text(text, message.chat.id, wait_msg.message_id, parse_mode="Markdown")
    else:
        bot.edit_message_text(f"❌ تعذر جلب الخدمات: {res.get('message')}", message.chat.id, wait_msg.message_id)

# بدء عملية الشحن
@bot.message_handler(func=lambda m: m.text == "🎮 شحن لعبة / تطبيق")
def start_order(message):
    user_states[message.chat.id] = {"step": "service_id"}
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ إلغاء العملية"))
    bot.send_message(message.chat.id, "🔢 أرسل **رقم الخدمة (Service ID)** المطلوبة:\n(يمكنك معرفته من قائمة الخدمات)", parse_mode="Markdown", reply_markup=markup)

# بدء الاستعلام عن طلب
@bot.message_handler(func=lambda m: m.text == "🔍 استعلام عن طلب")
def start_status(message):
    user_states[message.chat.id] = {"step": "check_id"}
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ إلغاء العملية"))
    bot.send_message(message.chat.id, "🆔 أرسل **رقم الطلب (Order ID)** للاستعلام عن حالته:", parse_mode="Markdown", reply_markup=markup)

# إلغاء أي عملية جارية
@bot.message_handler(func=lambda m: m.text == "❌ إلغاء العملية")
def cancel_action(message):
    user_states.pop(message.chat.id, None)
    bot.send_message(message.chat.id, "✅ تم إلغاء العملية والعودة للقائمة الرئيسية.", reply_markup=main_menu(message.from_user.id))

# معالجة المدخلات المتتابعة للمستخدم
@bot.message_handler(func=lambda m: m.chat.id in user_states)
def process_steps(message):
    chat_id = message.chat.id
    state = user_states[chat_id]
    step = state.get("step")

    if step == "service_id":
        if not message.text.isdigit():
            bot.reply_to(message, "⚠️ يرجى إدخال رقم خدمة صحيح (أرقام فقط).")
            return
        state["service_id"] = message.text
        state["step"] = "player_id"
        bot.send_message(chat_id, "👤 الآن أرسل **آيدي اللاعب (Player ID)** أو رقم الحساب المطلوب شحنه:", parse_mode="Markdown")

    elif step == "player_id":
        service_id = state["service_id"]
        player_id = message.text
        user_states.pop(chat_id, None)
        
        # توليد رقم مرجعي فريد لمنع التكرار
        unique_ref = f"{chat_id}_{int(time.time())}"
        
        wait_msg = bot.send_message(chat_id, "⏳ جاري إرسال طلبك إلى السيرفر، يرجى الانتظار...", reply_markup=main_menu(message.from_user.id))
        res = place_order(service_id, unique_ref, player_id)
        
        if res.get("status"):
            success_text = (
                f"✅ **تم استلام طلبك بنجاح في متجر بن فضل!**\n\n"
                f"🆔 رقم الطلب: `{res.get('orderid')}`\n"
                f"🎮 الآيدي المستهدف: `{player_id}`\n"
                f"💵 التكلفة: `{res.get('price')}`\n"
                f"🔖 المرجع: `{unique_ref}`\n\n"
                f"يمكنك متابعة حالة الشحن عبر زر (🔍 استعلام عن طلب)."
            )
            bot.edit_message_text(success_text, chat_id, wait_msg.message_id, parse_mode="Markdown")
        else:
            error_text = (
                f"❌ **عذراً، تم رفض الطلب!**\n"
                f"السبب: {res.get('message')}\n"
                f"رمز الخطأ: `{res.get('code')}`"
            )
            bot.edit_message_text(error_text, chat_id, wait_msg.message_id, parse_mode="Markdown")

    elif step == "check_id":
        order_id = message.text
        user_states.pop(chat_id, None)
        wait_msg = bot.send_message(chat_id, "⏳ جاري فحص حالة الطلب...", reply_markup=main_menu(message.from_user.id))
        res = check_order_status(order_id)
        
        if res.get("status"):
            progress = res.get("progress")
            status_map = {
                1: "تم استلام الطلب 📥",
                2: "قيد التنفيذ حالياً ⏳",
                4: "تم التنفيذ بنجاح ✅",
                5: "مرفوض / تم استرجاع الرصيد ❌"
            }
            state_desc = status_map.get(progress, "غير معروف")
            result_info = res.get("result") or "لا توجد تفاصيل إضافية بعد"
            
            status_text = (
                f"📊 **تقرير حالة الطلب ({order_id}):**\n\n"
                f"📌 الحالة: **{state_desc}**\n"
                f"📄 التفاصيل/الرد:\n`{result_info}`"
            )
            bot.edit_message_text(status_text, chat_id, wait_msg.message_id, parse_mode="Markdown")
        else:
            bot.edit_message_text(f"❌ تعذر العثور على الطلب: {res.get('msg')}", chat_id, wait_msg.message_id)

if __name__ == "__main__":
    # تشغيل خادم الويب في خيط منفصل
    threading.Thread(target=run_web, daemon=True).start()
    print("Bot is running...")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
