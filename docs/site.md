# ContentCreator · Decision Lab

[Українська](https://drromanmykolaichuk.github.io/ContentCreator/?lang=uk) · [English](https://drromanmykolaichuk.github.io/ContentCreator/?lang=en) · [Source](../site/engine.js)

## Українська

На сайті можна спробувати шість форматів на одній темі. Студент обирає модель для перевірки робіт за двома критеріями. Якість у балах максимізується, затримка в мілісекундах мінімізується. Усі значення синтетичні. Для вправи на перенесення використано інші дані.

Відкрийте `index.html` безпосередньо в браузері або скористайтеся GitHub Pages. Перемикач UK / EN зберігає стан уроку до перезавантаження вкладки. Окремі посилання використовують, наприклад, `?lang=en#game` чи `?lang=uk#simulation`. Сторінка не передає відповіді на сервер. Для обліку результатів у LMS передбачено окремий експорт.

| Формат | Умова виконання |
|---|---|
| Лекція | Прогноз і пояснення на кожному з трьох кроків |
| Інфографіка | Оглянути п’ять точок і відкрити підсумок |
| Тест | П’ять перших відповідей по 20 балів, залік від 80. Коригувальні запитання без балів |
| Тренажер | Правильно відтворити три кроки з можливістю виправлення |
| Симуляція | Зафіксувати два досліди з мінімумом якості 92 і лімітами 290 та 300 мс |
| Гра | Розподілити 11 кредитів на чотири раунди, порівняти підсумок з оптимумом |

Кожна сторінка генерує автономний HTML, архів SCORM 1.2 та архів скілу з інструкціями й робочими шаблонами. У конструкторі задайте власну тему та скопіюйте промпт. Власний промпт виконуйте у середовищі з підтримкою скілів. Завантаження зі сторінки завжди повертають перевірений приклад на початкову тему. Немає зовнішнього API ШІ або ключів у браузері.

Для апробації імпортуйте SCORM ZIP у тестовий курс без розпакування. Запустіть як слухач, дайте одну відповідь, скористайтеся кнопкою виходу та продовжте спробу. Перевірте статус і бал у журналі. Тест передає `passed` або `failed`, інші п’ять пакетів фіксують лише `completed`. Для повторного оцінювання створіть нову спробу в LMS. Ключі доступні у клієнтському коді, тому приклади призначені для навчання й самоперевірки. Перевірка з імітацією API не гарантує сумісності конкретної LMS.

## English

Use the language selector or open `?lang=en`. The six activities approach AI model selection using synthetic quality and latency figures. Predict and compare in the lecture, explore the Pareto frontier in the chart, check misconceptions with targeted follow-ups, practise on fresh data, vary model constraints in a lab, and manage a budget across four game rounds. This is a static website. Session progress is in memory and resets when the tab reloads.

Each activity offers offline HTML, a single-SCO SCORM 1.2 ZIP, and a downloadable authoring skill with reusable templates. The Create page prepares a prompt for an external AI workspace. It does not submit prompts or modify the example files. Extract the skill archive for use in a compatible Agent Skills environment.

For LMS acceptance, import the SCORM package intact. Check pause, resume, successful completion, failed quiz, review and a new attempt as a learner. Only the quiz reports a grade. The threshold is 80/100. The other activities record completion. Classroom effectiveness, specific AI clients and real LMS compatibility require separate evaluation.

## Development

Edit files in [site](../site/engine.js) and [catalog](../catalog/content-types.json), then regenerate the root HTML. Keep the generated file and the inputs in sync. No runtime dependencies, analytics or CDN requests. English catalogue labels are mapped to stable type IDs from the Ukrainian registry.

```sh
python tools/build_site.py
python tools/catalog.py
python -m unittest discover -s tools
python -m pip install playwright lxml PyYAML
python -m playwright install chromium
python tools/check_site.py
```

Set `CHROMIUM_PATH` to use an existing browser executable. Browser checks cover the two languages, all six complete interaction paths, downloaded resources, schema validation, SCORM API simulation and mobile layouts. The packaged schemas are based on [SCORM-Files](https://github.com/danielpoley/SCORM-Files) with the legacy default XML namespace declaration removed in ims_xml.xsd for parser compatibility.

Use GitHub Pages with branch `gh-pages`, folder `/ (root)`. After committing and testing changes on main, fast-forward the publishing branch with `git push origin main:gh-pages` if both branches share the expected history. A new commit on main alone does not update a separately configured publishing branch.

