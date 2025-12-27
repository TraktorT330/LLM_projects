
from typing import List

def split_text(text: str, max_len: int = 3900) -> List[str]:
    """Split text into chunks no longer than max_len, preferring line breaks.

    Ensures each returned chunk length <= max_len. If a single line exceeds
    max_len, it is hard-split into multiple chunks.
    """
    if not text:
        return [""]

    chunks: List[str] = []
    current: str = ""

    lines = text.split("\n")
    for line in lines:
        if not current:
            if len(line) <= max_len:
                current = line
            else:
                start = 0
                while start < len(line):
                    end = start + max_len
                    chunks.append(line[start:end])
                    start = end
                current = ""
        else:
            # consider adding this line with a newline
            added = ("\n" + line) if line else "\n"
            if len(current) + len(added) <= max_len:
                current += added
            else:
                chunks.append(current)
                current = ""
                if len(line) <= max_len:
                    current = line
                else:
                    start = 0
                    while start < len(line):
                        end = start + max_len
                        chunks.append(line[start:end])
                        start = end

    if current:
        chunks.append(current)

    return chunks