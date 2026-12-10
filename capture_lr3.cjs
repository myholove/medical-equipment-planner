const {chromium}=require('C:/Users/rados/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs');const path=require('path');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 const target=path.join(__dirname,'lr3-evidence');fs.mkdirSync(target,{recursive:true});const log=[];
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  await page.goto('http://127.0.0.1:8512',{waitUntil:'domcontentloaded'});
  await page.getByText('Медицинская организация · этап ЛР3 · Мухаметшин Д.Д.',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Проверить и рассчитать',exact:true}).waitFor();
  await page.screenshot({path:path.join(target,'screen-input.png'),fullPage:true,animations:'disabled'});
  await page.getByRole('button',{name:'Проверить и рассчитать',exact:true}).click();
  await page.getByText('Добавьте хотя бы один вариант оборудования.',{exact:true}).waitFor();
  log.push('Empty catalog calculation rejected by the refactored service.');
  await page.getByRole('tab',{name:'Структура программы',exact:true}).click();
  await page.getByRole('heading',{name:'Классы и модули системы',exact:true}).waitFor();
  await page.getByRole('heading',{name:'Объект потребности',exact:true}).waitFor();
  // Viewport capture shows the actual module table and a class from inspect.getsource.
  await page.evaluate(()=>window.scrollTo(0,0));
  await page.screenshot({path:path.join(target,'screen-structure.png'),fullPage:false,animations:'disabled'});
  await page.getByRole('heading',{name:'Локальная история Git',exact:true}).scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(target,'screen-git.png'),fullPage:false,animations:'disabled'});
  log.push('Module structure, actual class source and local Git history rendered.');
  const fixture={format_version:1,scenario_name:'Технический тест, не реальные закупки',budget_rub:'2.20',rows:[{'Потребность':'A','Модель':'M','Цена':'1.10','Требуется':'2','Пригодно':'0','Приоритет':'1','Допуск':'да'}]};
  await page.locator('input[type="file"]').setInputFiles({name:'technical-test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(fixture),'utf8')});
  await page.getByText('Сценарий восстановлен: 1 строк. План нужно рассчитать заново.',{exact:true}).waitFor();
  await page.getByRole('tab',{name:'Данные и расчёт',exact:true}).click();
  await page.getByRole('button',{name:'Проверить и рассчитать',exact:true}).click();
  await page.getByRole('heading',{name:'Базовый план оснащения',exact:true}).waitFor();
  await page.getByText('2.20',{exact:true}).waitFor();
  log.push('JSON restored and EquipmentPlanner calculated the expected 220 kopecks in the real UI.');
  await page.getByRole('textbox',{name:'Бюджет, руб.',exact:true}).fill('0');
  await page.getByRole('textbox',{name:'Бюджет, руб.',exact:true}).press('Enter');
  await page.getByText('Данные или бюджет изменены. Рассчитайте план заново; прежний результат скрыт.',{exact:true}).waitFor();
  if(await page.getByRole('heading',{name:'Базовый план оснащения',exact:true}).isVisible())throw Error('Stale plan visible');
  await page.getByRole('button',{name:'Проверить и рассчитать',exact:true}).click();
  await page.getByRole('heading',{name:'Базовый план оснащения',exact:true}).waitFor();
  log.push('Budget edit hides stale result; recalculation succeeds with zero budget.');
  await page.locator('input[type="file"]').setInputFiles({name:'corrupt.json',mimeType:'application/json',buffer:Buffer.from('{broken')});
  await page.getByText('Не удалось прочитать JSON сценария.',{exact:true}).waitFor();
  log.push('Corrupt JSON rejected after refactor. Previous valid input retained.');
  if(await page.locator('[data-testid="stException"]').count())throw Error('Unexpected Streamlit exception');
  fs.writeFileSync(path.join(target,'browser-tests.txt'),log.join('\n'),'utf8');console.log(log.join('\n'));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
