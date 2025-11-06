import sys
import os
import pytest
from unittest.mock import patch, MagicMock

# Добавляем путь для импорта
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Импортируем ДО определения тестов
from scraper import get_book_data, scrape_books


class TestGetBookData:
    """Тесты для функции get_book_data"""
    
    @patch('scraper.requests.get')
    def test_get_book_data_returns_dict_with_required_keys(self, mock_get):
        """Тест 1: Проверяем, что функция возвращает словарь с нужными ключами"""
        # Мокаем HTML-ответ
        mock_response = MagicMock()
        mock_response.content = """
        <html>
            <h1>Test Book Title</h1>
            <p class="price_color">£20.00</p>
            <p class="star-rating Three"></p>
            <p class="availability">In stock (5 available)</p>
            <div id="product_description">
                <h2>Product Description</h2>
            </div>
            <p>This is a test description</p>
        </html>
        """
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response
        
        result = get_book_data("http://test-url.com")
        
        required_keys = ['title', 'price', 'rating', 'stock_quantity', 'description']
        for key in required_keys:
            assert key in result
        assert isinstance(result, dict)
    
    @patch('scraper.requests.get')
    def test_get_book_data_handles_error(self, mock_get):
        """Тест 3: Проверяем обработку ошибок при запросе"""
        mock_get.side_effect = Exception("Connection error")
        
        result = get_book_data("http://invalid-url.com")
        
        assert isinstance(result, dict)
        assert 'error' in result


class TestScrapeBooks:
    """Тесты для функции scrape_books"""
    
    @patch('scraper.time.sleep', return_value=None)  # Важно: мокаем sleep!
    @patch('scraper.requests.get')
    def test_scrape_books_stops_immediately(self, mock_get, mock_sleep):
        """Тест, который гарантированно быстро завершается"""
        # Мокаем первую страницу как НЕ СУЩЕСТВУЮЩУЮ (404)
        mock_response = MagicMock()
        mock_response.status_code = 404  # Это остановит цикл на первой же итерации
        mock_get.return_value = mock_response
        
        result = scrape_books(is_save=False)
        
        # Должен вернуться пустой список, так как первая страница не найдена
        assert result == []
        assert isinstance(result, list)
    
    @patch('scraper.time.sleep', return_value=None)
    @patch('scraper.requests.get')
    @patch('scraper.get_book_data')
    def test_scrape_books_returns_books(self, mock_get_book, mock_get, mock_sleep):
        """Тест с одной страницей и быстрым завершением"""
        # Мокаем одну страницу с книгами
        mock_page_response = MagicMock()
        mock_page_response.status_code = 200
        mock_page_response.content = """
        <html>
            <article class="product_pod">
                <h3><a href="book1.html">Book 1</a></h3>
            </article>
        </html>
        """
        
        # Вторая страница будет 404 - остановит цикл
        mock_get.side_effect = [
            mock_page_response,  # page-1
            MagicMock(status_code=404)  # page-2 - остановка
        ]
        
        # Мокаем данные книги
        mock_get_book.return_value = {
            'title': 'Test Book', 'price': '£10.00'
        }
        
        result = scrape_books(is_save=False)
        
        assert len(result) == 1
        assert isinstance(result, list)
    
    @patch('scraper.time.sleep', return_value=None)
    @patch('scraper.requests.get')
    def test_scrape_books_empty_catalog(self, mock_get, mock_sleep):
        """Тест пустого каталога"""
        # Мокаем страницу без книг
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = "<html><body>No books</body></html>"
        mock_get.return_value = mock_response
        
        result = scrape_books(is_save=False)
        
        assert result == []
