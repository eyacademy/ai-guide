import html, re
from urllib.parse import urlparse

def dom(u):
    d = urlparse(u).netloc.replace("www.", "")
    p = urlparse(u).path.strip("/")
    return d + ("/" + p if p and len(d + p) < 26 and p.count("/") == 0 else "")

import json, os
BASE = globals().get("BASE") or ""
T = globals().get("T") or (lambda x: x)
LOGO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cardlogos.json"), encoding="utf-8"))


def logo(name, cls="cl", size=20):
    f = LOGO.get(name)
    return f'<img class="{cls}" src="{BASE}logos/{f}" width="{size}" height="{size}" alt="" loading="lazy">' if f else ""


def card(name, desc, url, tag=None, gray=False, small=None):
    t = f'<span class="tag{" g" if gray else ""}">{T(tag)}</span>' if tag else ""
    return (f'<a class="card" href="{url}" target="_blank" rel="noopener"><b>{logo(name)}{T(name)}{t}</b>'
            f'<p>{T(desc)}</p><small>{small or dom(url)}</small></a>')

def grid(items):
    return '<div class="grid">\n' + "\n".join(card(*i) if isinstance(i, tuple) else i for i in items) + "\n</div>"

# Link rows get the logo of the product they lead to; otherwise the vendor's.
ROW_LOGO = [("Notebook", "Gemini Notebook"), ("Labs", "Google Labs"), ("AI Studio", "Google AI Studio"), ("Claude Code", "Claude Code"),
            ("Codex", "Codex"), ("Copilot Chat", "Copilot"), ("Личный Copilot", "Copilot"), ("Higgsfield", "Higgsfield")]


def links(items, brand=None):
    def row(t):
        key = next((k for w, k in ROW_LOGO if w in t), brand)
        return logo(key, "ll", 16) if key else ""
    return '<ul class="links">' + "".join(
        f'<li><a href="{u}" target="_blank" rel="noopener"><em>{row(t)}{T(t)}</em> <span>{s}</span></a></li>' for t, u, s in items) + "</ul>"

MODELS = globals().get("MODELS") or {}


def models(creator, fallback, n=4):
    return (MODELS.get(creator) or fallback)[:n]


def model(creator, fallback):
    return models(creator, [fallback], 1)[0]


# Pictures, video and sound: names come from the Artificial Analysis arenas, newest version wins.
MEDIA = globals().get("MEDIA") or {}
EXTRA = globals().get("EXTRA") or {}


# Speed and resolution variants of the same model: "Veo 3.1 Fast", "Kling 3.0 1080p".
VARIANT = re.compile(r"\s+(sunburst|flare|fast|lite|mini|turbo|flex|klein|quality|preview|beta|\d{3,4}p)\b.*$", re.I)


def _ver(name):
    return tuple(float(x) for x in re.findall(r"\d+(?:\.\d+)?", name)) or (0,)


def media(kind, pattern, fallback):
    """Newest model of a line: latest version, plainest name, best place in the arena."""
    hits = [n for n in MEDIA.get(kind) or [] if re.search(pattern, n, re.I)]
    if hits:
        top = max(_ver(n) for n in hits)
        same = [n for n in hits if _ver(n) == top]
        name = min(same, key=lambda n: (len(n.split()), hits.index(n)))
        at = re.search(pattern, name, re.I)          # drop a hosting prefix: "Dreamina Seedance 2.5"
        name = VARIANT.sub("", name[at.start():] if at else name)
        if fallback and _ver(fallback) > top:        # the arena lags behind a release we already know of
            name = fallback
    else:
        name = fallback
    if fallback and fallback in LOGO:
        LOGO.setdefault(name, LOGO[fallback])
    return name


def retitle(old, new):
    """A card keeps its logo when a new model version changes its title."""
    if old in LOGO:
        LOGO.setdefault(new, LOGO[old])
    return new


def place(kind, pattern, what, default=""):
    """«первое место в рейтинге видео …», пусто за пределами топ-5."""
    for i, n in enumerate(MEDIA.get(kind) or [], 1):
        if re.search(pattern, n, re.I):
            return Tpl("первое место в рейтинге {what} Artificial Analysis", what=what) if i == 1 else (
                Tpl(f"{i}-е место в рейтинге {{what}} Artificial Analysis", what=what) if i <= 5 else "")
    return default


def placed(head, p, tail):
    """A sentence with a place in a rating put in, or without it when the model is outside the top five."""
    return Tpl(head + ", {p}" + tail, p=p) if p else head + tail


# Plans and data policy per assistant: shown in its own tab and in the comparison table below.
PLAN_ROWS = [("ChatGPT", "Free, Go $8, Plus $20, Pro от $100", "Да, отключается", "Business $20–25"),
             ("Claude", "Free, Pro $20, Max $100, Ultra $200", "По согласию пользователя; хранение до 5 лет", "Team $20–25"),
             ("Gemini", "Free, AI Plus $5, AI Pro $20, Ultra от $100", "Да, отключается", "Gemini Team $20–25 или Google Workspace от $7, Gemini включён"),
             ("Copilot", "Free, Microsoft 365 Personal $10, Premium $20, Pro $100", "Нет (в новом приложении)",
              "Copilot Chat бесплатно с M365, Microsoft 365 Copilot $21–30; с декабря 2026 можно без лицензии M365")]
PRIVACY = {
    "ChatGPT": "Settings → Data controls → выключить «Improve the model for everyone». Временные чаты не используются для обучения.",
    "Claude": "Settings → Privacy → выключить «Help improve Claude». Чаты в режиме инкогнито не используются для обучения.",
    "Gemini": "Activity → выключить «Keep Activity». Временные чаты не используются для обучения.",
}

VENDORS = []


def vendor(by, name, text, pills, lk):
    # Each big assistant becomes a tab: description and models on the left, links on the right.
    p = "".join(f'<span class="pill{" top" if i == 0 else ""}">{T(x)}</span>' for i, x in enumerate(pills))
    VENDORS.append((name, f'<div class="vd"><span class="by">{T(by)}</span><p>{T(text)}</p><div class="pills">{p}</div></div>' + link_cards(lk, name)))
    return ""


def link_cards(items, brand):
    """An assistant's entry points as cards, like the other chat-bots: where to open it and what is there."""
    out = []
    for t, u, s in items:
        key = next((k for w, k in ROW_LOGO if w in t.split(": ")[0]), brand)   # the title only, not what is inside
        t = T(t)
        m = re.match(r"(.+?): (.+)$", t) or re.match(r"(.+?) \((.+)\)$", t)
        title, desc = (m.group(1), m.group(2)[:1].upper() + m.group(2)[1:]) if m else (t, "")
        out.append(f'<a class="card" href="{u}" target="_blank" rel="noopener"><b>{logo(key) if key else ""}{title}</b>'
                   + (f"<p>{desc}</p>" if desc else "") + f"<small>{s}</small></a>")
    return '<div class="grid vd-links">' + "".join(out) + "</div>"


def vendor_tabs(extra):
    tabs = VENDORS + extra
    btns = "".join(f'<button type="button"{" class=on" if i == 0 else ""}>{logo(n, "tl", 16)}{T(n)}</button>' for i, (n, _) in enumerate(tabs))
    panels = "".join(f'<div class="pl-panel"{" hidden" if i else ""}>{b}</div>' for i, (_, b) in enumerate(tabs))
    return f'<div class="pl-box"><div class="pl-tabs">{btns}</div>{panels}</div>'

def sec(id_, num, title, lead, body):
    l = f'<p class="sec-lead">{T(lead)}</p>' if lead else ""
    return f'<section id="eyai-{id_}">\n<div class="sec-h"><span class="num">{num}</span><h2>{T(title)}</h2></div>\n{l}\n{body}\n</section>\n'

SHORT = {"Агенты для команды": "Команда и процессы", "Агенты для разработки": "Разработка",
         "Сайты и приложения без программирования": "Сайты и приложения",
         "Документы, презентации, инфографика": "Документы и презентации",
         "Изображения, видео и аудио": "Изображения, видео, аудио", "Проверка на плагиат": "Антиплагиат",
         "Свой стек на сервере": "Своя инфраструктура", "Запуск на своём компьютере": "Локальный запуск", "Дообучение моделей": "Дообучение"}


def short_label(heading):
    """Headings arrive already translated, so match the short label in the same language."""
    for ru, short in SHORT.items():
        if T(ru) == heading:
            return T(short)
    return heading


def tabify(body):
    """Turn a run of h3 + caption + cards into one framed block with a tab per subsection."""
    tabs = []
    for part in [x for x in re.split(r"(?=<h3>)", body) if x.strip()]:
        m = re.match(r'<h3>(.*?)</h3>(?:<p class="cap">(.*?)</p>)?', part, re.S)
        tabs.append((m.group(1), m.group(2), part[m.end():]))
    btns = "".join(f'<button type="button"{" class=on" if i == 0 else ""}>{short_label(t)}</button>' for i, (t, _, _) in enumerate(tabs))
    panels = "".join(f'<div class="pl-panel"{" hidden" if i else ""}>' + (f'<p class="pcap">{c}</p>' if c else "") + b + "</div>"
                     for i, (_, c, b) in enumerate(tabs))
    return f'<div class="pl-box"><div class="pl-tabs">{btns}</div>{panels}</div>'


def h3(t, cap=None):
    return f"<h3>{T(t)}</h3>" + (f'<p class="cap">{T(cap)}</p>' if cap else "")


def sub(t):
    """A small label above a row of cards inside one tab."""
    return f'<p class="gsub">{T(t)}</p>'


NAV = [("rating", "Рейтинг"), ("llm", "Чат-боты"), ("agents", "ИИ-агенты"),
       ("media", "Медиаконтент"), ("tools", "Прикладные сервисы"), ("company", "Внедрение ИИ"), ("detect", "Детекторы")]

out = ['<div id="eyai" data-v="{VERSION}">', '<div class="toc"><div class="w">' +
       "".join(f'<a href="#eyai-{i}"><span>{n}</span>{T(t)}</a>' for n, (i, t) in enumerate(NAV, 1))
       + f'<a class="toc-cta" href="{T("https://eyacademyeurasia.com/ai/chatgpt")}?utm_source=ai-guide" target="_blank" rel="noopener">{T("Тренинг по ИИ")} &rarr;</a>'
       + "</div></div>",
       '<div class="w">']

# 2. rating
rating = ('<div class="chart">{RATING_TABS}<div class="rt-main"><div class="chart-top"><span class="rt-cap">'
          + T("Топ-{n} моделей, баллы из 100").replace("{n}", "{CHART_N}")
          + '</span><span class="rt-date">{CHART_DATE}</span></div>'
          '<div class="plot"><div class="rt-grid">{CHART_GRID}</div><ol class="bars cut">{CHART_BARS}</ol></div>'
          '<button type="button" class="rt-more">' + T("Показать все") + '</button>'
          '<div class="legend">{CHART_LEGEND}</div></div><div class="rt-value" hidden>{COMPARE}</div></div>'
          '<p class="src">' + T("Источник:") + ' <a href="https://artificialanalysis.ai" target="_blank" rel="noopener">Artificial Analysis</a></p>')
out.append(sec("rating", "01", "Рейтинг моделей",
               "Artificial Analysis Intelligence Index. Независимая лаборатория оценивает модели по набору тестов: агентные задачи, программирование, знания, научное мышление. Чем выше балл, тем лучше модель справляется со сложной работой.",
               rating))

# 3. chat
v = ""
v += vendor("OpenAI", "ChatGPT",
            "Универсальный помощник для вопросов, текстов и файлов. Режим Work с декабря 2026 стал частью чата: длинную задачу можно дать прямо в нём и получить готовые документы, таблицы и презентации. В приложении для компьютера есть отдельный режим Codex для работы с кодом. Самые сильные модели открыты в платных тарифах.",
            models("OpenAI", ["GPT-6.3 Astra", "GPT-6.2 Sol", "GPT-6.1 Terra", "GPT-6 Luna"]),
            [("Чат", "https://chatgpt.com", "chatgpt.com"),
             ("Приложение для компьютера: ChatGPT и Codex", "https://chatgpt.com/download/", "chatgpt.com/download"),
             ("Codex в браузере", "https://chatgpt.com/codex", "chatgpt.com/codex"),
             ("API", "https://platform.openai.com", "platform.openai.com")])
v += vendor("Anthropic", "Claude",
            "Точно понимает формулировку задачи и пишет естественным языком, поэтому текст требует меньше правок. Сильные стороны — программирование, длинные документы и длительная самостоятельная работа. Отдельный режим Cowork стал частью обычного чата.",
            models("Anthropic", ["Claude Fable 5.2", "Claude Opus 5.6", "Claude Sonnet 5.6", "Claude Haiku 5.5"]),
            [("Чат", "https://claude.ai", "claude.ai"),
             ("Приложение для компьютера: Claude и Claude Code", "https://claude.com/download", "claude.com/download"),
             ("Claude в Excel, Word и PowerPoint", "https://claude.com/claude-for-microsoft-365", "claude.com"),
             ("API", "https://platform.claude.com", "platform.claude.com")])
v += vendor("Google", "Gemini",
            "Выбор для компаний на Google Workspace: встроен в Gmail, Docs, Sheets и Meet. Большое контекстное окно, удобен для объёмных документов.",
            models("Google", ["Gemini 4 Neon", "Gemini 4 Carbon", "Gemini Helium"]),
            [("Чат", "https://gemini.google.com/app", "gemini.google.com"),
             ("Приложение для компьютера: Windows и macOS", "https://gemini.google/desktop/", "gemini.google/desktop"),
             ("Gemini Notebook (бывший NotebookLM)", "https://notebook.google.com", "notebook.google.com"),
             ("Gemini в Gmail, Docs и Sheets", "https://workspace.google.com/solutions/ai/", "workspace.google.com"),
             ("Google Labs: экспериментальные ИИ-инструменты", "https://labs.google", "labs.google"),
             ("API и AI Studio", "https://aistudio.google.com", "aistudio.google.com")])
v += vendor("Microsoft", "Copilot",
            "Выбор для компаний на Microsoft 365. Copilot Chat бесплатно входит в подписку M365: чат, файлы, поиск в интернете. Платный Microsoft 365 Copilot работает внутри Word, Excel, PowerPoint, Outlook и Teams и через Work IQ видит вашу почту, встречи и документы.",
            ["Microsoft 365 Copilot", "Copilot Chat"],
            [("Microsoft 365 Copilot", "https://www.microsoft.com/en-us/copilot", "microsoft.com"),
             ("Copilot Chat для организаций", "https://www.microsoft.com/en-us/copilot/features/chat", "microsoft.com"),
             ("Личный Copilot", "https://copilot.com", "copilot.com")])
llm = v
# Subscriptions: kinds, value, per-model limits and privacy in one tabbed block.
# One table: the two kinds of plans side by side, no repeated cards.
kcell = lambda label, v: f'<td data-l="{T(label)}">{T(v)}</td>'   # the label shows on phones, where a row becomes a card
kinds = ('<p class="pcap">' + T("Личная подписка может обучать модели на вашей переписке, пока эта настройка не отключена, и не даёт компании контроля над данными. "
         "Бизнес-подписка не обучает модели на ваших данных, предусматривает администратора, вход через корпоративный аккаунт и единый счёт; подключается от 2 пользователей.") + '</p>'
         f'<div class="pl-wrap"><table class="pl pl-k"><tbody><tr class="pl-h"><th>{T("Сервис")}</th><th>{T("Личные тарифы")}</th>'
         f'<th>{T("Обучение на данных пользователей")}</th><th>{T("Бизнес-тарифы")}</th></tr>'
         + "".join(f'<tr><td><b>{logo(n, "pl-lg", 16)}{n}</b></td>{kcell("Личные тарифы", a)}{kcell("Обучение на данных пользователей", t)}{kcell("Бизнес-тарифы", b)}</tr>' for n, a, t, b in PLAN_ROWS)
         + f'<tr><td><b>API</b></td>{kcell("Личные тарифы", "Оплата по объёму запросов")}'
         f'{kcell("Обучение на данных пользователей", "Нет по умолчанию (кроме бесплатного уровня Gemini API)")}<td class="pl-nil">—</td></tr>'
         f'</tbody></table></div><p class="src">{T("Цены за пользователя в месяц в долларах США. У бизнес-тарифов меньшая цена при оплате за год.")}</p>')
privacy = '<div class="grid">' + "".join(f'<div class="card"><b>{logo(a)}{a}</b><p>{T(t)}</p></div>' for a, t in PRIVACY.items()) + "</div>"
llm += h3("Тарифы и лимиты", "Типы тарифов, их стоимость и объём использования. Для работы с документами компании рекомендуем бизнес-тариф: "
          "он сопоставим по цене с личным, а данные остаются под контролем компании.")
llm += ('<div class="pl-box"><div class="pl-tabs"><button type="button" class="on">' + T("Типы тарифов") + '</button>{SUBS_TABS}'
        '<button type="button">' + T("Отключение обучения") + '</button>{SUBS_DL}</div>'
        f'<div class="pl-panel">{kinds}</div>' + "{SUBS_PANELS}" + f'<div class="pl-panel" hidden>{privacy}</div></div>')
others = grid([
    ("DeepSeek", Tpl("Сильная китайская модель {m}. Бесплатный чат, веса можно скачать и запустить у себя.", m=model('DeepSeek', 'DeepSeek V4.1 Flash')), "https://chat.deepseek.com", "открытые веса"),
    ("Perplexity", "Поиск в интернете с источниками под каждым ответом. Агент Computer выполняет многошаговые задачи.", "https://www.perplexity.ai"),
    ("Grok", Tpl("Модель {m} от SpaceXSI (бывшая xAI). Встроен в соцсеть X.", m=model('SpaceXAI', 'Grok 4.7')), "https://grok.com"),
    ("Genspark", "Чат, презентации, таблицы и исследования в одном месте.", "https://www.genspark.ai"),
    ("Meta AI", "Ассистент Meta на моделях Muse. Встроен в WhatsApp, Instagram и Facebook.", "https://www.meta.ai"),
    ("Mistral Vibe", "Европейский помощник, бывший Le Chat: чат, рабочие задачи и код.", "https://chat.mistral.ai", "открытые веса"),
    ("Qwen", Tpl("Модели Alibaba. Флагман {m}, младшие модели открыты для скачивания.", m=model('Alibaba', 'Qwen4 Max')), "https://chat.qwen.ai"),
    ("Z.ai (GLM)", Tpl("Китайские модели GLM, флагман {m}. Веса части моделей открыты.", m=model('Z.ai', 'GLM-5.4')), "https://chat.z.ai"),
    ("Kimi", Tpl("{m} от Moonshot AI. Запускает группу агентов для крупных задач, делает документы, таблицы и презентации.", m=model('Kimi', 'Kimi K3.1 Pro')), "https://www.kimi.com", "открытые веса"),
])
llm = vendor_tabs([("Другие чат-боты", others)]) + llm
out.append(sec("llm", "02", "Чат-боты и модели",
               "Для большинства задач достаточно одного из четырёх сервисов ниже. У всех есть бесплатный тариф, но самые сильные модели доступны только в платных.", llm))

# 4. agents
ag = h3("Проактивные агенты 24/7", "Работают в облаке постоянно, даже при выключенном компьютере, и сами берутся за дела. Данные хранятся у поставщика. Разовую большую задачу можно дать и обычному чату ChatGPT или Claude.")
ag += grid([
    ("dots", "OpenAI, сентябрь 2026. Постоянные агенты в ChatGPT, Slack и Teams: следят за вашими делами и берут на себя повторяющиеся задачи.", "https://chatgpt.com/dots", "Plus", True, "chatgpt.com/dots"),
    ("Claude Duet", "Anthropic, декабрь 2026. Проактивный агент: следит за почтой и чатами, сам начинает задачи и спрашивает разрешения перед важными действиями.", "https://claude.com/product/claude-duet", "Pro", True, "claude.com"),
    ("Grok Bot", "SpaceXSI, август 2026. Команда ботов на одном облачном компьютере. Задачу можно показать, и бот запомнит порядок действий.", "https://grok.com/product/bot", "Premium", True, "grok.com"),
    ("Gemini Tasks", "Google, бывший Gemini Spark. Выполняет задачи в фоновом режиме: почта, календарь, документы.", "https://gemini.google/overview/agent/spark/", "доступен не во всех странах", True, "gemini.google"),
    ("Manus", "Универсальный агент: исследования, отчёты, сайты по одной задаче. Запускается по расписанию или по событию, например новому письму.", "https://manus.im"),
    ("Muse", "Meta, сентябрь 2026. Личный агент с отдельной виртуальной машиной. Агент Sentinel пропускает в интернет только одобренные действия.", "https://muse.ai", "доступен не во всех странах", True),
])
ag += h3("Агенты для команды", "Общие агенты и цепочки действий: пришло письмо — ИИ его разобрал — задача появилась в CRM.")
ag += sub("Агенты в рабочих чатах")
ag += grid([
    ("ChatGPT Workspace Agents", "Общие агенты команды: отчёты, ответы, подготовка документов. Работают в ChatGPT и Slack, по расписанию.", "https://chatgpt.com", "Business", True, "chatgpt.com"),
    ("Claude Tag", "Claude как участник Slack-канала: любой сотрудник упоминает @Claude и поручает задачу. Помнит контекст канала и напоминает о важных вопросах.", "https://claude.com/product/tag", "Team", True),
    ("Copilot Agent Builder", "Простой агент внутри Microsoft 365: отвечает на вопросы по вашим документам и инструкциям.", "https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder", None, False, "learn.microsoft.com"),
    ("Copilot Studio", "Агенты, которые реагируют на события и выполняют действия во внешних системах.", "https://copilotstudio.microsoft.com"),
])
ag += sub("Автоматизация без программирования")
ag += grid([
    ("n8n", "Гибкий конструктор с ИИ-агентами. Можно развернуть на серверах компании.", "https://n8n.io"),
    ("Zapier", "Облачная автоматизация для 10 000+ приложений, свои агенты и MCP.", "https://zapier.com"),
    ("Make", "Визуальный конструктор сценариев с ветками и условиями.", "https://www.make.com/en", None, False, "make.com"),
])
ag += h3("Агенты для разработки", "Пишут, проверяют и запускают код вместе с разработчиком или самостоятельно.")
ag += grid([
    ("Codex", "Агент OpenAI для кода: режим в приложении ChatGPT и версия в браузере.", "https://chatgpt.com/codex", None, False, "chatgpt.com/codex"),
    ("Claude Code", "Агент Anthropic: терминал, IDE, приложение для компьютера, браузер.", "https://claude.com/product/claude-code"),
    ("Grok Build", "Бывший Cursor, с августа 2026 принадлежит SpaceX. Редактор кода со встроенными агентами и версия для терминала.", "https://grok.com/product/build", None, False, "grok.com"),
    ("Google Antigravity", "Среда разработки Google, построенная вокруг агентов.", "https://antigravity.google"),
    ("GitHub Copilot", "Помощник и агент в IDE, терминале и на GitHub.", "https://github.com/features/copilot"),
    ("Devin Desktop", "Бывший Windsurf. Управляет локальными и облачными агентами Devin.", "https://devin.ai/desktop"),
])
ag += h3("Свой сервер и MCP", "Для ИТ-отдела: агенты с открытым кодом на вашем сервере и подключение ИИ к системам компании.")
ag += sub("Открытые агенты: данные не передаются поставщику, модель можно выбрать любую")
ag += grid([
    ("OpenClaw", "Самый популярный открытый агент, около 400 тыс. звёзд на GitHub. Браузер, файлы, терминал; общается через WhatsApp, Telegram, Slack и другие мессенджеры.", "https://openclaw.ai", "открытый код", False),
    ("Hermes Agent", "Nous Research. Устанавливается одной командой, сам создаёт навыки из выполненных задач и помнит контекст. 20+ каналов, включая Telegram и Teams.", "https://hermesagent.com", "открытый код", False),
    ("NVIDIA NemoClaw", "Открытые шаблоны NVIDIA для запуска OpenClaw, Hermes и других агентов в защищённой среде с правилами безопасности.", "https://www.nvidia.com/en-us/ai/nemoclaw/", "открытый код", False),
])
ag += sub("MCP: единый способ подключить ИИ к вашим программам и данным")
ag += grid([
    ("Документация MCP", "Официальное описание протокола и примеры.", "https://modelcontextprotocol.io"),
    ("MCP Registry", "Официальный реестр публичных MCP-серверов.", "https://registry.modelcontextprotocol.io", None, False, "modelcontextprotocol.io"),
    ("Glama", "Самый большой каталог MCP-серверов с поиском.", "https://glama.ai/mcp/servers"),
])
ag += '<p class="note">' + T("<b>Агенты и MCP-серверы действуют автономно.</b> Перед подключением к рабочим данным ограничьте права доступа и проверьте, кто автор сервера.") + "</p>"
out.append(sec("agents", "03", "ИИ-агенты",
               "Чат-бот отвечает на вопросы. Агент сам выполняет задачу: планирует шаги, пользуется инструментами и доводит работу до результата.", tabify(ag)))

# 5. media
m = h3("Комплексные платформы", "Платформы, где в одной подписке собраны модели для изображений, видео и аудио.")
m += grid([
    ("Higgsfield", "Компания-единорог, основанная в Казахстане: фото, видео и звук в одном сервисе. Ведущие модели (Seedance, Kling, Muse, HappyWan, Nano Banana) и собственные инструменты: Cinema Studio, Soul ID. Популярен у маркетологов для социальных сетей.", "https://higgsfield.ai", "из Казахстана"),
    ("Adobe Firefly", "Модели Adobe, Google, OpenAI и других в одной подписке. Для коммерческого использования безопасны собственные модели Firefly.", "https://firefly.adobe.com"),
    ("Magnific", "Бывший Freepik. Фотосток и ИИ-инструменты для картинок, видео и озвучки.", "https://www.magnific.com"),
])
m += h3("Изображения")
m += grid([
    (retitle("ChatGPT Images 2.5", re.sub(r"^GPT Image\b", "ChatGPT Images", media("image", r"^(GPT|ChatGPT) Image", "ChatGPT Images 2.6"))),
     "Генерация и точное редактирование прямо в ChatGPT. Читаемый текст на изображениях, в том числе на кириллице, и GIF-анимации.", "https://chatgpt.com"),
    (retitle("Nano Banana 2 и Pro", media("image", r"^Nano Banana", "Nano Banana 3")),
     "Модель Google для изображений: точная правка по описанию. Работает в приложении Gemini и в Google Flow.", "https://deepmind.google/models/nano-banana/"),
    ("Midjourney", Tpl("Художественная генерация с сильным стилем. Версия {m}.", m=EXTRA.get('midjourney') or 'V9'), "https://www.midjourney.com"),
    ("Grok Imagine", "Изображения и видео от SpaceXSI: ролики до 15 секунд в 1080p с озвученной речью.", "https://grok.com/imagine"),
    ("FLUX", (lambda n: Tpl("Модели Black Forest Labs для изображений и видео, актуальная {m}. Доступны через сайт и API.", m=n) if n else "Модели Black Forest Labs для изображений и видео. Доступны через сайт и API.")(media("image", r"^FLUX", "")), "https://bfl.ai"),
])
m += h3("Генерация видео", "Видео по описанию или по фотографии. Почти все новые модели сразу создают звук и речь.")
m += grid([
    (retitle("Muse Video", media("video", r"^Muse Video", "Muse Video 2")),
     placed("Модель Meta", place("video", r"^Muse Video", "видео"), ". Ролики до 30 секунд со звуком. Работает в приложении Muse и в Higgsfield."), "https://muse.ai"),
    ("Google Flow", "Студия Google: видео со звуком, изображения и монтаж сцен. Работает на Gemini Omni Flash и Veo 3.1 Lite, правки можно просить словами: «убери человека слева».", "https://flow.google.com"),
    (retitle("Seedance 2.5", media("video", r"Seedance", "Seedance 2.6")),
     "Модель ByteDance: ролики до 30 секунд со звуком. Доступна в Dreamina (CapCut) и Higgsfield.", "https://dreamina.capcut.com"),
    ("Kling", Tpl("Реалистичное видео и «оживление» фото. Актуальная модель — {m}: ролики до 45 секунд со звуком.", m=media('video', r'^Kling', 'Kling 4.5 Preview')), "https://kling.ai"),
    (retitle("Wan 3.0", media("video", r"^HappyWan", "HappyWan")),
     placed("Модель Alibaba, преемник Wan 3.0", place("video", r"^HappyWan", "видео"), ". Ролики до 45 секунд со звуком."), "https://www.happywan.com"),
    ("PixVerse", placed("Ролики до 60 секунд со звуком", place("video", r"^PixVerse", "видео"), ". Работает в браузере и на телефоне."), "https://pixverse.ai"),
])
m += h3("Монтаж, аватары и перевод", "Правка готового видео, говорящие аватары, субтитры и дубляж на другие языки.")
m += grid([
    ("HeyGen", "Аватар по одной фотографии, ролик по описанию, перевод видео на 175+ языков с синхронизацией губ.", "https://www.heygen.com"),
    ("Synthesia", "Корпоративное обучение: видео с аватарами, перевод готовых роликов и ролевые тренировки с аватаром. 140+ языков.", "https://www.synthesia.io"),
    ("Runway", "Студия для видео: собственные модели, правка готового ролика текстом и ИИ-агент. Внутри есть и чужие модели, например Kling и Nano Banana.", "https://runway.com"),
    ("CapCut", "Популярный видеоредактор. Помощник EditPilot монтирует по текстовой команде; есть автосубтитры и генерация видео.", "https://www.capcut.com"),
    ("VEED", "Видеоредактор в браузере: субтитры на 125+ языках, озвучка перевода на 29 языках, ИИ-аватары, шумоподавление.", "https://www.veed.io"),
])
m += h3("Аудио и музыка")
m += grid([
    ("ElevenLabs", placed("Озвучка, клонирование голоса, дубляж", place("speech", r"eleven", "речи", "лучшая модель речи в рейтинге"), ". Работает с речью на 90+ языках."), "https://elevenlabs.io"),
    ("Suno", Tpl("Песни и фоновая музыка по описанию. Версия {m}.", m=media('music', r'^Suno', 'Suno v6.1').replace('Suno ', '')), "https://suno.com"),
    ("Mureka", "Песни и музыка по описанию, альтернатива Suno.", "https://www.mureka.ai"),
])
m += h3("Дизайн")
m += grid([
    ("Canva", "Шаблоны и ИИ-агент Cora (сменяет Canva AI, доступ открывают постепенно): посты, баннеры, презентации.", "https://www.canva.com"),
    ("Claude Design", "Слайды, одностраничники и прототипы по описанию, прямо в чате Claude, есть и на бесплатном тарифе. Экспорт в PPTX, PDF и Canva.", "https://claude.com/product/design", None, False, "claude.com"),
    ("Figma Make", "Кликабельный прототип интерфейса по описанию.", "https://www.figma.com/make/"),
])
out.append(sec("media", "04", "Медиаконтент: изображения, видео, аудио",
               "Многие сервисы работают на моделях сторонних разработчиков, поэтому одна и та же модель встречается в разных местах. Выбирайте по удобству и цене.", tabify(m)))

# 6. tools
t = h3("Сайты и приложения без программирования")
t += grid([
    ("Lovable", "Сайты, веб- и мобильные приложения по описанию, с базой данных и публикацией в один клик.", "https://lovable.dev"),
    ("ChatGPT Sites", "Сайты и простые приложения прямо в ChatGPT, с базой данных и своим доменом.", "https://help.openai.com/en/articles/20001339", "Plus", True, "chatgpt.com"),
    ("Claude Artifacts", "Интерактивные страницы, калькуляторы и мини-приложения прямо в чате Claude. Можно открыть доступ по ссылке.", "https://claude.com/features/artifacts"),
    ("Google AI Studio Build", "Веб- и Android-приложения по описанию, с базой, авторизацией и публикацией в Google Cloud.", "https://aistudio.google.com/apps", None, False, "aistudio.google.com"),
    ("Base44", "Бизнес-приложения и ИИ-агенты по описанию: CRM, заявки, внутренние порталы.", "https://base44.com"),
    ("Replit", "Облачная среда: агент пишет сайт, веб- или мобильное приложение и сразу публикует.", "https://replit.com"),
])
t += h3("Документы, презентации, инфографика", "Начните с того, что уже есть в вашем чат-боте: ChatGPT, Claude, Copilot и Gemini сами готовят документы, таблицы и презентации.")
t += grid([
    ("ChatGPT Slides", "Презентации в ChatGPT с совместной правкой и экспортом в PowerPoint и Google Slides.", "https://chatgpt.com/features/slides/", "Pro, Business", True, "chatgpt.com"),
    ("Claude Docs, Slides, Sheets", "Документы, презентации и таблицы с формулами в чате Claude. Доступны и на бесплатном тарифе.", "https://claude.com/features/artifacts"),
    ("Copilot в Word, Excel и PowerPoint", "Создаёт и правит файлы прямо в приложениях Microsoft, учитывает шаблоны компании.", "https://www.microsoft.com/en-us/copilot", "Microsoft 365", True, "microsoft.com"),
    ("Gemini Notebook", "Бывший NotebookLM. Отвечает только по вашим источникам, делает аудио- и видеопересказ, презентации, тесты.", "https://notebook.google.com"),
    ("Gamma", "Презентации, документы и сайты по описанию. Экспорт в PowerPoint и PDF.", "https://gamma.app"),
    ("Napkin AI", "Превращает текст в схемы и инфографику.", "https://www.napkin.ai"),
])
t += h3("Протоколы встреч", "Сначала проверьте встроенные функции. Конспект на русском умеют делать Zoom и Teams (нужен Teams Premium или Copilot), в Google Meet русского пока нет.")
t += grid([
    ("Granola", "Конспект встречи без бота в звонке, на компьютере и телефоне. Поддерживает русский.", "https://www.granola.ai"),
    ("Fireflies", "Записывает звонки с ботом или без него, 100+ языков, выгружает итоги в CRM.", "https://fireflies.ai"),
    ("tl;dv", "Запись и конспект встреч на 100+ языках, хранение данных в ЕС.", "https://tldv.io"),
    ("Plaud", "Карманный диктофон с ИИ для личных встреч, звонков и онлайн-созвонов.", "https://www.plaud.ai"),
])
out.append(sec("tools", "05", "Прикладные сервисы", None, tabify(t)))

# 7. company
c = ""
c += h3("Поставщики API", "API подключает модель к вашей программе, сайту или боту. Оплата по объёму запросов.")
c += sub("Напрямую у разработчика модели")
c += grid([
    ("OpenAI", "Модели GPT. Вход через аккаунт ChatGPT.", "https://platform.openai.com"),
    ("Anthropic", "Модели Claude.", "https://platform.claude.com"),
    ("Google AI Studio", "Модели Gemini, есть бесплатный лимит.", "https://aistudio.google.com"),
    ("DeepSeek", "Одни из самых низких цен среди сильных моделей.", "https://platform.deepseek.com"),
])
c += sub("Один ключ для всех моделей и быстрые платформы")
c += grid([
    ("Vercel AI Gateway", "400+ моделей разных компаний по ценам разработчиков, без наценки. Каждый месяц $5 бесплатно, единый счёт и лимиты расходов.", "https://vercel.com/ai-gateway"),
    ("OpenRouter", "Один ключ для сотен моделей, есть бесплатные. Цены разработчиков плюс 5,5% при пополнении счёта.", "https://openrouter.ai"),
    ("Groq", "Очень быстрые ответы открытых моделей. Не путать с Grok от SpaceXSI: это разные компании.", "https://groq.com"),
    ("Cerebras", "Ещё одна платформа сверхбыстрых ответов, часто быстрее Groq по числу слов в секунду.", "https://www.cerebras.ai"),
])
c += sub("Через облако компании: единый договор, права доступа, выбор региона")
c += grid([
    ("Amazon Bedrock", "Claude, модели OpenAI и открытые модели в облаке AWS.", "https://aws.amazon.com/bedrock/"),
    ("Microsoft Foundry", "Модели OpenAI, Claude, Mistral, DeepSeek и тысячи других в облаке Azure.", "https://azure.microsoft.com/en-us/products/ai-foundry"),
    ("Gemini Enterprise Agent Platform", "Бывший Vertex AI: дообучение и запуск моделей в облаке Google.", "https://cloud.google.com/products/gemini-enterprise-agent-platform", None, False, "cloud.google.com"),
])
c += '<p class="note">' + T("<b>Как платить меньше.</b> Пакетная обработка снижает цену вдвое, если ответ не нужен сразу; кэширование удешевляет повторяющийся текст запроса. В Claude Max, Claude Ultra и ChatGPT Pro входят ежемесячные кредиты на API. Данные из API по умолчанию не идут на обучение моделей, кроме бесплатного уровня Gemini API.") + "</p>"
c += h3("Свой стек на сервере", "Когда данные нельзя передавать за пределы компании, ИИ разворачивают во внутренней инфраструктуре. Стек собирают по слоям: "
        "интерфейс для сотрудников, база знаний по документам, шлюз с лимитами и сам движок моделей.")
c += grid([
    ("Open WebUI", "Интерфейс: привычный чат для сотрудников. Вход по логину, своя история, загрузка документов, права доступа.", "https://openwebui.com"),
    ("Qdrant", "База знаний: хранит документы в виде векторов. Промышленное решение для компании.", "https://qdrant.tech"),
    ("Chroma", "Более простая база знаний: встроена в Open WebUI по умолчанию и не требует настройки. Подходит для пилотного проекта.", "https://www.trychroma.com"),
    ("pgvector", "База знаний внутри PostgreSQL. Подходит, если PostgreSQL уже используется.", "https://github.com/pgvector/pgvector"),
    ("RAGFlow", "Готовый сервер базы знаний с интерфейсом. Подходит для сложных PDF и сканов, если в команде нет разработчиков.", "https://ragflow.io"),
    ("LiteLLM", "Шлюз: отдельный ключ каждому сотруднику, лимиты по расходам, переключение между моделями.", "https://www.litellm.ai"),
    ("vLLM", "Движок: обрабатывает сотни запросов одновременно. Ollama достаточно одному пользователю, компании нужен vLLM.", "https://docs.vllm.ai"),
    ("LlamaIndex", "Для разработчиков: разбор сложных документов и поиск по ним.", "https://www.llamaindex.ai"),
    ("LangChain", "Для разработчиков: создание ИИ-агентов (LangGraph) и контроль их работы (LangSmith).", "https://www.langchain.com"),
])
c += h3("Запуск на своём компьютере", "На обычном компьютере работают компактные открытые модели: Gemma 4, gpt-oss-20b, младшие Qwen. Полные версии DeepSeek, GLM и Kimi занимают сотни гигабайт, им нужен сервер.")
c += grid([
    ("Hugging Face", "Главный каталог открытых моделей и датасетов.", "https://huggingface.co"),
    ("LM Studio", "Запуск моделей на компьютере в несколько кликов. Агент Bionic работает с документами и кодом.", "https://lmstudio.ai"),
    ("Ollama", "Запуск моделей из командной строки или приложения. Есть и облачные модели: для закрытых данных выбирайте локальные.", "https://ollama.com"),
    ("Jan", "Бесплатная программа с открытым кодом для Windows, Mac и Linux.", "https://www.jan.ai"),
    '<div class="card"><b>' + logo("PocketPal") + 'PocketPal</b><p>' + T("Небольшие модели на телефоне, без интернета.") + '</p><small><a href="https://play.google.com/store/apps/details?id=com.pocketpalai" target="_blank" rel="noopener" style="text-decoration:underline">Android</a> · <a href="https://apps.apple.com/app/pocketpal-ai/id6502579498" target="_blank" rel="noopener" style="text-decoration:underline">iOS</a></small></div>',
])
c += h3("Оборудование", "Для работы модели на своём оборудовании нужна общая память: чем её больше, тем крупнее модель можно запустить.")
c += grid([
    ("NVIDIA DGX Spark", "Настольный ИИ-компьютер на Linux с 64 или 128 ГБ общей памяти.", "https://www.nvidia.com/en-us/products/workstations/dgx-spark/"),
    ("NVIDIA RTX Spark", "Ноутбуки и компактные ПК на Windows: чип Grace Blackwell, до 128 ГБ общей памяти.", "https://nvidianews.nvidia.com/news/nvidia-microsoft-windows-pcs-agents-rtx-spark", "новое"),
    ("Мини-ПК на AMD Ryzen AI Max+", "Альтернатива DGX Spark: до 128 ГБ памяти, в новом поколении до 192 ГБ.", "https://www.amd.com/en/products/processors/laptop/ryzen/ai-300-series/amd-ryzen-ai-max-plus-395.html"),
    ("Mac Studio", "Apple Silicon с общей памятью до 512 ГБ: тихий вариант для небольшой команды.", "https://www.apple.com/mac-studio/"),
])
c += h3("Дообучение моделей", "Нужно, когда важен строгий формат ответа или свой стиль. Чтобы ИИ просто отвечал по вашим документам, "
        "дообучение не нужно — для этого есть база знаний.")
c += grid([
    ("Unsloth", "Дообучение на одной видеокарте: быстрее и экономнее обычного способа. Есть программа для работы без кода.", "https://unsloth.ai"),
    ("LLaMA Factory", "Дообучение открытых моделей через интерфейс, без своего кода.", "https://github.com/hiyouga/LlamaFactory"),
    ("Gemini Enterprise Agent Platform", "Бывший Vertex AI: дообучение и запуск моделей в облаке Google.", "https://cloud.google.com/products/gemini-enterprise-agent-platform", None, False, "cloud.google.com"),
])
out.append(sec("company", "06", "Внедрение ИИ в компании", None, tabify(c)))

# 8. detect
d = h3("Изображения, видео и аудио", "Отсутствие метки не означает, что файл создан человеком.")
d += grid([
    ("SynthID Detector", "Проверяет фото, видео и аудио на скрытую метку ИИ от Google, OpenAI, NVIDIA, Kakao, Apple и HeyGen, а также на данные о происхождении файла (C2PA). Бесплатно.", "https://synthid.com"),
    ("Content Credentials", "Показывает подпись файла: какой программой он создан и что в нём меняли. Бесплатно, работает, если подпись сохранилась.", "https://verify.contentauthenticity.org", None, False, "contentauthenticity.org"),
    ("Hive Detect", "Ищет признаки генерации в самом изображении, видео или звуке, даже без метки. Есть бесплатная проверка.", "https://hivemoderation.com/ai-generated-content-detection"),
])
d += h3("Текст")
d += grid([
    ("Pangram", "Лидер независимых сравнений по точности и редким ложным срабатываниям. Текст, изображения и видео, 20 бесплатных проверок в день, есть русский язык.", "https://www.pangram.com"),
    ("GPTZero", "Популярный детектор, теперь часть Superhuman (Grammarly).", "https://gptzero.me"),
    ("Originality.ai", "Детектор показывает долю ИИ-текста, есть проверка плагиата и фактов.", "https://originality.ai"),
    ("Turnitin", "Стандарт проверки в университетах.", "https://www.turnitin.com/solutions/topics/ai-writing/", None, False, "turnitin.com"),
    ("Copyleaks", "Детектор и проверка плагиата на 30+ языках.", "https://copyleaks.com/ai-content-detector"),
])
d += '<p class="note">' + T("<b>Результат детектора — не доказательство.</b> Детекторы часто принимают текст человека за ИИ-текст, особенно если автор пишет не на родном языке. Используйте его как основание для дополнительной проверки, а не как окончательный вывод.") + "</p>"
d += h3("Проверка на плагиат")
d += grid([
    ("Grammarly", "Проверка плагиата в платных тарифах, начиная с Grammarly Pro.", "https://www.grammarly.com/plagiarism-checker"),
    ("QuillBot", "Проверка на 100+ языках, входит в Premium.", "https://quillbot.com/plagiarism-checker"),
    ("Scribbr", "Проверка академических работ на технологии Turnitin.", "https://www.scribbr.com"),
])
out.append(sec("detect", "07", "Детекторы ИИ-контента", None, tabify(d)))

out.append("</div>")
out.append(f'<div class="cta"><div class="w"><div><h2>{T("Корпоративное обучение работе с ИИ")}</h2>'
           f'<p>{T("Корпоративные тренинги Академии бизнеса EY под задачи вашей компании.")}</p></div>'
           f'<a class="btn" href="{T("https://eyacademyeurasia.com/ai")}?utm_source=ai-guide" target="_blank" rel="noopener">{T("Узнать о программах")} &rarr;</a></div></div>')
out.append("</div>")
BODY = "\n".join(out)
