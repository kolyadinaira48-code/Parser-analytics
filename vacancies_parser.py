
import json
import re
import html
import time
from pathlib import Path

import requests


# -------------------- НАСТРОЙКИ --------------------

API_URL = "https://www.arbeitnow.com/api/job-board-api"

MAX_VACANCIES = 30
MAX_PAGES = 5
REQUEST_TIMEOUT = 20

# Папка data рядом с текущим Python-файлом
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / "vacancies.json"


# -------------------- КЛЮЧЕВЫЕ СЛОВА --------------------

# Направления, которые нас интересуют.
# Проверяем именно название должности, чтобы не захватывать
# инженеров дата-центров и другие нерелевантные позиции.
ROLE_PATTERNS = [
    r"\bdata analyst\b",
    r"\bbusiness analyst\b",
    r"\bbi analyst\b",
    r"\bbi analyst\b",
    r"\bbusiness intelligence analyst\b",
    r"\bdata analytics analyst\b",
    r"\banalytics analyst\b",
    r"\bdata & business analyst\b",
    r"\bdata and business analyst\b",
    r"\bdata analysis intern\b",
    r"\bdata analyst intern\b",
    r"\bbusiness analyst intern\b",
    r"\bjunior analyst\b",
    r"\bgraduate analyst\b",
    r"\bvaluation[s]? (?:&|and) data analyst\b",
]

# Признаки начального уровня.
ENTRY_KEYWORDS = [
    "junior",
    "intern",
    "internship",
    "graduate",
    "entry level",
    "entry-level",
    "trainee",
    "working student",
    "berufseinstieg",
    "werkstudent",
    "praktikum",
    "0-1 years",
    "0-2 years",
    "0-3 years",
    "1-2 years",
    "1-3 years",
    "no experience",
    "without experience",
    "little experience",
    "early career",
    "early-career",
]

# Исключаем вакансии с явно высоким уровнем должности.
EXCLUDE_KEYWORDS = [
    "senior",
    "lead ",
    "head of",
    "director",
    "principal",
    "chief",
    "staff analyst",
]


# -------------------- ОБРАБОТКА ТЕКСТА --------------------

def clean_html(text):
    """Удаляет HTML-теги и декодирует HTML-сущности."""

    if not text:
        return ""

    text = html.unescape(str(text))

    # Удаляем содержимое служебных HTML-блоков
    text = re.sub(
        r"<(script|style).*?>.*?</\1>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    # Удаляем HTML-теги
    text = re.sub(r"<[^>]+>", " ", text)

    # Повторно декодируем сущности
    text = html.unescape(text)

    # Убираем лишние пробелы и переносы строк
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_text(text):
    """Приводит текст к единому формату для поиска."""

    return clean_html(text).lower()


# -------------------- ФИЛЬТРАЦИЯ ВАКАНСИЙ --------------------

def is_relevant_role(title):
    """Проверяет, относится ли название вакансии к аналитике."""

    title = normalize_text(title)

    for pattern in ROLE_PATTERNS:
        if re.search(pattern, title):
            return True

    return False


def is_not_senior(title):
    """Исключает вакансии высокого уровня."""

    title = normalize_text(title)

    for keyword in EXCLUDE_KEYWORDS:
        if keyword in title:
            return False

    return True


def has_entry_level_signs(vacancy):
    """Проверяет наличие признаков начального уровня."""

    title = normalize_text(vacancy.get("title", ""))

    tags = vacancy.get("tags", [])
    job_types = vacancy.get("job_types", [])

    # Собираем дополнительную информацию о вакансии
    additional_info = " ".join(
        str(item) for item in tags + job_types
    ).lower()

    description = normalize_text(vacancy.get("description", ""))

    combined_text = " ".join([
        title,
        additional_info,
        description
    ])

    return any(
        keyword in combined_text
        for keyword in ENTRY_KEYWORDS
    )


def is_relevant(vacancy):
    """Общая проверка вакансии."""

    title = vacancy.get("title", "")

    # 1. Проверяем направление
    if not is_relevant_role(title):
        return False

    # 2. Исключаем senior и руководящие позиции
    if not is_not_senior(title):
        return False

    # 3. Проверяем начальный уровень
    if not has_entry_level_signs(vacancy):
        return False

    return True


# -------------------- ЗАПРОСЫ К API --------------------

def get_vacancies_page(url, session):
    """Получает одну страницу вакансий."""

    try:
        response = session.get(
            url,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("API вернул данные неожиданного формата.")

        vacancies = data.get("data")

        if not isinstance(vacancies, list):
            raise ValueError("В ответе API отсутствует список вакансий.")

        return data

    except requests.exceptions.Timeout:
        print("Ошибка: превышено время ожидания ответа API.")

    except requests.exceptions.ConnectionError:
        print("Ошибка: не удалось подключиться к серверу.")

    except requests.exceptions.HTTPError as error:
        print(f"Ошибка HTTP: {error}")

    except requests.exceptions.RequestException as error:
        print(f"Ошибка запроса: {error}")

    except (ValueError, json.JSONDecodeError) as error:
        print(f"Ошибка обработки ответа API: {error}")

    return None


# -------------------- НОРМАЛИЗАЦИЯ ДАННЫХ --------------------

def normalize_vacancy(vacancy):
    """Приводит вакансию к единому формату JSON."""

    description = clean_html(vacancy.get("description", ""))

    return {
        "id": str(vacancy.get("slug", "")),
        "name": clean_html(vacancy.get("title", "")),
        "employer": clean_html(vacancy.get("company_name", "")),
        "description": description,
        "url": vacancy.get("url", ""),
        "location": clean_html(vacancy.get("location", "")),
        "remote": vacancy.get("remote", False),
        "tags": vacancy.get("tags", []),
        "job_types": vacancy.get("job_types", []),
        "created_at": vacancy.get("created_at", "")
    }


# -------------------- СБОР ВАКАНСИЙ --------------------

def collect_vacancies():

    session = requests.Session()

    session.headers.update({
        "User-Agent": "StudentVacanciesResearch/1.0",
        "Accept": "application/json"
    })

    current_url = API_URL

    collected = []
    seen_ids = set()

    print("Начинаем сбор вакансий...")
    print(f"Цель: до {MAX_VACANCIES} вакансий\n")

    for page in range(1, MAX_PAGES + 1):

        if len(collected) >= MAX_VACANCIES:
            break

        print(f"Загрузка страницы {page}...")

        response_data = get_vacancies_page(
            current_url,
            session
        )

        if response_data is None:
            print("Сбор остановлен из-за ошибки API.")
            break

        vacancies = response_data.get("data", [])

        print(f"Получено вакансий на странице: {len(vacancies)}")

        if not vacancies:
            print("На странице больше нет вакансий.")
            break

        added_on_page = 0

        for vacancy in vacancies:

            if not isinstance(vacancy, dict):
                continue

            if not is_relevant(vacancy):
                continue

            normalized = normalize_vacancy(vacancy)

            vacancy_id = (
                normalized["id"]
                or normalized["url"]
            )

            # Проверка на дубликаты
            if not vacancy_id or vacancy_id in seen_ids:
                continue

            seen_ids.add(vacancy_id)
            collected.append(normalized)
            added_on_page += 1

            print(
                f"  + {normalized['name']} "
                f"| {normalized['employer']}"
            )

            if len(collected) >= MAX_VACANCIES:
                break

        print(
            f"Подходящих вакансий на странице: {added_on_page}"
        )

        # Получаем ссылку на следующую страницу
        next_url = response_data.get("links", {}).get("next")

        if not next_url:
            print("Следующих страниц нет.")
            break

        current_url = next_url

        time.sleep(0.5)

    session.close()

    return collected


# -------------------- СОХРАНЕНИЕ РЕЗУЛЬТАТОВ --------------------

def save_vacancies(vacancies):

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            vacancies,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nФайл сохранён: {OUTPUT_FILE}")


# -------------------- ЗАПУСК ПРОГРАММЫ --------------------

def main():

    vacancies = collect_vacancies()

    print("\n" + "=" * 45)
    print("РЕЗУЛЬТАТЫ СБОРА")
    print("=" * 45)

    print(f"Собрано подходящих вакансий: {len(vacancies)}")

    if vacancies:
        save_vacancies(vacancies)
        print("Сбор завершён.")
    else:
        print("Подходящие вакансии не найдены.")
        print("Файл с пустой выборкой не сохранён.")


if __name__ == "__main__":
    main()
