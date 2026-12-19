"""Create a reproducible authoring trial and two blank blinded rating forms.
Does not run a model, send data or create fictitious ratings. Requires Python 3.9+.
"""
import argparse
import csv
from itertools import product
from pathlib import Path
from random import Random

FORMATS = {
    'lecture': 'Інтерактивна лекція з прогнозами перед поясненнями',
    'infographic': 'Інтерактивна інфографіка з вибором об’єктів і текстовою альтернативою',
    'quiz': 'Тест із п’яти задач і коригувальними запитаннями',
    'trainer': 'Тренажер з перевіркою кожного кроку й корекцією помилок',
    'simulation': 'Параметрична симуляція з гіпотезою і журналом',
    'game': 'Стратегічна гра з обмеженим бюджетом та кількома ходами',
    'explorer': 'Інтерактивна таблиця з фільтрацією та сортуванням',
    'sequence': 'Впорядкування кроків із перевіркою допустимих послідовностей',
    'spot': 'Виявлення першої помилки та її виправлення',
    'numeric': 'Числова задача з аналізом типової помилки',
    'branch': 'Кейс з наслідками та трьома гілками',
    'explain': 'Аркуш самопояснення зі зразком та самооцінкою',
    'transfer': 'Самостійне підсумкове випробування за чотирма критеріями',
    'glossary': 'Глосарій. Знайти два різні терміни, потім відрізнити обмеження від домінування',
    'matching': 'Відповідності. Для кожної із чотирьох меж вибрати найякіснішу доступну модель. Виправити невідповідні пари',
    'calculation': 'Тренажер обчислень. Обчислити корисність B і D з урахуванням штрафу за час. Зіставити значення. Допуск ±0,01',
    'dialogue': 'Діалог із замовником. З’ясувати мету, бюджет і час, потім дати допустиму й оптимальну рекомендацію',
    'stochastic': 'Стохастична симуляція. Дати прогноз, порівняти вибірки з 20 і 200 спроб за сталого початкового значення та повторити експеримент з іншим. Відрізнити частоту від імовірності',
    'quest': 'Квест. Відновити часову межу, знайти основну та резервну моделі за додаткового обмеження',
    'conceptmap': 'Карта понять. Побудувати три спрямовані зв’язки з підписами. Порядок додавання довільний. Перевіряється конкретна модель понять',
    'checklist': 'Пам’ятка. Три правила для перевірки рішення за нової межі.',
    'multiple': 'Множинний вибір. Знайдіть усі моделі, які проходять два пороги.',
    'blanks': 'Заповнення пропусків. Відновіть висновок із трьох фрагментів.',
    'adaptive': 'Тест із розгалуженням. Отримайте наступне питання за типом помилки.',
    'allocation': 'Розподіл ресурсів. Розподіліть спільний бюджет між двома сервісами.',
    'lab': 'Віртуальна лабораторія. Перевірте гіпотезу за контрольованих умов.',
    'reflection': 'Журнал рефлексії. Зафіксуйте рішення, нове свідчення й наступну дію.',
}
TOPICS = {
    'near': ('Вибір плану копіювання архіву курсу. Мінімізувати час і максимізувати охоплення. '
             'Плани за хвилинами й відсотками A (6,72), B (12,85), C (16,90), D (18,88), E (22,96). '
             'Обґрунтувати рішення за вікна 15 і 16 хвилин.'),
    'far': ('Діагностика повторного підрахунку суми замовлення після SQL JOIN. '
            'Замовлення 1 на 100 і 2 на 50. Перше має три рядки товарів, друге один. '
            'Виявити причину помилки, виправити обчислення та перевірити випадок однакових сум.')
}


def write_csv(file, header, rows):
    with file.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def plan(out, seed, all_formats, expanded=False, studio=False):
    keys = list(FORMATS)[:27 if studio else 20 if expanded else 13 if all_formats else 6]
    cases = list(product(keys, TOPICS, ('brief', 'skill'), range(1, 4)))
    rng = Random(seed)
    rng.shuffle(cases)
    blind = rng.sample(range(100000, 999999), len(cases))
    out.mkdir(parents=True, exist_ok=False)
    manifest = []
    for i, ((fmt, topic, arm, rep), code) in enumerate(zip(cases, blind), 1):
        brief = ('Українською для магістрів ІТ. До 8 хвилин. '+FORMATS[fmt]+'. '+TOPICS[topic]+
                 ' Використай позначені синтетичні дані. Додай незалежний приклад. '
                 'Надай автономний HTML, SCORM 1.2 ZIP та перевірки. Реальні перевірки зазнач окремо.')
        manifest.append([i,code,topic,fmt,arm,rep,'create-'+fmt if arm=='skill' else '',brief])
    write_csv(out/'operator.csv', ['order','code','topic','format','arm','replicate','skill','brief'],manifest)
    write_csv(out/'runs.csv',['code','model','version','seed','token_budget','first_build_ok',
              'seconds','edit_minutes','attempts','notes'],[[code]+['']*9 for code in blind])
    for reviewer in [1,2]:
        order = list(blind)
        rng.shuffle(order)
        write_csv(out/f'reviewer-{reviewer}.csv',
                  ['code','correct','decision','feedback','accessible','parity','blocker','comment'],
                  [[code]+['']*7 for code in order])
    print(len(cases), 'planned assignments. No model generations or ratings performed.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--seed',type=int,default=20261219)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--all',action='store_true',help='Original thirteen formats')
    group.add_argument('--expanded',action='store_true',help='All twenty formats')
    group.add_argument('--studio',action='store_true',help='Twenty-seven formats')
    args=parser.parse_args()
    plan(args.output,args.seed,args.all,args.expanded,args.studio)
