"""Пакетный запуск того же сервиса расчёта без браузера."""
import argparse
import json
from pathlib import Path
from file_io import checked_size, read_table_csv, read_xlsx, read_scenario
from planning import EquipmentPlanner
from validation import InputError


def main(argv=None):
    parser = argparse.ArgumentParser(description='Базовый план оснащения из CSV, XLSX или JSON')
    parser.add_argument('input', type=Path)
    parser.add_argument('--budget', help='Бюджет в рублях; обязателен для CSV/XLSX')
    parser.add_argument('--output', type=Path, required=True, help='Новый JSON-файл результата')
    args = parser.parse_args(argv)
    try:
        if args.input.stat().st_size > 10 * 1024 * 1024:
            raise InputError('Файл должен быть не больше 10 МБ.')
        data = args.input.read_bytes()
        checked_size(data)
        suffix = args.input.suffix.casefold()
        if suffix == '.json':
            scenario = read_scenario(data)
            rows = scenario['rows']
            budget = args.budget if args.budget is not None else scenario['budget_rub']
        elif suffix in {'.csv', '.xlsx'}:
            if args.budget is None:
                raise InputError('Для таблицы укажите --budget.')
            rows = read_table_csv(data) if suffix == '.csv' else read_xlsx(data)
            budget = args.budget
        else:
            raise InputError('Поддерживаются только CSV, XLSX и JSON.')
        result = EquipmentPlanner().calculate(rows, budget)
        serialized = json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
        # Exclusive creation protects existing files and the original input.
        with args.output.open('x', encoding='utf-8') as stream:
            stream.write(serialized)
    except (InputError, OSError) as error:
        parser.exit(2, f'Ошибка: {error}\n')
    print(f'План записан. Позиций: {len(result.lines)}; расходы: {result.spent} коп.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
