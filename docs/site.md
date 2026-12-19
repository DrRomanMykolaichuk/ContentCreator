# ContentCreator · Decision Lab 0.2.0

[Українська](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk) · [English](https://drromanmykolaichuk.github.io/ContentCreator/?lang=en) · [13 скілів / Skills](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#create) · [Перевірки / Validation](retest.md)

## Як провести заняття

Магістри ІТ та викладачі обирають модель за якістю і часом відповіді. Мета — обґрунтувати вибір, пояснити вилучення альтернатив і переглянути рішення після зміни обмеження. Дані синтетичні. Бали якості не є виміряною точністю реальних систем.

Для короткого маршруту відведіть орієнтовно 21 хвилину. Проведіть лекцію (5), тренажер (5), симуляцію (6) та окремий тест Q2 (5). Можна додати самопояснення й обговорення ціни C. Усі 13 прикладів разом мають авторську оцінку 59 хвилин. Фактичний час не вимірювався.

| Тип | Дія та умова завершення |
| --- | --- |
| [P2 · Лекція](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#lecture) | Дати п’ять прогнозів, порівняти перші відповіді з ключем, розрізнити рівність і домінування |
| [A3 · Графік](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#infographic) | Знайти свідка домінування, потім дослідити всі п’ять точок і відкрити підсумок |
| [Q1 · Самоперевірка](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#quiz) | П’ять перших відповідей по 20 балів. Для заліку від 80 і правильна перша відповідь на п’яте питання. Коригування без балів |
| [T1 · Тренажер](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#trainer) | Побудувати фронт, застосувати ліміт та обрати переможця. Допускає виправлення |
| [E1 · Симуляція](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#simulation) | Зберегти прогноз, записати два сусідні досліди по різні боки межі та розв’язати задачу для нового мінімуму |
| [F4 · Стратегічна гра](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#game) | Скласти допустимий план. За неоптимального першого плану перепланувати або перевірити знижку на C. Ігрові очки окремі від оцінки |
| [A2 · Таблиця](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#explorer) | Відфільтрувати рядки й позначити недоміновані. Сортування зберігає позначки |
| [W1 · Порядок дій](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#sequence) | Упорядкувати п’ять кроків. Є дві припустимі послідовності |
| [W4 · Пошук помилки](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#spot) | Виявити перший хибний крок і виправити наслідок |
| [R2 · Числова задача](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#numeric) | Визначити додатковий час на бал, допуск ±0,01 |
| [D2 · Кейс](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#branch) | Перше рішення визначає наступний ліміт. Потрібно правильно відповісти на змінену умову |
| [K1 · Самопояснення](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#explain) | Написати обґрунтування до відкриття зразка і виконати самооцінку. Формальна перевірка введення не оцінює зміст |
| [Q2 · Перенесення](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk#transfer) | Фронт, докази вилучення, вибір, новий вибір із причиною. Одночасне подання. Тільки 4/4 дають залік |

Верхній лічильник відповідає завершеним вправам. Два результати подано окремо. Сайт зберігає спробу в пам’яті вкладки до перезавантаження. Перемикання UK/EN не скидає відповіді. Попередні й нові SCORM мають різні ідентифікатори та формат стану. Нові пакети слід імпортувати як окремі активності. У LMS стан K1 містить введену чернетку. Не вводьте персональні дані.

## Як створити власну вправу

1. Відкрийте «Створити». Виберіть формат, тему, аудиторію, тривалість від 1 до 240 хв та мету. Конструктор формує текст завдання. Експорти містять вихідні приклади.
2. Завантажте один двомовний скіл або комплект усіх 13. Розпакуйте й відкрийте відповідну папку create-* у сумісному середовищі. Передайте промпт і матеріали, дозволені для використання.
3. В окремій копії змініть дані, обидві мови й очікувані результати. У файлі assets/format.json задайте унікальний id латиницею. Починайте з малої літери. Перевірте сценарії, підказки та межі в assets/module.js. Вказівки для нової предметної логіки є у references/contract.md.
4. Виконайте команду нижче з теки скілу. Складання порівнює незалежний розрахунок Python і модель JS з еталоном. За суперечності нових файлів не створює. Не використовуйте старі результати після невдалого складання.
5. Відкрийте артефакти dist, пройдіть сценарії з references/qa.md та перевірте конкретну LMS. Для викладання потрібна предметна рецензія.

```sh
node scripts/build.cjs
```

## English

Choose any of 13 bilingual activities or try a 21-minute path through the lecture, trainer, simulation and independent assessment. Activity completion, Q1 self-check and Q2 transfer are separate. Q1 requires at least 80/100 and a correct first response on the last item. Q2 uses a fresh instance and requires 4/4. The other eleven activities report completion. Text in the explanation worksheet is self-reviewed. In an LMS the draft is part of saved progress. Use synthetic data only.

Use Create to prepare a prompt and download a bilingual skill or the bundle. The form edits the prompt. The example files retain the original topic. Work in a copy. Review the skill’s contract and verification checklist. Set a new activity ID, edit the JSON, decision rules, feedback and independent oracle as appropriate. Run the build command above from the skill’s root with Node 18+ and Python 3.9+ available as python or via PYTHON. The output includes two standalone pages and separate UK/EN SCORM packages.

Import each new ZIP intact as a separate activity. Test suspension, resumption, grading, review, and a new attempt. No server stores progress on the public site. Refreshing the tab clears progress. Client-side keys are inspectable, so use these exercises for formative work. Learner outcomes and compatibility with a particular LMS require separate evaluation.

## Development

Edit [the specification](../site/spec.json), [rules](../site/model.js), [shared rendering](../site/engine.js), [core activities](../site/activities.js), [additional practice](../site/practice.js), [blueprints](../site/metadata.js) and [exports](../site/export.js). Regenerate the root index.html. The published page and all examples run offline without dependencies.

```sh
python tools/build_site.py
python tools/catalog.py
python -m unittest discover -s tools
python -m pip install playwright lxml PyYAML
python -m playwright install chromium
python tools/check_site.py
python tools/redteam.py
```

The authoring and browser suites require Node.js 18+ and Python 3.9+. Set CHROMIUM_PATH to use an existing Chromium. To retest an exact public copy, set CC_URL to a trusted local file URI matching the commit. The packaged schemas originate from [SCORM-Files](https://github.com/danielpoley/SCORM-Files) with a legacy default XML namespace declaration removed in ims_xml.xsd for parser compatibility.

GitHub Pages publishes the root of gh-pages. After testing main, fast-forward gh-pages to the same commit. Confirm the published HTML matches the build and retest downloads.
