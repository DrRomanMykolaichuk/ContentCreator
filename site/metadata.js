const modules=[lecture,infographic,quiz,trainer,simulation,game]
const ids=['lecture','infographic','quiz','trainer','simulation','game']
const codes=['P2','A3','Q1','T1','E1','F4']
const minutes=[5,3,6,5,5,7]
const names=[
 ['Інтерактивна лекція','Interactive lecture'],
 ['Інтерактивна інфографіка','Interactive infographic'],
 ['Тест із поясненнями','Adaptive quiz'],
 ['Процедурний тренажер','Step-by-step trainer'],
 ['Параметрична симуляція','Parameter simulation'],
 ['Стратегічна гра','Strategy game']
]
const desc=[
 ['Пройдіть шлях від двох критеріїв до вибору моделі. Дайте прогноз перед кожним поясненням.','Go from two criteria to a decision. Make a prediction before each explanation.'],
 ['Дослідіть п’ять точок і з’ясуйте, чому одна з них не належить фронту Парето.','Explore five points and find out why one lies outside the Pareto front.'],
 ['Розв’яжіть п’ять завдань. Після помилки перевірте те саме правило на новому прикладі.','Answer five questions. After a mistake, try the same rule on a fresh example.'],
 ['На нових даних відкиньте доміновані варіанти, застосуйте ліміт і зробіть вибір.','On new data, remove dominated options, apply a limit and select a model.'],
 ['Змінюйте дві умови та перевірте, де виникає перше допустиме рішення.','Vary two constraints to find the first feasible solution.'],
 ['Розподіліть 11 кредитів на чотири раунди й спробуйте досягти максимальної якості.','Allocate 11 credits across four rounds and try to maximise total quality.']
]
const outcomes=[
 ['Розрізнити напрям критерію, домінування й обмеження. Завершення трьох кроків фіксує участь. Для перевірки навички дайте тренажер.','Distinguish criterion direction, dominance and constraints. Completing three steps records participation. Use the trainer to test transfer.'],
 ['Визначити компроміс між двома характеристиками. Попросіть пояснити, чому повільніша модель може бути недомінованою. Облік за переглядом усіх точок.','Identify a trade-off. Ask why a slower model can be nondominated. Exploring all points records completion.'],
 ['Розпізнати хибну аргументацію. За кожну правильну першу відповідь нараховується 20 балів. Поріг — 80 зі 100. Коригувальні вправи не оцінюються.','Identify faulty reasoning. Each correct first answer earns 20 points. The pass mark is 80/100. Remedial items are ungraded.'],
 ['Застосувати три кроки на нових даних. Потрібно правильно завершити кожний крок. Виправлення дозволені, результат фіксує виконання з підтримкою.','Apply three steps to fresh data. Each step must be completed correctly. Retries are allowed, so completion reflects guided practice.'],
 ['Визначити граничне значення. Зафіксувати два контрольні досліди й пояснити, чому додаткові 10 мс змінюють результат. LMS фіксує виконання дослідів.','Identify a threshold. Record two specified trials and explain why an extra 10 ms changes the outcome. The LMS tracks trial completion.'],
 ['Планувати витрати на кілька раундів. Порівняти рішення з обчисленим оптимумом. Завершення гри та ігрові очки не визначають академічної оцінки.','Plan expenditure across rounds. Compare the outcome with the computed optimum. Completion and in-game points carry no academic grade.']
]
const rules=[
 ['Створи три короткі етапи. На кожному попроси зробити прогноз, зафіксуй відповідь, поясни принцип на конкретних даних і запропонуй нову ситуацію.','Use three short stages. At each one collect a prediction before revealing the reasoning, explain it with concrete data and give a transfer scenario.'],
 ['Створи масштабовану SVG-візуалізацію з доступними клавіатурою кнопками, одиницями вимірювання, підписами й альтернативною таблицею. Прив’яжи пояснення до вибраного об’єкта.','Create a scalable SVG visualisation with keyboard controls, units, labels and a table alternative. Explain the selected object in context.'],
 ['Дай п’ять завдань із правдоподібними помилками. Для кожної помилки додай пояснення та нове неоцінюване питання. Рахуй лише перші відповіді, перевір граничний бал.','Create five items with plausible distractors. After errors provide reasoning and a fresh ungraded item. Score first answers only and test the pass boundary.'],
 ['Розбий процедуру на перевірювані кроки. При помилці дай конкретну підказку й повторну спробу. Перевір усі допустимі розв’язки та підсумуй виправлення.','Split the procedure into verifiable steps. For each error offer a targeted hint and a retry. Accept all valid solutions and summarise corrections.'],
 ['Опиши модель, одиниці, обмеження та допустимі значення. Дай прогноз, два контрольовані досліди, журнал і розбір межі. Оброби випадок без розв’язку.','Specify the model, units, constraints and valid values. Include a prediction, two controlled trials, a log and a threshold explanation. Handle infeasibility.'],
 ['Задай правила раундів, бюджет і ціль. Завжди залишай щонайменше один допустимий хід. Обчисли справжній оптимум, покажи відставання й дозволь переграти.','Define rounds, budget and objective. Preserve at least one legal move. Compute the actual optimum, show the gap and support replay.']
]
const titlePair=['Вибір ШІ-моделі за якістю та затримкою','Choosing an AI model by quality and latency']
const audiencePair=['Магістри ІТ','IT master’s students']
const sourceLinks=[
 ['Biggs · 1996','https://doi.org/10.1007/BF00138871'],['Noetel et al. · 2022','https://doi.org/10.3102/00346543211052329'],
 ['Van der Kleij et al. · 2015','https://doi.org/10.3102/0034654314564881'],['Yang et al. · 2021','https://doi.org/10.1037/bul0000309'],
 ['Chernikova et al. · 2020','https://doi.org/10.3102/0034654320933544'],['Wouters et al. · 2013','https://doi.org/10.1037/a0031311']
]
const research=[
 ['Перед поясненням слухач приймає рішення, яке відповідає цілі заняття.','Learners make a decision aligned with the learning objective before an explanation.'],
 ['Пояснення вибраної точки розміщено поряд із графіком, а активний елемент виділено.','Explanations appear next to the chart and the selected point is highlighted.'],
 ['Після помилки слухач отримує пояснення й додаткову спробу на змінених даних. Адаптація працює за правилами.','Errors trigger an explanation and a new item using different data. Adaptation is rule-based.'],
 ['Кожен крок вимагає відтворення правила на іншому наборі даних.','Each step calls for retrieval of a rule using a different dataset.'],
 ['Контрольовані досліди допомагають перевірити прогноз за заданої умови.','Controlled trials let learners test a prediction under a specified constraint.'],
 ['Після гри доцільно дати незалежне завдання на перенесення стратегії.','Follow the game with an independent transfer task.']
]
function promptFor(i,lang,topic,who,time,goal){
 const tr=x=>x[lang==='uk'?0:1]
 return [lang==='uk'?'Створи навчальний матеріал українською. Формат — '+tr(names[i])+'. Тема — '+topic+'. Аудиторія — '+who+'. Тривалість — '+time+' хв. Результат — '+goal:'Create an English learning activity. Format — '+tr(names[i])+'. Topic — '+topic+'. Audience — '+who+'. Duration — '+time+' min. Outcome — '+goal,tr(rules[i]),lang==='uk'?'Використай марковані синтетичні дані. Дай автономний адаптивний HTML з CSS і JS та окремий ZIP SCORM 1.2. Перевір ключі, керування клавіатурою, збереження і відновлення. Вкажи, які перевірки реально виконано.':'Use labelled synthetic data. Deliver a self-contained, responsive HTML file with CSS and JS and a separate SCORM 1.2 ZIP. Check answer keys, keyboard use, saving and resuming. State which checks you actually ran.'].join('\n\n')
}
