"""Технические проверки ЛР2; фикстуры не являются реальными закупками."""
import io
import json
import unittest
from openpyxl import Workbook
from planner import FIELDS,InputError,export_csv,money,normalize
from file_io import canonical_rows,read_table_csv,read_xlsx,export_xlsx,scenario_bytes,read_scenario
from test_planner import row

def workbook_bytes(values):
    w=Workbook();s=w.active
    for r in values:s.append(r)
    b=io.BytesIO();w.save(b);w.close();return b.getvalue()

class FileTests(unittest.TestCase):
    def test_csv_roundtrip(self):
        self.assertEqual(read_table_csv(export_csv([row()])),[row()])
    def test_header_order_spaces_case(self):
        fields=list(reversed(FIELDS));data=(';'.join(' '+x.upper()+' ' for x in fields)+'\n'+';'.join(row()[x] for x in fields)+'\n').encode()
        self.assertEqual(read_table_csv(data),[row()])
    def test_duplicate_headers(self):
        with self.assertRaises(InputError):read_table_csv((';'.join(['Цена']*7)+'\n'+';'.join(['1']*7)).encode())
    def test_wrong_columns(self):
        with self.assertRaises(InputError):read_table_csv('x;y\na;b'.encode())
    def test_encoding(self):
        with self.assertRaises(InputError):read_table_csv('Потребность'.encode('cp1251'))
    def test_empty_csv(self):
        with self.assertRaises(InputError):read_table_csv(b'')
    def test_csv_missing_cell(self):
        with self.assertRaises(InputError):read_table_csv((';'.join(FIELDS)+'\nA;M;1;2;0;1\n').encode())
    def test_csv_quote_and_semicolon(self):
        r=row(model='M; 2')
        self.assertEqual(read_table_csv(export_csv([r])),[r])
    def test_names_and_nbsp_price(self):
        r=row(need='  Отделение\t А  ',model='  Модель   1  ',price='1\u00a0234,50',eligible=' ДА ')
        c=canonical_rows([r])[0]
        self.assertEqual(c['Потребность'],'Отделение А');self.assertEqual(c['Модель'],'Модель 1')
        self.assertEqual(c['Цена'],'1234.50');self.assertEqual(c['Допуск'],'да')
    def test_duplicates_after_cleanup(self):
        with self.assertRaises(InputError):normalize([row(model='Модель 1'),row(model='  модель   1 ')])
    def test_xlsx_roundtrip(self):
        self.assertEqual(read_xlsx(export_xlsx([row()])),[row()])
    def test_xlsx_numbers(self):
        values=['A','M',1.1,2,0,1,'да']
        self.assertEqual(read_xlsx(workbook_bytes([FIELDS,values])),[row()])
    def test_xlsx_formula(self):
        values=['A','M','=1+1',2,0,1,'да']
        with self.assertRaises(InputError):read_xlsx(workbook_bytes([FIELDS,values]))
    def test_xlsx_corrupt(self):
        with self.assertRaises(InputError):read_xlsx(b'not excel')
    def test_xlsx_literal_name(self):
        r=row(model='=HYPERLINK("x")')
        self.assertEqual(read_xlsx(export_xlsx([r])),[r])
    def test_scenario_roundtrip(self):
        s=read_scenario(scenario_bytes([row()],'2,20','  Проверка   сценария '))
        self.assertEqual(s['rows'],[row()]);self.assertEqual(s['budget_rub'],'2.20');self.assertEqual(s['scenario_name'],'Проверка сценария')
    def test_scenario_empty(self):
        self.assertEqual(read_scenario(scenario_bytes([],'0','Настройка'))['rows'],[])
    def test_json_duplicate_key(self):
        with self.assertRaises(InputError):read_scenario(b'{"format_version":1,"format_version":1}')
    def test_json_nan(self):
        with self.assertRaises(InputError):read_scenario(b'{"x":NaN}')
    def test_json_wrong_version(self):
        s=json.loads(scenario_bytes([row()],'2','S'));s['format_version']=True
        with self.assertRaises(InputError):read_scenario(json.dumps(s).encode())
    def test_json_untrusted_results(self):
        s=json.loads(scenario_bytes([row()],'2','S'));s['plan']={'spent':0}
        with self.assertRaises(InputError):read_scenario(json.dumps(s).encode())
    def test_bad_rows_type(self):
        with self.assertRaises(InputError):canonical_rows({})
    def test_blank_scenario_name(self):
        with self.assertRaises(InputError):scenario_bytes([],'0',' ')
    def test_invalid_budget(self):
        with self.assertRaises(InputError):scenario_bytes([row()],'NaN','S')

if __name__=='__main__':unittest.main(verbosity=2)
