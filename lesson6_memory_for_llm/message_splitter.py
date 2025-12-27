# Лимит символов для сообщений Telegram (официальное ограничение API)
TELEGRAM_MESSAGE_LIMIT = 4096




def split_message(text: str, limit: int = TELEGRAM_MESSAGE_LIMIT) -> list[str]:
    """
    Разделяет длинное сообщение на части, соответствующие лимиту Telegram.


    Функция учитывает HTML-разметку: если разрез происходит внутри блока
    кода (<pre><code>...</code></pre>), теги автоматически закрываются
    в конце текущей части и открываются в начале следующей.


    Аргументы:
        text: Исходный текст сообщения
        limit: Максимальная длина одной части (по умолчанию 4096)


    Возвращает:
        Список строк, каждая из которых не превышает лимит
    """
    # Если сообщение короткое, возвращаем как есть
    if len(text) <= limit:
        return [text]


    chunks = []  # Список частей сообщения
    remaining = text  # Оставшийся текст для обработки


    # HTML-теги для блоков кода, которые нужно отслеживать
    code_open = "<pre><code>"  # Открывающий тег блока кода
    code_close = "</code></pre>"  # Закрывающий тег блока кода


    while remaining:
        # Если остаток помещается в лимит, добавляем и заканчиваем
        if len(remaining) <= limit:
            chunks.append(remaining)
            break


        # Резервируем место для возможного закрытия тегов
        effective_limit = limit - len(code_close)
        chunk = remaining[:effective_limit]


        # Проверяем, находимся ли мы внутри блока кода
        # Если последний открывающий тег позже закрывающего - мы внутри
        last_open = chunk.rfind(code_open)
        last_close = chunk.rfind(code_close)
        inside_code = last_open > last_close


        # Ищем оптимальную точку разреза
        split_pos = -1


        if inside_code:
            # Внутри кода: разрезаем по переносу строки
            split_pos = chunk.rfind("\n")
        else:
            # Вне кода: пробуем разные варианты


            # 1. Сначала пробуем разрезать по двойному переносу (абзац)
            split_pos = chunk.rfind("\n\n")


            # 2. Если не нашли абзац, пробуем по концу блока кода
            if split_pos == -1 or split_pos < effective_limit // 2:
                split_pos = chunk.rfind(code_close)
                if split_pos != -1:
                    # Включаем закрывающий тег в текущую часть
                    split_pos += len(code_close)


            # 3. Если не получилось, пробуем по переносу строки
            if split_pos == -1 or split_pos < effective_limit // 2:
                split_pos = chunk.rfind("\n")


        # 4. Если ничего не подошло, пробуем по пробелу
        if split_pos == -1 or split_pos < effective_limit // 2:
            split_pos = chunk.rfind(" ")


        # 5. В крайнем случае режем принудительно на лимите
        if split_pos == -1 or split_pos < effective_limit // 2:
            split_pos = effective_limit


        # Вырезаем текущую часть
        current_chunk = remaining[:split_pos].rstrip()
        remaining = remaining[split_pos:].lstrip()


        # Проверяем, заканчивается ли эта часть внутри блока кода
        last_open = current_chunk.rfind(code_open)
        last_close = current_chunk.rfind(code_close)
        ends_in_code = last_open > last_close


        if ends_in_code:
            # Закрываем блок кода в этой части
            current_chunk += code_close
            # Открываем его снова в следующей части
            remaining = code_open + remaining


        chunks.append(current_chunk)


    return chunks