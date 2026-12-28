# ContentCreator Studio 1.3 · Курс із джерела

[Дослідницький практикум для MyResearchLab](../docs/research-labs.md) · [Відкрити шість вправ](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=uk&course=research) · [Research labs](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=en&course=research)

## Studio 1.3 · Як створити курс

1. Відкрийте [генератор](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=uk&course=source). Натисніть **Приклад із правилом** або вставте власний матеріал. Зазначте, яке рішення чи дію має продемонструвати слухач. Виберіть аудиторію, тривалість і поріг.
2. Залиште **Автоматично із 67 форматів**. Для проби введіть ціль «Упорядкувати дії» для інструкції та «Знайти помилку» для тієї ж інструкції. Перегляньте відмінності. За потреби задайте конкретний формат. Для нової теми замініть джерело.
3. Натисніть **Сформувати курс**. Розгорніть добір форматів і картки вправ. Звірте рядки джерела, згенеровані умови й відповіді. Темні мітки позначають елементи з балами. Збережіть план JSON для пояснення початкового вибору.
4. Натисніть **Відкрити в редакторі**. Уточніть вправи й порядок. Перегляньте маршрут, потім збережіть проєкт JSON. Це редагована версія курсу. План початкового добору після ручних змін не оновлюється.
5. Натисніть **SCORM 1.2 →**. Перевірка читає поточну версію. За критичних зауважень виправте курс і повторіть спробу. Перегляньте ключі, підтвердьте зміст і завантажте ZIP. Звіт доступний у JSON. Перевірку можна запустити окремо кнопкою **Ред-тім**.

### Як добираються вправи

Кожна позиція каталогу має вимоги до вхідних даних. Вони перевіряються перед ранжуванням. Далі враховуються назва та мовні ознаки дії, спеціальні поля, заголовок, рівень аудиторії й час. Великі ваги мають явні назви та ознаки цілі. Опорний формат доповнюється сумісним маршрутом із вправами на матеріалі джерела. Тому всі 67 форматів доступні для добору, а перелік для конкретного джерела коротший. Інтерфейс показує сумісність, основну причину та опорні рядки, експортований план містить ваги. Це евристичні правила. Вони потребують змістової перевірки за неоднозначних цілей.

Для процедур Studio створює пошкоджені журнали, для понять — картки з помилковими підписами, для чисел — нові синтетичні порогові задачі. Для матеріалу з tools/list, tools/call і декоратором MCP є окремий сценарій діагностики. Для довільної прози доступне тренування з перевірки тверджень. Якщо потрібне конкретне фахове рішення, задайте правило або дві ситуації вручну. Нові числові приклади синтетичні. Автор підтверджує їхню предметну доцільність. Базова генерація працює локально, без моделі.

### Приклади структурованого вводу

Кожний запис починається з нового рядка. У двомовному інтерфейсі розпізнаються англомовні й українські назви полів. Поля відокремлює вертикальна риска. Випробовуйте приклади окремо.

```text
# Робочі місця · синтетичні дані
Правило | Учасники | 12 | Одна зміна | Дві зміни | Скасувати
```

Перший варіант правильний для значення до порога включно, другий — понад поріг, третій відволікає. У тестових ситуаціях використовуються поріг і поріг плюс одиниця. Для дробових шкал перевірте змістовність такого кроку.

```text
# Три виклики · синтетичні групи
Lab | compare_sets | Result | list_sets | X | 17 | Y | 9 | points
```

У T5 вкажіть назву функції, схему, каталог наявних інструментів через кому, назву і середнє першої групи, назву і відмінне середнє другої, одиницю. Симуляція перевіряє обгортку для порівняння двох груп. Довільний Python не виконується.

| Потрібний матеріал | Приклад одного рядка | Умова |
|---|---|---|
| Подія | `Event \| 2026 \| Запуск` | Від двох подій у правильному порядку |
| Фрагмент коду | `Code \| x = 5` | Від трьох різних фрагментів у правильному порядку |
| Панель | `Setting \| Режим \| Читання \| Запис` | Від двох параметрів, спочатку ключ |
| Витрати і бал | `Option \| A \| 3 \| 70` | Від двох варіантів і один Limit |
| Ресурс | `Limit \| 10 \| 60 \| кредити` | Межа витрат, мінімальний бал, одиниця. Для D3 і F4 перевірте можливість двох ходів |
| Черга | `Queue \| 10 \| 4 \| 6` | Початкова черга, надходження, потужність |
| Випадкові події | `Chance \| 35 \| 100` | Відсоток і кількість спроб |
| Аудіо чи відео | `Cue \| 0 \| Перша репліка` | Власний медіафайл та від трьох різних реплік із часом у секундах за зростанням від нуля. Для P4 пауза на другій позначці |
| Точка | `Point \| 25 \| 40 \| A \| Деталь` | Зображення і три точки, координати у відсотках |
| Шар | `Layer \| 25 \| 40 \| A \| Деталь \| Захід` | Зображення і три позначки з назвами шарів |
| Панорама | `View \| 90 \| A \| Деталь` | Власна панорама і три напрями у градусах від 0 до 359 |

Для згенерованого елемента Studio перевіряє блоки за шаблоном відповідного скілу. Збереження проєкту і виведення HTML доступні для подальшої роботи з чернеткою. Перед експортом ZIP потрібно пройти перевірку окремого елемента або курсу. Збережені у каталозі старі демонстраційні матеріали мають окремий програвач.

### Оцінювання і контроль якості

- У режимі двох D1 оцінюються тільки ці рішення. Потрібні дві правильні відповіді та поріг понад 50 %. На відновлення відведено інші тренувальні блоки. Ручне редагування порога або режимів спричиняє повторну перевірку.
- Для виконання роботи з перевіркою викладачем усі вправи практичні. У LMS надходить завершення без бала. Зберіть і перевірте продукт окремо. Текст рефлексії не оцінюється програмно.
- Проєкти cc.course/1 приймають необов’язкове поле assessment зі значенням decisions або external. У режимі за елементами діють вихідні правила та загальний поріг. Проєкти 1.2 без цього поля підтримуються.
- Аналіз перевіряє поріг і компенсацію, повторення та підказки, відповідність дії типу доказу за двомовними ознаками, окремі числові співвідношення й конфлікти ключів. Автоматична перевірка не встановлює предметну істинність усіх тверджень. Кожен новий експорт потребує перевірки автором. Файл звіту містить ключі, залишайте його у викладача.

## Studio 1.3 · English

Choose [From source](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=en&course=source), try **Rule example** or paste a source, specify the learner action and choose **Generate course**. Studio filters 67 skill templates by available evidence, ranks them using outcome cues, audience and time, then builds a course with source references. For specialised simulations and media, use the English row names above. Files stay in the browser unless you explicitly enable the optional local model.

A Rule row has the measurement label, inclusive cap, action at or below the cap, action above it and a distractor. For two scored decisions set the threshold above 50%. For real performance choose instructor review. The LMS receives completion only in this mode. **Open in editor** lets you revise the draft. Save your project, then click **SCORM 1.2 →** to run a fresh pedagogical review. Resolve blocking findings and verify the content before downloading. Keep the review JSON private because it contains keys. The rule-based review cannot certify subject accuracy or learner competence.


## T5 · Interactive Code Lab

[Редактор T5](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=uk&format=T5) · [Редагувати Day 3](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=en&course=day3) · [Learner HTML](examples/Day3-MCP-EN.html) · [SCORM 1.2](examples/Day3-MCP-EN-SCORM12.zip) · [Course JSON](examples/Day3-MCP-EN.json)

T5 додає редактор фрагмента Python та симуляцію реєстрації MCP. Задайте назву функції та тип результату, початковий код із пропусками, початковий каталог, два різні синтетичні середні та одиницю. Оновіть каркас відповідно до змінених імен. На відміну від вправи T4 на порядок фрагментів, тут слухач пише власні рядки й перевіряє поведінку обгортки. Для використання у власному курсі оберіть T5 у бібліотеці Studio. Для автоматичного добору T5 додайте рядок Lab.

The English course takes an estimated 16 minutes within a live workshop. Walk through P2, W2 and T4 before the T5 lab, W4 diagnosis and Q2 assessment. **Preview T5 lab** in the standalone HTML opens independent practice. Close the dialog to return to your previous place. In the LMS follow the sequence. Only the final four questions contribute to the score, 25 points each. The course requires 100 to pass. The LMS controls retakes.

Use inline hints to fix the first incomplete line. Register the tool, then run A/B, B/A and A/A. Check for +14.2, −14.2 and a rejection. Try reversing the forwarded arguments and run the first test again. The catalogue can change even when the result is wrong. Editing clears the simulated registration and evidence. After completing a lab, notes can be downloaded from the summary during that session. Only progress and scoring state are sent to the LMS. Leave and return during an unfinished lab to restart that lab with the starter text.

The simulator recognises the workshop's eight-line wrapper shape. It checks an import, decorator, typed signature, one-line docstring, try/except and forwarding to an existing two-argument function. Use four spaces per indentation level. It does not interpret unrestricted Python or judge docstring meaning. It uses two supplied numeric fixtures and a local model of a signed difference. No MCP server, external libraries, model, credentials or network calls are required. Demonstrate actual execution separately in [Day 3](https://github.com/DrRomanMykolaichuk/Marry-Cristmas-Project/blob/main/day3/README.md). The synthetic record counter in Q2 is a separate transfer task.

Build from the Studio directory with `python build.py`. With the test dependencies installed run `python tests/day3.py`. The optional `--write` flag regenerates the learner HTML and ZIP from the course JSON. Use `python build.py --pages` to refresh the root Studio. The sample stays local when edited. Before deployment, check the score, suspension and re-entry in the target LMS.

[Українська](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=uk&course=source) · [English](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=en&course=source) · [Зразок для слухача](https://drromanmykolaichuk.github.io/ContentCreator/studio/examples/MCP-uk.html) · [SCORM 1.2](examples/MCP-uk-SCORM12.zip)

## Один матеріал → цілий курс

1. Виберіть **З джерела**. Вставте лекцію або відкрийте TXT, MD у кодуванні UTF-8 чи DOCX. Для першої спроби відкрийте **Приклад MCP**. Вебверсія за посиланням вище вже містить цей текст.
2. Укажіть аудиторію, тривалість від 5 до 90 хвилин і поріг заліку. Назву та результат можна доручити генератору. У режимі автоматичного добору редактор враховує явні ознаки результату навчання та доступні дані. Щоб змінити акцент, задайте основну дію слухача.
3. Натисніть **Сформувати курс**. Розгорніть елементи плану. Перевірте тексти, дистрактори, ключі та відповідні рядки джерела. Номери рядків відраховуються від першого рядка в полі вводу включно з порожніми. **План JSON** зберігає початковий маршрут і походження матеріалу. Його можна зіставляти з оригіналом. Для редагування курсу зберігайте окремий JSON проєкту.
4. Натисніть **Відкрити в редакторі**. Змініть порядок, тривалість чи склад завдань. Пройдіть матеріал у перегляді. Після правок план залишається знімком первинної генерації. Збережіть проєкт і завантажте HTML або один ZIP SCORM 1.2.
5. Імпортуйте ZIP як окрему активність у тестовому курсі LMS. Перевірте успішну та неуспішну спроби, вихід і повернення.

### Як формується послідовність

| Вхідні дані | Дидактична дія | Можливі формати |
|---|---|---|
| Не менше трьох повних речень з різними змістовними словами | Відібрати твердження, побудувати пояснення, відновити пропуски | M1, K1, W3, R1 |
| Від трьох пар «термін — визначення» окремими рядками | Розрізнити поняття, зіставити їх та назвати за ознакою | B2, F1, K1, R1, R4 |
| Від 3 до 40 різних нумерованих дій | Простежити послідовність і відтворити процедуру | B2 за наявності термінів, V2, T1, K1, W1 |
| Дві колонки з роздільником «|», заголовок і 3–35 невід’ємних чисел | Порівняти варіанти, прочитати діаграму й обчислити різницю | A2, A3, K1, R2 |
| Додатковий рядок ситуації чи ввімкнена локальна модель | Прийняти рішення і пояснити його | D1 |

Курс складається програмно з використанням правил web/catalog.js, web/source.js, web/planner.js, web/compose.js і web/situations.js. Для кожного елемента застосовується мовний JSON відповідного скілу, типи та порядок полів звіряються з шаблоном. Перевірка заліку реалізована у web/audit.js.

Генератор обирає один основний маршрут. Якщо матеріал змішаний, явний вибір автора має пріоритет. За відсутності такого вибору спочатку враховуються ключові слова результату навчання, потім доступність послідовності, таблиці, визначень, нарешті звичайного тексту. Тривалість впливає на кількість вправ і розподіляється цілими хвилинами. Це оцінка автора для планування, фактична тривалість потребує апробації.

**Підготовка джерела.** Додайте заголовок після #. Для списку запишіть кожний номер і дію на новому рядку. Для таблиці використайте один показник, сталі одиниці та щонайменше два різні значення. За потреби додайте рядок «Ситуація | запитання | правильна відповідь | хибна відповідь | друга хибна відповідь | пояснення». Перевірте статус цього рішення в плані. Дані для числового порівняння обробляються з точністю до чотирьох знаків після крапки. Зверніть увагу на неоднозначні відповіді, альтернативні порядки дій та повноту опрацювання тексту.

Ліміт на джерело становить 120 000 знаків. Для великих текстів відбираються до 12 опорних фрагментів. Код у блоках Markdown пропускається. Максимальний розмір файла 16 МіБ. Для DOCX читаються звичайні абзаци й прості таблиці основного документа, до 6 МБ XML. Перевірте нумерацію Word, формули, зображення й текст у складних макетах. Для PDF скопіюйте текст у поле. Редактор не відновлює відсутні відомості з мережі. Перевірки відтворення тексту самі по собі не доводять перенесення знань. Додайте нову ситуацію, перш ніж робити такий висновок.

### Додаткова генерація через Ollama

Працює за бажанням автора. Введіть назву локально встановленої моделі. У режимі Ollama запит іде до 127.0.0.1:11434/api/chat на комп’ютері автора. Запит містить тему, аудиторію, мету, інструкцію D1 та окремі фрагменти. Використовуйте локальну модель, придатну для даних проєкту. Готовий курс містить витяги з матеріалу. Не публікуйте приватні дані.

У комплекті відкрийте **open_local.py** у VS Code й виберіть **Run Python File**. Потрібні Python 3.10+, запущена Ollama з локальною моделлю та вільний порт 8754. Відкриється локальна Studio. У разі обмежень браузера на GitHub Pages використовуйте цей самий спосіб. Для закриття сервера зупиніть запущену програму. Доступ обмежено адресою 127.0.0.1 і файлом редактора.

Модель доповнює курс одним практичним D1. Вона пише коротку ситуацію і матеріал для рефлексії. Структура вправи, варіанти, ключ та опорна відповідь виводяться із джерела. За потреби редактор бере завершене речення та додає запитання до нього. Відсутність валідної відповіді дає явну помилку. Автор перевіряє смисл кейсу й відповідність джерелу до експорту. [Документація Ollama](https://docs.ollama.com/capabilities/structured-outputs)

### Наскрізний приклад

Приклад про MCP створено для цієї демонстрації на основі [інструкції зі створення сервера](https://modelcontextprotocol.io/docs/develop/build-server) і [специфікації інструментів MCP](https://modelcontextprotocol.io/specification/2025-06-18/server/tools). Його мета — пояснити реєстрацію функції, виявлення інструмента та перевірку виклику. Відтворюється конкретна навчальна послідовність. Інші коректні технічні процеси можуть мати інший порядок. Код Python у курсі не виконується.

| Мова | Джерело | Початковий план | Проєкт | Перегляд | Для LMS |
|---|---|---|---|---|---|
| Українська | [MD](examples/MCP-uk-source.md) | [План](examples/MCP-uk-plan.json) | [JSON](examples/MCP-uk.json) | [HTML](https://drromanmykolaichuk.github.io/ContentCreator/studio/examples/MCP-uk.html) | [ZIP](examples/MCP-uk-SCORM12.zip) |
| English | [MD](examples/MCP-en-source.md) | [Plan](examples/MCP-en-plan.json) | [JSON](examples/MCP-en.json) | [HTML](https://drromanmykolaichuk.github.io/ContentCreator/studio/examples/MCP-en.html) | [ZIP](examples/MCP-en-SCORM12.zip) |

### English · Source to course

Open **From source**. Paste at least three substantial sentences or import UTF-8 TXT, Markdown or simple DOCX. Add an outcome, audience, duration and pass mark. Choose an action or use automatic selection. Click **Generate course**, check each item and its cited source lines, then **Open in editor**. Save the project JSON before exporting a single SCORM 1.2 ZIP. Plan JSON records the initial route. Keep the original source separately.

Automatic selection considers all 67 editable formats with input constraints. The local rules use excerpts, definitions, consecutive numbered steps or a two-column numeric table. A row in the form “Case | prompt | correct action | distractor | other distractor | rationale” adds a decision exercise. Optional local Ollama generates extra practice context and reflection. Keys stay grounded in the source. Start open_local.py if the browser restricts access from Pages. Review meaning, coverage and accessibility before use. See [test coverage](TESTS.md).

## Редактор і комбіновані курси


[Курс із чотирьох елементів](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=uk&course=demo) · [Власний курс](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=uk&course=1) · [English course](https://drromanmykolaichuk.github.io/ContentCreator/studio.html?lang=en&course=demo)

## Зібрати курс

1. Оберіть вкладку **Курс**. Відкрийте приклад або натисніть **Новий курс**. Приклад розрахований на магістрів ІТ й займає орієнтовно 20 хвилин. Після практики слухач вибирає сервіс з урахуванням часу та якості на нових даних.
2. Додайте елементи кнопкою **+ Формат** чи виберіть кілька JSON-проєктів через **+ З JSON**. Так можна додати й збережений курс, розгорнувши його елементи в поточному. **Відкрити JSON** натомість відкриває курс як окремий проєкт. У редакторі окремого матеріалу скористайтеся **+ До курсу**. Копії незалежні.
3. Розгорніть **Параметри курсу**. Укажіть назву, аудиторію, спільний результат і поріг. Стрілки змінюють порядок. Відкрийте **Редагувати**, змініть елемент і натисніть **Застосувати до курсу**. Перевірте, чи вихід одного елемента готує слухача до наступного.
4. Увімкніть **До оцінки** лише для потрібних елементів. Усі автоматично перевірні запитання таких елементів мають однакову вагу. Спільний поріг курсу замінює локальні пороги. Три правильні з чотирьох дають 75%. За порога 75% це залік. Практичні завдання, прогнози й нотатки не дають балів. У курсі без оцінюваних запитань фіксується завершення.
5. Пройдіть курс з початку у вікні перегляду. Збережіть JSON для редагування. **↓ HTML** готує автономний курс, **↓ SCORM 1.2** завантажує єдиний ZIP для імпорту в LMS. У курсі один SCO зі спільним результатом. Проходження послідовне. Слухач бачить маршрут і поточний елемент. Розбір оцінюваних відповідей з’являється наприкінці.

| Етап прикладу | Формат | Час | Що робить слухач |
|---|---|---|---|
| 1 | B1 · Стаття | 4 хв | Розбирає два обмеження і випадок без рішення |
| 2 | T1 · Процедурний тренажер | 5 хв | Відбирає допустимі моделі та вибирає найкращу |
| 3 | E1 · Симуляція | 6 хв | Порівнює ліміти 299 і 300 мс |
| 4 | Q2 · Підсумковий тест | 5 хв | Розв’язує чотири завдання на нових даних |

Проєкт cc.course/1 містить мову, назву, аудиторію, навчальну мету, поріг і впорядкований масив lessons. Кожен запис має схему cc.lesson/1. У межах однієї мовної версії можна поєднувати власні та базові композиції. Обмеження редактора становлять 100 елементів, 500 блоків і 52 МіБ JSON на один курс. Підтримується імпорт редагованих JSON. Довільні сторонні ZIP та HTML потребують окремого перенесення змісту.

Папка examples містить Course-uk.json та Course-en.json. Для повторної перевірки у LMS імпортуйте Course-uk-SCORM12.zip, пройдіть перший елемент і вийдіть. Після повернення перевірте початок тренажера. На першому оцінюваному запитанні зафіксуйте відповідь, вийдіть до переходу далі й перевірте, що вона врахована один раз. У нових спробах звірте 3/4 та 2/4 із журналом. Окремо перевірте повторний перегляд без зміни бала.

## Скіли Studio

У довідці **?** є ZIP із 67 скілами. Через **Запит для ШІ** доступний скіл конкретної базової композиції. Кожна папка містить SKILL.md, два редаговані зразки та перевірку структури. Відкрийте потрібну папку, створіть lesson.json за зразком і виконайте `node scripts/check.cjs lesson.json`. Коректний файл відкрийте в редакторі. Не сплутайте з попередніми скілами Decision Lab, які розраховані на окремі програмні приклади. Валідатор Studio перевіряє формат даних. Факти й ключі перевіряйте окремо.

## Course builder in English

Open **Course**, select **Example** or start a new course. Add formats or editable Studio JSON files. **Add to course** copies a lesson. Reorder the copies, edit each one and click **Apply to course**. Mark the lessons to count towards the grade. Questions in scored lessons have equal weights. The common pass mark replaces individual thresholds. Save the project JSON, then download HTML or one SCORM 1.2 ZIP. One SCO handles navigation, resume and the shared score. An all-practice course reports completion without a score. No third-party ZIP import. The **?** dialog offers 67 bilingual Studio skills.

## Збірка й тести

Для локальної роботи відкрийте studio.html із комплекту. Якщо ви працюєте у клоні GitHub, з кореня репозиторію запустіть `python studio/build.py`. Перший запуск витягне наявні медіа із сусіднього index.html. Для оновлення вебверсії виконайте `python studio/build.py --pages`. Команда створить кореневий studio.html, який використовує медіа з index.html на тому самому сервері. З кореня каталогу Studio також виконайте `python tests/courses.py --examples --skills` для перевірки складених курсів і скілів. Потрібен Node.js 18+. Сторінки перевіряються командою `python tests/pages.py http://localhost:8000` після запуску вебсервера з кореня репозиторію.

## Окремий елемент


Автономний редактор навчальних матеріалів. Відкрийте **studio.html** у сучасному браузері. Достатньо одного файла. Додаткові програми потрібні тільки для зміни коду або повторення тестів.

## Спробуйте за кілька хвилин

1. Натисніть **Спробувати X61 · SQL**. Це окремий приклад до каталогу з 67 стартових форматів. Матеріал розрахований на студентів ІТ, які вже знають JOIN та SUM. За шість хвилин вони мають пояснити множення рядків і перенести спосіб підрахунку на рахунки.
2. У правій панелі запишіть прогноз. Перевірте, як зміниться пояснення після фіксації відповіді. Прогноз слугує для самоперевірки. Два наступні завдання дають по 50 балів. Поріг заліку становить 100.
3. Натисніть **Зберегти як новий формат**. Укажіть назву, наприклад «Прогноз, контрприклад і перенесення». Збережіть завантажений JSON. У новій бібліотеці це буде X61.
4. Виберіть останній блок у лівій панелі. Додайте після нього «Власна відповідь». Замініть приклад запитанням «Чому два різні рахунки по 80 гривень не можна об’єднати за сумою?» Додайте критерій самоперевірки «Відповідь розрізняє ідентифікатор рахунку і його суму». Збережіть композицію як X62.
5. Натисніть **Спочатку** й пройдіть весь матеріал. Завантажте HTML для слухача або ZIP SCORM 1.2 для LMS. Для подальшого редагування залиште собі JSON проєкту.

У каталозі є шість дослідницьких форматів, T5 для MCP та 60 початкових композицій на тему вибору моделі ШІ. Загалом доступні 47 типів блоків. У деяких форматах є спільні механіки. Це редаговані версії, які можуть відрізнятися деталями взаємодії від демонстрацій на GitHub Pages. X61 використовує три наявні типи блоків. Його можна зберегти під іншим кодом. Усі навчальні дані в прикладах умовні.

## Власна тема

- Кнопка з кодом і назвою формату відкриває пошук за кодом, українською чи англійською назвою. Зміна формату замінює блоки. Щоб перенести тему, аудиторію, час і мету, позначте відповідний прапорець. Збережіть попередній проєкт окремо.
- Заповніть умови, виберіть мову матеріалу, змініть зміст кожного блоку, перевірте дистрактори, ключі та розбір. Новий блок вставляється після вибраного. Стрілки змінюють порядок. Дозволено 1–40 блоків у матеріалі. Кількість власних шаблонів обмежує сховище браузера.
- Кнопки УКР та EN перемикають інтерфейс і мову незмінених вбудованих зразків. Для власного перекладу створіть копію, виберіть мову матеріалу й перекладіть всі поля. Використовуйте різні коди для двох мовних версій власного формату, наприклад X61UK і X61EN. Приклади JSON у папці examples мають один код X61, тому одночасний імпорт обох версій запропонує замінити першу.
- Для заповнення через ШІ відкрийте **Запит для ШІ**, додайте факти й обмеження, скопіюйте запит у вибрану модель. Вставте її JSON та натисніть **Перевірити й відкрити**. Редактор готує запит локально. Зовнішній сервіс отримає лише те, що ви самі передасте. Перед копіюванням вилучіть конфіденційні дані. Замість файлів медіа в запиті є позначки @asset. Для нового змісту замініть записи, стенограму та часові мітки самостійно.
- Валідатор звіряє структуру, діапазони та частину зв’язків між полями. Попередження про залишки прикладу шукає точні збіги окремих полів. Факти, дидактичну доцільність, правильність розв’язків, ліцензії та відповідність запису стенограмі перевіряє автор. Зіставте ключ з незалежним розрахунком.
- **Зберегти проєкт** створює cc.lesson/1. **Зберегти як новий формат** створює cc.template/1 з поточним вмістом і додає шаблон до локальної бібліотеки. **Відкрити JSON** приймає обидва види. Через **?** можна вивантажувати і прибирати власні шаблони. Зберігайте JSON як переносну копію. Сховище браузера може залежати від шляху до HTML, дозволів та обсягу медіа. Автозбереження проєкту відсутнє.

## Що входить до пакета

| Файл | Призначення |
|---|---|
| studio.html | Автономний редактор з усіма шаблонами |
| examples/X61-uk.json, examples/X61-en.json | Редаговані версії нового формату |
| examples/X61-uk.html, examples/X61-en.html | Готові вправи для слухачів |
| examples/X61-uk-SCORM12.zip, examples/X61-en-SCORM12.zip | Саме ці ZIP імпортуйте в LMS по одному |
| web, build.py, extract.py | Вихідний код і складання |
| tests, requirements.txt, TESTS.md | Відтворювані технічні перевірки |

## Обмеження та перевірка для LMS

Практика дає негайний розбір. Оцінювання використовує рівну вагу блоків із позначкою «Бал». За блок нараховується повна вага або нуль, розбір доступний у підсумку. Відкриті відповіді та відвідування сторінок не дають балів. Оцінка у відсотках відображається до сотих з округленням униз. Поріг застосовано до точної частки. Групову комунікацію та збір думок організовує викладач за межами сторінки.

SCORM 1.2 містить один SCO. Після переходу до наступного блоку зберігаються позиція й ознаки правильності. Введення на незавершеному кроці та нотатки зникають після закриття. Нотатки можна завантажити наприкінці як TXT. У практиці очікується completed, в оцінюванні passed або failed і 0–100. Ключі доступні у вихідному коді клієнта. Для захищеного іспиту використовуйте серверну перевірку.

Перед навчальним запуском імпортуйте приклад у тестовий курс. Під тестовим обліковим записом вийдіть після другого кроку, поверніться до третього, завершіть і звірте журнал. Повторіть з неправильною відповіддю в новій спробі. Перевірте збереження на цільовій LMS та відтворення власних медіа в браузері слухача.

## English quick start

Open **studio.html** in a current browser and choose **EN**. Select a starter by name or code, or use **Try X61 · SQL**. Edit the brief, every block and its key. Changing the topic alone leaves exercise content in place. Use **AI prompt** to draft content in an external model if desired. Paste its JSON back for structural validation. Review facts, translations, media and keys yourself.

Use **Save project** for an editable JSON lesson. **Save as a new format** registers a reusable composition with its content in this browser and downloads a portable JSON template. Use **Open JSON** to restore one. Choose separate codes for two language versions. Browser storage may be unavailable or limited. Keep your JSON copies. Add, clone and reorder blocks to create more formats without coding. Brand-new interaction types require a player and validation changes.

Download HTML for offline use or import the individual SCORM 1.2 ZIP into an LMS. Each package uses one SCO. Practice reports completion. Scored blocks have equal weight and report a score and a pass or fail status. Notes stay in the tab and can be downloaded at the end. Collaboration happens outside the page. Answers are accessible in client code. Test resume and grades in your target LMS before deployment.

## Розроблення / Development

Для повторного складання достатньо Python 3.10+. Додаткові залежності потрібні для тестів.

```sh
python build.py
python -m pip install -r requirements.txt
python -m playwright install chromium
python tests/verify.py --examples
```

The build is self-contained. To use a specific Chromium executable, set CHROMIUM_PATH. The optional --examples flag regenerates the two learner HTML files and SCORM packages. To deploy separately, place studio.html next to a static site. Links such as studio.html?lang=en&format=Q2 and studio.html?lang=uk&format=X61 open specific starting points. No deployment is performed by these scripts.

To add a permanent profile, edit web/items.json, the item list in web/library.json, and the composition in web/presets.js together. For a new interaction, add the bilingual starter and label, fields in web/author.js, checks in web/validate.js, learner behaviour in web/runtime.js and a route in tests/path.js. Update the expected catalogue counts in tests after a deliberate change. The player dispatches on block type independently of the template ID.

Source snapshot for metadata, prompts, demo media, XSD and export helpers — [ContentCreator 9037efb](https://github.com/DrRomanMykolaichuk/ContentCreator/tree/9037efb13f7311132e8041595662cf248b3cf4b9). The optional extract.py script reads the matching original site HTML and replaces web/base.js and web/library.json. Run it only when refreshing this reference on a separate copy. It is unnecessary for normal builds.

## Публічні приклади / Public examples

| Мова | Курс для слухача | Вихідний проєкт | Пакет для LMS |
|---|---|---|---|
| Українська | [Пройти курс](https://drromanmykolaichuk.github.io/ContentCreator/studio/examples/Course-uk.html) | [JSON](examples/Course-uk.json) | [SCORM 1.2](examples/Course-uk-SCORM12.zip) |
| English | [Take the course](https://drromanmykolaichuk.github.io/ContentCreator/studio/examples/Course-en.html) | [JSON](examples/Course-en.json) | [SCORM 1.2](examples/Course-en-SCORM12.zip) |

Під редактором курсу на GitHub Pages доступні вихідні файли прикладу. Кнопки експорту вгорі стосуються поточної авторської версії.
