import json
import re
from pathlib import Path

# ЗАДАЧА 1: Словарь навыков + привязка к дисциплинам
SKILLS_DICTIONARY = {
    "Python / R": {
        "keywords": ["python", " r ", "pandas", "numpy", "scipy", "scripting", "скрипт"],
        "disciplines": ["Программирование", "ООП", "Основы структурного программирования", "Функциональное программирование и интеллектуальные системы"]
    },
    "SQL / Базы данных": {
        "keywords": ["sql", "postgresql", "mysql", "databricks", "database", "data warehouse", "хранилище данных", "queries"],
        "disciplines": ["Программирование баз данных", "Хранилища данных", "Введение в анализ данных"]
    },
    "Excel / Таблицы": {
        "keywords": ["excel", "vba", "pivot", "spreadsheet", "google sheets", "сводная таблица"],
        "disciplines": ["Компьютерный инструментарий бизнес-аналитика", "Автоматизированный бухгалтерский учёт"]
    },
    "Power BI / Tableau / Визуализация": {
        "keywords": ["power bi", "tableau", "qlik", "dashboard", "visualization", "data viz", "дашборд", "визуализация"],
        "disciplines": ["Визуализация данных", "Компьютерный инструментарий бизнес-аналитика"]
    },
    "Статистика / Теория вероятностей": {
        "keywords": ["statistic", "probability", "hypothesis", "a/b", "regression", "econometrics", "матстат", "теория вероятностей"],
        "disciplines": ["Теория вероятностей", "Эконометрика", "Математический анализ", "Дискретная математика"]
    },
    "Анализ данных / Data Analysis": {
        "keywords": ["data analysis", "data analytics", "анализ данных", "data science", "insight", "kpi"],
        "disciplines": ["Введение в анализ данных", "Методика научных исследований", "Клиентская аналитика"]
    },
    "Бизнес-процессы / BPM / ERP": {
        "keywords": ["business process", "bpmn", "sap", "erp", "crm", "ivalua", "workflow", "бизнес-процесс", "процесс"],
        "disciplines": ["Анализ и моделирование бизнес-процессов", "Управление бизнес-процессами", "Архитектура корпоративных информационных систем", "Имитационное моделирование бизнес-процессов"]
    },
    "Управление требованиями / Agile": {
        "keywords": ["requirements", "user story", "jira", "agile", "scrum", "backlog", "требования"],
        "disciplines": ["Управление требованиями", "Управление разработкой информационных систем"]
    },
    "Финансовое моделирование": {
        "keywords": ["financial model", "valuation", "dcf", "forecast", "finance", "финансов", "инвестицион"],
        "disciplines": ["Финансовое моделирование инвестиционных проектов", "Финансовый инжиниринг", "Инвестиционный менеджмент", "Микроэкономика", "Макроэкономика"]
    },
    "AI / ML / Автоматизация": {
        "keywords": ["ai", "machine learning", "ml", "automation", "artificial intelligence", "искусственный интеллект", "автоматиз"],
        "disciplines": ["Функциональное программирование и интеллектуальные системы", "Цифровые технологии анализа маркетинговых данных", "Средства цифровой обработки и передачи данных"]
    }
}

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "data" / "vacancies.json"
OUTPUT_FILE = BASE_DIR / "results" / "skills.json"


# ЗАДАЧА 2 и 3: Проверка описаний и подсчёт
def analyze_skills(vacancies):
    counts = {skill: 0 for skill in SKILLS_DICTIONARY}
    details = {skill: set() for skill in SKILLS_DICTIONARY}

    for vacancy in vacancies:
        # Собираем весь текст вакансии в нижний регистр
        text = " ".join([
            str(vacancy.get("name", "")),
            str(vacancy.get("description", "")),
            " ".join(str(t) for t in vacancy.get("tags", []))
        ]).lower()

        for skill, info in SKILLS_DICTIONARY.items():
            for keyword in info["keywords"]:
                # Граница слова, чтобы "ai" не нашлось внутри "said"
                pattern = r'\b' + re.escape(keyword.strip()) + r'\b'
                if re.search(pattern, text):
                    counts[skill] += 1
                    details[skill].add(keyword.strip())
                    break  # одна вакансия = один счёт навыка

    return counts, details


# ЗАДАЧА 4: Формирование рейтинга
def build_rating(counts, details, total):
    sorted_items = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    rating = []
    for skill, count in sorted_items:
        rating.append({
            "навык": skill,
            "вакансий": count,
            "доля_вакансий": f"{round(count / total * 100, 1)}%" if total else "0%",
            "найденные_ключевые_слова": sorted(details[skill]),
            "соответствующие_дисциплины": SKILLS_DICTIONARY[skill]["disciplines"]
        })
    return rating

def main():
    if not INPUT_FILE.exists():
        print(f"❌ Файл {INPUT_FILE} не найден. Пусть Человек 1 сначала запустит vacancies_parser.py")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        vacancies = json.load(f)

    total = len(vacancies)
    print(f"✅ Загружено вакансий: {total}\n")

    counts, details = analyze_skills(vacancies)
    rating = build_rating(counts, details, total)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "total_vacancies": total,
        "skills_rating": rating
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=4)

    print(f"🎉 Результат сохранён в {OUTPUT_FILE}\n")
    print("--- РЕЙТИНГ НАВЫКОВ ---")
    for item in rating:
        bar = "█" * item["вакансий"]
        print(f"{item['вакансий']:>2} {bar:<30} {item['навык']} ({item['доля_вакансий']})")

if __name__ == "__main__":
    main()