#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import logging
import json
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from aiohttp import web
import asyncio

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', 0))
WEBAPP_URL = os.getenv('WEBAPP_URL', 'https://your-domain.com/index.html')
API_PORT = int(os.getenv('API_PORT', 8080))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")
if not ADMIN_ID:
    raise ValueError("ADMIN_ID не найден в .env файле")

class SmartStayBot:
    def __init__(self):
        self.admin_id = ADMIN_ID
        self.webapp_url = WEBAPP_URL
        self.bot_token = BOT_TOKEN
        self.api_port = API_PORT
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        user_id = user.id
        
        welcome_text = f"""
🏖️ <b>Добро пожаловать в SmartStay!</b>

Привет, {user.first_name}! 👋

Это система управления бронированием особых дат для совместной собственности.

<b>Что вы можете делать:</b>
• 🎯 Просматривать свою позицию в очереди
• 📅 Бронировать даты
• 📋 Управлять своими бронированиями
• 🔔 Настраивать уведомления

<b>Для бронирования нажмите кнопку ниже:</b>
        """
        
        keyboard = [
            [InlineKeyboardButton(
                "🏖️ Открыть SmartStay", 
                web_app=WebAppInfo(url=self.webapp_url)
            )]
        ]
        
        if user_id == self.admin_id:
            keyboard.extend([
                [InlineKeyboardButton("⚙️ Админ панель", callback_data="admin_panel")],
                [InlineKeyboardButton("📊 Статистика", callback_data="stats")]
            ])
        else:
            keyboard.append([InlineKeyboardButton("ℹ️ Помощь", callback_data="help")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_html(
            welcome_text,
            reply_markup=reply_markup
        )
        
        logger.info(f"Пользователь {user.first_name} (ID: {user_id}) запустил бота")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        help_text = """
<b>📖 Справка по SmartStay</b>

<b>Основные команды:</b>
/start - Главное меню
/help - Эта справка
/status - Ваш статус в очереди
/bookings - Ваши бронирования

<b>Как пользоваться:</b>
1. Нажмите "Открыть SmartStay" для входа в приложение
2. Выберите нужную вкладку в меню
3. Следуйте инструкциям в приложении

<b>Особые даты:</b>
• Новый год (20.12-05.01)
• Август (высокий сезон)
• Праздничные дни
• Локальные праздники

<b>Система очереди:</b>
• Каждый владелец получает 72 часа на выбор даты
• Очередь вращается ежегодно
• Уведомления приходят автоматически

<b>Поддержка:</b>
Если у вас есть вопросы, обратитесь к администратору.
        """
        
        await update.message.reply_html(help_text)
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        user_id = user.id
        
        status_text = f"""
<b>📊 Ваш статус</b>

👤 Пользователь: {user.first_name}
🆔 ID: {user_id}
🎯 Позиция в очереди: Загрузка...
⏰ Время до хода: Загрузка...

Для подробной информации откройте приложение.
        """
        
        keyboard = [[InlineKeyboardButton(
            "🏖️ Открыть SmartStay", 
            web_app=WebAppInfo(url=self.webapp_url)
        )]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_html(
            status_text,
            reply_markup=reply_markup
        )
    
    async def bookings_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        
        bookings_text = f"""
<b>📋 Ваши бронирования</b>

Для просмотра и управления бронированиями откройте приложение.

Там вы сможете:
• Просмотреть все активные бронирования
• Отменить бронирование
• Забронировать новую дату
        """
        
        keyboard = [[InlineKeyboardButton(
            "🏖️ Открыть SmartStay", 
            web_app=WebAppInfo(url=self.webapp_url)
        )]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_html(
            bookings_text,
            reply_markup=reply_markup
        )
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        if data == "admin_panel":
            if user_id == self.admin_id:
                admin_text = """
<b>⚙️ Админ панель</b>

Доступные действия:
• Управление очередью
• Добавление особых дат
• Запуск распределения
• Просмотр статистики

Откройте приложение для управления.
                """
                
                keyboard = [[InlineKeyboardButton(
                    "🏖️ Открыть SmartStay", 
                    web_app=WebAppInfo(url=self.webapp_url)
                )]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    admin_text,
                    reply_markup=reply_markup,
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text("❌ У вас нет прав администратора")
        
        elif data == "stats":
            if user_id == self.admin_id:
                stats_text = """
<b>📊 Статистика</b>

• Всего пользователей: Загрузка...
• Активных бронирований: Загрузка...
• Особых дат: Загрузка...
• Статус очереди: Загрузка...

Откройте приложение для подробной статистики.
                """
                
                keyboard = [[InlineKeyboardButton(
                    "🏖️ Открыть SmartStay", 
                    web_app=WebAppInfo(url=self.webapp_url)
                )]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(
                    stats_text,
                    reply_markup=reply_markup,
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text("❌ У вас нет прав администратора")
        
        elif data == "help":
            help_text = """
<b>ℹ️ Помощь</b>

<b>Как начать:</b>
1. Нажмите "Открыть SmartStay"
2. Выберите нужную вкладку
3. Следуйте инструкциям

<b>Возможности:</b>
• Просмотр очереди
• Бронирование дат
• Управление уведомлениями

<b>Поддержка:</b>
Обратитесь к администратору при возникновении проблем.
            """
            
            keyboard = [[InlineKeyboardButton(
                "🏖️ Открыть SmartStay", 
                web_app=WebAppInfo(url=self.webapp_url)
            )]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                help_text,
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        logger.error(f"Ошибка при обработке обновления: {context.error}")
        
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "❌ Произошла ошибка. Попробуйте позже или обратитесь к администратору."
            )
    
    async def api_config(self, request):
        try:
            config = {
                "adminId": self.admin_id,
                "botToken": self.bot_token,
                "webappUrl": self.webapp_url,
                "apiUrl": f"http://localhost:{self.api_port}"
            }
            return web.json_response(config)
        except Exception as e:
            logger.error(f"Ошибка API config: {e}")
            return web.json_response({"error": "Internal server error"}, status=500)
    
    async def api_user_info(self, request):
        try:
            data = await request.json()
            user_id = data.get('userId')
            
            if not user_id:
                return web.json_response({"error": "User ID required"}, status=400)
            
            is_admin = user_id == self.admin_id
            
            user_info = {
                "userId": user_id,
                "isAdmin": is_admin,
                "permissions": {
                    "canManageQueue": is_admin,
                    "canAddSpecialDates": is_admin,
                    "canStartAllocation": is_admin,
                    "canViewStats": is_admin
                }
            }
            
            return web.json_response(user_info)
        except Exception as e:
            logger.error(f"Ошибка API user_info: {e}")
            return web.json_response({"error": "Internal server error"}, status=500)
    
    async def api_health(self, request):
        return web.json_response({
            "status": "ok",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0"
        })
    
    def setup_api_routes(self, app):
        app.router.add_get('/api/config', self.api_config)
        app.router.add_post('/api/user-info', self.api_user_info)
        app.router.add_get('/api/health', self.api_health)

async def start_api_server(bot):
    app = web.Application()
    bot.setup_api_routes(app)
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, 'localhost', bot.api_port)
    await site.start()
    
    print(f"🌐 API сервер запущен на порту {bot.api_port}")
    return runner

def main():
    print("🚀 Запуск SmartStay Bot...")
    print(f"📱 WebApp URL: {WEBAPP_URL}")
    print(f"👤 Admin ID: {ADMIN_ID}")
    print(f"🌐 API Port: {API_PORT}")
    
    bot = SmartStayBot()
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("status", bot.status_command))
    application.add_handler(CommandHandler("bookings", bot.bookings_command))
    
    application.add_handler(CallbackQueryHandler(bot.button_callback))
    
    application.add_error_handler(bot.error_handler)
    
    async def run_bot():
        api_runner = await start_api_server(bot)
        
        await application.initialize()
        await application.start()
        await application.updater.start_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )
        
        print("✅ Бот и API сервер запущены и готовы к работе!")
        print("🛑 Для остановки нажмите Ctrl+C")
        
        try:
            stop_event = asyncio.Event()
            await stop_event.wait()
        except KeyboardInterrupt:
            print("\n🛑 Остановка сервисов...")
        finally:
            await application.updater.stop()
            await application.stop()
            await application.shutdown()
            await api_runner.cleanup()
            print("✅ Сервисы остановлены")
    
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        print("\n🛑 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка запуска бота: {e}")

if __name__ == '__main__':
    main()