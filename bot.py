import logging
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from config import TELEGRAM_BOT_TOKEN
from database import get_db_session, User, BookRecommendation
from book_service import BookService

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask для health checks
app = Flask(__name__)

@app.route('/health')
def health_check():
    return {"status": "healthy", "service": "book-bot"}

class BookBot:
    def __init__(self):
        self.token = TELEGRAM_BOT_TOKEN
        self.book_service = BookService()
        self.application = Application.builder().token(self.token).build()
        
        # Регистрация обработчиков
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("preferences", self.preferences_command))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        self.application.add_handler(CallbackQueryHandler(self.handle_button_click))

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        db = get_db_session()
        
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            user = User(user_id=user_id)
            db.add(user)
            db.commit()
        
        welcome_text = """
📚 Добро пожаловать в "Что почитать?"!

Я помогу найти интересные книги по вашим предпочтениям.

🎯 Расскажите о любимых жанрах или авторах
📖 Я подберу 10 книг с аннотациями и ссылками

Начните с /preferences или просто напишите что вам нравится!
        """
        
        await update.message.reply_text(welcome_text)

    async def preferences_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = """
📖 Расскажите о ваших предпочтениях:

• Любимые жанры (фантастика, детективы и т.д.)
• Интересные темы
• Что не нравится

Пример: "Люблю фантастику и психологические романы, не нравятся ужасы"
        """
        await update.message.reply_text(text)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user_text = update.message.text
        
        db = get_db_session()
        user = db.query(User).filter(User.user_id == user_id).first()
        
        if not user:
            user = User(user_id=user_id)
            db.add(user)
        
        preferences, disliked = self._analyze_user_input(user_text)
        
        if preferences:
            user.preferences = list(set((user.preferences or []) + preferences))
        if disliked:
            user.disliked_genres = list(set((user.disliked_genres or []) + disliked))
        
        db.commit()
        
        await update.message.reply_text("🔍 Ищу книги для вас...")
        
        recommendations = self.book_service.get_book_recommendations(
            user.preferences or [], 
            user.disliked_genres or []
        )
        
        for book_data in recommendations:
            recommendation = BookRecommendation(
                user_id=user_id,
                book_data=book_data
            )
            db.add(recommendation)
        db.commit()
        
        await self._show_recommendations(update, context, recommendations)

    def _analyze_user_input(self, text):
        text_lower = text.lower()
        preferences = []
        disliked = []
        
        genre_keywords = {
            'фантастика': ['фантастик', 'нф', 'sci-fi', 'космос'],
            'фэнтези': ['фэнтези', 'фентази', 'маги', 'драконы'],
            'детектив': ['детектив', 'расследование', 'преступлен'],
            'роман': ['роман', 'любов', 'отношен'],
            'классика': ['классик', 'русск', 'зарубеж'],
            'психология': ['психолог', 'сознание'],
            'ужасы': ['ужас', 'хоррор', 'страшн']
        }
        
        for genre, keywords in genre_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                if 'не ' in text_lower or 'не нрав' in text_lower:
                    disliked.append(genre)
                else:
                    preferences.append(genre)
        
        return preferences, disliked

    async def _show_recommendations(self, update: Update, context: ContextTypes.DEFAULT_TYPE, recommendations):
        keyboard = []
        
        for i, book in enumerate(recommendations[:10], 1):
            keyboard.append([
                InlineKeyboardButton(
                    f"{i}. {book['title']} - {book['author']}", 
                    callback_data=f"book_{i}"
                )
            ])
        
        keyboard.append([InlineKeyboardButton("❌ Мне не интересно", callback_data="not_interested")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        text = "📚 Вот 10 книг для вас:\n\nВыберите книгу для подробной информации:"
        
        if update.message:
            await update.message.reply_text(text, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(text, reply_markup=reply_markup)

    async def handle_button_click(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        db = get_db_session()
        
        if data == "not_interested":
            user = db.query(User).filter(User.user_id == user_id).first()
            if user:
                user.disliked_genres = (user.disliked_genres or []) + ["current_recommendations"]
                db.commit()
            
            await query.edit_message_text("Хорошо, учту ваши предпочтения!")
            return
        
        elif data.startswith("book_"):
            book_index = int(data.split("_")[1]) - 1
            
            recommendations = db.query(BookRecommendation).filter(
                BookRecommendation.user_id == user_id
            ).all()
            
            if recommendations and book_index < len(recommendations):
                book_data = recommendations[book_index].book_data
                await self._show_book_details(query, book_data)

    async def _show_book_details(self, query, book_data):
        text = f"""
📖 <b>{book_data['title']}</b>
✍️ <i>{book_data['author']}</i>
🎭 Жанр: {book_data['genre']}

📝 <b>Аннотация:</b>
{book_data['annotation']}

🛒 <b>Где купить:</b>
• OZON: {book_data['marketplace_links']['ozon']}
• WildBerries: {book_data['marketplace_links']['wildberries']}
• Литрес: {book_data['marketplace_links']['litres']}
        """
        
        keyboard = [
            [InlineKeyboardButton("🔍 Найти другие книги", callback_data="more_books")],
            [InlineKeyboardButton("❌ Не интересно", callback_data="not_interested")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')

    def run_flask(self):
        app.run(host='0.0.0.0', port=8080)

    def start(self):
        flask_thread = threading.Thread(target=self.run_flask)
        flask_thread.daemon = True
        flask_thread.start()
        
        print("🤖 Бот запускается на Northflank...")
        self.application.run_polling()

if __name__ == "__main__":
    bot = BookBot()
    bot.start()