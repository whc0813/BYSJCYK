import fitz  # PyMuPDF
import re
from typing import List

# ---------- 需要截断的非正文章节标题 ----------
_STOP_SECTION_RE = re.compile(
    r'^[\s]*(?:参\s*考\s*文\s*献|References|Bibliography|REFERENCES|BIBLIOGRAPHY'
    r'|致\s*谢|致谢语|Acknowledgements?'
    r'|附\s*录|Appendix'
    r'|声\s*明|作者简介)\s*$',
    re.IGNORECASE
)
# 参考文献条目行：[数字] 或 [数字空格] 开头
_REF_ITEM_RE = re.compile(r'^\s*\[\d+\]\s*\S')


def extract_text_from_pdf(filepath: str) -> str:
    """从PDF提取干净的纯文本"""
    doc = fitz.open(filepath)
    pages_text = []
    for page in doc:
        pages_text.append(page.get_text())
    doc.close()

    raw = "\n".join(pages_text)

    # 把每行末尾的连字符断行合并（如 "现\n代" -> "现代"）
    # 规则：上一行末尾是中文字符或字母数字，下一行开头也是，则直接拼接
    raw = re.sub(r'([^\s])\n([^\s\[\n])', r'\1\2', raw)

    # [数字] 前强制换行，确保每条参考文献独立一行
    raw = re.sub(r'(?<!\n)(\[\d+\])', r'\n\1', raw)

    lines = raw.split('\n')
    lines = _cut_references(lines)
    lines = _clean_lines(lines)
    return "\n".join(lines).strip()


def _cut_references(lines: List[str]) -> List[str]:
    """截断参考文献/致谢/附录等非正文章节，逐行判断"""
    # 第一遍：找章节标题行（参考文献、致谢、附录等）
    for i, line in enumerate(lines):
        if _STOP_SECTION_RE.match(line.strip()):
            cut = lines[:i]
            # 截断后若正文太少（<200字），说明文档本身就是参考文献列表，原样返回
            if len("".join(cut).strip()) < 200:
                return lines
            return cut

    # 第二遍：找连续2行以上 [数字] 开头的条目块
    count = 0
    start = None
    for i, line in enumerate(lines):
        if _REF_ITEM_RE.match(line):
            if count == 0:
                start = i
            count += 1
            if count >= 2:
                cut = lines[:start]
                # 截断后若正文太少，原样返回
                if len("".join(cut).strip()) < 200:
                    return lines
                return cut
        else:
            count = 0
            start = None

    return lines


def _clean_lines(lines: List[str]) -> List[str]:
    """清洗每行：去除页码噪声、修复断词"""
    cleaned = []
    for line in lines:
        # 跳过纯数字页码行
        if re.match(r'^\s*\d{1,4}\s*$', line):
            continue
        cleaned.append(line)

    # 合并被换行打断的行
    merged = []
    for line in cleaned:
        if not merged or not line:
            merged.append(line)
            continue
        prev = merged[-1]
        cur_is_ref = bool(_REF_ITEM_RE.match(line))
        prev_is_ref = bool(_REF_ITEM_RE.match(prev))

        if cur_is_ref:
            # 新条目行，独立起一行
            merged.append(line)
        elif prev_is_ref or (not prev_is_ref and len(prev) > 10
                             and not re.search(r'[。！？；…]$', prev)
                             and not line.startswith(" ")):
            # 续行：合并到上一行（无论上一行是条目行还是普通行）
            merged[-1] += line
        else:
            merged.append(line)

    # 压缩连续空行为最多一个
    result = []
    prev_empty = False
    for line in merged:
        is_empty = not line.strip()
        if is_empty and prev_empty:
            continue
        result.append(line)
        prev_empty = is_empty

    return result


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """按自然段落优先切分，超长段落再按字符数滑窗分块（接受纯文本）"""
    paragraphs = [p.strip() for p in re.split(r'\n{2,}', text) if p.strip()]

    chunks = []
    buffer = ""

    for para in paragraphs:
        if len(para) > chunk_size:
            if buffer:
                chunks.append(buffer.strip())
                buffer = ""
            start = 0
            while start < len(para):
                chunk = para[start:start + chunk_size]
                if chunk.strip():
                    chunks.append(chunk.strip())
                start += chunk_size - overlap
        elif len(buffer) + len(para) + 1 <= chunk_size:
            buffer = buffer + ("\n" if buffer else "") + para
        else:
            if buffer:
                chunks.append(buffer.strip())
            buffer = buffer[-overlap:] + "\n" + para if buffer else para

    if buffer.strip():
        chunks.append(buffer.strip())

    return chunks
