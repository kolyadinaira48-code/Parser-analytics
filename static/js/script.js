// ===== ДАННЫЕ О НАВЫКАХ (синхронизировано с Python-скриптом) =====
const SKILLS_DATA = {
    "Python / R": {
        keywords: ["python", "pandas", "numpy", "скрипт"],
        disciplines: ["Программирование", "ООП", "Основы структурного программирования"]
    },
    "SQL / Базы данных": {
        keywords: ["sql", "postgresql", "mysql", "database"],
        disciplines: ["Программирование баз данных", "Хранилища данных", "Введение в анализ данных"]
    },
    "Excel / Таблицы": {
        keywords: ["excel", "vba", "pivot", "сводная таблица"],
        disciplines: ["Компьютерный инструментарий бизнес-аналитика"]
    },
    "Power BI / Tableau": {
        keywords: ["power bi", "tableau", "dashboard", "визуализация"],
        disciplines: ["Визуализация данных", "Компьютерный инструментарий бизнес-аналитика"]
    },
    "Статистика / Теория вероятностей": {
        keywords: ["statistic", "probability", "hypothesis", "теория вероятностей"],
        disciplines: ["Теория вероятностей", "Эконометрика", "Математический анализ"]
    },
    "Анализ данных": {
        keywords: ["data analysis", "анализ данных", "data science"],
        disciplines: ["Введение в анализ данных", "Методика научных исследований"]
    },
    "Бизнес-процессы / BPM": {
        keywords: ["business process", "bpmn", "sap", "erp", "бизнес-процесс"],
        disciplines: ["Анализ и моделирование бизнес-процессов", "Управление бизнес-процессами"]
    },
    "Управление требованиями / Agile": {
        keywords: ["requirements", "jira", "agile", "scrum", "требования"],
        disciplines: ["Управление требованиями", "Управление разработкой информационных систем"]
    },
    "Финансовое моделирование": {
        keywords: ["financial model", "valuation", "finance", "финансов"],
        disciplines: ["Финансовое моделирование инвестиционных проектов", "Финансовый инжиниринг"]
    },
    "AI / ML": {
        keywords: ["ai", "machine learning", "автоматиз", "искусственный интеллект"],
        disciplines: ["Функциональное программирование и интеллектуальные системы"]
    }
};

// ТОП-5 навыков с рынка (из skills.json)
const TOP_MARKET_SKILLS = [
    "Python / R",
    "SQL / Базы данных",
    "Анализ данных",
    "Excel / Таблицы",
    "Power BI / Tableau"
];

// ===== ГЕНЕРАЦИЯ ЧЕКБОКСОВ НАВЫКОВ =====
document.addEventListener('DOMContentLoaded', function() {
    const skillsGrid = document.getElementById('skillsGrid');
    if (skillsGrid) {
        Object.keys(SKILLS_DATA).forEach(skill => {
            const card = document.createElement('div');
            card.className = 'skill-card';
            card.innerHTML = `
                <input type="checkbox" id="skill_${skill.replace(/\s+/g, '_')}" value="${skill}">
                <div style="flex: 1;">
                    <div class="skill-name">${skill}</div>
                    <div class="skill-level">
                        <select id="level_${skill.replace(/\s+/g, '_')}">
                            <option value="beginner">🌱 Начинающий</option>
                            <option value="intermediate">🌿 Средний</option>
                            <option value="advanced">🌳 Продвинутый</option>
                        </select>
                    </div>
                </div>
            `;
            
            // Обработка клика по карточке
            card.addEventListener('click', (e) => {
                if (e.target.tagName !== 'SELECT' && e.target.tagName !== 'OPTION') {
                    const checkbox = card.querySelector('input[type="checkbox"]');
                    checkbox.checked = !checkbox.checked;
                    card.classList.toggle('checked', checkbox.checked);
                }
            });
            
            skillsGrid.appendChild(card);
        });
    }

    // ===== ОБРАБОТКА ОТПРАВКИ ФОРМЫ =====
    const form = document.getElementById('studentForm');
    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Собираем данные формы
            const formData = {
                name: document.getElementById('name').value,
                course: document.getElementById('course').value,
                specialty: document.getElementById('specialty').value,
                format: document.querySelector('input[name="format"]:checked')?.value,
                experience: document.getElementById('experience').value,
                location: document.getElementById('location').value,
                cases: document.getElementById('cases').value,
                skills: {}
            };

            // Собираем выбранные навыки
            document.querySelectorAll('.skill-card input[type="checkbox"]:checked').forEach(cb => {
                const skillName = cb.value;
                const levelSelect = document.getElementById(`level_${skillName.replace(/\s+/g, '_')}`);
                formData.skills[skillName] = levelSelect.value;
            });

            // Анализируем профиль
            analyzeProfile(formData);
        });
    }
});

// ===== АНАЛИЗ ПРОФИЛЯ =====
function analyzeProfile(data) {
    const selectedSkills = Object.keys(data.skills);
    
    // Считаем совпадения с топом рынка
    const matched = selectedSkills.filter(s => TOP_MARKET_SKILLS.includes(s));
    const missing = TOP_MARKET_SKILLS.filter(s => !selectedSkills.includes(s));
    
    // Процент совпадения
    const matchPercent = Math.round((matched.length / TOP_MARKET_SKILLS.length) * 100);
    
    // Собираем все рекомендуемые дисциплины
    const allDisciplines = new Set();
    selectedSkills.forEach(skill => {
        if (SKILLS_DATA[skill]) {
            SKILLS_DATA[skill].disciplines.forEach(d => allDisciplines.add(d));
        }
    });
    missing.forEach(skill => {
        if (SKILLS_DATA[skill]) {
            SKILLS_DATA[skill].disciplines.forEach(d => allDisciplines.add(d));
        }
    });

    // Отображаем результат
    displayResult(data, matched, missing, matchPercent, Array.from(allDisciplines));
}

// ===== ОТОБРАЖЕНИЕ РЕЗУЛЬТАТА =====
function displayResult(data, matched, missing, percent, disciplines) {
    const resultSection = document.getElementById('resultSection');
    if (resultSection) {
        resultSection.classList.add('visible');
        
        // Прокручиваем к результату
        resultSection.scrollIntoView({ behavior: 'smooth' });

        // Круговой прогресс
        const circle = document.getElementById('progressCircle');
        const circumference = 2 * Math.PI * 50; // 314
        const offset = circumference - (percent / 100) * circumference;
        setTimeout(() => {
            circle.style.strokeDashoffset = offset;
        }, 100);
        document.getElementById('progressText').textContent = `${percent}%`;

        // Совпавшие навыки
        const matchedDiv = document.getElementById('matchedSkills');
        if (matchedDiv) {
            if (matched.length > 0) {
                matchedDiv.innerHTML = matched.map(s => 
                    `<span class="skill-tag matched">✅ ${s} (${getLevelText(data.skills[s])})</span>`
                ).join('');
            } else {
                matchedDiv.innerHTML = '<p style="color: #999;">Пока нет совпадений с топом рынка</p>';
            }
        }

        // Чего не хватает
        const missingDiv = document.getElementById('missingSkills');
        if (missingDiv) {
            if (missing.length > 0) {
                missingDiv.innerHTML = missing.map(s => 
                    `<span class="skill-tag missing">❌ ${s}</span>`
                ).join('');
            } else {
                missingDiv.innerHTML = '<p style="color: #2e7d32; font-weight: 600;">🎉 Ты соответствуешь всем ключевым требованиям!</p>';
            }
        }

        // Дисциплины
        const disciplinesList = document.getElementById('disciplinesList');
        if (disciplinesList) {
            disciplinesList.innerHTML = disciplines.map(d => 
                `<li>📖 ${d}</li>`
            ).join('');
        }

        // Анализ кейсов
        const casesText = data.cases.toLowerCase();
        let casesAnalysis = '';
        
        if (casesText.length < 20) {
            casesAnalysis = '💭 Ты не описал(а) свой опыт. Попробуй добавить информацию о курсовых работах, хакатонах или стажировках — это поможет точнее оценить твой профиль.';
        } else {
            const caseSkills = [];
            Object.entries(SKILLS_DATA).forEach(([skill, info]) => {
                info.keywords.forEach(kw => {
                    if (casesText.includes(kw.toLowerCase()) && !caseSkills.includes(skill)) {
                        caseSkills.push(skill);
                    }
                });
            });
            
            if (caseSkills.length > 0) {
                casesAnalysis = `🔍 В твоём опыте я нашёл(а) упоминания навыков: <b>${caseSkills.join(', ')}</b>. `;
                casesAnalysis += 'Это отличный сигнал для работодателей! Не забудь добавить эти навыки в резюме.';
            } else {
                casesAnalysis = '💡 В твоём описании опыта я не нашёл(а) явных упоминаний технических навыков. Попробуй использовать конкретные термины (например, "Python", "SQL", "анализ данных") — это поможет алгоритму точнее оценить твой профиль.';
            }
        }
        
        const casesAnalysisDiv = document.getElementById('casesAnalysis');
        if (casesAnalysisDiv) {
            casesAnalysisDiv.innerHTML = casesAnalysis;
        }
    }
}

function getLevelText(level) {
    const levels = {
        'beginner': 'начинающий',
        'intermediate': 'средний',
        'advanced': 'продвинутый'
    };
    return levels[level] || level;
}