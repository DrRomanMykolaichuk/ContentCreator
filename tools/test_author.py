"""Exercise the content contract for every authoring profile."""
import unittest
from pathlib import Path
import json,runpy

ROOT=Path(__file__).resolve().parents[1]
site=ROOT/'site'
profiles=json.loads((site/'author.json').read_text(encoding='utf8'))
for wave in ('content-batch2-author.json','content-batch3-author.json','content-final-author.json'):
    profiles.update(json.loads((site/wave).read_text(encoding='utf8')))
check=runpy.run_path(str(site/'author.py'))['check']

class TestAuthor(unittest.TestCase):
    def test_all_profiles(self):
        for fmt,(uk,en,a,b) in profiles.items():
            with self.subTest(fmt=fmt):
                self.assertTrue(uk and en and a!=b)
                keys={'key1':'33','key2':'35','newKey':'27'}
                draft=dict(**keys,task='Порахуйте кількість заявок після кожної поставки.',
                    why='30+3=33, 33+2=35.',hint='Додайте другу партію до попереднього підсумку.',
                    new='Надійшло 20 заявок і ще 7. Скільки разом?',learningMinutes=4,
                    units='заявки',domainLimits='Дві партії',**{a:'example 1',b:'example 2'})
                self.assertEqual(check(draft,keys,[a,b]),[])
                for k in draft:
                    x=draft.copy()
                    del x[k]
                    self.assertTrue(check(x,keys,[a,b]),k)
                for k,v in [('task','Run scripts/build.cjs'),('why','Створи HTML'),
                            ('new',draft['task']),('hint','Очистіть таблицю замовлень'),
                            ('key1',100),('newKey',0),('learningMinutes',241)]:
                    self.assertTrue(check(dict(draft,**{k:v}),keys,[a,b]),k)
if __name__=='__main__':unittest.main()
