import pandas as pd
import json
import os
from flask import Flask, request, render_template

app = Flask(__name__)

# 1. Загрузка данных
df = pd.read_csv("Pokemon.csv")
df.fillna('', inplace=True)  # Очистка пустых значений

# Файл для хранения отзывов
REVIEWS_FILE = "reviews.json"

# Загрузка отзывов из JSON файла
def load_reviews():
    if os.path.exists(REVIEWS_FILE):
        with open(REVIEWS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

# Сохранение отзывов в JSON файл
def save_reviews():
    with open(REVIEWS_FILE, 'w', encoding='utf-8') as f:
        json.dump(reviews_db, f, ensure_ascii=False, indent=2)

# База для хранения отзывов
reviews_db = load_reviews()




def calculate_score(row, query):
    score = 0
    q = query.lower()

    # Совпадение типа (+40-50 баллов)
    if any(w in q for w in ['огонь', 'fire', 'огненный']) and 'fire' in [row['type1'], row['type2']]: score += 45
    if any(w in q for w in ['вода', 'water', 'водный']) and 'water' in [row['type1'], row['type2']]: score += 45
    if any(w in q for w in ['трава', 'grass', 'травяной']) and 'grass' in [row['type1'], row['type2']]: score += 45
    if any(w in q for w in ['электричество', 'electric', 'электрический']) and 'electric' in [row['type1'],
                                                                                              row['type2']]: score += 45
    if any(w in q for w in ['псих', 'psychic', 'психический']) and 'psychic' in [row['type1'],
                                                                                 row['type2']]: score += 45
    if any(w in q for w in ['дракон', 'dragon']) and 'dragon' in [row['type1'], row['type2']]: score += 50

    # Ключевые слова характеристик
    if any(w in q for w in ['сильный', 'strong', 'мощный']): score += row['attack'] * 0.4
    if any(w in q for w in ['быстрый', 'fast', 'скорость']): score += row['speed'] * 0.4
    if any(w in q for w in ['живучий', 'hp']): score += row['hp'] * 0.4
    if any(w in q for w in ['умный', 'smart']): score += row['sp_attack'] * 0.4

    return score


@app.route('/')
def index():
    return render_template('index.html', results="Здесь будут результаты поиска...")


@app.route('/search', methods=['POST'])
def search():
    query = request.form.get('query', '')

    # Поиск слабых покемонов
    if 'слаб' in query.lower():
        df['total_stats'] = df['hp'] + df['attack'] + df['defense'] + df['speed']
        weakest = df.sort_values(by='total_stats').head(5)
        res_html = f"<h4>Топ 5 самых слабых покемонов:</h4><ul>"
        for _, row in weakest.iterrows():
            res_html += f"<li><b>{row['name'].upper()}</b> (Сумма статов: {row['total_stats']})</li>"
        res_html += "</ul>"
        return render_template('index.html', results=res_html)

    # Умный подбор
    scores = []
    for _, row in df.iterrows():
        score = calculate_score(row, query)
        if score > 0:
            percent = min(score, 100.0)
            scores.append((row, percent))

    scores.sort(key=lambda x: x[1], reverse=True)
    top5 = scores[:5]

    if not top5:
        return render_template('index.html', results="Покемоны не найдены. Попробуйте другой запрос.")

    res_html = f"<h4>Топ 5 по запросу '{query}':</h4><ul>"
    for row, percent in top5:
        res_html += f"<li><b>{row['name'].upper()}</b> - Тип: {row['type1']} {row['type2']}<br>"
        res_html += f"Совместимость: {percent:.1f}%<br>"
        res_html += f"<small>Атака: {row['attack']} | Скорость: {row['speed']} | HP: {row['hp']} | Спец. Атака: {row['sp_attack']}</small></li><br>"
    res_html += "</ul>"

    return render_template('index.html', results=res_html)


@app.route('/search_name', methods=['POST'])
def search_name():
    name = request.form.get('name', '').strip().lower()
    found = df[df['name'].str.lower() == name]
    if found.empty:
        return render_template('index.html', results="Покемон с таким именем не найден.")

    row = found.iloc[0]
    res_html = f"<h4>Найден покемон: {row['name'].upper()}</h4>"
    res_html += f"<p>Тип: {row['type1']}<br>HP: {row['hp']} | Атака: {row['attack']} | Защита: {row['defense']} | Скорость: {row['speed']}</p>"
    return render_template('index.html', results=res_html)


@app.route('/search_range', methods=['POST'])
def search_range():
    stat = request.form.get('stat')
    min_v = int(request.form.get('min_val', 0))
    max_v = int(request.form.get('max_val', 1000))

    # Фильтруем и выводим первые 10 для удобства
    filtered = df[(df[stat] >= min_v) & (df[stat] <= max_v)].head(10)

    res_html = f"<h4>Покемоны с {stat} от {min_v} до {max_v}:</h4><ul>"
    for _, row in filtered.iterrows():
        res_html += f"<li><b>{row['name'].upper()}</b> - {stat}: {row[stat]}</li>"
    res_html += "</ul>"
    return render_template('index.html', results=res_html)


@app.route('/add_review', methods=['POST'])
def add_review():
    name = request.form.get('pokemon_name', '').strip().lower()
    review = request.form.get('review_text', '').strip()

    if name not in reviews_db:
        reviews_db[name] = []
    reviews_db[name].append(review)
    
    # Сохраняем отзывы в JSON файл
    save_reviews()

    res_html = f"<p style='color: green;'>Отзыв для <b>{name.upper()}</b> успешно добавлен!</p>"
    return render_template('index.html', results=res_html)


@app.route('/stats')
def stats():
    res_html = "<h2>Статистика и Отзывы</h2>"

    # Выгрузка отзывов
    res_html += "<h3>Отзывы пользователей:</h3>"
    if not reviews_db:
        res_html += "<p>Отзывов пока нет.</p>"
    else:
        res_html += "<table border='1' cellpadding='5' style='border-collapse: collapse;'>"
        res_html += "<tr><th>Покемон</th><th>Отзывы</th></tr>"
        for name, revs in reviews_db.items():
            res_html += f"<tr><td><b>{name.upper()}</b></td><td>{'<br>'.join(revs)}</td></tr>"
        res_html += "</table>"

    # Базовая статистика по датасету
    res_html += "<h3>Общая статистика:</h3>"
    res_html += f"<p>Всего покемонов в базе: {len(df)}</p>"

    type_counts = df['type1'].value_counts().head(5)
    res_html += "<b>Топ-5 самых частых типов:</b><ul>"
    for t, count in type_counts.items():
        res_html += f"<li>{t}: {count} шт.</li>"
    res_html += "</ul>"

    res_html += '<br><a href="/"><button>Вернуться назад</button></a>'
    return res_html


if __name__ == '__main__':
    print("http://127.0.0.1:5000/")
    app.run(debug=True)