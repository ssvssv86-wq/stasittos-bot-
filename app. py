import json
import requests

# Адреса вашого запущеного FastAPI сервера
API_URL = "http://127.0.0"

# Опціонально: якщо ви запускаєте FastAPI без системного ключа, вкажіть його тут
HEADERS = {
    "Content-Type": "application/json",
    # "X-API-Key": "ВАШ_КЛЮЧ_ЯКЩО_НЕМАЄ_В_ОТОЧЕННІ" 
}

# Локальна історія повідомлень для збереження контексту (пам'яті) розмови
chat_history = []

print("🚀 Клієнт підключено до FastAPI мікросервісу.")
print("💡 Бот пам'ятає контекст. Введіть 'exit' для виходу.\n")

while True:
    try:
        user_input = input("Користувач 👤: ").strip()
        if not user_input:
            continue
            
        if user_input.lower() in ['exit', 'quit', 'вихід']:
            print("Бувай! 👋")
            break
            
        # 1. Додаємо нове повідомлення користувача в локальну історію
        chat_history.append({"role": "user", "content": user_input})
        
        print("Надсилаю запит на FastAPI бекенд... ⏳")
        
        # 2. Формуємо payload для REST API
        payload = {
            "model": "gemini-2.5-flash",
            "temperature": 0.2,
            "messages": chat_history
        }
        
        # 3. Робимо HTTP POST запит до нашого мікросервісу
        response = requests.post(API_URL, json=payload, headers=HEADERS)
        
        # Перевіряємо, чи успішний статус відповіді від сервера (200 OK)
        if response.status_code == 200:
            # Отримуємо чистий розпарсений JSON
            bot_data = response.json()
            
            # Виводимо дані в консоль
            print("\n🤖 Відповідь від API (Структурований JSON):")
            print(f"💡 Суть: {bot_data['summary']}")
            print(f"📝 Детально: {bot_data['detailed_answer']}")
            print(f"🏷️ Терміни: {', '.join(bot_data['technical_terms'])}")
            print(f"🎯 Впевненість: {bot_data['confidence_score']}")
            
            # 4. Додаємо відповідь бота (як dict/json) в історію, щоб зберігся контекст
            chat_history.append({"role": "model", "content": bot_data})
            
        else:
            print(f"\n❌ Помилка сервера (Код {response.status_code}): {response.text}")
            # Видаляємо останній запит користувача, оскільки бот на нього не відповів
            chat_history.pop()
            
        print("-" * 50 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Помилка з'єднання: Переконайтеся, що ваш FastAPI сервер запущений (uvicorn main:app --reload)\n")
    except KeyboardInterrupt:
        print("\nВихід... 👋")
        break
