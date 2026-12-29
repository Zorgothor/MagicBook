import type { Page } from "@playwright/test";

/** Очищает IndexedDB (изоляция между тестами). */
export async function clearData(page: Page): Promise<void> {
  await page.goto("/");
  await page.evaluate(
    () =>
      new Promise<void>((resolve) => {
        const request = indexedDB.deleteDatabase("magicbook");
        request.onsuccess = () => resolve();
        request.onerror = () => resolve();
        request.onblocked = () => resolve();
      }),
  );
  await page.reload();
}

export async function openApp(page: Page): Promise<void> {
  await page.goto("/");
}

/** Переключает раздел через гамбургер-меню. */
export async function navigateTo(page: Page, label: string): Promise<void> {
  await page.locator('[aria-label="Разделы"]').click();
  await page.locator(".nav-chip").getByText(label, { exact: true }).click();
}

// ---------- Мок каталога dnd.su ----------

const SPELLS_LIST = `<script>window.LIST = {"cards":[` +
  `{"title":"Огненный шар","level":"3","link":"/spells/205-fireball/","item_prefix":1},` +
  `{"title":"Призыв высшего демона","level":"5","link":"/spells/500-summon/","item_prefix":1},` +
  `{"title":"Свет","level":"Заговор","link":"/spells/307-light/","item_prefix":0}` +
  `]}</script>`;

const FIREBALL_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<ul class="params">` +
  `<li><strong>Уровень:</strong> 3 уровень</li>` +
  `<li><strong>Школа:</strong> Воплощение</li>` +
  `</ul>` +
  `<div itemprop="description">` +
  `<p>Яркий луч устремляется к цели. Урон 8к6 огнём.</p>` +
  `</div>` +
  `</div><div class="card__footer"></div>`;

const LIGHT_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<div itemprop="description"><p>Предмет светится ярким светом.</p></div>` +
  `</div><div class="card__footer"></div>`;

const SUMMON_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<div itemprop="description">` +
  `<p>Вы призываете <a href="/bestiary/70-manes/">существо</a>. ` +
  `Подходят <a href="https://dnd.su/bestiary/?search=&kind=демон&type=31&danger=10%7C11%7C12%7C13%7C14%7C15%7C16%7C17%7C18" target="_blank">5 или ниже</a>.</p>` +
  `</div>` +
  `</div><div class="card__footer"></div>`;

const BESTIARY_PAGE = `<form>` +
  `<select name="size" data-list='[{"list":[{"value":"M","title":"Средний"},{"value":"S","title":"Маленький"}]}]'></select>` +
  `<select name="type" data-list='[{"list":[{"value":"F","title":"Исчадие"},{"value":"G","title":"Гуманоид"},{"value":"31","title":"Исчадие"}]}]'></select>` +
  `<select name="danger" data-list='[{"list":[{"value":"1","title":"1/4"},{"value":"10","title":"0  - 0 опыта"},{"value":"11","title":"1/8  - 25 опыта"},{"value":"12","title":"1/4  - 50 опыта"},{"value":"13","title":"1/2  - 100 опыта"},{"value":"14","title":"1  - 200 опыта"},{"value":"15","title":"2  - 450 опыта"},{"value":"16","title":"3  - 700 опыта"},{"value":"17","title":"4  - 1100 опыта"},{"value":"18","title":"5  - 1800 опыта"}]}]'></select>` +
  `</form>`;

const BESTIARY_LIST = `<div class='col list-item__beast' data-id='70' data-letter='м'>` +
  `<div class='list-item-title'>Манес</div>` +
  `<a href='/bestiary/70-manes/'>Манес</a>` +
  `<div class='list-mark__danger'>[<span>1/4</span>]</div>` +
  `</div>` +
  `<div class='col list-item__beast' data-id='71' data-letter='г'>` +
  `<div class='list-item-title'>Гоблин</div>` +
  `<a href='/bestiary/71-goblin/'>Гоблин</a>` +
  `<div class='list-mark__danger'>[<span>1/4</span>]</div>` +
  `</div>` +
  `<div class='col list-item__beast' data-id='72' data-letter='в'>` +
  `<div class='list-item-title'>Высший демон</div>` +
  `<a href='/bestiary/72-demon/'>Высший демон</a>` +
  `<div class='list-mark__danger'>[<span>5</span>]</div>` +
  `</div>` +
  `<script>window.filterItems = {"70":{"size":["M"],"type":["F"]},"71":{"size":["S"],"type":["G"]},"72":{"size":["M"],"type":["F"]}};</script>`;

const MANES_PAGE = `<h1>Манес</h1>` +
  `<div class="card__body new-article" itemprop="articleBody">` +
  `<ul class="params">` +
  `<li class='size-type-alignment'>Маленькое исчадие, хаотично-злое</li>` +
  `<li class='abilities'>` +
  `<div class='stat' title='Сила'><div>Сил</div><div>10 (<strong>+0</strong>)</div></div>` +
  `<div class='stat' title='Ловкость'><div>Лов</div><div>9 (<strong>-1</strong>)</div></div>` +
  `</li>` +
  `<li><strong>Хиты:</strong> 9 (2к8)</li>` +
  `<li class='subsection'><div><p>Демон Манес атакует когтями. ` +
  `См. <a href="/spells/307-light/">Свет</a> и ` +
  `<a href="/items/2337-abracadabrus/">Абракадабрус</a>.</p></div></li>` +
  `</ul>` +
  `</div><div class="card__footer"></div>`;

const GOBLIN_PAGE = `<h1>Гоблин</h1>` +
  `<div class="card__body new-article" itemprop="articleBody">` +
  `<ul class="params">` +
  `<li class='size-type-alignment'>Маленький гуманоид, нейтрально-злой</li>` +
  `<li><strong>Хиты:</strong> 7 (2к6)</li>` +
  `<li class='subsection'><div><p>Гоблин атакует.</p></div></li>` +
  `</ul>` +
  `</div><div class="card__footer"></div>`;

const DEMON_PAGE = `<h1>Высший демон</h1>` +
  `<div class="card__body new-article" itemprop="articleBody">` +
  `<ul class="params">` +
  `<li class='size-type-alignment'>Среднее исчадие, хаотично-злое</li>` +
  `<li><strong>Хиты:</strong> 50 (10к8)</li>` +
  `<li class='subsection'><div><p>Высший демон атакует.</p></div></li>` +
  `</ul>` +
  `</div><div class="card__footer"></div>`;

const ITEMS_PAGE = `<form>` +
  `<select name="type" data-list='[{"list":[{"value":"W","title":"Чудесный предмет"},{"value":"J","title":"Кольцо"},{"value":"8","title":"Зелье"}]}]'></select>` +
  `<select name="quality" data-list='[{"list":[{"value":"R","title":"Редкий"},{"value":"U","title":"Обычный"}]}]'></select>` +
  `<select name="attunement" data-list='[{"list":[{"value":"A","title":"Требуется настройка"},{"value":"N","title":"Не требуется настройка"}]}]'></select>` +
  `</form>`;

const ITEMS_LIST = `<div class='col list-item__spell for_filter' data-id='2337' data-letter='а'>` +
  `<div class='list-item-title'>Абракадабрус</div>` +
  `<a href='/items/2337-abracadabrus/'>Абракадабрус</a>` +
  `</div>` +
  `<div class='col list-item__spell for_filter' data-id='2338' data-letter='к'>` +
  `<div class='list-item-title'>Кольцо переменной редкости</div>` +
  `<a href='/items/2338-varying/'>Кольцо переменной редкости</a>` +
  `</div>` +
  `<div class='col list-item__spell for_filter' data-id='2339' data-letter='о'>` +
  `<div class='list-item-title'>Обычное кольцо</div>` +
  `<a href='/items/2339-ring/'>Обычное кольцо</a>` +
  `</div>` +
  `<div class='col list-item__spell for_filter' data-id='2340' data-letter='з'>` +
  `<div class='list-item-title'>Зелье лечения</div>` +
  `<a href='/items/2340-healing-potion/'>Зелье лечения</a>` +
  `</div>` +
  `<script>window.filterItems = {"2337":{"type":["W"],"quality":["R"],"attunement":["A"]},"2338":{"type":["J"],"quality":["R"],"attunement":["N"]},"2339":{"type":["J"],"quality":["U"],"attunement":["N"]},"2340":{"type":["8"],"quality":["U"],"attunement":["N"]}};\n\t\tconsole.log("piece");</script>`;

const ITEM_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<div itemprop="description">` +
  `<p>Чудесный предмет. Палочка имеет 7 зарядов.</p>` +
  `<p>См. <a href="/spells/205-fireball/">Огненный шар</a> и ` +
  `<a href="/bestiary/70-manes/">Манес</a>.</p>` +
  `</div>` +
  `</div><div class="card__footer"></div>`;

const VARYING_ITEM_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<ul class="params"><li class='size-type-alignment'>Редкость варьируется</li></ul>` +
  `<div itemprop="description"><p>Варианты: (Обычный) (Редкий) (Легендарный).</p></div>` +
  `</div><div class="card__footer"></div>`;

const RING_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<div itemprop="description"><p>Простое кольцо без зарядов.</p></div>` +
  `</div><div class="card__footer"></div>`;

const POTION_PAGE = `<div class="card__body new-article" itemprop="articleBody">` +
  `<div itemprop="description"><p>Зелье лечения восстанавливает 2к4+2 хитов.</p></div>` +
  `</div><div class="card__footer"></div>`;

/** Перехватывает запросы к dnd.su и возвращает фиктивный каталог. */
export async function mockDnd(page: Page): Promise<void> {
  await page.route(/https?:\/\/(dnd\.su|5e14\.dnd\.su)\/.*/, (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    let body = "";

    if (path === "/piece/spells/index-list/") body = SPELLS_LIST;
    else if (path === "/spells/205-fireball/") body = FIREBALL_PAGE;
    else if (path === "/spells/307-light/") body = LIGHT_PAGE;
    else if (path === "/spells/500-summon/") body = SUMMON_PAGE;
    else if (path === "/bestiary/") {
      body = url.searchParams.has("kind")
        ? BESTIARY_LIST
        : BESTIARY_PAGE;
    } else if (path === "/piece/bestiary/index-list/") body = BESTIARY_LIST;
    else if (path === "/bestiary/70-manes/") body = MANES_PAGE;
    else if (path === "/bestiary/71-goblin/") body = GOBLIN_PAGE;
    else if (path === "/bestiary/72-demon/") body = DEMON_PAGE;
    else if (path === "/items/") body = ITEMS_PAGE;
    else if (path === "/piece/items/index-list/") body = ITEMS_LIST;
    else if (path === "/items/2337-abracadabrus/") body = ITEM_PAGE;
    else if (path === "/items/2338-varying/") body = VARYING_ITEM_PAGE;
    else if (path === "/items/2339-ring/") body = RING_PAGE;
    else if (path === "/items/2340-healing-potion/") body = POTION_PAGE;

    if (!body) {
      return route.fulfill({ status: 404, body: "not found" });
    }
    return route.fulfill({
      status: 200,
      contentType: "text/html; charset=UTF-8",
      body,
    });
  });
}
