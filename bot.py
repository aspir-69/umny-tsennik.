"""Telegram-бот «Умный ценник»."""
import logging
from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import (
    Application, CommandHandler, ContextTypes, ConversationHandler,
    MessageHandler, filters,
)
from config import BOT_TOKEN
from calculator import parse_product, compare_products, discount_percent
from database import init_db, save_comparison, get_history
from marketing import all_tips

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

FIRST_PRODUCT, SECOND_PRODUCT, DISCOUNT_OLD, DISCOUNT_NEW = range(4)
MENU = ReplyKeyboardMarkup(
    [["🔎 Сравнить товары", "🏷 Проверить скидку"],
     ["🧠 Маркетинговые уловки", "📚 История"],
     ["ℹ️ Помощь"]],
    resize_keyboard=True,
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Здравствуйте! Я — <b>Умный ценник</b>.\n"
        "Помогаю сравнивать продукты по цене за 1 кг или 1 л, "
        "проверять размер скидки и замечать маркетинговые приёмы.\n\n"
        "Выберите действие в меню.",
        reply_markup=MENU, parse_mode="HTML",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "<b>Как пользоваться ботом</b>\n"
        "Для сравнения введите каждый товар в формате:\n"
        "<code>Молоко; 89,90; 900; мл</code>\n\n"
        "Поля: название; цена в рублях; количество; единица измерения.\n"
        "Допустимые единицы: г, кг, мл, л.\n"
        "Сравнивайте товары одной категории и сопоставимого качества.",
        parse_mode="HTML", reply_markup=MENU,
    )


async def compare_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("first_product", None)
    await update.message.reply_text(
        "Введите первый товар в формате:\n"
        "<code>Молоко; 89,90; 900; мл</code>",
        parse_mode="HTML",
    )
    return FIRST_PRODUCT


async def receive_first(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["first_product"] = parse_product(update.message.text)
    except ValueError as exc:
        await update.message.reply_text(f"Не удалось разобрать товар. {exc}\nПопробуйте ещё раз.")
        return FIRST_PRODUCT
    await update.message.reply_text(
        "Теперь введите второй товар в таком же формате:\n"
        "<code>Молоко; 99; 1000; мл</code>",
        parse_mode="HTML",
    )
    return SECOND_PRODUCT


async def receive_second(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        second = parse_product(update.message.text)
        first = context.user_data["first_product"]
        result = compare_products(first, second)
    except ValueError as exc:
        await update.message.reply_text(f"Не удалось выполнить сравнение. {exc}\nПопробуйте ещё раз.")
        return SECOND_PRODUCT
    save_comparison(update.effective_user.id, first, second, result)
    await update.message.reply_text(
        f"<b>Результат сравнения</b>\n\n"
        f"1. {first.name}: <b>{result['first_unit_price']:.2f} ₽/{result['unit']}</b>\n"
        f"2. {second.name}: <b>{result['second_unit_price']:.2f} ₽/{result['unit']}</b>\n\n"
        f"<b>{result['winner']}</b>\n"
        f"Разница: {result['difference']:.2f} ₽ за {result['unit']}.\n\n"
        "Учитывайте состав, качество и срок годности: низкая цена не всегда означает лучший выбор.",
        parse_mode="HTML", reply_markup=MENU,
    )
    context.user_data.pop("first_product", None)
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Действие отменено. Выберите пункт меню.", reply_markup=MENU)
    return ConversationHandler.END


async def discount_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введите прежнюю цену товара в рублях, например: 150")
    return DISCOUNT_OLD


async def discount_old(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        value = float(update.message.text.replace(",", ".").strip())
        if value <= 0:
            raise ValueError
        context.user_data["old_price"] = value
    except ValueError:
        await update.message.reply_text("Введите положительное число, например 150.")
        return DISCOUNT_OLD
    await update.message.reply_text("Введите новую цену товара, например: 120")
    return DISCOUNT_NEW


async def discount_new(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        new = float(update.message.text.replace(",", ".").strip())
        old = context.user_data["old_price"]
        percent = discount_percent(old, new)
        if percent < 0:
            message = f"Новая цена выше прежней на {abs(percent):.1f}%."
        else:
            message = f"Снижение цены составляет {percent:.1f}%."
        await update.message.reply_text(
            f"{message}\nРасчёт сделан по введённым вами ценам. "
            "Проверьте, действительно ли прежняя цена применялась в магазине.",
            reply_markup=MENU,
        )
    except ValueError as exc:
        await update.message.reply_text(f"Проверьте новую цену. {exc}")
        return DISCOUNT_NEW
    context.user_data.pop("old_price", None)
    return ConversationHandler.END


async def marketing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("<b>На что обращать внимание</b>\n\n" + all_tips(),
                                    parse_mode="HTML", reply_markup=MENU)


async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = get_history(update.effective_user.id)
    if not rows:
        await update.message.reply_text("История пока пуста. Сначала сравните два товара.", reply_markup=MENU)
        return
    lines = ["<b>Последние сравнения</b>"]
    for row in rows:
        a, b, pa, pb, unit, created = row
        lines.append(f"• {a}: {pa:.2f} ₽/{unit}; {b}: {pb:.2f} ₽/{unit}\n  <i>{created}</i>")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML", reply_markup=MENU)


async def menu_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔎 Сравнить товары":
        return await compare_start(update, context)
    if text == "🏷 Проверить скидку":
        return await discount_start(update, context)
    if text == "🧠 Маркетинговые уловки":
        return await marketing(update, context)
    if text == "📚 История":
        return await history(update, context)
    if text == "ℹ️ Помощь":
        return await help_command(update, context)
    await update.message.reply_text("Выберите команду в меню или отправьте /help.", reply_markup=MENU)


def main():
    if not BOT_TOKEN:
        raise SystemExit("Не задан BOT_TOKEN. Создайте .env по образцу .env.example.")
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    compare_conversation = ConversationHandler(
        entry_points=[CommandHandler("compare", compare_start)],
        states={
            FIRST_PRODUCT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_first)],
            SECOND_PRODUCT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_second)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    discount_conversation = ConversationHandler(
        entry_points=[CommandHandler("discount", discount_start)],
        states={
            DISCOUNT_OLD: [MessageHandler(filters.TEXT & ~filters.COMMAND, discount_old)],
            DISCOUNT_NEW: [MessageHandler(filters.TEXT & ~filters.COMMAND, discount_new)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(compare_conversation)
    app.add_handler(discount_conversation)
    app.add_handler(MessageHandler(filters.Regex("^🔎 Сравнить товары$"), compare_start))
    app.add_handler(MessageHandler(filters.Regex("^🏷 Проверить скидку$"), discount_start))
    app.add_handler(MessageHandler(filters.Regex("^🧠 Маркетинговые уловки$"), marketing))
    app.add_handler(MessageHandler(filters.Regex("^📚 История$"), history))
    app.add_handler(MessageHandler(filters.Regex("^ℹ️ Помощь$"), help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_router))
    logger.info("Умный ценник запущен.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
