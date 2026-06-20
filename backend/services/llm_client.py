from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
)
MODEL = os.getenv("LLM_MODEL", "qwen3.6-plus-2026-04-02")


SUMMARY_PROMPT_TEMPLATE = """请对以下学术文献进行深度分析，生成一份结构完整、内容详实的中文学术摘要。

严格按照以下五个部分输出，每部分以"**标题：**"开头，内容2-4句话，共500-800字：

**研究背景：**
（阐述该研究所处的技术背景、领域现状及当前存在的核心问题与挑战）

**研究目的：**
（明确该研究旨在解决什么问题、达到什么目标、填补哪些空白）

**研究方法：**
（具体说明采用的技术路线、算法、模型、数据集及实验设计）

**主要发现：**
（总结实验结果、关键数据指标、与基线对比的性能提升等核心发现）

**结论与意义：**
（归纳研究结论，阐明理论贡献与实际应用价值，指出未来研究方向）

文献内容：
{text}

注意：
1. 严格保持上述五个标题格式，不得省略任何部分
2. 每部分内容基于文献原文，不得随意编造
3. 使用学术化中文表达，语言简洁准确"""


async def generate_summary(text: str) -> str:
    """生成文献摘要（非流式，用于保存到数据库）"""
    truncated = text[:10000]
    prompt = SUMMARY_PROMPT_TEMPLATE.format(text=truncated)

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


async def generate_summary_stream(text: str):
    """生成文献摘要（流式，用于SSE推送）"""
    truncated = text[:10000]
    prompt = SUMMARY_PROMPT_TEMPLATE.format(text=truncated)

    stream = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        stream=True,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


async def extract_metadata(text: str) -> dict:
    """从文献中抽取元数据"""
    truncated = text[:4000]
    prompt = f"""从以下学术文献内容中提取关键元数据，以JSON格式返回。

需要提取的字段：
- title: 论文标题（字符串）
- authors: 作者列表（字符串，多个作者用逗号分隔）
- pub_year: 发表年份（字符串，如"2023"，不确定则为null）
- journal: 期刊或会议名称（字符串，不确定则为null）
- keywords: 关键词（字符串，多个用逗号分隔，最多5个）
- research_method: 研究方法简述（字符串，50字以内）
- conclusion: 核心结论简述（字符串，100字以内）

文献内容：
{truncated}

请只返回JSON对象，不要返回其他内容。示例格式：
{{"title": "...", "authors": "...", "pub_year": "2023", "journal": "...", "keywords": "...", "research_method": "...", "conclusion": "..."}}"""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    content = response.choices[0].message.content.strip()
    # 提取JSON部分
    if "```" in content:
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    try:
        return json.loads(content)
    except Exception:
        return {}


async def chat_with_context(question: str, context_chunks: list, history: list) -> str:
    """基于文献上下文的问答（非流式）"""
    context = "\n\n".join(context_chunks)
    system_prompt = f"""你是一个专业的学术文献助手，请基于以下文献内容回答用户的问题。
    
回答要求：
1. 仅根据提供的文献内容回答，不要编造信息
2. 回答使用中文，语言清晰准确
3. 如果文献中没有相关信息，请明确说明
4. 对于专业术语给出简明解释

相关文献内容：
{context}"""

    messages = [{"role": "system", "content": system_prompt}]
    # 加入历史对话（最多保留最近6轮）
    for msg in history[-12:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": question})

    response = await client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.5,
    )
    return response.choices[0].message.content.strip()


async def chat_with_context_stream(question: str, context_chunks: list, history: list):
    """基于文献上下文的问答（流式）"""
    context = "\n\n---\n\n".join(
        f"[片段{i+1}]\n{chunk}" for i, chunk in enumerate(context_chunks)
    )
    system_prompt = f"""你是一位专业的学术文献分析助手，用户正在阅读一篇学术论文，你的任务是帮助用户深入理解文献内容。

你的能力范围：
- 术语解释：遇到专业术语时，结合文献给出清晰解释，并说明其在本文中的具体含义
- 方法阐述：详细解释文献中的研究方法、技术路线、算法原理
- 数据解读：解读实验数据、图表结论、与基线的对比结果
- 概念对比：对比文中不同概念、方法或模型的区别与联系
- 内容总结：总结某章节、某实验或整篇文献的核心要点

回答规范：
1. 优先基于文献内容回答，引用时注明"文中指出…"或"根据[片段X]…"
2. 如文献片段信息不足，可结合通用学术知识补充，但需注明"文献中未详述，以下为通用解释："
3. 对复杂问题分点作答，结构清晰
4. 专业术语首次出现时给出括号内的简短解释
5. 使用中文回答，语言准确、学术化但易于理解

文献相关片段：
{context}"""

    messages = [{"role": "system", "content": system_prompt}]
    for msg in history[-12:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": question})

    stream = await client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.5,
        stream=True,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


async def generate_recommendation_reason(paper_info: dict, rec_title: str, rec_abstract: str) -> str:
    """为推荐文献生成推荐理由"""
    prompt = f"""当前文献信息：
标题：{paper_info.get('title', '未知')}
关键词：{paper_info.get('keywords', '未知')}
核心结论：{paper_info.get('conclusion', '未知')}

推荐文献：
标题：{rec_title}
摘要：{rec_abstract[:500] if rec_abstract else '暂无摘要'}

请用2-3句话说明推荐该文献的理由，重点说明它与当前文献的关联性和互补性。直接输出推荐理由，不要添加前缀。"""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
    )
    return response.choices[0].message.content.strip()
