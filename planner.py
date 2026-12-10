"""Базовый алгоритм ЛР1. Приоритет потребности, затем минимальная цена.

Это детерминированная эвристика, а не оптимизационный решатель.
Деньги представлены целыми копейками. Вход не содержит данных пациентов.
"""
from decimal import Decimal, InvalidOperation
import csv
import io

FIELDS = ['Потребность', 'Модель', 'Цена', 'Требуется', 'Пригодно', 'Приоритет', 'Допуск']

class InputError(ValueError):
    pass

def money(value):
    try:
        number = Decimal(''.join(str(value).split()).replace(',', '.'))
    except InvalidOperation:
        raise InputError('Укажите сумму числом.') from None
    if not number.is_finite() or number < 0 or number > Decimal('1000000000000'):
        raise InputError('Сумма должна быть конечной, неотрицательной и не больше 10¹² рублей.')
    if number != number.quantize(Decimal('.01')):
        raise InputError('В сумме допускается не более двух знаков после запятой.')
    return int(number * 100)

def integer(value, name, minimum=0):
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        raise InputError(f'{name}: требуется целое число.') from None
    if not number.is_finite() or number != number.to_integral_value() or not minimum <= number <= 1000000:
        raise InputError(f'{name}: укажите целое число от {minimum} до 1000000.')
    return int(number)

def read_csv(data):
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise InputError('Сохраните CSV в кодировке UTF-8.') from None
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=';,\t')
        reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    except csv.Error:
        raise InputError('Не удалось определить разделитель CSV.') from None
    if reader.fieldnames != FIELDS:
        raise InputError('Столбцы CSV должны соответствовать скачанному шаблону и идти в том же порядке.')
    rows = list(reader)
    if len(rows) > 10000:
        raise InputError('Для прототипа допускается не более 10000 строк.')
    return rows

def normalize(rows):
    if not rows:
        raise InputError('Добавьте хотя бы один вариант оборудования.')
    needs, seen = {}, set()
    for index, row in enumerate(rows, 1):
        try:
            need = ' '.join(str(row.get('Потребность', '') or '').split())
            model = ' '.join(str(row.get('Модель', '') or '').split())
            if not need or not model:
                raise InputError('Нужны название потребности и модель.')
            if len(need) > 200 or len(model) > 200:
                raise InputError('Названия не должны превышать 200 символов.')
            key = (need.casefold(), model.casefold())
            if key in seen:
                raise InputError('Повторяется модель для одной потребности.')
            seen.add(key)
            required = integer(row.get('Требуется'), 'Требуется')
            usable = integer(row.get('Пригодно'), 'Пригодно')
            priority = integer(row.get('Приоритет'), 'Приоритет', 1)
            price = money(row.get('Цена'))
            if price == 0:
                raise InputError('Цена единицы должна быть больше нуля.')
            flag = str(row.get('Допуск', '')).strip().casefold()
            if flag not in {'да', 'нет'}:
                raise InputError('Допуск должен иметь значение «да» либо «нет».')
            signature = (required, usable, priority)
            item = needs.setdefault(need.casefold(), {'name': need, 'signature': signature, 'offers': []})
            if item['signature'] != signature:
                raise InputError('У вариантов одной потребности должны совпадать количества и приоритет.')
            item['offers'].append({'model': model, 'price': price, 'eligible': flag == 'да'})
        except InputError as error:
            raise InputError(f'Строка {index}: {error}') from None
    return needs

def build_plan(rows, budget):
    limit = money(budget)
    needs = normalize(rows)
    remainder = limit
    result = []
    for need in sorted(needs.values(), key=lambda n: (-n['signature'][2], n['name'].casefold())):
        required, usable, priority = need['signature']
        deficit = max(required - usable, 0)
        allowed = sorted((o for o in need['offers'] if o['eligible']), key=lambda o: (o['price'], o['model'].casefold()))
        quantity, cost, model, reason = 0, 0, '', ''
        if deficit == 0:
            reason = 'Потребность покрыта имеющимся пригодным оборудованием.'
        elif not allowed:
            reason = 'Нет вариантов с подтверждённым допуском.'
        else:
            offer = allowed[0]
            model = offer['model']
            quantity = min(deficit, remainder // offer['price'])
            cost = quantity * offer['price']
            remainder -= cost
            reason = 'Выбрана минимальная цена среди допущенных моделей.'
            if quantity < deficit:
                reason += ' Бюджета недостаточно для полного покрытия.'
        result.append({'Потребность': need['name'], 'Приоритет': priority, 'Дефицит': deficit,
                       'Модель': model, 'Включено': quantity, 'Отложено': deficit - quantity,
                       'Стоимость, руб.': format(Decimal(cost) / 100, '.2f'), 'Объяснение': reason})
    # Independent checks of arithmetic and quantity invariants.
    spent = sum(money(r['Стоимость, руб.']) for r in result)
    if spent > limit or spent + remainder != limit:
        raise RuntimeError('Нарушена проверка бюджета.')
    if any(not 0 <= r['Включено'] <= r['Дефицит'] or r['Отложено'] != r['Дефицит'] - r['Включено'] for r in result):
        raise RuntimeError('Нарушена проверка количества.')
    return {'rows': result, 'spent': spent, 'remaining': remainder,
            'status': 'Базовый план; оптимальность не доказана'}

def export_csv(rows):
    buffer = io.StringIO(newline='')
    names = list(rows[0]) if rows else FIELDS
    writer = csv.DictWriter(buffer, fieldnames=names, delimiter=';')
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode('utf-8-sig')
