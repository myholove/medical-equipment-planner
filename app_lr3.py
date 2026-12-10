"""ЛР3: интерфейс над независимыми классами и модулями."""
import hashlib
import json
import platform
from decimal import Decimal
import pandas as pd
import streamlit as st
from validation import FIELDS, InputError, export_csv
from planning import EquipmentPlanner
import inspect
import subprocess
from pathlib import Path
from models import Need, PlanResult
from file_io import canonical_rows, export_xlsx, read_table_csv, read_xlsx, read_scenario, scenario_bytes

st.set_page_config(page_title='Планирование оснащения', page_icon='🏥', layout='wide')
state = st.session_state
for key, value in {'seed_rows': [], 'current_rows': [], 'revision': 0, 'budget': '0.00',
                   'scenario_name': 'План оснащения', 'last_import': None, 'import_message': ''}.items():
    if key not in state:
        state[key] = value
st.title('Планирование оснащения')
st.caption('Медицинская организация · этап ЛР3 · Мухаметшин Д.Д.')
st.sidebar.header('Сценарий')
uploaded = st.sidebar.file_uploader('Открыть таблицу или сценарий', type=['csv','xlsx','json'], max_upload_size=10)
if uploaded is not None:
    data = uploaded.getvalue()
    marker = hashlib.sha256(uploaded.name.encode() + data).hexdigest()
    if marker != state.last_import:
        try:
            suffix = uploaded.name.rsplit('.',1)[-1].lower()
            if suffix == 'json':
                scenario = read_scenario(data)
                rows = scenario['rows']
                state.budget = scenario['budget_rub']
                state.scenario_name = scenario['scenario_name']
                message = f'Сценарий восстановлен: {len(rows)} строк. План нужно рассчитать заново.'
            else:
                rows = read_table_csv(data) if suffix == 'csv' else read_xlsx(data)
                message = f'Таблица загружена: {len(rows)} строк.'
            state.seed_rows = rows
            state.current_rows = rows
            state.revision += 1
            state.pop('plan',None)
            state.import_message = message
            state.pop('import_error',None)
        except InputError as error:
            state.import_error = str(error)
            state.import_message = ''
        state.last_import = marker
if state.get('import_error'):
    st.sidebar.error(state.import_error)
    st.sidebar.caption('Предыдущая корректная таблица сохранена. Исправьте файл и откройте его повторно.')
elif state.import_message:
    st.sidebar.success(state.import_message)
name = st.sidebar.text_input('Название сценария',key='scenario_name')
budget = st.sidebar.text_input('Бюджет, руб.',key='budget')
st.sidebar.info('Базовый метод: приоритет потребности, затем минимальная цена. Оптимальность плана не гарантируется.')
data_tab,files_tab,algorithm_tab,structure_tab,about_tab = st.tabs(['Данные и расчёт','Файлы и сценарий','Алгоритм','Структура программы','О проекте'])
with data_tab:
    st.header('Каталог и потребности')
    st.write('Каждая строка — модель для указанной потребности. Цены должны быть приведены к сопоставимой комплектации и периоду.')
    c1,c2 = st.columns(2)
    c1.download_button('Пустой шаблон CSV',export_csv([]),file_name='equipment_template.csv',mime='text/csv')
    c2.download_button('Пустой шаблон XLSX',export_xlsx([]),file_name='equipment_template.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    if not state.seed_rows:
        st.info('Откройте собственный файл или добавьте записи ниже. Демонстрационные закупки не подставляются.')
    frame = pd.DataFrame(state.seed_rows,columns=FIELDS).astype('string')
    edited = st.data_editor(frame,num_rows='dynamic',hide_index=True,width='stretch',key=f'rows_{state.revision}')
    payload = edited.fillna('').to_dict('records')
    state.current_rows = payload
    st.caption('Требуется и Пригодно — целые количества. Приоритет — положительное целое число. Допуск — «да» либо «нет». Лишние пробелы в названиях удаляются при проверке.')
    fingerprint = hashlib.sha256(json.dumps([payload,budget],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    if st.button('Проверить и рассчитать',type='primary'):
        try:
            state.plan = (fingerprint,EquipmentPlanner().calculate(payload,budget).to_dict())
        except InputError as error:
            state.pop('plan',None)
            st.error(str(error))
    saved = state.get('plan')
    if saved and saved[0] != fingerprint:
        st.warning('Данные или бюджет изменены. Рассчитайте план заново; прежний результат скрыт.')
    elif saved:
        result = saved[1]
        st.subheader('Базовый план оснащения')
        st.caption(result['status'])
        a,b = st.columns(2)
        a.metric('Плановые расходы, руб.',f"{Decimal(result['spent']) / 100:,.2f}")
        b.metric('Остаток бюджета, руб.',f"{Decimal(result['remaining']) / 100:,.2f}")
        st.dataframe(pd.DataFrame(result['rows']),hide_index=True,width='stretch')
        x,y = st.columns(2)
        x.download_button('План CSV',export_csv(result['rows']),file_name='equipment_plan.csv',mime='text/csv')
        y.download_button('План XLSX',export_xlsx(result['rows']),file_name='equipment_plan.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
with files_tab:
    st.header('Сохранение и восстановление сценария')
    st.write('JSON сохраняет название, бюджет и проверенные исходные строки. Для восстановления откройте JSON в боковой панели. Сохранённый файл не содержит готового расчётного результата.')
    try:
        scenario_data = scenario_bytes(payload,budget,name)
        clean = canonical_rows(payload,allow_empty=True)
        st.download_button('Сохранить сценарий JSON',scenario_data,file_name='equipment_scenario.json',mime='application/json')
        a,b = st.columns(2)
        a.download_button('Текущая таблица CSV',export_csv(clean),file_name='equipment_catalog.csv',mime='text/csv')
        b.download_button('Текущая таблица XLSX',export_xlsx(clean),file_name='equipment_catalog.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        st.subheader('Структура сохраняемого файла')
        st.code(scenario_data.decode('utf-8'),language='json')
        if not payload:
            st.caption('Пустой сценарий можно сохранить как настройку. Для расчёта потребуется добавить оборудование.')
    except InputError as error:
        st.warning('Сначала исправьте данные для сохранения: ' + str(error))
with algorithm_tab:
    st.header('От входных данных к базовому плану')
    st.markdown('''1. Прочитать CSV, XLSX либо сценарий JSON.
2. Проверить структуру, типы и согласованность вариантов.
3. Нормализовать пробелы, денежные значения и признаки допуска.
4. Вычислить дефицит и упорядочить потребности по приоритету.
5. Выбрать минимальную цену среди допущенных моделей.
6. Вычислить целое количество в пределах бюджета и дефицита.
7. Независимо проверить расходы и количества.
8. Показать план и объяснения; выгрузить CSV/XLSX.''')
    st.warning('Автоматическая проверка характеристик и оптимизационный поиск ещё не реализованы. Допуск подтверждает пользователь.')
with structure_tab:
    st.header('Классы и модули системы')
    st.write('Один сервис расчёта используется веб-интерфейсом и консольным приложением. Загрузка файлов и отображение результата отделены от правил планирования.')
    st.dataframe(pd.DataFrame([
        {'Модуль':'models.py','Ответственность':'Offer, Need, PlanLine, PlanResult — неизменяемые объекты'},
        {'Модуль':'validation.py','Ответственность':'Проверка типов, денег, количества и согласованности'},
        {'Модуль':'planning.py','Ответственность':'EquipmentPlanner.calculate — формирование плана'},
        {'Модуль':'file_io.py','Ответственность':'Импорт и экспорт CSV, XLSX и JSON'},
        {'Модуль':'app_lr3.py / cli.py','Ответственность':'Веб-интерфейс и пакетный запуск одного сервиса'},
        {'Модуль':'planner.py','Ответственность':'Совместимость функций с ЛР1 и ЛР2'}
    ]),hide_index=True,width='stretch')
    st.subheader('Объект потребности')
    st.code(inspect.getsource(Need),language='python')
    st.subheader('Сервис формирования плана')
    st.code(inspect.getsource(EquipmentPlanner),language='python')
    st.subheader('Локальная история Git')
    try:
        history = subprocess.run(['git', 'log', '-4', '--format=%h %s'],
                                 cwd=Path(__file__).parent, capture_output=True,
                                 text=True, encoding='utf-8', timeout=3, check=True)
        st.code(history.stdout, language='text')
    except (OSError, subprocess.SubprocessError):
        st.info('История доступна после восстановления репозитория из project.bundle.')
    st.caption('Публикация на GitHub в текущей поставке ещё не выполнена.')
with about_tab:
    st.header('Тема ВКР')
    st.write('Разработка системы поддержки принятия решений при планировании оснащения медицинской организации оборудованием')
    st.subheader('Добавлено в ЛР3')
    st.write('Классы предметной области, независимый сервис расчёта, разделение модулей, консольный запуск и локальная история Git. Форматы данных ЛР2 сохранены.')
    st.subheader('Среда исполнения')
    import openpyxl
    st.json({'Python':platform.python_version(),'Streamlit':st.__version__,'pandas':pd.__version__,'openpyxl':openpyxl.__version__})
    st.caption('Результаты реальной апробации пока не заявляются.')
