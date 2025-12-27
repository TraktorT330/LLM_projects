import re




# Поддерживаемые HTML-теги Telegram
TELEGRAM_ALLOWED_TAGS = {
    "b",
    "strong",  # жирный
    "i",
    "em",  # курсив
    "u",  # подчёркнутый
    "s",
    "strike",
    "del",  # зачёркнутый
    "code",  # встроенный код
    "pre",  # блок кода
    "a",  # ссылки
    "span",  # для спойлеров
    "tg-spoiler",  # спойлер
    "blockquote",  # цитата
    "tg-emoji",  # кастомные эмодзи
}




def sanitize_html_for_telegram(text: str) -> str:
    """
    Очищает HTML-контент для совместимости с Telegram.


    Удаляет неподдерживаемые HTML-теги, исправляет неправильную вложенность,
    экранирует символы < и >, которые могут вызвать ошибки парсинга.
    Также конвертирует распространённые Markdown-паттерны в HTML.


    Аргументы:
        text: Сырой текст от LLM, который может содержать невалидный HTML


    Возвращает:
        Очищенный HTML, безопасный для Telegram
    """
    if not text:
        return text


    # Предобработка: конвертируем Markdown-паттерны в HTML
    # Это запасной вариант на случай, если LLM игнорирует инструкции


    # Конвертируем *текст* в начале строки в <i>текст</i> (курсив)
    # Паттерн: начало строки, опционально пробелы, *слово...*, не = после
    text = re.sub(
        r"^(\s*)\*([^*\n]+)\*(:?)(\s)", r"\1<i>\2</i>\3\4", text, flags=re.MULTILINE
    )


    # Конвертируем **текст** в <b>текст</b> (жирный)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)


    # Паттерн для поиска всех HTML-подобных тегов (валидных и нет)
    tag_pattern = re.compile(r"<(/?)(\w+)([^>]*)>", re.IGNORECASE)


    result = []
    tag_stack = []  # Стек для отслеживания открытых тегов
    last_end = 0


    def escape_text_segment(segment: str) -> str:
        """Экранирует символы <, которые могут быть приняты за HTML-теги."""
        # Экранируем только те <, которые НЕ являются частью валидных тегов
        # Это ловит такие случаи как <=, <- или одиночные < в тексте
        # Паттерн: < за которым НЕ следует буква или /
        return re.sub(r"<(?![a-zA-Z/])", "&lt;", segment)


    for match in tag_pattern.finditer(text):
        # Добавляем экранированный текст перед этим тегом
        text_segment = text[last_end : match.start()]
        result.append(escape_text_segment(text_segment))
        last_end = match.end()


        is_closing = match.group(1) == "/"
        tag_name = match.group(2).lower()
        attributes = match.group(3)


        # Пропускаем неподдерживаемые теги (их содержимое сохраняется)
        if tag_name not in TELEGRAM_ALLOWED_TAGS:
            continue


        if is_closing:
            # Закрывающий тег - проверяем соответствие последнему открытому
            if tag_stack and tag_stack[-1] == tag_name:
                result.append(f"</{tag_name}>")
                tag_stack.pop()
            elif tag_name in tag_stack:
                # Тег есть в стеке, но не наверху - закрываем промежуточные
                while tag_stack and tag_stack[-1] != tag_name:
                    result.append(f"</{tag_stack.pop()}>")
                if tag_stack:
                    result.append(f"</{tag_stack.pop()}>")
            # иначе: сиротский закрывающий тег - пропускаем
        else:
            # Открывающий тег
            if tag_name == "a":
                href_match = re.search(
                    r'href\s*=\s*["\']([^"\']+)["\']', attributes, re.IGNORECASE
                )
                if href_match:
                    result.append(f'<a href="{href_match.group(1)}">')
                else:
                    result.append("<a>")
            elif tag_name == "span":
                if "tg-spoiler" in attributes:
                    result.append('<span class="tg-spoiler">')
                else:
                    continue  # Пропускаем неподдерживаемый span
            else:
                result.append(f"<{tag_name}>")


            if tag_name not in ("br", "hr", "img"):
                tag_stack.append(tag_name)


    # Добавляем оставшийся экранированный текст
    result.append(escape_text_segment(text[last_end:]))


    # Закрываем все незакрытые теги
    while tag_stack:
        result.append(f"</{tag_stack.pop()}>")


    return "".join(result)