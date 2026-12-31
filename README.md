<div align="center">

# html-deck — HTML-презентации для Claude Code и Codex

**Скилл для создания и редактирования HTML-презентаций: агент готовит план, собирает слайды и проверяет текст и вёрстку.**

Один HTML-файл, сцена 1280×720, шесть тем со встроенными шрифтами.
Готовая дека открывается в браузере без интернета; PDF получается через печать.

[![Claude Code](https://img.shields.io/badge/Claude_Code-skill-1F8A70)](#установка)
[![Codex](https://img.shields.io/badge/Codex-skill-1F8A70)](#установка)
[![Release](https://img.shields.io/github/v/release/tonyprots/html-deck-skill?label=release&color=1F8A70)](https://github.com/tonyprots/html-deck-skill/releases/latest)
[![MIT](https://img.shields.io/badge/license-MIT-17201B)](LICENSE)

<img src="docs/media/preview.png" width="880" alt="Шесть слайдов из шаблона html-deck в теме «Клуб»: обложка, карточки с мазком кисти, таблица с обводкой от руки, круговая диаграмма, бенто итогов, четыре варианта">

<sub><a href="#быстрый-старт">Быстрый старт</a> · <a href="#установка">Другие способы установки</a> · <a href="#использование">Скрипты</a> · <a href="#темы">Темы</a> · <a href="#ограничения">Ограничения</a> · <a href="#english-summary">English summary</a></sub>

</div>

## Быстрый старт

Установите скилл из папки проекта через [skills CLI](https://github.com/vercel-labs/skills)
и выберите своего агента. Для этой команды нужны Node.js и npm; для скриптов скилла — Python 3.9+.

```bash
npx skills add tonyprots/html-deck-skill --skill html-deck
```

Затем попросите агента:

> Используй html-deck. Собери HTML-презентацию для команды по итогам квартала,
> на 10 минут. Сначала предложи план; после согласования собери деку.

Агент уточнит аудиторию и исходные материалы, предложит план, затем соберёт деку.
Откройте готовый HTML-файл в браузере. Стрелки и пробел листают слайды, F включает полный экран.
Для правки готовой презентации: «Используй html-deck, причеши эту деку» и путь к файлу.

Результат — HTML-презентация. PPTX скилл не создаёт. Текстовые правила рассчитаны на русский язык.

## Как скилл собирает презентацию

- **Заголовок называет, о чём слайд.** Тема, прямой вопрос («Как выглядит
  пайплайн») или описание устройства; вывод живёт в теле слайда. Над
  заголовком — крошка «Раздел / Тема», на перебивке — мостик к разделу.
  Подковырки, лозунги и выводы в заголовке агент убирает сам.
- **Правила из настоящих правок.** 47 пар «было → стало» и таблицы того,
  что снималось и почему, словами докладчика: «вывод убрать», «серые
  строчки чаще всего мешают», «пример выдуманный — замени реальным».
  На новой деке агент ищет такие же типы ошибок, дословные совпадения
  ему не нужны.
- **Сначала план текстом, потом вёрстка.** Агент спрашивает аудиторию,
  длительность и обязательные темы, затем пишет план по слайдам со всем
  текстом, примерами и источниками цифр. Верстать он начинает только после
  вашего «да». Так большие волны правок приходятся на план, пока
  переделывать дёшево.
- **Фиксированная сцена.** Слайд 1280×720 масштабируется целиком,
  сохраняя пропорции блоков. Перед показом на другом устройстве нужно проверить шрифты и переносы.
- **Одна проверка перед показом.** `check_deck.py` проверяет вёрстку, каждый шаг анимации
  и полноэкранный режим, ищет на слайдах служебные фразы. Окно браузера не открывается.
  Агент запоминает версию деки, которую вы уже видели, сверяет с ней следующую
  и называет пропавшие слайды, числа и кнопки.
- **Аудит вместо «мне кажется».** `audit-browser.js` измеряет все слайды и
  ловит наезды текста, зазоры меньше 8 px, элементы за краем слайда, контраст ниже нормы (и на
  полупрозрачных фонах тоже), кегль меньше 12 px, тёмные плашки в светлой деке,
  наложение кнопок на контент и забытую фавиконку из шаблона.
  `deck_text.py --lint` считает слова на каждом слайде, ловит обороты «не X, а Y» и
  собирает в список слова на латинице: залу может понадобиться их расшифровка.
- **Два режима.** «Собрать с нуля» из шаблона и «причесать» готовую деку.
  Во втором режиме агент делит находки на то, что правит сам, что показывает диффом и что
  оставляет вам в разделе «На решение автора». Продиктованное вами дословно
  он не переписывает.
- **Одна дека — один файл.** Шрифты темы вшиваются в HTML. Шаблон с темой
  работает без внешних загрузок; добавленные видео и другие внешние материалы нужно проверять отдельно.
- **Пульт с телефона.** `add-clicker.py` подшивает в деку блок, который
  листает слайды с телефона, показывает оглавление и гасит экран. Разметку
  деки блок не трогает. Нужен свой ретранслятор, см. «Ограничения».
- **Тема с характером.** «Клуб» вырос из настоящего доклада, где шрифты,
  маркер и пометки выбирались в несколько раундов сравнения: заголовки Wix
  Madefor Display, подписи капителью Geologica, мазок кисти лаймом под
  главным словом, красная обводка от руки вокруг цифры.

## Установка

Нужен агент с поддержкой `SKILL.md`. Python-скрипты используют только стандартную библиотеку.
Исключение — `check_deck.py` и скрипты, которые его запускают: им нужен [Playwright](https://playwright.dev/python/docs/intro) с Chromium.
Без Playwright вёрстку проверяют через браузер агента или в DevTools.

**Claude Code**, через маркетплейс плагинов:

```text
/plugin marketplace add tonyprots/html-deck-skill
/plugin install html-deck@tonyprots-html-deck
```

Если плагин уже стоит как `html-deck@tonyprots`, см. [«Плагин установлен до версии 1.2.2»](#плагин-установлен-до-версии-122).

**Claude Code и Codex:** команда skills CLI приведена в [быстром старте](#быстрый-старт).
Чтобы сначала посмотреть доступные скиллы без установки:

```bash
npx skills add tonyprots/html-deck-skill --list
```

**Вручную**, клоном и симлинком:

```bash
git clone https://github.com/tonyprots/html-deck-skill
mkdir -p ~/.claude/skills
ln -s "$PWD/html-deck-skill/skills/html-deck" ~/.claude/skills/html-deck
```

Для Codex создайте каталог `~/.agents/skills/` и поместите ссылку туда.
Если `html-deck` уже установлен, сначала проверьте существующую папку; эти команды её не заменяют.

### Обновление

В начале работы агент проверяет, не вышла ли новая версия. Если вышла, он спрашивает, обновить ли скилл,
и после вашего «да» сам выполняет команду, подходящую к способу установки:

| Как установлен | Команда |
|---|---|
| Плагин Claude Code | `claude plugin update html-deck@tonyprots-html-deck`, затем перезапустите Claude Code |
| skills CLI, в проекте | `npx skills update html-deck -p` |
| skills CLI, для всех проектов | `npx skills update html-deck -g` |
| Клон репозитория | `git pull --ff-only` в папке клона |

Проверка обновлений появилась в версии 1.2.0. Если у вас 1.0.0 или 1.1.0, один раз обновите скилл вручную командой из таблицы.
Скрипт `update_check.py` обращается к GitHub не чаще раза в неделю и узнаёт только номер последнего релиза. Сведений о деках он не отправляет.
Выключить проверку обновлений можно переменной окружения `HTML_DECK_NO_UPDATE_CHECK=1`.

#### Плагин установлен до версии 1.2.2

До версии 1.2.2 каталог плагинов назывался `tonyprots`, и так же назывались каталоги
[transcriber](https://github.com/tonyprots/transcriber-skill) и [cinematic-deck](https://github.com/tonyprots/cinematic-deck-skill).
Claude Code не подключает два каталога с одним именем, поэтому из трёх плагинов ставился только один. Теперь у каждого каталога своё имя.

Переустанавливать html-deck не нужно. Он остаётся в списке плагинов как `html-deck@tonyprots`, и два других ставятся рядом с ним.
Обновляет его прежняя команда:

```bash
claude plugin update html-deck@tonyprots
```

Команды с новым именем при такой установке не сработают. Чтобы перейти на новое имя, удалите старый каталог и поставьте плагин заново.
Вместе с каталогом удалится и сам html-deck, поэтому нужны все три команды:

```bash
claude plugin marketplace remove tonyprots
claude plugin marketplace add tonyprots/html-deck-skill
claude plugin install html-deck@tonyprots-html-deck
```

Если вы переносите `settings.json` на другой компьютер, замените в нём старое имя: в `extraKnownMarketplaces` ключ `tonyprots`
на `tonyprots-html-deck`, в `enabledPlugins` ключ `html-deck@tonyprots` на `html-deck@tonyprots-html-deck`. По старому имени плагин там не установится.

## Использование

Скрипты работают и без агента. После клонирования выполните команды **из корня репозитория**:

```bash
cd html-deck-skill

# создать локальный пример и встроить тему
cp skills/html-deck/assets/template.html example.html
python3 skills/html-deck/scripts/apply-theme.py example.html skills/html-deck/themes/club

# проверить текст примера
python3 skills/html-deck/scripts/deck_text.py example.html --lint
python3 skills/html-deck/scripts/deck_text.py example.html --lint --genre analytic

# проверить вёрстку, шаги анимации и полноэкранный режим (нужен Playwright)
python3 skills/html-deck/scripts/check_deck.py example.html

# необязательно: добавить блок пульта и запрет индексации
python3 skills/html-deck/scripts/add-clicker.py example.html --noindex -o public/deck.html
```

Откройте `example.html` в браузере. Пульту нужен отдельный ретранслятор, см. [ограничения](#ограничения).
Код выхода 1 у текстового линтера и `check_deck.py` означает найденные замечания: их нужно разобрать по контексту.

Аудит вёрстки лежит в [scripts/audit-browser.js](skills/html-deck/scripts/audit-browser.js). Его выполняют на открытой
деке при окне 1280×720: агент делает это через доступный браузерный инструмент, а
вручную можно вставить содержимое файла в консоль DevTools. Скрипт возвращает JSON со
списком слайдов и проблем.

Горячие клавиши деки: стрелки и пробел листают, F (или А в русской
раскладке) включает полный экран, `#s=N` в адресе открывает слайд N (счёт с нуля),
`?export=1` прячет кнопки и анимацию. Нужен PDF — печать из браузера с
`?export=1`, по слайду на страницу.

## Темы

<img src="docs/media/themes.png" width="880" alt="Один и тот же слайд с карточками и выводом в шести темах: Клуб, Тетрадь, Калька, Школа, Графит, Синька">

| Тема | Характер | Когда брать |
|---|---|---|
| `club` · Клуб | белая сцена, синий акцент, мазок кисти лаймом под главным словом, обводка от руки | по умолчанию: доклад, митап, внешнее выступление |
| `notebook` · Тетрадь | бумага в точку, зелёные чернила, блоки — вклеенные листы, вывод — лаймовый стикер | исследование, аналитика, стратегия |
| `draft` · Калька | чертёжная сетка, заголовки капсом, блоки — контуры, вывод — пунктирная рамка | архитектура, инженерный доклад |
| `school` · Школа | тетрадь в линейку с красным полем, вывод обведён красной ручкой | обучение, онбординг, лекция |
| `graphite` · Графит | тёмная: тёплый графит, лаймовый акцент | финансы, метрики, тёмный зал |
| `blueprint` · Синька | тёмная: чертёжный синий, жёлтые пометки | инженерия в тёмном зале |
| без темы | белый, глубокий зелёный акцент, антиква New York | тема не нужна или дека уйдёт в чужой шаблон |

Тема задаёт цвета, шрифты и форму блоков: у карточек, вывода
слайда и плиток бенто в каждой теме своя заливка, рамка, тень и скругление.
Шрифты распространяются по SIL OFL 1.1 и вшиваются в деку. Тёмные темы агент берёт только по
прямой просьбе.

Контраст каждой темы пересчитан: текст от 7:1, подписи и текст акцентом от
4,5:1, крупные числа и линии от 3:1. Свою корпоративную тему или тему
площадки, где вы выступаете, можно завести одной папкой с `theme.css`,
`logo.svg` и `THEME.md` (см. [создание темы](skills/html-deck/themes/README.md), за образец удобно взять `club`).

## Что внутри

Файлы скилла находятся в [`skills/html-deck/`](skills/html-deck/). Пути в таблице указаны относительно этой папки.

| Файл | Зачем |
|---|---|
| `SKILL.md` | 13 правил, два режима работы, приём правок |
| `assets/template.html` | каркас: сцена, токены, 15 типовых слайдов (обложка, перебивка, карточки в две колонки, карточки в три колонки, четыре карточки с лесенкой, матрица, таблица, таймлайн, квадраты, круговая, «Что забрать», бенто итогов, «Кто говорит», «Что сделать в первую очередь», «Спасибо») |
| `references/text-rules.md` | заголовок, лид, вывод, что вычёркивать, словарь, форматы чисел, 47 пар «было → стало» |
| `references/repeat-offenders.md` | что агент делал не так по нескольку раз; с этого начинается режим «причесать» |
| `references/layout-rules.md` | сцена, зазоры, карточки, цвет и контраст, характер темы, тема площадки, типографика |
| `references/components.md` | какой компонент под какое содержание |
| `references/process.md` | разбор правок, версии, порядок вычитки, проверка в браузере |
| `scripts/` | проверка перед показом, аудит вёрстки, линтер текста, наложение темы, пульт, проверка обновлений |
| `themes/` | шесть тем, шрифты к ним (SIL OFL 1.1) и как завести свою |

## Ограничения

- **Русский язык.** Правила текста, словарь, линтер и примеры написаны для
  русскоязычных дек. Вёрстка, темы и аудит от языка не зависят.
- **Антиква New York есть только на macOS.** На Windows и Linux дека без
  темы откатывается на Georgia с другой шириной, поэтому перед показом с чужого
  ноутбука проверьте переносы заголовков или возьмите любую тему: её шрифты
  вшиты в деку.
- **Пульту нужен ретранслятор.** Дека и телефон обмениваются командами
  через небольшой HTTP-сервис, который хранит последнюю команду. Ни его, ни
  страницы для телефона в скилле нет; протокол описан в шапке
  `assets/clicker.js`. Без пульта дека работает как обычно.
- **Конвейер вычитки опирается на соседние скиллы:** `anti-slop`,
  `humanizer-ru`, `editorial`, `design-auditor`. Если их нет, агент проходит
  эти шаги по правилам самого html-deck и пишет об этом в отчёте.
- **PPTX скилл не делает.** Результат — HTML. Если нужен редактируемый
  PPTX на корпоративном шаблоне, это отдельный инструмент.

## Лицензия

MIT для кода, шаблона и текстов скилла — см. [LICENSE](LICENSE). Шрифты в [`themes/_fonts/`](skills/html-deck/themes/_fonts/)
распространяются по SIL Open Font License 1.1, тексты лицензий лежат рядом.

---

## English summary

`html-deck` is a Claude Code / Codex skill that teaches a coding agent to
build presentation decks as single-file HTML: a fixed 1280×720 stage that
scales as a whole, one idea per slide, headlines that name the topic, and
no AI-slop styling. The rules come from hundreds of real edits a presenter
made on six real decks (47 before → after pairs, tables of what was
cut and why). The agent interviews you, writes the full slide-by-slide plan
as text for approval, and only then builds from the template. It can also
clean up an existing deck, sorting findings into fixes it makes, rewrites it
shows as a diff, and decisions it leaves to you. One pre-show
check (`check_deck.py`, needs Playwright) walks every slide and animation step and
lists what went missing since the version you last saw. It ships with a browser
layout audit (gaps under 8 px, overflow, WCAG contrast over translucent
fills, dark fills in a light deck, font size floor), a text linter (words
per slide, "not X but Y" swings, Latin terms), six themes with embedded OFL
fonts, each with its own card, callout and bento styling (the default "Club"
has a lime brush-stroke marker and a hand-drawn ring; two are dark), and a phone remote (bring your own relay). Output is HTML
only; print to PDF from the browser. The text rules are written for Russian-language decks; layout,
themes and audit are language-agnostic. Install with
`/plugin marketplace add tonyprots/html-deck-skill` and
`/plugin install html-deck@tonyprots-html-deck`, or
`npx skills add tonyprots/html-deck-skill --skill html-deck`. The agent checks
for a new release at most once a week and updates only with your consent. MIT license, by
[Anton Protsenko](https://tonyprots.ru).
