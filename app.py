from flask import Flask, render_template, request, jsonify
import json
from pathlib import Path

app = Flask(__name__)

# Пути к файлам данных
BASE_DIR = Path(__file__).resolve().parent
SKILLS_FILE = BASE_DIR / "results" / "skills.json"
VACANCIES_FILE = BASE_DIR / "data" / "vacancies.json"

def load_skills_data():
    """Загружает данные из skills.json."""
    with open(SKILLS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def load_vacancies():
    """Загружает вакансии из vacancies.json."""
    with open(VACANCIES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# ===== ГЛАВНАЯ СТРАНИЦА =====
@app.route("/")
def home():
    """Главная страница с описанием проекта."""
    return render_template("index.html")

# ===== АНАЛИТИКА РЫНКА =====
@app.route("/market")
def market():
    """Страница с рейтингом навыков."""
    skills_data = load_skills_data()
    total_vacancies = skills_data.get("total_vacancies", 0)
    skills_rating = skills_data.get("skills_rating", [])
    
    return render_template(
        "market.html",
        total_vacancies=total_vacancies,
        skills=skills_rating
    )

# ===== ПРОФИЛЬ СТУДЕНТА =====
@app.route("/profile", methods=["GET", "POST"])
def profile():
    """Форма ввода навыков студента и анализ профиля."""
    errors = []  # Список ошибок для отображения
    
    if request.method == "POST":
        # Получаем данные из формы
        student_name = request.form.get("name", "").strip()
        student_course = request.form.get("course", "").strip()
        student_skills = request.form.getlist("skills")
        student_cases = request.form.get("cases", "").strip()
        
        # ===== ВАЛИДАЦИЯ =====
        
        # 1. Проверка имени
        if not student_name:
            errors.append("Пожалуйста, введи своё имя")
        elif len(student_name) < 2:
            errors.append("Имя должно содержать минимум 2 символа")
        elif len(student_name) > 50:
            errors.append("Имя слишком длинное (максимум 50 символов)")
        
        # 2. Проверка курса
        if not student_course:
            errors.append("Пожалуйста, выбери курс обучения")
        
        # 3. Проверка навыков (хотя бы один должен быть выбран)
        if not student_skills:
            errors.append("Выбери хотя бы один навык, иначе анализ невозможен")
        
        # 4. Проверка опыта (не обязательна, но предупреждаем)
        if len(student_cases) < 20 and student_cases:
            errors.append("Описание опыта слишком короткое. Напиши хотя бы 20 символов, чтобы анализ был точнее")
        
        # Если есть ошибки — возвращаем форму с сообщениями
        if errors:
            return render_template(
                "profile.html",
                errors=errors,
                name=student_name,  # Сохраняем введённые данные
                course=student_course,
                cases=student_cases,
                show_result=False
            )
        
        # ===== АНАЛИЗ (если ошибок нет) =====
        
        # Загружаем данные рынка
        skills_data = load_skills_data()
        skills_rating = skills_data.get("skills_rating", [])
        
        # Топ-5 навыков с рынка
        top_market_skills = [item["навык"] for item in skills_rating[:5]]
        
        # Анализируем профиль
        matched = [s for s in student_skills if s in top_market_skills]
        missing = [s for s in top_market_skills if s not in student_skills]
        match_percent = round((len(matched) / len(top_market_skills)) * 100) if top_market_skills else 0
        
        # Собираем рекомендуемые дисциплины
        all_disciplines = set()
        for skill_info in skills_rating:
            skill_name = skill_info.get("навык", "")
            if skill_name in student_skills or skill_name in missing:
                disciplines = skill_info.get("соответствующие_дисциплины", [])
                all_disciplines.update(disciplines)
        
        return render_template(
            "profile.html",
            name=student_name,
            course=student_course,
            matched=matched,
            missing=missing,
            match_percent=match_percent,
            disciplines=sorted(all_disciplines),
            cases=student_cases,
            show_result=True,
            errors=[]  # Ошибок нет
        )
    
    # GET-запрос: просто показываем форму
    return render_template("profile.html", show_result=False, errors=[])

# ===== ЗАПУСК СЕРВЕРА =====
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)