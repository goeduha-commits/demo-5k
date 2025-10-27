
import os
import sqlite3
import logging
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', 0))
WEBAPP_URL = os.getenv('WEBAPP_URL', 'https://your-domain.com/index.html')

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")
if not ADMIN_ID:
    raise ValueError("ADMIN_ID не найден в .env файле")

class SmartStayDB:
    def __init__(self, db_path="smartstay.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT,
                username TEXT,
                photo_url TEXT,
                role TEXT DEFAULT 'owner',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS special_dates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                year INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                date DATE NOT NULL,
                name TEXT DEFAULT 'Обычное бронирование',
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                position INTEGER NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS allocation (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL UNIQUE,
                status TEXT DEFAULT 'active',
                current_position INTEGER DEFAULT 1,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                message TEXT NOT NULL,
                priority TEXT DEFAULT 'normal',
                read_status BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("База данных SQLite инициализирована")
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def add_user(self, user_data):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO users (id, first_name, last_name, username, photo_url, role)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            user_data['id'],
            user_data['first_name'],
            user_data.get('last_name'),
            user_data.get('username'),
            user_data.get('photo_url'),
            user_data.get('role', 'owner')
        ))
        
        conn.commit()
        conn.close()
        return True
    
    def get_user(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'first_name': result[1],
                'last_name': result[2],
                'username': result[3],
                'photo_url': result[4],
                'role': result[5],
                'created_at': result[6]
            }
        return None
    
    def get_all_users(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users ORDER BY created_at')
        results = cursor.fetchall()
        conn.close()
        
        users = []
        for result in results:
            users.append({
                'id': result[0],
                'first_name': result[1],
                'last_name': result[2],
                'username': result[3],
                'photo_url': result[4],
                'role': result[5],
                'created_at': result[6]
            })
        return users
    
    def add_special_date(self, name, start_date, end_date):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        year = datetime.now().year
        cursor.execute('''
            INSERT INTO special_dates (name, start_date, end_date, year)
            VALUES (?, ?, ?, ?)
        ''', (name, start_date, end_date, year))
        
        conn.commit()
        conn.close()
        return True
    
    def get_special_dates(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM special_dates ORDER BY start_date')
        results = cursor.fetchall()
        conn.close()
        
        dates = []
        for result in results:
            dates.append({
                'id': result[0],
                'name': result[1],
                'startDate': result[2],
                'endDate': result[3],
                'year': result[4],
                'status': result[5],
                'created_at': result[6]
            })
        return dates
    
    def add_booking(self, user_id, user_name, date, name="Обычное бронирование"):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO bookings (user_id, user_name, date, name)
            VALUES (?, ?, ?, ?)
        ''', (user_id, user_name, date, name))
        
        conn.commit()
        conn.close()
        return True
    
    def get_user_bookings(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM bookings 
            WHERE user_id = ? AND status = 'active'
            ORDER BY date DESC
        ''', (user_id,))
        results = cursor.fetchall()
        conn.close()
        
        bookings = []
        for result in results:
            bookings.append({
                'id': result[0],
                'userId': result[1],
                'userName': result[2],
                'date': result[3],
                'name': result[4],
                'status': result[5],
                'created_at': result[6]
            })
        return bookings
    
    def cancel_booking(self, booking_id, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE bookings 
            SET status = 'cancelled' 
            WHERE id = ? AND user_id = ?
        ''', (booking_id, user_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success
    
    def setup_queue(self, user_ids):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM queue')
        
        for i, user_id in enumerate(user_ids):
            cursor.execute('''
                INSERT INTO queue (user_id, position)
                VALUES (?, ?)
            ''', (user_id, i + 1))
        
        conn.commit()
        conn.close()
        return True
    
    def get_queue(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT q.*, u.first_name, u.last_name 
            FROM queue q
            JOIN users u ON q.user_id = u.id
            ORDER BY q.position
        ''')
        results = cursor.fetchall()
        conn.close()
        
        queue = []
        for result in results:
            queue.append({
                'id': result[0],
                'userId': result[1],
                'position': result[2],
                'created_at': result[3],
                'firstName': result[4],
                'lastName': result[5]
            })
        return queue
    
    def get_priority_status(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT position FROM queue WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        if not result:
            return {
                'position': 'Не в очереди',
                'isActive': False,
                'timeLeft': None
            }
        
        position = result[0]
        
        cursor.execute('''
            SELECT current_position, started_at 
            FROM allocation 
            WHERE year = ? AND status = 'active'
        ''', (datetime.now().year,))
        
        allocation = cursor.fetchone()
        
        if not allocation:
            return {
                'position': position,
                'isActive': False,
                'timeLeft': None
            }
        
        current_position = allocation[0]
        started_at = datetime.fromisoformat(allocation[1])
        
        is_active = current_position == position
        
        time_left = None
        if is_active:
            user_start_time = started_at + timedelta(hours=72 * (position - 1))
            user_end_time = user_start_time + timedelta(hours=72)
            now = datetime.now()
            
            if now > user_end_time:
                time_left = "Время истекло"
            else:
                remaining = user_end_time - now
                hours = int(remaining.total_seconds() // 3600)
                minutes = int((remaining.total_seconds() % 3600) // 60)
                time_left = f"{hours}ч {minutes}м"
        
        conn.close()
        
        return {
            'position': position,
            'isActive': is_active,
            'timeLeft': time_left
        }
    
    def start_allocation(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        current_year = datetime.now().year
        
        cursor.execute('SELECT id FROM allocation WHERE year = ?', (current_year,))
        if cursor.fetchone():
            conn.close()
            return False
        
        cursor.execute('''
            INSERT INTO allocation (year, status, current_position)
            VALUES (?, 'active', 1)
        ''', (current_year,))
        
        conn.commit()
        conn.close()
        return True

class SmartStayBot:
    def __init__(self):
        self.admin_id = ADMIN_ID
        self.webapp_url = WEBAPP_URL
        self.db = SmartStayDB()
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        user_id = user.id
        
        self.db.add_user({
            'id': user_id,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'username': user.username,
            'photo_url': getattr(user, 'photo_url', None),
            'role': 'admin' if user_id == self.admin_id else 'owner'
        })
        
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
        
        status = self.db.get_priority_status(user_id)
        
        status_text = f"""
<b>📊 Ваш статус</b>

👤 Пользователь: {user.first_name}
🆔 ID: {user_id}
🎯 Позиция в очереди: {status['position']}
⏰ Время до хода: {status['timeLeft'] or 'Не активно'}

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
        user_id = user.id
        
        bookings = self.db.get_user_bookings(user_id)
        
        if not bookings:
            bookings_text = f"""
<b>📋 Ваши бронирования</b>

У вас нет активных бронирований.

Для бронирования откройте приложение.
            """
        else:
            bookings_list = "\n".join([
                f"• {booking['name']} - {booking['date']}"
                for booking in bookings[:5]
            ])
            
            bookings_text = f"""
<b>📋 Ваши бронирования</b>

{bookings_list}

{f"... и еще {len(bookings) - 5} бронирований" if len(bookings) > 5 else ""}

Для управления бронированиями откройте приложение.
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
                users = self.db.get_all_users()
                bookings = []
                for user in users:
                    user_bookings = self.db.get_user_bookings(user['id'])
                    bookings.extend(user_bookings)
                
                stats_text = f"""
<b>📊 Статистика</b>

• Всего пользователей: {len(users)}
• Активных бронирований: {len(bookings)}
• Особых дат: {len(self.db.get_special_dates())}
• Статус очереди: Активна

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

def main():
    print("🚀 Запуск SmartStay Bot с SQLite...")
    print(f"📱 WebApp URL: {WEBAPP_URL}")
    print(f"👤 Admin ID: {ADMIN_ID}")
    print(f"🗄️ База данных: smartstay.db")
    
    bot = SmartStayBot()
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("status", bot.status_command))
    application.add_handler(CommandHandler("bookings", bot.bookings_command))
    
    application.add_handler(CallbackQueryHandler(bot.button_callback))
    
    application.add_error_handler(bot.error_handler)
    
    print("✅ Бот запущен и готов к работе!")
    print("🛑 Для остановки нажмите Ctrl+C")
    
    try:
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )
    except KeyboardInterrupt:
        print("\n🛑 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка запуска бота: {e}")

if __name__ == '__main__':
    main()