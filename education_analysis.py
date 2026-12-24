"""
Человек 3 — связь навыков с учебной программой
Модуль читает results/skills.json, отправляет данные в GigaChat API
и формирует аналитический отчёт в Markdown.
"""

import json
import os
from pathlib import Path

from gigachat import GigaChat
from gigachat.models import Messages, Chat

# ---------- НАСТРОЙКИ ----------
GIGACHAT_CREDENTIALS = os.environ.get(
    "GIGACHAT_CREDENTIALS",
    "ВСТАВЬТЕ_СЮДА_СВОЙ_ТОКЕН"  
)

BASE_DIR = Path(__file__).resolve().parent
SKILLS_FILE = BASE_DIR / "results" / "skills.json"
REPORT_FILE = BASE_DIR / "results" / "report.md"

# ---------- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ----------

def normalize_key(key: str) -> str:
    """Убирает лишние пробелы в ключах JSON (защита от артефактов парсинга)."""
    return key.strip() if isinstance(key, str) else key

def load_skills(path: Path) -> dict:
    """Загружает и нормализует результаты анализа навыков из JSON."""
    if not path.exists():
        raise FileNotFoundError(
            f"Файл {path} не найден.\n"
            "Сначала убедитесь, что Человек 2 запустил skills_analyzer.py"
        )
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    
    return {normalize_key(k): v for k, v in raw.items()}

def build_prompt(skills_data: dict) -> tuple:
    """Формирует системный и пользовательский промпт для GigaChat."""
    total = skills_data.get("total_vacancies", 0)
    skills_raw = skills_data.get("skills_rating", [])
    
    skills = [{normalize_key(k): v for k, v in s.items()} for s in skills_raw]
    
    relevant = [s for s in skills if s.get("вакансий", 0) > 0]
    
    lines = [f"📊 Проанализировано вакансий: {total}.\n"]
    lines.append("Топ востребованных навыков и соответствующие им дисциплины:\n")
    
    for s in relevant:
        name = s.get("навык", "—")
        count = s.get("вакансий", 0)
        share = s.get("доля_вакансий", "—")
        keywords = ", ".join(s.get("найденные_ключевые_слова", [])) or "—"
        disciplines = ", ".join(s.get("соответствующие_дисциплины", [])) or "—"
        
        lines.append(
            f"• **{name}** — встречается в {count} вакансиях ({share}).\n"
            f"  _Ключевые слова:_ {keywords}\n"
            f"  _Дисциплины:_ {disciplines}\n"
        )
    
    data_block = "\n".join(lines)
    
    system_prompt = (
        "Ты — опытный методист университета и карьерный консультант. "
        "Твоя задача — помочь студентам понять, какие учебные дисциплины "
        "помогают освоить востребованные на рынке навыки. "
        "Отвечай структурированно, по делу, на русском языке. "
        "Используй Markdown: заголовки ##, списки, выделение жирным."
    )
    
    user_prompt = (
        "На основе данных о востребованных навыках junior-аналитиков "
        "и бизнес-аналитиков составь аналитический отчёт.\n\n"
        f"{data_block}\n"
        "В отчёте обязательно включи:\n"
        "1. Краткое введение: какие навыки сейчас наиболее востребованы.\n"
        "2. Разбор топ-3 навыков: объясни, какие именно учебные дисциплины "
        "помогают их освоить и почему.\n"
        "3. Краткие выводы: на чём студенту стоит сфокусироваться в первую очередь.\n"
    )
    
    return system_prompt, user_prompt

def ask_gigachat(system_prompt: str, user_prompt: str, credentials: str) -> str:
    """Отправляет запрос в GigaChat и возвращает текстовый ответ."""
    with GigaChat(
        credentials=credentials,
        model="GigaChat:latest",
        base_url="https://gigachat.devices.sberbank.ru/api/v1",
        verify_ssl_certs=False
    ) as giga:
        payload = Chat(
            messages=[
                Messages(role="system", content=system_prompt),
                Messages(role="user", content=user_prompt),
            ],
            temperature=0.3,
            max_tokens=2000,
        )
        response = giga.chat(payload=payload)
        return response.choices[0].message.content

def save_report(content: str, path: Path) -> None:
    """Сохраняет отчёт в Markdown-файл."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✅ Отчёт успешно сохранён: {path}")

# ---------- ТОЧКА ВХОДА ----------

def main():
    print("📚 Запуск модуля связи с учебной программой...")
    
    # 1. Загружаем данные
    skills_data = load_skills(SKILLS_FILE)
    skills_list = skills_data.get("skills_rating", [])
    print(f"   Загружено навыков для анализа: {len(skills_list)}")
    
    # 2. Формируем промпт
    system_prompt, user_prompt = build_prompt(skills_data)
    
    # 3. Отправляем в GigaChat
    print("   🤖 Отправляю запрос в GigaChat...")
    try:
        report = ask_gigachat(system_prompt, user_prompt, GIGACHAT_CREDENTIALS)
    except Exception as e:
        print(f"   ❌ Ошибка при запросе к GigaChat: {e}")
        print("   Проверьте, что вы вставили правильный токен в переменную GIGACHAT_CREDENTIALS")
        return
    
    # 4. Сохраняем и выводим
    save_report(report, REPORT_FILE)
    
    print("\n" + "=" * 60)
    print("📄 ИТОГОВЫЙ ОТЧЁТ")
    print("=" * 60)
    print(report)

if __name__ == "__main__":
    main()