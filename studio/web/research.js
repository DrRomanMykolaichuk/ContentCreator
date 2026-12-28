// Native practice blocks. All rows and responses are data, including code excerpts.
const researchFormats={T6:'promptLab',W5:'verifyAI',T7:'debugLab',E5:'experimentLab',T8:'workflowLab',K5:'portfolioLab'}
const researchTags={promptLab:'prompt',verifyAI:'claim',debugLab:'debug',experimentLab:'trial',workflowLab:'workflow',portfolioLab:'portfolio'}
const researchOutcomes={
 T6:[['План незалежної перевірки','An independent check'],['Складіть запит, за яким можна повторити розрахунок.','Write a prompt that makes the calculation reproducible.']],
 W5:[['Три твердження про воду','Three claims about water'],['Розрізніть помилку в обчисленні та брак відомостей.','Tell a calculation error from missing evidence.']],
 T7:[['Пошук контрольного випадку','Finding a decisive test'],['Поясніть, який тест виявляє хибну правку.','Explain which test exposes a faulty patch.']],
 E5:[['Витрата і залишок','Withdrawal and stock'],['Порівняйте три результати за однаковий проміжок часу.','Compare three results over the same time interval.']],
 T8:[['Від прогнозу до перевірки змін','From prediction to review'],['Для кожної дії вкажіть результат, потрібний на наступному етапі.','Identify the output each following step needs.']],
 K5:[['Протокол для колеги','A record for a colleague'],['Задокументуйте рішення, свідчення й обмеження моделі.','Document the decision, evidence and limits of the model.']]
}
const researchHints={
 promptLab:['Розділ запиту | підказка для слухача. Від двох розділів, включно з перевіркою.','Prompt section | hint. Include at least two sections and an independent check.'],
 verifyAI:['Твердження | YES, NO або UNKNOWN | пояснення за джерелом. Додайте принаймні два різні статуси.','Claim | YES, NO or UNKNOWN | evidence. Use at least two different verdicts.'],
 debugLab:['Перший рядок — тест | еталон | початковий код | виправлення A | виправлення B. Далі в тому самому порядку — вхід і чотири результати. Лише одна правка має пройти всі тести.','Header — case | reference | faulty code | patch A | patch B. Then input and four outputs per row. Exactly one patch must pass all tests.'],
 experimentLab:['Запас | витрата за крок | час. Від трьох різних проб. Цілі числа від 0 до 100 000. Формула max(0, S − r × t). Укажіть одиниці в умові.','Stock | rate per step | time. At least three distinct trials, integers from 0 to 100,000. Model max(0, S − r × t). Include units in the task.'],
 workflowLab:['Етап | результат. Від трьох залежних кроків у правильному порядку.','Stage | output. At least three dependent steps in the correct order.'],
 portfolioLab:['Критерій | очікуване свідчення. Додайте відтворення й обмеження.','Criterion | expected evidence. Include reproduction and limitations.']
}
function researchStarters(lang){
 const t=(u,e)=>lang==='uk'?u:e
 const task=t('Синтетичні дані. Резервуар містить 120 л. Витрата стала, 8 л/год. Поповнення немає. Датчик вимірює наявну воду.','Synthetic data. A tank holds 120 L. Withdrawal is constant at 8 L/h. There is no refill. The sensor measures available water.')
 const sample=(type,title,body,rows,feedback)=>({type,title,body,rows,feedback})
 return {
  promptLab:sample('promptLab',t('Як перевірити модель, не підказуючи відповідь?','How can you test a model without giving away the answer?'),
   task+'\n'+t('Яким буде показ датчика через 20 годин? Як це перевірити незалежним тестом?','What will the sensor show at hour 20? What independent test can verify the answer?'),
   t('Завдання | Що має пояснити модель?\nМежі | Що відомо про запас і поповнення?\nПеревірка | Яку величину обчислите незалежно?\nФормат | Який вигляд матиме відтворювана відповідь?',
   'Task | What should the model explain?\nConstraints | What is known about stock and refill?\nVerification | Which quantity will you compute independently?\nFormat | How should a reproducible answer look?'),
   t('Відокремте розрахунок попиту від показу датчика. Перевірте час до, у момент і після спорожнення.','Distinguish demand from the sensor reading. Test before, at and after depletion.')),
  verifyAI:sample('verifyAI',t('Чи можна довіряти відповіді помічника?','Can you trust the assistant’s answer?'),
   task+'\n'+t('Нижче наведено вигадану відповідь ШІ. Зіставте кожну тезу з умовою.','The simulated AI response below has three claims. Compare each with the facts.'),
   t('Через 15 годин вода закінчиться. | YES | 120 ÷ 8 = 15 год.\nПісля 20 годин у резервуарі буде 40 л. | NO | 160 л — попит. Різниця 40 л є дефіцитом. Води залишилося 0 л.\nДатчик передає дані щохвилини. | UNKNOWN | В умові не зазначено частоту вимірювань.',
   'The tank empties after 15 hours. | YES | 120 ÷ 8 = 15 h.\nThere are 40 L left at hour 20. | NO | Demand is 160 L. The 40 L shortfall is not water in storage. The tank is empty.\nThe sensor reports every minute. | UNKNOWN | No reporting frequency is given.'),
   t('Збережіть розрахунок і поясніть, що потрібно дізнатися додатково.','Record the calculation and identify the missing information.')),
  debugLab:sample('debugLab',t('Чому датчик показує −40 л?','Why does the sensor report −40 L?'),
   task+'\n'+t('S — запас, r — витрата, t — час. Відтворіть збій та порівняйте дві правки за контрольними прикладами.','S is stock, r is rate and t is time. Reproduce the failure and compare two patches against the test cases.'),
   t('Час | Літри','Time | Litres')+' | return S - r*t | return abs(S - r*t) | return max(0, S - r*t)\n0 h | 120 | 120 | 120 | 120\n15 h | 0 | 0 | 0 | 0\n20 h | 0 | -40 | 40 | 0',
   t('Модуль перетворює дефіцит на фіктивний запас. Перевірте виправлення на новому прикладі в Python.','Absolute value turns a shortfall into fictitious stock. Test the fix on a new input in Python.')),
  experimentLab:sample('experimentLab',t('Що зміниться за іншої витрати?','What if the withdrawal rate changes?'),
   task+'\n'+t('Змінюйте витрату r у л/год, зберігаючи запас S у літрах і час t у годинах. Перед першою пробою спрогнозуйте вплив нульової витрати.','Vary r in L/h while holding stock S in litres and time t in hours fixed. Predict the effect of zero withdrawal before the first trial.'),
   '120 | 8 | 20\n120 | 5 | 20\n120 | 0 | 20',
   t('Зіставте серію з прогнозом. За нульової витрати запас зберігається, ділити на нуль не потрібно.','Compare the series with your prediction. Zero withdrawal preserves stock and requires no division.')),
  workflowLab:sample('workflowLab',t('Як відтворити зміну в MyResearchLab?','How can a peer reproduce the change in MyResearchLab?'),
   task+'\n'+t('Відновіть домовлений порядок роботи з особистою копією. Назвіть свідчення для захисту.','Restore the agreed order for working on a personal copy. Identify evidence for your defence.'),
   t('Зафіксувати прогноз | Очікуваний показ за 20 годин\nВідтворити початковий збій | Розбіжність із прогнозом у журналі запуску\nВиправити модель в окремій гілці | Різниця в одному рядку коду\nПовторити тести на зміненому коді | Протокол до та після правки\nВідкрити PR із протоколом | Посилання на пропозицію змін',
   'Record a prediction | Expected reading at hour 20\nReproduce the original failure | Run log showing the discrepancy\nChange the model in a separate branch | One-line diff\nRerun tests on the revision | Before and after results\nOpen a PR with test results | Link to the proposed change'),
   t('У своєму репозиторії звірте гілку, змінений рядок і результати.','Check the branch, changed line and results in your repository.')),
  portfolioLab:sample('portfolioLab',t('Підготуйте матеріали до захисту','Prepare evidence for your defence'),
   t('Зберіть перевірюваний запис для MyResearchLab. Якщо GitHub або Python недоступні, збережіть репетицію та вкажіть, що ще слід виконати.','Prepare a verifiable record for MyResearchLab. If GitHub or Python is unavailable, record a rehearsal and specify what remains to be done.'),
   t('Постановка і припущення | Що вимірюємо та в яких одиницях?\nРішення щодо ШІ | Яку пораду відхилили і чому?\nВідтворення | Файл і команда запуску, результат до й після\nСвідчення змін | Гілка, коміт або PR. Для репетиції вкажіть наступну дію.\nОбмеження | Який новий випадок може змінити висновок?',
   'Question and assumptions | What do you measure and in what units?\nAI review | Which advice did you reject and why?\nReproduction | File, command and results before and after\nChange evidence | Branch, commit or PR. For a rehearsal, describe the next action.\nLimits | What new case could change the conclusion?'),
   t('Перевірте матеріали перед публікацією. Додайте файл Markdown до власної копії проєкту та покажіть реальний запуск окремо.','Review before sharing. Add the Markdown file to your own project and demonstrate a real run separately.'))
 }
}
function researchCourse(lang){
 const uk=lang==='uk',lessons=Object.keys(researchFormats).map(k=>original(k,lang))
 return {schema:'cc.course/1',lang,assessment:'external',pass:75,lessons,audience:lessons[0].audience,
  title:uk?'Чи може запас бути від’ємним?':'Can a stock be negative?',
  goal:uk?'Перевірте відповідь ШІ на моделі запасу води, обґрунтуйте правку й збережіть протокол для MyResearchLab.':'Verify an AI answer against a water stock model, justify a patch and save your evidence for MyResearchLab.'}
}
