import logging
import os
from collections import defaultdict, deque
from openai import AsyncOpenAI
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(name)s | %(message)s", level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("abdullah-idrees-ai")
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
HF_TOKEN = os.environ["HF_TOKEN"]
HF_MODEL = os.getenv("HF_MODEL", "Qwen/Qwen2.5-7B-Instruct")
client = AsyncOpenAI(base_url="https://router.huggingface.co/v1", api_key=HF_TOKEN)
histories = defaultdict(lambda: deque(maxlen=12))
SYSTEM_PROMPT = "اسمك عبدالله ادريس، مساعد ذكاء اصطناعي مفيد ومحترم. أجب باللغة التي يستخدمها الشخص، وافهم اللهجة العراقية وحاول الرد بها. كن واضحاَ ومختصراَ، وإذا لم تعرف الإجابة فقل ذلك ولا تخترع معلومات."

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("هلا بيك! أنا عبدالله ادريس 🤖\nاسألني أي سؤال.\nاكتب /reset لمسح سياق المحادثة.")

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    histories.pop(update.effective_user.id, None)
    await update.message.reply_text("تم مسح سياق المحادثة. نبدأ من جديد!")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("أرسل سؤالك برسالة نصية.\n/start — بدء الاستخدام\n/reset — مسح سياق المحادثة\n/help — المساعدة")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    user = update.effective_user
    if not message or not message.text:
        return
    history = histories[user.id]
    history.append({"role": "user", "content": message.text})
    await context.bot.send_chat_action(chat_id=message.chat_id, action=ChatAction.TYPING)
    try:
        response = await client.chat.completions.create(
            model=HF_MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, *list(history)],
            max_tokens=700,
            temperature=0.7,
        )
        answer = response.choices[0].message.content or "ما كدرت أجهز جواب هالمرة."
        history.append({"role": "assistant", "content": answer})
        for i in range(0, len(answer), 4000):
            await message.reply_text(answer[i:i + 4000])
    except Exception:
        log.exception("AI request failed")
        if history and history[-1].get("role") == "user":
            history.pop()
        await message.reply_text("صار خطأ بالاتصال بخدمة الذكاء الاصطناعي. جرّب بعد شوي.")

def main() -> None:
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    log.info("Starting Abdullah Idrees AI bot with model %s", HF_MODEL)
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
