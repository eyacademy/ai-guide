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
PLAN_ROWS = [("ChatGPT", "Free, Go $8, Plus $20, Pro от $100", "Да, отключается", "Business от 1 места. Standard $20–25, Premium $100–125"),
             ("Claude", "Free, Pro $20, Max $100, Ultra $200", "С вашего согласия. Хранение до 5 лет", "Team от 2 мест. Standard $20–25, Premium $100–125"),
             ("Gemini", "Free, AI Plus $5, AI Pro $20, Ultra от $100", "Да, отключается", "Gemini Team $20–25 или Google Workspace от $7, Gemini включён"),
             ("Copilot", "Free, Microsoft 365 Personal $10, Premium $20, Pro $100", "Нет (в новом приложении)",
              "Copilot Chat входит в Microsoft 365. Microsoft 365 Copilot $21–30, доступен и отдельно")]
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
               "Чем выше балл, тем лучше результат в тестах Artificial Analysis. Для рабочих задач выберите свою отрасль во вкладке «Отраслевые индексы».",
               rating))

# 3. chat
v = ""
v += vendor("OpenAI", "ChatGPT",
            "Готовит документы, таблицы и презентации прямо в чате (бывший режим Work). Для кода есть Codex в приложении и браузере.",
            models("OpenAI", ["GPT-6.3 Astra", "GPT-6.2 Sol", "GPT-6.1 Terra", "GPT-6 Luna"]),
            [("Чат", "https://chatgpt.com", "chatgpt.com"),
             ("Приложение для компьютера: ChatGPT и Codex", "https://chatgpt.com/download/", "chatgpt.com/download"),
             ("Codex в браузере", "https://chatgpt.com/codex", "chatgpt.com/codex"),
             ("API", "https://platform.openai.com", "platform.openai.com")])
v += vendor("Anthropic", "Claude",
            "Редактирует тексты, сравнивает длинные документы и пишет код. Задачи из Cowork теперь можно поручить прямо в чате.",
            models("Anthropic", ["Claude Fable 5.2", "Claude Opus 5.6", "Claude Sonnet 5.6", "Claude Haiku 5.5"]),
            [("Чат", "https://claude.ai", "claude.ai"),
             ("Приложение для компьютера: Claude и Claude Code", "https://claude.com/download", "claude.com/download"),
             ("Claude в Excel, Word и PowerPoint", "https://claude.com/claude-for-microsoft-365", "claude.com"),
             ("API", "https://platform.claude.com", "platform.claude.com")])
v += vendor("Google", "Gemini",
            "Работает в Gmail, Docs, Sheets и Meet. Удобен для разбора больших документов.",
            models("Google", ["Gemini 4 Neon", "Gemini 4 Carbon", "Gemini Helium"]),
            [("Чат", "https://gemini.google.com/app", "gemini.google.com"),
             ("Приложение для компьютера: Windows и macOS", "https://gemini.google/desktop/", "gemini.google/desktop"),
             ("Gemini Notebook (бывший NotebookLM)", "https://notebook.google.com", "notebook.google.com"),
             ("Gemini в Gmail, Docs и Sheets", "https://workspace.google.com/solutions/ai/", "workspace.google.com"),
             ("Google Labs: экспериментальные ИИ-инструменты", "https://labs.google", "labs.google"),
             ("API и AI Studio", "https://aistudio.google.com", "aistudio.google.com")])
v += vendor("Microsoft", "Copilot",
            "Copilot Chat входит в Microsoft 365. В чате можно искать в интернете и разбирать файлы. Платный Copilot работает с письмами, встречами и документами в Word, Excel, PowerPoint, Outlook и Teams.",
            ["Microsoft 365 Copilot", "Copilot Chat"],
            [("Microsoft 365 Copilot", "https://www.microsoft.com/en-us/copilot", "microsoft.com"),
             ("Copilot Chat для организаций", "https://www.microsoft.com/en-us/copilot/features/chat", "microsoft.com"),
             ("Личный Copilot", "https://copilot.com", "copilot.com")])
llm = v
# Subscriptions: kinds, value, per-model limits and privacy in one tabbed block.
# One table: the two kinds of plans side by side, no repeated cards.
kcell = lambda label, v: f'<td data-l="{T(label)}">{T(v)}</td>'   # the label shows on phones, where a row becomes a card
kinds = ('<p class="pcap">' + T("На бизнес-тарифах обучение на ваших данных по умолчанию отключено. Компания управляет доступом и получает один счёт.") + '</p>'
         f'<div class="pl-wrap"><table class="pl pl-k"><tbody><tr class="pl-h"><th>{T("Сервис")}</th><th>{T("Личные тарифы")}</th>'
         f'<th>{T("Обучение на личных тарифах")}</th><th>{T("Бизнес-тарифы")}</th></tr>'
         + "".join(f'<tr><td><b>{logo(n, "pl-lg", 16)}{n}</b></td>{kcell("Личные тарифы", a)}{kcell("Обучение на личных тарифах", t)}{kcell("Бизнес-тарифы", b)}</tr>' for n, a, t, b in PLAN_ROWS)
         + f'<tr><td><b>API</b></td>{kcell("Личные тарифы", "Оплата по объёму запросов")}'
         f'{kcell("Обучение на личных тарифах", "Нет по умолчанию (кроме бесплатного уровня Gemini API)")}<td class="pl-nil">—</td></tr>'
         f'</tbody></table></div><p class="src">{T("Цены в долларах США за человека в месяц. Для Business и Team меньшая цена действует при оплате за год.")}</p>')
privacy = '<div class="grid">' + "".join(f'<div class="card"><b>{logo(a)}{a}</b><p>{T(t)}</p></div>' for a, t in PRIVACY.items()) + "</div>"
llm += h3("Тарифы и лимиты", "Для рабочих документов используйте аккаунт, который одобрила ваша компания.")
llm += ('<div class="pl-box"><div class="pl-tabs"><button type="button" class="on">' + T("Типы тарифов") + '</button>{SUBS_TABS}'
        '<button type="button">' + T("Отключение обучения") + '</button>{SUBS_DL}</div>'
        f'<div class="pl-panel">{kinds}</div>' + "{SUBS_PANELS}" + f'<div class="pl-panel" hidden>{privacy}</div></div>')
others = grid([
    ("DeepSeek", Tpl("Бесплатный чат с {m}. Модель можно скачать и запустить у себя.", m=model('DeepSeek', 'DeepSeek V4.1 Flash')), "https://chat.deepseek.com", "открытые веса"),
    ("Perplexity", "Ищет в интернете и даёт ссылки на источники. Агент Computer выполняет задачи в несколько шагов.", "https://www.perplexity.ai"),
    ("Grok", Tpl("Модель {m} от SpaceXSI (бывшая xAI). Встроен в соцсеть X.", m=model('SpaceXAI', 'Grok 4.7')), "https://grok.com"),
    ("Genspark", "Чат, презентации, таблицы и исследования в одном месте.", "https://www.genspark.ai"),
    ("Meta AI", "Помощник на базе Muse в WhatsApp, Instagram и Facebook.", "https://www.meta.ai"),
    ("Mistral Vibe", "Бывший Le Chat. Работает с текстами и кодом.", "https://chat.mistral.ai", "открытые веса"),
    ("Qwen", Tpl("Старшая модель Alibaba — {m}. Модели поменьше можно скачать.", m=model('Alibaba', 'Qwen4 Max')), "https://chat.qwen.ai"),
    ("Z.ai (GLM)", Tpl("Старшая модель — {m}. Часть моделей GLM можно скачать.", m=model('Z.ai', 'GLM-5.4')), "https://chat.z.ai"),
    ("Kimi", Tpl("{m} от Moonshot AI. Несколько агентов вместе готовят документы, таблицы и слайды.", m=model('Kimi', 'Kimi K3.1 Pro')), "https://www.kimi.com", "открытые веса"),
])
llm = vendor_tabs([("Другие чат-боты", others)]) + llm
out.append(sec("llm", "02", "Чат-боты и модели",
               "ChatGPT, Claude, Gemini и Copilot можно попробовать бесплатно. Тарифы и лимиты — ниже.", llm))

# 4. agents
ag = h3("Агенты 24/7", "Работают в облаке, даже когда компьютер выключен. Данные хранятся у поставщика.")
ag += grid([
    ("dots", "Агенты OpenAI выполняют повторяющиеся задачи в ChatGPT, Slack и Teams.", "https://chatgpt.com/dots", "Plus", True, "chatgpt.com/dots"),
    ("Claude Duet", "Следит за почтой и чатами. Начинает работу сам, перед важными действиями спрашивает разрешение.", "https://claude.com/product/claude-duet", "Pro", True, "claude.com"),
    ("Grok Bot", "Покажите ботам, как выполнить задачу на облачном компьютере. Они запомнят шаги.", "https://grok.com/product/bot", "Premium", True, "grok.com"),
    ("Gemini Tasks", "Работает с почтой, календарём и документами в фоновом режиме. Раньше назывался Gemini Spark.", "https://gemini.google/overview/agent/spark/", "доступен не во всех странах", True, "gemini.google"),
    ("Manus", "Готовит исследования, отчёты и сайты. Запускается по расписанию или при новом письме.", "https://manus.im"),
    ("Muse", "Агент Meta со своим облачным компьютером. Sentinel контролирует доступ в интернет.", "https://muse.ai", "доступен не во всех странах", True),
])
ag += h3("Агенты для команды", "Например, агент читает письмо клиента и создаёт задачу в CRM.")
ag += sub("Агенты в рабочих чатах")
ag += grid([
    ("ChatGPT Workspace Agents", "Готовят отчёты, ответы и документы в ChatGPT и Slack. Могут работать по расписанию.", "https://chatgpt.com", "Business", True, "chatgpt.com"),
    ("Claude Tag", "Упомяните @Claude в Slack и дайте задание. Агент учитывает переписку в канале.", "https://claude.com/product/tag", "Team", True),
    ("Copilot Agent Builder", "Отвечает на вопросы по документам и инструкциям в Microsoft 365.", "https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder", None, False, "learn.microsoft.com"),
    ("Copilot Studio", "Запускает действия в других системах, например при поступлении заявки.", "https://copilotstudio.microsoft.com"),
])
ag += sub("Автоматизация без программирования")
ag += grid([
    ("n8n", "Связывает приложения и агентов. Можно установить на сервер компании.", "https://n8n.io"),
    ("Zapier", "Связывает 10 000+ приложений. Поддерживает агентов и MCP.", "https://zapier.com"),
    ("Make", "Собирайте цепочки действий на схеме и задавайте условия для каждого шага.", "https://www.make.com/en", None, False, "make.com"),
])
ag += h3("Агенты для разработки", "Пишут, запускают и проверяют код.")
ag += grid([
    ("Codex", "Работает в приложении ChatGPT и в браузере.", "https://chatgpt.com/codex", None, False, "chatgpt.com/codex"),
    ("Claude Code", "Работает в терминале, редакторе кода, приложении и браузере.", "https://claude.com/product/claude-code"),
    ("Grok Build", "Бывший Cursor. Редактор кода с агентами и версия для терминала.", "https://grok.com/product/build", None, False, "grok.com"),
    ("Google Antigravity", "Редактор Google для работы с несколькими агентами.", "https://antigravity.google"),
    ("GitHub Copilot", "Помогает писать код в редакторе, терминале и на GitHub.", "https://github.com/features/copilot"),
    ("Devin Desktop", "Бывший Windsurf. Управляет агентами Devin на компьютере и в облаке.", "https://devin.ai/desktop"),
])
ag += h3("Свой сервер и MCP", "На своём сервере вы выбираете модель и решаете, к каким данным у агента будет доступ.")
ag += sub("Агенты с открытым кодом")
ag += grid([
    ("OpenClaw", "Управляет браузером, файлами и терминалом. Принимает задачи в WhatsApp, Telegram и Slack.", "https://openclaw.ai", "открытый код", False),
    ("Hermes Agent", "Запоминает, как выполнять задачи. Работает в 20+ каналах, включая Telegram и Teams.", "https://hermesagent.com", "открытый код", False),
    ("NVIDIA NemoClaw", "Шаблоны для запуска OpenClaw, Hermes и других агентов с ограничениями доступа.", "https://www.nvidia.com/en-us/ai/nemoclaw/", "открытый код", False),
])
ag += sub("MCP связывает ИИ с программами и данными компании")
ag += grid([
    ("Документация MCP", "Официальное описание протокола и примеры.", "https://modelcontextprotocol.io"),
    ("MCP Registry", "Официальный реестр публичных MCP-серверов.", "https://registry.modelcontextprotocol.io", None, False, "modelcontextprotocol.io"),
    ("Glama", "Каталог MCP-серверов с поиском.", "https://glama.ai/mcp/servers"),
])
ag += '<p class="note">' + T("<b>Перед подключением</b> проверьте, кто создал сервер и куда уходят данные. Дайте агенту только нужные для задачи права.") + "</p>"
out.append(sec("agents", "03", "ИИ-агенты",
               "Агент сам планирует шаги и выполняет задачу. Например, собирает данные из писем и обновляет таблицу.", tabify(ag)))

# 5. media
m = h3("Всё в одном", "Изображения, видео и звук по одной подписке.")
m += grid([
    ("Higgsfield", "Фото и видео для соцсетей. Есть Seedance, Kling, Muse, HappyWan, Nano Banana и свои инструменты Cinema Studio и Soul ID.", "https://higgsfield.ai", "из Казахстана"),
    ("Adobe Firefly", "Модели Adobe, Google и OpenAI. Для коммерческих проектов проверьте условия выбранной модели.", "https://firefly.adobe.com"),
    ("Magnific", "Бывший Freepik. Фотосток, создание изображений, видео и озвучки.", "https://www.magnific.com"),
])
m += h3("Изображения")
m += grid([
    (retitle("ChatGPT Images 2.5", re.sub(r"^GPT Image\b", "ChatGPT Images", media("image", r"^(GPT|ChatGPT) Image", "ChatGPT Images 2.6"))),
     "Создаёт и правит картинки в чате. Поддерживает надписи на русском и GIF-анимацию.", "https://chatgpt.com"),
    (retitle("Nano Banana 2 и Pro", media("image", r"^Nano Banana", "Nano Banana 3")),
     "Правит изображения по описанию в Gemini и Google Flow.", "https://deepmind.google/models/nano-banana/"),
    ("Midjourney", Tpl("Иллюстрации в разных стилях. Версия {m}.", m=EXTRA.get('midjourney') or 'V9'), "https://www.midjourney.com"),
    ("Grok Imagine", "Картинки и видео с речью до 15 секунд в 1080p.", "https://grok.com/imagine"),
    ("FLUX", (lambda n: Tpl("{m} от Black Forest Labs. Изображения и видео на сайте и через API.", m=n) if n else "Изображения и видео от Black Forest Labs на сайте и через API.")(media("image", r"^FLUX", "")), "https://bfl.ai"),
])
m += h3("Генерация видео", "Создайте ролик по описанию или оживите фотографию.")
m += grid([
    (retitle("Muse Video", media("video", r"^Muse Video", "Muse Video 2")),
     placed("Модель Meta", place("video", r"^Muse Video", "видео"), ". Ролики до 30 секунд со звуком. Работает в приложении Muse и в Higgsfield."), "https://muse.ai"),
    ("Google Flow", "Монтирует видео по описанию, например «убери человека слева». Модели Gemini Omni Flash и Veo 3.1 Lite.", "https://flow.google.com"),
    (retitle("Seedance 2.5", media("video", r"Seedance", "Seedance 2.6")),
     "Видео со звуком до 30 секунд. Доступно в Dreamina (CapCut) и Higgsfield.", "https://dreamina.capcut.com"),
    ("Kling", Tpl("{m} оживляет фото и создаёт видео со звуком до 45 секунд.", m=media('video', r'^Kling', 'Kling 4.5 Preview')), "https://kling.ai"),
    (retitle("Wan 3.0", media("video", r"^HappyWan", "HappyWan")),
     placed("Модель Alibaba, преемник Wan 3.0", place("video", r"^HappyWan", "видео"), ". Ролики до 45 секунд со звуком."), "https://www.happywan.com"),
    ("PixVerse", placed("Ролики до 60 секунд со звуком", place("video", r"^PixVerse", "видео"), ". Работает в браузере и на телефоне."), "https://pixverse.ai"),
])
m += h3("Монтаж, аватары и перевод", "Добавьте субтитры, переведите речь или замените ведущего аватаром.")
m += grid([
    ("HeyGen", "Создаёт аватар по фото. Переводит видео на 175+ языков и подстраивает движения губ под речь.", "https://www.heygen.com"),
    ("Synthesia", "Учебные видео и ролевые упражнения с аватарами. Перевод на 140+ языков.", "https://www.synthesia.io"),
    ("Runway", "Правит видео по описанию. Есть ИИ-агент, свои модели, Kling и Nano Banana.", "https://runway.com"),
    ("CapCut", "EditPilot монтирует видео по описанию и помогает добавить субтитры.", "https://www.capcut.com"),
    ("VEED", "Монтаж в браузере. Субтитры на 125+ языках, озвучка на 29, аватары и удаление шума.", "https://www.veed.io"),
])
m += h3("Аудио и музыка")
m += grid([
    ("ElevenLabs", placed("Озвучка, клонирование голоса, дубляж", place("speech", r"eleven", "речи", "лучшая модель речи в рейтинге"), ". Работает с речью на 90+ языках."), "https://elevenlabs.io"),
    ("Suno", Tpl("Песни и фоновая музыка по описанию. Версия {m}.", m=media('music', r'^Suno', 'Suno v6.1').replace('Suno ', '')), "https://suno.com"),
    ("Mureka", "Песни и музыка по описанию, альтернатива Suno.", "https://www.mureka.ai"),
])
m += h3("Дизайн")
m += grid([
    ("Canva", "Посты, баннеры и презентации по шаблонам. Доступ к агенту Cora открывают постепенно.", "https://www.canva.com"),
    ("Claude Design", "Слайды, страницы и прототипы в чате, в том числе бесплатно. Экспорт в PPTX, PDF и Canva.", "https://claude.com/product/design", None, False, "claude.com"),
    ("Figma Make", "Кликабельный прототип интерфейса по описанию.", "https://www.figma.com/make/"),
])
out.append(sec("media", "04", "Медиаконтент: изображения, видео, аудио",
               "Одна модель бывает в разных сервисах. Сравните цены и выберите удобный интерфейс.", tabify(m)))

# 6. tools
t = h3("Сайты и приложения без программирования")
t += grid([
    ("Lovable", "Создаёт сайты и приложения с базой данных. Публикация в один клик.", "https://lovable.dev"),
    ("ChatGPT Sites", "Сайты и приложения с базой данных и своим доменом.", "https://help.openai.com/en/articles/20001339", "Plus", True, "chatgpt.com"),
    ("Claude Artifacts", "Создаёт страницы, калькуляторы и мини-приложения. Ими можно поделиться по ссылке.", "https://claude.com/features/artifacts"),
    ("Google AI Studio Build", "Веб- и Android-приложения с базой данных и входом для пользователей. Публикация в Google Cloud.", "https://aistudio.google.com/apps", None, False, "aistudio.google.com"),
    ("Base44", "Создаёт CRM, формы заявок и внутренние порталы по описанию.", "https://base44.com"),
    ("Replit", "Пишет и публикует сайты, веб- и мобильные приложения.", "https://replit.com"),
])
t += h3("Документы, презентации, инфографика", "Сначала попробуйте свой чат. ChatGPT, Claude, Copilot и Gemini умеют создавать документы, таблицы и слайды.")
t += grid([
    ("ChatGPT Slides", "Совместная работа над слайдами. Экспорт в PowerPoint и Google Slides.", "https://chatgpt.com/features/slides/", "Pro, Business", True, "chatgpt.com"),
    ("Claude Docs, Slides, Sheets", "Документы, слайды и таблицы с формулами даже на бесплатном тарифе.", "https://claude.com/features/artifacts"),
    ("Copilot в Word, Excel и PowerPoint", "Создаёт и правит файлы по шаблонам компании.", "https://www.microsoft.com/en-us/copilot", "Microsoft 365", True, "microsoft.com"),
    ("Gemini Notebook", "Бывший NotebookLM. По вашим материалам готовит ответы, слайды, тесты, аудио и видео.", "https://notebook.google.com"),
    ("Gamma", "Презентации, документы и сайты по описанию. Экспорт в PowerPoint и PDF.", "https://gamma.app"),
    ("Napkin AI", "Превращает текст в схемы и инфографику.", "https://www.napkin.ai"),
])
t += h3("Протоколы встреч", "Конспект на русском доступен в Zoom и Teams (с Teams Premium или Copilot). В Google Meet русского пока нет.")
t += grid([
    ("Granola", "Делает конспект на русском без бота в звонке. Работает на компьютере и телефоне.", "https://www.granola.ai"),
    ("Fireflies", "Записывает встречи с ботом или без него и передаёт итоги в CRM. 100+ языков.", "https://fireflies.ai"),
    ("tl;dv", "Запись и конспект встреч на 100+ языках, хранение данных в ЕС.", "https://tldv.io"),
    ("Plaud", "Карманный диктофон с ИИ для личных встреч, звонков и онлайн-созвонов.", "https://www.plaud.ai"),
])
out.append(sec("tools", "05", "Прикладные сервисы", None, tabify(t)))

# 7. company
c = ""
c += h3("Поставщики API", "Через API можно встроить ИИ в сайт, приложение или чат-бот. Цена зависит от объёма запросов и ответов.")
c += sub("Прямой доступ к моделям")
c += grid([
    ("OpenAI", "Модели GPT. Вход через аккаунт ChatGPT.", "https://platform.openai.com"),
    ("Anthropic", "Модели Claude.", "https://platform.claude.com"),
    ("Google AI Studio", "Модели Gemini, есть бесплатный лимит.", "https://aistudio.google.com"),
    ("DeepSeek", "Недорогие модели для больших объёмов запросов.", "https://platform.deepseek.com"),
])
c += sub("Доступ к разным моделям и быстрые ответы")
c += grid([
    ("Vercel AI Gateway", "400+ моделей без наценки. Единый счёт, лимиты расходов и $5 бесплатно каждый месяц.", "https://vercel.com/ai-gateway"),
    ("OpenRouter", "Сотни моделей по одному ключу, есть бесплатные. Комиссия при пополнении — 5,5%.", "https://openrouter.ai"),
    ("Groq", "Быстрые ответы открытых моделей. Grok — другой сервис.", "https://groq.com"),
    ("Cerebras", "Быстро выдаёт длинные ответы. Скорость можно сравнить с Groq.", "https://www.cerebras.ai"),
])
c += sub("Облако компании с выбором региона и настройкой доступа")
c += grid([
    ("Amazon Bedrock", "Claude, модели OpenAI и открытые модели в облаке AWS.", "https://aws.amazon.com/bedrock/"),
    ("Microsoft Foundry", "Модели OpenAI, Claude, Mistral и DeepSeek в Azure.", "https://azure.microsoft.com/en-us/products/ai-foundry"),
    ("Gemini Enterprise Agent Platform", "Бывший Vertex AI. Запуск и дообучение моделей в облаке Google.", "https://cloud.google.com/products/gemini-enterprise-agent-platform", None, False, "cloud.google.com"),
])
c += '<p class="note">' + T("<b>Как сэкономить.</b> Если ответ может подождать, отправляйте запросы пакетом. Скидка может достигать 50%. Для повторяющегося текста используйте кэш. В Claude Max, Claude Ultra и ChatGPT Pro есть ежемесячные кредиты на API.") + "</p>"
c += h3("Свой стек на сервере", "Если данные должны оставаться в компании, запустите модель на своём сервере. Подключите чат для сотрудников и поиск по документам.")
c += grid([
    ("Open WebUI", "Чат для сотрудников с историей, загрузкой файлов и настройкой доступа.", "https://openwebui.com"),
    ("Qdrant", "Ищет фрагменты документов по смыслу запроса.", "https://qdrant.tech"),
    ("Chroma", "База для поиска по документам. Уже встроена в Open WebUI.", "https://www.trychroma.com"),
    ("pgvector", "Добавляет поиск по смыслу в PostgreSQL.", "https://github.com/pgvector/pgvector"),
    ("RAGFlow", "Ищет ответы в сложных PDF и сканах. Есть готовый интерфейс.", "https://ragflow.io"),
    ("LiteLLM", "Позволяет менять модели и задавать лимит расходов для каждого сотрудника.", "https://www.litellm.ai"),
    ("vLLM", "Запускает модели на сервере и обрабатывает много запросов одновременно.", "https://docs.vllm.ai"),
    ("LlamaIndex", "Помогает разработчикам извлекать данные из сложных документов и искать по ним.", "https://www.llamaindex.ai"),
    ("LangChain", "Разработчики создают агентов в LangGraph и отслеживают их работу в LangSmith.", "https://www.langchain.com"),
])
c += h3("Запуск на своём компьютере", "На обычном компьютере можно запустить Gemma 4, gpt-oss-20b и небольшие Qwen. Крупным моделям DeepSeek, GLM и Kimi нужны сотни гигабайт памяти.")
c += grid([
    ("Hugging Face", "Каталог открытых моделей и наборов данных.", "https://huggingface.co"),
    ("LM Studio", "Запускает модели на компьютере. Агент Bionic работает с документами и кодом.", "https://lmstudio.ai"),
    ("Ollama", "Запускает модели на компьютере или в облаке. Для закрытых данных выбирайте локальный запуск.", "https://ollama.com"),
    ("Jan", "Бесплатная программа с открытым кодом для Windows, Mac и Linux.", "https://www.jan.ai"),
    '<div class="card"><b>' + logo("PocketPal") + 'PocketPal</b><p>' + T("Небольшие модели на телефоне, без интернета.") + '</p><small><a href="https://play.google.com/store/apps/details?id=com.pocketpalai" target="_blank" rel="noopener" style="text-decoration:underline">Android</a> · <a href="https://apps.apple.com/app/pocketpal-ai/id6502579498" target="_blank" rel="noopener" style="text-decoration:underline">iOS</a></small></div>',
])
c += h3("Оборудование", "Чем больше памяти, тем крупнее модель можно запустить.")
c += grid([
    ("NVIDIA DGX Spark", "Настольный ИИ-компьютер на Linux с 64 или 128 ГБ общей памяти.", "https://www.nvidia.com/en-us/products/workstations/dgx-spark/"),
    ("NVIDIA RTX Spark", "Ноутбуки и компактные ПК на Windows: чип Grace Blackwell, до 128 ГБ общей памяти.", "https://nvidianews.nvidia.com/news/nvidia-microsoft-windows-pcs-agents-rtx-spark", "новое"),
    ("Мини-ПК на AMD Ryzen AI Max+", "Альтернатива DGX Spark: до 128 ГБ памяти, в новом поколении до 192 ГБ.", "https://www.amd.com/en/products/processors/laptop/ryzen/ai-300-series/amd-ryzen-ai-max-plus-395.html"),
    ("Mac Studio", "Компьютер Apple с общей памятью до 512 ГБ для небольшой команды.", "https://www.apple.com/mac-studio/"),
])
c += h3("Дообучение моделей", "Для ответов по документам обычно хватает базы знаний. Дообучение помогает соблюдать нужный стиль и формат.")
c += grid([
    ("Unsloth", "Дообучение на одной видеокарте. Можно работать без кода.", "https://unsloth.ai"),
    ("LLaMA Factory", "Дообучение открытых моделей без программирования.", "https://github.com/hiyouga/LlamaFactory"),
    ("Gemini Enterprise Agent Platform", "Бывший Vertex AI. Запуск и дообучение моделей в облаке Google.", "https://cloud.google.com/products/gemini-enterprise-agent-platform", None, False, "cloud.google.com"),
])
out.append(sec("company", "06", "Внедрение ИИ в компании", None, tabify(c)))

# 8. detect
d = h3("Изображения, видео и аудио", "Отсутствие метки не означает, что файл создан человеком.")
d += grid([
    ("SynthID Detector", "Проверяет метки Google, OpenAI, NVIDIA, Kakao, Apple и HeyGen. Читает данные о происхождении файла (C2PA). Бесплатно.", "https://synthid.com"),
    ("Content Credentials", "По цифровой подписи показывает, где создали файл и что меняли. Бесплатно.", "https://verify.contentauthenticity.org", None, False, "contentauthenticity.org"),
    ("Hive Detect", "Ищет признаки ИИ в фото, видео и аудио даже без метки. Есть бесплатная проверка.", "https://hivemoderation.com/ai-generated-content-detection"),
])
d += h3("Текст")
d += grid([
    ("Pangram", "Проверяет тексты, изображения и видео. Поддерживает русский язык. 20 бесплатных проверок в день.", "https://www.pangram.com"),
    ("GPTZero", "Ищет признаки ИИ в тексте. Входит в Superhuman (Grammarly).", "https://gptzero.me"),
    ("Originality.ai", "Оценивает долю ИИ-текста, проверяет факты и ищет заимствования.", "https://originality.ai"),
    ("Turnitin", "Проверяет студенческие работы на заимствования и признаки ИИ.", "https://www.turnitin.com/solutions/topics/ai-writing/", None, False, "turnitin.com"),
    ("Copyleaks", "Детектор и проверка плагиата на 30+ языках.", "https://copyleaks.com/ai-content-detector"),
])
d += '<p class="note">' + T("<b>Результат детектора — не доказательство.</b> Ошибки чаще встречаются в текстах на неродном языке. Проверьте черновики.") + "</p>"
d += h3("Проверка на плагиат")
d += grid([
    ("Grammarly", "Проверка плагиата в платных тарифах, начиная с Grammarly Pro.", "https://www.grammarly.com/plagiarism-checker"),
    ("QuillBot", "Проверка на 100+ языках, входит в Premium.", "https://quillbot.com/plagiarism-checker"),
    ("Scribbr", "Проверка академических работ на технологии Turnitin.", "https://www.scribbr.com"),
])
out.append(sec("detect", "07", "Детекторы ИИ-контента", None, tabify(d)))

out.append("</div>")
out.append(f'<div class="cta"><div class="w"><div><h2>{T("Корпоративное обучение работе с ИИ")}</h2>'
           f'<p>{T("На тренинге разберём рабочие задачи вашей команды.")}</p></div>'
           f'<a class="btn" href="{T("https://eyacademyeurasia.com/ai")}?utm_source=ai-guide" target="_blank" rel="noopener">{T("Узнать о программах")} &rarr;</a></div></div>')
out.append("</div>")
BODY = "\n".join(out)
