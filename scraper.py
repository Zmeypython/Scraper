import requests
from bs4 import BeautifulSoup
import re
import os
import time


def get_book_data(book_url: str) -> dict:
    """
    Парсит данные о книге с указанной страницы сайта Books to Scrape.

    Функция получает HTML-страницу книги, извлекает основную информацию
    (название, цена, рейтинг, наличие, описание) и дополнительные характеристики
    из таблицы Product Information.

    Args:
        book_url (str): URL-адрес страницы с книгой для парсинга

    Returns:
        book_data (dict): Словарь с данными о книге, где ключи - 
        названия параметров, значения - соответствующие данные. 
        В случае ошибки возвращает словарь с ключом 'error'.
    """

    try:
        # Отправляем запрос и получаем HTML-страницу
        response = requests.get(book_url)
        response.raise_for_status()  # Проверяем успешность запроса

        # Создаем объект BeautifulSoup для парсинга
        soup = BeautifulSoup(response.content, 'html.parser')

        # Извлекаем основные данные
        book_data = {}

        # Название книги
        title_element = soup.find('h1')
        book_data['title'] = title_element.text.strip() if title_element else None

        # Цена
        price_element = soup.find('p', class_='price_color')
        book_data['price'] = price_element.text.strip() if price_element else None

        # Рейтинг - ИСПРАВЛЕННАЯ ЛОГИКА
        rating_element = soup.find('p', class_='star-rating')
        if rating_element:
            # Получаем все классы элемента
            rating_classes = rating_element.get('class', [])
            # Ищем класс, который соответствует рейтингу (One, Two, Three, Four, Five)
            rating_map = {
                'One': '1',
                'Two': '2',
                'Three': '3',
                'Four': '4',
                'Five': '5'
            }
            for cls in rating_classes:
                if cls in rating_map:
                    book_data['rating'] = rating_map[cls]
                    break
            else:
                book_data['rating'] = None
        else:
            book_data['rating'] = None

        # Наличие в наличии
        availability_element = soup.find('p', class_='availability')
        if availability_element:
            availability_text = availability_element.text.strip()
            # Извлекаем количество из текста (например: "In stock (22 available)")
            if 'In stock' in availability_text:   
                stock_match = re.search(r'\((\d+) available\)', availability_text)
                book_data['stock_quantity'] = stock_match.group(1) if stock_match else '0'
            else:
                book_data['stock_quantity'] = '0'
        else:
            book_data['stock_quantity'] = None

        # Описание
        description_element = soup.find('div', id='product_description')
        if description_element:
            # Ищем следующий элемент после заголовка описания
            next_sibling = description_element.find_next_sibling('p')
            book_data['description'] = next_sibling.text.strip() if next_sibling else None
        else:
            book_data['description'] = None

        # Таблица Product Information
        product_info = {}
        info_table = soup.find('table', class_='table table-striped')
        if info_table:
            rows = info_table.find_all('tr')
            for row in rows:
                header = row.find('th')
                value = row.find('td')
                if header and value:
                    key = header.text.strip().lower().replace(' ', '_')
                    product_info[key] = value.text.strip()

        # Добавляем product information в основные данные
        book_data.update(product_info)

        return book_data

    except requests.RequestException as e:
        return {'error': f'Ошибка при запросе: {str(e)}'}
    except Exception as e:
        return {'error': f'Ошибка при парсинге: {str(e)}'}


def scrape_books(is_save: bool = False) -> list[dict]:
    """
    Парсит информацию о книгах со всех страниц каталога books.toscrape.com.
    
    Args:
        is_save (bool): Флаг для сохранения результатов в файл. Если True, 
                       данные сохраняются в файл 'books_data.txt'
    
    Returns:
        list[dict]: Список словарей с информацией о книгах, где каждый словарь
                   содержит данные одной книги
    """
    base_url = "http://books.toscrape.com/catalogue/page-{}.html"
    all_books_data = []
    page_number = 1
    
    while True:
        try:
            url = base_url.format(page_number)
            response = requests.get(url)
            
            # Проверяем, существует ли страница
            if response.status_code != 200:
                break
                
            soup = BeautifulSoup(response.content, 'html.parser')
            books = soup.find_all('article', class_='product_pod')
            
            # Если на странице нет книг, значит мы дошли до конца
            if not books:
                break
            
            # Парсим книги на текущей странице
            for book in books:
                # Получаем ссылку на страницу книги
                book_link = book.find('h3').find('a')
                if book_link:
                    # Формируем полный URL книги
                    book_url = book_link.get('href')
                    if book_url.startswith('../../../'):
                        # Преобразуем относительную ссылку в абсолютную
                        book_url = book_url.replace('../../../', 'http://books.toscrape.com/catalogue/')
                    elif book_url.startswith('catalogue/'):
                        book_url = f"http://books.toscrape.com/{book_url}"
                    elif not book_url.startswith('http'):
                        book_url = f"http://books.toscrape.com/catalogue/{book_url}"
                    
                    # Получаем данные книги
                    book_data = get_book_data(book_url)
                    if book_data and 'error' not in book_data:
                        all_books_data.append(book_data)
                    
                    # Добавляем небольшую задержку чтобы не перегружать сервер
                    time.sleep(0.1)
            
            print(f"Обработана страница {page_number}, собрано книг: {len(all_books_data)}")
            page_number += 1
            
        except Exception as e:
            print(f"Ошибка при обработке страницы {page_number}: {e}")
            break
    
    # Сохранение в файл, если установлен флаг is_save
    if is_save:
        try:
            # Сохраняем в текущую директорию Colab (временная сессия)
            file_path = 'books_data.txt'
            with open(file_path, 'w', encoding='utf-8') as file:
                for book in all_books_data:
                    file.write(str(book) + '\n')
            print(f"Данные сохранены в файл: {file_path}")
        except Exception as e:
            print(f"Ошибка при сохранении в файл: {e}")
    
    return all_books_data
