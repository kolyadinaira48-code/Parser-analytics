
import json
import re
import html
import time
from pathlib import Path

import requests


# -------------------- НАСТРОЙКИ --------------------

API_URL = "https://www.arbeitnow.com/api/job-board-api"

MAX_VACANCIES = 30
MAX_PAGES = 50
REQUEST_TIMEOUT = 30

# Количество повторных попыток при ошибке
MAX_RETRIES = 5

# Пауза между обычными запросами
REQUEST_DELAY = 3

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / "vacancies.json"


# -------------------- КЛЮЧЕВЫЕ СЛОВА --------------------

ROLE_PATTERNS = [
    r"\bdata analyst\b",
    r"\bbusiness analyst\b",
    r"\bbi analyst\b",
    r"\bbusiness intelligence analyst\b",
    r"\bdata analytics analyst\b",
    r"\banalytics analyst\b",
    r"\bdata analyst intern\b",
    r"\bbusiness analyst intern\b",
    r"\bjunior analyst\b",
    r"\bgraduate analyst\b",
    r"\breporting analyst\b",
    r"\boperations analyst\b",
    r"\bmarket research analyst\b",
    r"\bmarketing analyst\b",
    r"\bproduct analyst\b",
    r"\bfinancial analyst\b",
    r"\bbusiness systems analyst\b",
    r"\bprocess analyst\b",
    r"\bcommercial analyst\b",
    r"\bdata and business analyst\b",
    r"\bdata & business analyst\b",
    r"\bvaluation[s]? (?:&|and) data analyst\b",
    r"\bdata analytics intern\b",
    r"\banalytics intern\b",
    r"\bdata specialist\b",
    r"\breporting specialist\b",
]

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
    "no experience",
    "without experience",
    "little experience",
    "early career",
    "early-career",
    "0-1 years",
    "0-2 years",
    "0-3 years",
    "1-2 years",
    "1-3 years",
]

EXCLUDE_KEYWORDS = [
    "senior",
    "lead",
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

    text = re.sub(
        r"<(script|style).*?>.*?</\1>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_text(text):
    """Приводит текст к нижнему регистру."""

    return clean_html(text).lower()


# -------------------- ФИЛЬТРАЦИЯ --------------------

def is_relevant_role(title):
    """Проверяет направление вакансии по названию."""

    title = normalize_text(title)

    return any(
        re.search(pattern, title)
        for pattern in ROLE_PATTERNS
    )


def is_not_senior(title):
    """Исключает руководящие и высокоуровневые позиции."""

    title = normalize_text(title)

    return not any(
        re.search(
            r"\b" + re.escape(keyword) + r"\b",
            title
        )
        for keyword in EXCLUDE_KEYWORDS
    )


def has_high_experience_requirement(description):
    """
    Проверяет, требуется ли явно более двух лет опыта.
    Если опыт не указан, вакансия не исключается.
    """

    description = normalize_text(description)

    patterns = [
        r"(?:at least|minimum of?|min\.?)\s*(\d+)\s*\+?\s*years?",
        r"\b(\d+)\s*\+\s*years?\b",
        r"\b(\d+)\s*[-–]\s*(\d+)\s*years?\b",
        r"\b(\d+)\s+years?\s+(?:of\s+)?(?:professional\s+)?experience\b",
    ]

    for pattern in patterns:
        matches = re.findall(pattern, description)

        for match in matches:

            if isinstance(match, tuple):
                minimum = int(match[0])
            else:
                minimum = int(match)

            if minimum > 2:
                return True

    return False


def has_entry_level_signs(vacancy):
    """Проверяет наличие признаков начального уровня."""

    title = normalize_text(vacancy.get("title", ""))
    description = normalize_text(vacancy.get("description", ""))

    tags = vacancy.get("tags") or []
    job_types = vacancy.get("job_types") or []

    if not isinstance(tags, list):
        tags = [tags]

    if not isinstance(job_types, list):
        job_types = [job_types]

    additional_info = " ".join(
        str(item).lower()
        for item in tags + job_types
    )

    combined_text = " ".join([
        title,
        description,
        additional_info
    ])

    return any(
        keyword in combined_text
        for keyword in ENTRY_KEYWORDS
    )


def is_relevant(vacancy):
    """Основная проверка вакансии."""

    title = vacancy.get("title", "")
    description = vacancy.get("description", "")

    if not is_relevant_role(title):
        return False

    if not is_not_senior(title):
        return False

    if has_high_experience_requirement(description):
        return False

    return True


# -------------------- ЗАПРОСЫ К API --------------------

def get_vacancies_page(url, session):
    """Получает страницу с повторными попытками при ошибках."""

    for attempt in range(MAX_RETRIES):

        try:
            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT
            )

            # Ограничение количества запросов
            if response.status_code == 429:

                retry_after = response.headers.get("Retry-After")

                if retry_after:
                    try:
                        wait_time = max(1, int(retry_after))
                    except ValueError:
                        wait_time = 60
                else:
                    wait_time = min(60, 10 * (2 ** attempt))

                print(
                    f"Получена ошибка 429. "
                    f"Ожидание {wait_time} секунд..."
                )

                time.sleep(wait_time)
                continue

            # Временные ошибки сервера
            if response.status_code in (500, 502, 503, 504):

                wait_time = min(60, 5 * (2 ** attempt))

                print(
                    f"Ошибка сервера {response.status_code}. "
                    f"Повтор через {wait_time} секунд..."
                )

                time.sleep(wait_time)
                continue

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("API вернул неожиданный формат данных.")

            if not isinstance(data.get("data"), list):
                raise ValueError("В ответе API отсутствует список вакансий.")

            return data

        except requests.exceptions.Timeout:
            print("Превышено время ожидания ответа API.")

        except requests.exceptions.ConnectionError:
            print("Не удалось подключиться к серверу.")

        except requests.exceptions.HTTPError as error:
            print(f"Ошибка HTTP: {error}")
            return None

        except requests.exceptions.RequestException as error:
            print(f"Ошибка запроса: {error}")

        except (ValueError, json.JSONDecodeError) as error:
            print(f"Ошибка обработки ответа API: {error}")
            return None

        if attempt < MAX_RETRIES - 1:
            wait_time = min(60, 5 * (2 ** attempt))

            print(
                f"Повторная попытка через {wait_time} секунд..."
            )

            time.sleep(wait_time)

    print("Не удалось получить страницу после всех попыток.")
    return None


# -------------------- НОРМАЛИЗАЦИЯ ДАННЫХ --------------------

def normalize_vacancy(vacancy):
    """Приводит вакансию к единому формату JSON."""

    return {
        "id": str(vacancy.get("slug", "")),
        "name": clean_html(vacancy.get("title", "")),
        "employer": clean_html(vacancy.get("company_name", "")),
        "description": clean_html(vacancy.get("description", "")),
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

    total_checked = 0
    total_rejected = 0

    print("Начинаем сбор вакансий...")
    print(f"Цель: до {MAX_VACANCIES} вакансий")
    print(f"Максимум страниц: {MAX_PAGES}\n")

    try:

        for page in range(1, MAX_PAGES + 1):

            if len(collected) >= MAX_VACANCIES:
                break

            print(f"\nЗагрузка страницы {page}...")

            response_data = get_vacancies_page(
                current_url,
                session
            )

            if response_data is None:
                print("Сбор остановлен из-за ошибки API.")
                break

            vacancies = response_data["data"]

            print(
                f"Получено вакансий на странице: {len(vacancies)}"
            )

            if not vacancies:
                print("На странице больше нет вакансий.")
                break

            total_checked += len(vacancies)

            added_on_page = 0

            for vacancy in vacancies:

                if not isinstance(vacancy, dict):
                    continue

                if not is_relevant(vacancy):
                    total_rejected += 1
                    continue

                normalized = normalize_vacancy(vacancy)

                vacancy_id = (
                    normalized["id"]
                    or normalized["url"]
                )

                if not vacancy_id or vacancy_id in seen_ids:
                    continue

                seen_ids.add(vacancy_id)
                collected.append(normalized)
                added_on_page += 1

                level = (
                    "начальный уровень указан"
                    if has_entry_level_signs(vacancy)
                    else "уровень не указан"
                )

                print(
                    f"  + {normalized['name']} "
                    f"| {normalized['employer']} "
                    f"| {level}"
                )

                if len(collected) >= MAX_VACANCIES:
                    break

            print(
                f"Подходящих вакансий на странице: {added_on_page}"
            )

            if len(collected) >= MAX_VACANCIES:
                print("\nДостигнуто необходимое количество вакансий.")
                break

            next_url = response_data.get(
                "links", {}
            ).get("next")

            if not next_url:
                print("Следующих страниц нет.")
                break

            current_url = next_url

            time.sleep(REQUEST_DELAY)

    finally:
        session.close()

    print("\nСтатистика:")
    print(f"Всего просмотрено записей: {total_checked}")
    print(f"Отсеяно фильтрами: {total_rejected}")
    print(f"Собрано уникальных вакансий: {len(collected)}")

    return collected


# -------------------- СОХРАНЕНИЕ --------------------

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


# -------------------- ЗАПУСК --------------------

def main():

    vacancies = collect_vacancies()

    print("\n" + "=" * 45)
    print("РЕЗУЛЬТАТЫ СБОРА")
    print("=" * 45)

    print(
        f"Собрано подходящих вакансий: {len(vacancies)}"
    )

    if vacancies:
        save_vacancies(vacancies)
        print("Сбор завершён.")

    else:
        print("Подходящие вакансии не найдены.")
        print("Файл с пустой выборкой не сохранён.")


if __name__ == "__main__":
    main()
