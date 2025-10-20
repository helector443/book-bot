import requests
import json
from config import OPENROUTER_API_URL, OPENROUTER_API_KEY, MODEL_NAME, MARKETPLACES

class BookService:
    def __init__(self):
        self.api_url = OPENROUTER_API_URL
        self.api_key = OPENROUTER_API_KEY
        self.model = MODEL_NAME

    def get_book_recommendations(self, user_preferences, disliked_genres, count=10):
        prompt = self._build_prompt(user_preferences, disliked_genres, count)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Ты - помощник по подбору книг. Отвечай ТОЛЬКО в формате JSON."
                },
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            "temperature": 0.7
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            books_data = json.loads(content)
            return self._enhance_books_data(books_data)
            
        except Exception as e:
            print(f"Error: {e}")
            return self._get_fallback_recommendations()

    def _build_prompt(self, preferences, disliked_genres, count):
        prompt = f"""
        Пользователь интересуется: {', '.join(preferences) if preferences else 'разными жанрами'}
        Не рекомендовать: {', '.join(disliked_genres) if disliked_genres else 'нет'}
        
        Верни JSON массив с {count} книгами:
        [
          {{
            "title": "Название",
            "author": "Автор", 
            "genre": "Жанр",
            "annotation": "Аннотация",
            "keywords": ["слово1", "слово2"]
          }}
        ]
        """
        return prompt

    def _enhance_books_data(self, books_data):
        for book in books_data:
            search_query = f"{book['title']} {book['author']}"
            book['marketplace_links'] = {}
            
            for marketplace, url_template in MARKETPLACES.items():
                book['marketplace_links'][marketplace] = url_template.format(
                    search_query.replace(' ', '+')
                )
        return books_data

    def _get_fallback_recommendations(self):
        return [
            {
                "title": "Мастер и Маргарита",
                "author": "Михаил Булгаков", 
                "genre": "Классика",
                "annotation": "Мистический роман о любви и добре.",
                "keywords": ["мастер маргарита булгаков"],
                "marketplace_links": {
                    "ozon": "https://www.ozon.ru/search/?text=Мастер+и+Маргарита+Булгаков",
                    "wildberries": "https://www.wildberries.ru/catalog/0/search.aspx?search=Мастер+и+Маргарита+Булгаков", 
                    "litres": "https://www.litres.ru/search/Мастер%20и%20Маргарита%20Булгаков/"
                }
            }
        ]