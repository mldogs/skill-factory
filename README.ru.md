# Skill Factory

[English](README.md) · **Русский**

Коллекция скиллов для Claude Code и Codex. Каждый скилл устанавливается отдельной папкой.

## Видео

<a href="examples/motion-storyteller/README.ru.md"><img align="right" width="124" src="examples/motion-storyteller/perspective/preview.ru.gif" alt="Поворот камеры открывает второго человека под балкой"></a>

### [Motion Storyteller](video/motion-storyteller/SKILL.md)

**Сюжетная 2D-инфографика с персонажами из простых линий.** Человечек замирает, камера поворачивается, и знакомый жест приобретает новый смысл. Характер героя читается по позе и движению. Свет отделяет силуэты от фона, счётчики реагируют на события, а в кадре остаются только нужные слова. Для объяснения процесса ту же роль может сыграть движущаяся схема.

Можно заказать сценарий по секундам, раскадровку или MP4 с редактируемыми исходниками. Язык, стиль и формат ролика задаются в запросе.

[Три анимации с исходниками](examples/motion-storyteller/README.ru.md) · [Сюжет](video/motion-storyteller/references/story.md) · [Сборка](video/motion-storyteller/references/render.md)

<br clear="right">

## Учебные материалы

Эти скиллы для Claude Code превращают книгу или видео в интерактивную HTML-страницу. Текст на русском с английской терминологией и переключателем RU/EN. Страница открывается локально без сервера, иллюстрации лежат рядом с HTML-файлом.

| Скилл | Вход | Выход |
| --- | --- | --- |
| [Book Deepdive](learning/book-deepdive/) | Название книги и автор | `books/<slug>/` с диаграммами, иллюстрациями, глоссарием, тестами и ответами на вопросы |
| [Podcast Deepdive](learning/podcast-deepdive/) | Ссылка на YouTube | `podcasts/<slug>/` с таймкодами глав, сверенными цитатами, карточками разногласий, глоссарием и ответами на вопросы |

Несколько агентов параллельно анализируют источник и проверяют факты друг за другом. Данные хранятся в `book.json` или `podcast.json`. После правки и проверки по JSON Schema страницу можно пересобрать скриптом на Python.

[Разбор доклада «Как построить AI-First компанию»](https://mldogs.github.io/skill-factory/examples/podcast-deepdive/ai-first-company/ai-first-company.html) · [Исходники](examples/podcast-deepdive/ai-first-company/)

## Установка

Клонируйте репозиторий рядом со своим проектом. Замените `your-project` именем папки проекта.

```sh
git clone https://github.com/mldogs/skill-factory
```

### Motion Storyteller

Для Codex скопируйте скилл в проект.

```sh
mkdir -p your-project/.agents/skills
cp -R skill-factory/video/motion-storyteller your-project/.agents/skills/
```

Для Claude Code замените `.agents` на `.claude` в обеих командах. Вызовите `$motion-storyteller` в Codex или `/motion-storyteller` в Claude Code.

> Покажи, почему длинная очередь к кассе иногда движется быстрее короткой. Дай зрителю выбрать, куда встать. Пусть всё будет понятно по жестам человечков, без диктора. Сначала покажи сценарий.

Для сборки MP4 нужны `uv`, `ffmpeg` с libx264 и AAC и `ffprobe`. Сценарий можно подготовить без них. Рендер работает локально без ключей API.

### Book Deepdive и Podcast Deepdive

```sh
mkdir -p your-project/.claude/skills
cp -R skill-factory/learning/book-deepdive your-project/.claude/skills/
cp -R skill-factory/learning/podcast-deepdive your-project/.claude/skills/
```

Для установки во все проекты сразу копируйте в `~/.claude/skills/`. После перезапуска Claude Code доступны команды `/book-deepdive` и `/podcast-deepdive`.

#### Зависимости учебных скиллов

- Claude Code с инструментом Workflow для анализа несколькими агентами.
- `uv` для запуска валидаторов `validate_book.py` и `validate_podcast.py` с зависимостью `jsonschema`.
- `yt-dlp` для загрузки субтитров подкастов.
- Для генерации иллюстраций можно добавить `.env` в корень проекта.

```dotenv
OPEN_ROUTER_API_KEY=sk-or-...
IMG_MODEL=google/gemini-3.1-flash-image-preview   # опционально
IMG_STYLE=...                                     # опционально, свой стиль
```

Сгенерированные иллюстрации кешируются между сборками. Без ключа остаются локальные SVG-диаграммы.

## Лицензия

[MIT](LICENSE)
