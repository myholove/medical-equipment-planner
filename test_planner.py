"""Технические фикстуры: не каталог реального оборудования и не апробация."""
import unittest
from planner import InputError,build_plan,money,read_csv,export_csv

def row(need='A',model='M',price='1.10',required='2',usable='0',priority='1',eligible='да'):
    return dict(zip(['Потребность','Модель','Цена','Требуется','Пригодно','Приоритет','Допуск'],[need,model,price,required,usable,priority,eligible]))

class PlannerTests(unittest.TestCase):
    def test_exact_money(self):
        p=build_plan([row()], '2.20');self.assertEqual(p['spent'],220);self.assertEqual(p['remaining'],0)
    def test_budget_partial(self):
        p=build_plan([row()], '1.50');self.assertEqual(p['rows'][0]['Включено'],1);self.assertEqual(p['remaining'],40)
    def test_no_deficit(self):
        self.assertEqual(build_plan([row(usable='5')],'100')['spent'],0)
    def test_reject_ineligible(self):
        self.assertEqual(build_plan([row(eligible='нет')],'100')['spent'],0)
    def test_cheapest_alternative(self):
        p=build_plan([row(model='expensive',price='50'),row(model='cheap',price='10')],'20')
        self.assertEqual(p['rows'][0]['Модель'],'cheap');self.assertEqual(p['spent'],2000)
    def test_priority(self):
        p=build_plan([row(need='A',priority='1'),row(need='B',priority='2')],'2.20')
        self.assertEqual(p['rows'][0]['Потребность'],'B');self.assertEqual(p['rows'][1]['Включено'],0)
    def test_inconsistent_need(self):
        with self.assertRaises(InputError):build_plan([row(),row(model='M2',required='3')],'100')
    def test_duplicates(self):
        with self.assertRaises(InputError):build_plan([row(),row()],'100')
    def test_invalid_values(self):
        for value in ['NaN','Infinity','-1','1.001','']:
            with self.subTest(value=value),self.assertRaises(InputError):money(value)
    def test_empty(self):
        with self.assertRaises(InputError):build_plan([],'10')
    def test_integer_validation(self):
        for value in ['1.5','NaN','-1']:
            with self.subTest(value=value),self.assertRaises(InputError):build_plan([row(required=value)],'10')
    def test_csv_roundtrip(self):
        self.assertEqual(read_csv(export_csv([row()])),[row()])
    def test_zero_budget(self):
        p=build_plan([row()],'0');self.assertEqual(p['spent'],0);self.assertEqual(p['rows'][0]['Отложено'],2)

if __name__=='__main__':unittest.main(verbosity=2)
