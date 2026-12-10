"""ЛР2: файлы, строки, типы и восстановление входного сценария.

JSON содержит исходные данные, а не доверенный кэш результата.
Функции не записывают ничего в файловую систему сервера.
"""
import csv
import io
import json
from decimal import Decimal
from zipfile import ZipFile, BadZipFile
from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from validation import FIELDS, InputError, integer, money, normalize

MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 10000

def checked_size(data):
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise InputError('Файл должен быть не больше 10 МБ.')

def text(value):
    return ' '.join(str(value if value is not None else '').split())

def header_order(headers):
    normalized = [text(v).lstrip('\ufeff').casefold() for v in headers]
    expected = [n.casefold() for n in FIELDS]
    if len(normalized) != len(set(normalized)):
        raise InputError('В заголовке повторяется название столбца.')
    if sorted(normalized) != sorted(expected):
        raise InputError('Нужны столбцы: ' + ', '.join(FIELDS) + '.')
    return [normalized.index(name) for name in expected]

def canonical_rows(rows, allow_empty=False):
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise InputError('Ожидается список не более чем из 10000 строк.')
    if not rows:
        if allow_empty:
            return []
        raise InputError('Файл не содержит записей оборудования.')
    output = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise InputError(f'Строка {index}: состав полей не соответствует шаблону.')
        record = {
            'Потребность': text(row['Потребность']), 'Модель': text(row['Модель']),
            'Цена': format(Decimal(money(row['Цена'])) / 100, '.2f'),
            'Требуется': str(integer(row['Требуется'], 'Требуется')),
            'Пригодно': str(integer(row['Пригодно'], 'Пригодно')),
            'Приоритет': str(integer(row['Приоритет'], 'Приоритет', 1)),
            'Допуск': text(row['Допуск']).casefold(),
        }
        output.append(record)
    normalize(output)
    return output

def rows_from_values(headers, values):
    order = header_order(headers)
    records = []
    for number, row in enumerate(values, 2):
        if number > MAX_ROWS + 1:
            raise InputError('Для прототипа допускается не более 10000 строк.')
        if all(not text(v) for v in row):
            continue
        if len(row) != len(headers):
            raise InputError(f'Строка {number}: число полей не совпадает с заголовком.')
        records.append(dict(zip(FIELDS, [row[i] for i in order])))
    return canonical_rows(records)

def read_table_csv(data):
    checked_size(data)
    try:
        decoded = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise InputError('Сохраните CSV в кодировке UTF-8.') from None
    try:
        dialect = csv.Sniffer().sniff(decoded.splitlines()[0], delimiters=';,\t')
        reader = csv.reader(io.StringIO(decoded), dialect=dialect, strict=True)
        headers = next(reader)
        return rows_from_values(headers, reader)
    except (csv.Error, StopIteration, IndexError):
        raise InputError('CSV пуст или содержит некорректную структуру.') from None

def read_xlsx(data):
    checked_size(data)
    try:
        with ZipFile(io.BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 50 * 1024 * 1024:
                raise InputError('Распакованный XLSX слишком велик для прототипа.')
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=False, keep_links=False)
        try:
            sheet = workbook.worksheets[0]
            if sheet.max_row > MAX_ROWS + 1 or sheet.max_column != len(FIELDS):
                raise InputError('XLSX должен содержать 7 столбцов и не более 10000 записей.')
            values = []
            for row in sheet.iter_rows():
                if any(c.data_type == 'f' for c in row):
                    raise InputError('В XLSX обнаружена формула. Замените формулы подтверждёнными значениями.')
                values.append([c.value for c in row])
            return rows_from_values(values[0], values[1:])
        finally:
            workbook.close()
    except InputError:
        raise
    except (BadZipFile, InvalidFileException, KeyError, IndexError, ValueError, OSError):
        raise InputError('Не удалось прочитать XLSX. Используйте обычную книгу с таблицей на первом листе.') from None

def export_xlsx(rows, columns=None):
    headers = columns or (list(rows[0]) if rows else FIELDS)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Оборудование'
    sheet.append(headers)
    for row in rows:
        # All values are literal strings; formulas supplied as names are not executed.
        sheet.append([str(row.get(name, '')) for name in headers])
        for cell in sheet[sheet.max_row]:
            cell.data_type = 's'
    sheet.freeze_panes = 'A2'
    for column in sheet.columns:
        sheet.column_dimensions[column[0].column_letter].width = 23
    output = io.BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()

def scenario_bytes(rows, budget, name):
    cleaned = canonical_rows(rows, allow_empty=True)
    label = text(name)
    if not label or len(label) > 120:
        raise InputError('Название сценария должно содержать от 1 до 120 символов.')
    obj = {'format_version': 1, 'scenario_name': label,
           'budget_rub': format(Decimal(money(budget)) / 100, '.2f'), 'rows': cleaned}
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False).encode('utf-8')

def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InputError('JSON содержит повторяющийся ключ: ' + key)
        obj[key] = value
    return obj

def reject_constant(value):
    raise InputError('JSON содержит недопустимое числовое значение: ' + value)

def read_scenario(data):
    checked_size(data)
    try:
        obj = json.loads(data.decode('utf-8-sig'), object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise InputError('Не удалось прочитать JSON сценария.') from None
    expected = {'format_version', 'scenario_name', 'budget_rub', 'rows'}
    if not isinstance(obj, dict) or set(obj) != expected:
        raise InputError('Структура JSON не соответствует формату сценария.')
    if type(obj['format_version']) is not int or obj['format_version'] != 1:
        raise InputError('Версия формата сценария не поддерживается.')
    if not isinstance(obj['scenario_name'], str):
        raise InputError('Название сценария должно быть строкой.')
    # Reuse the save validator; imported results are never accepted as computed plans.
    return json.loads(scenario_bytes(obj['rows'], obj['budget_rub'], obj['scenario_name']))
