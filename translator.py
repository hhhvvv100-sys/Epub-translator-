import json
import os
import re
import time
from typing import List

from google import genai
from google.genai import types


SYSTEM_INSTRUCTION = """
أنت مترجم أدبي محترف من الإنجليزية إلى العربية الفصحى.
ترجم النصوص بأمانة ودقة وبأسلوب عربي أدبي طبيعي وسلس.
حافظ على المعنى والسياق ونبرة الراوي وشخصية كل متحدث.
لا تلخص، ولا تحذف، ولا تضف أحداثاً أو تفسيرات.
حافظ على أسماء الشخصيات والأماكن والمصطلحات موحدة كما تظهر في النص.
استخدم علامات الترقيم العربية المناسبة، ولا تترجم أسماء العلم ترجمة حرفية.
أعد النصوص المترجمة فقط ضمن مصفوفة JSON وبنفس ترتيب المدخلات وعددها.
لا تضف Markdown أو أي شرح خارج JSON.
"""

def _extract_json_array(text: str):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end < start:
        raise ValueError("The translation model did not return a JSON array.")
    return json.loads(text[start:end + 1])


def translate_batch(client, texts: List[str], model: str, retries: int = 4) -> List[str]:
    payload = [{"id": i, "text": value} for i, value in enumerate(texts)]
    prompt = (
        "ترجم العناصر التالية إلى العربية. أعد مصفوفة JSON من النصوص المترجمة "
        "بنفس الترتيب تماماً، دون تغيير عدد العناصر.\n\n"
        + json.dumps(payload, ensure_ascii=False)
    )
    last_error = None
    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.25,
                    response_mime_type="application/json",
                    response_schema=types.Schema(
                        type=types.Type.ARRAY,
                        items=types.Schema(type=types.Type.STRING),
                    ),
                ),
            )
            result = _extract_json_array(response.text or "")
            if len(result) != len(texts) or not all(isinstance(x, str) for x in result):
                raise ValueError("Unexpected number or type of translated paragraphs.")
            return result
        except Exception as exc:
            last_error = exc
            if attempt == retries - 1:
                break
            time.sleep(min(2 ** attempt, 12))
    raise RuntimeError(f"Translation batch failed: {last_error}")



def translate_texts(texts: List[str], api_key: str, model: str = None) -> List[str]:
    if not texts:
        return []
    client = genai.Client(api_key=api_key)
    model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    max_chars = int(os.getenv("BATCH_MAX_CHARS", "7000"))

    # Keep a mapping from each original paragraph to its pieces.
    all_pieces = []
    piece_counts = []
    for original in texts:
        if len(original) <= max_chars:
            pieces = [original]
        else:
            sentences = re.split(r"(?<=[.!?؟…])\\s+", original)
            pieces, current = [], ""
            for sentence in sentences:
                if len(sentence) > max_chars:
                    if current:
                        pieces.append(current)
                        current = ""
                    pieces.extend(
                        sentence[i:i + max_chars]
                        for i in range(0, len(sentence), max_chars)
                    )
                elif current and len(current) + len(sentence) + 1 > max_chars:
                    pieces.append(current)
                    current = sentence
                else:
                    current = (current + " " + sentence).strip()
            if current:
                pieces.append(current)
        piece_counts.append(len(pieces))
        all_pieces.extend(pieces)

    # Batch adjacent pieces without exceeding the approximate character budget.
    translated_pieces = []
    current, size = [], 0
    for piece in all_pieces:
        if current and size + len(piece) > max_chars:
            translated_pieces.extend(translate_batch(client, current, model))
            current, size = [], 0
        current.append(piece)
        size += len(piece)
    if current:
        translated_pieces.extend(translate_batch(client, current, model))

    # Reassemble long paragraphs in their original positions.
    result, offset = [], 0
    for count in piece_counts:
        result.append(" ".join(translated_pieces[offset:offset + count]))
        offset += count
    return result
