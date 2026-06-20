import httpx
import json
import asyncio
import random
import urllib.parse
from bs4 import BeautifulSoup
from typing import List, Dict

# ---- 知网接口常量（来自抓包） ----
CNKI_BASE_URL = "https://kns.cnki.net"
CNKI_GRID_URL = CNKI_BASE_URL + "/kns8s/brief/grid"
CNKI_SEARCH_PAGE_URL = CNKI_BASE_URL + "/kns8s/defaultresult/index"

# 知网中文数据库资源代码（总库）
PRODUCT_STR = "YSTT4HG0,LSTPFY1C,RMJLXHZ3,JQIRZIYA,JUP3MUPD,1UR4K4HZ,BPBAFJ5S,R79MZMCB,MPMFIG1A,WQ0UVIAA,NB3BWEHK,XVLO76FD,HR1YT1Z9,BLZOG7CK,PWFIRAGL,EMRPGLPA,J708GVCE,ML4DRIDX,NLBO1Z6R,NN3FJMUV,"
KUA_KU_CODE = "YSTT4HG0,LSTPFY1C,JUP3MUPD,MPMFIG1A,WQ0UVIAA,BLZOG7CK,PWFIRAGL,EMRPGLPA,NLBO1Z6R,NN3FJMUV"

CRAWL_TIMEOUT = 20.0
CRAWL_DELAY_MIN = 1.0
CRAWL_DELAY_MAX = 2.5

GRID_HEADERS = {
    "Host": "kns.cnki.net",
    "X-Requested-With": "XMLHttpRequest",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Origin": "https://kns.cnki.net",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

# 基础Cookie，Ecp_ClientId 是相对稳定的标识
BASE_COOKIES = {
    "Ecp_ClientId": "7f2893a378ab8ea8a1c8f75c70048cda0V0a8ixDaa",
    "drlang": "ch",
}


def _build_query_json(keyword: str) -> str:
    """构造知网搜索QueryJson参数"""
    query = {
        "Platform": "",
        "Resource": "CROSSDB",
        "Classid": "WD0FTY92",
        "Products": "",
        "QNode": {
            "QGroup": [{
                "Key": "Subject",
                "Title": "",
                "Logic": 0,
                "Items": [{
                    "Field": "SU",
                    "Value": keyword,
                    "Operator": "TOPRANK",
                    "Logic": 0,
                    "Title": "主题"
                }],
                "ChildItems": []
            }]
        },
        "ExScope": 1,
        "SearchType": 2,
        "Rlang": "CHINESE",
        "KuaKuCode": KUA_KU_CODE,
        "Expands": {},
        "SearchFrom": 1,
    }
    return json.dumps(query, ensure_ascii=False)


def _build_grid_data(keyword: str, page_size: int) -> dict:
    """构造 grid 接口的 POST 表单数据"""
    return {
        "boolSearch": "true",
        "QueryJson": _build_query_json(keyword),
        "pageNum": "1",
        "pageSize": str(page_size),
        "dstyle": "listmode",
        "boolSortSearch": "false",
        "productStr": PRODUCT_STR,
        "aside": f"主题：{keyword}",
        "searchFrom": "资源范围：总库",
        "subject": "",
        "turnpage": "1",
        "language": "",
        "uniplatform": "",
        "CurPage": "1",
    }


def _parse_grid_html(html: str, max_results: int) -> List[Dict]:
    """解析 grid 接口返回的 HTML，提取文献列表"""
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("table.result-table-list tbody tr")
    results = []

    for row in rows[:max_results]:
        try:
            # 标题 + 链接：<a class="fz14">
            title_el = row.select_one("td.name a.fz14")
            if not title_el:
                continue
            title = title_el.get_text(separator=" ", strip=True)
            href = title_el.get("href", "")
            if href and not href.startswith("http"):
                href = CNKI_BASE_URL + href

            # 作者：<td class='author'>
            author_el = row.select_one("td.author")
            authors = author_el.get_text("；", strip=True) if author_el else ""

            # 来源期刊：<td class="source">
            source_el = row.select_one("td.source a")
            source = source_el.get_text(strip=True) if source_el else ""

            # 发表日期：<td class="date">
            date_el = row.select_one("td.date")
            year = date_el.get_text(strip=True)[:4] if date_el else ""

            results.append({
                "rec_title": title,
                "rec_authors": authors,
                "rec_year": year,
                "rec_source": source,
                "rec_url": href,
                "rec_abstract": "",
            })
        except Exception:
            continue

    return results


async def search_cnki(keywords: List[str], max_results: int = 5) -> List[Dict]:
    """通过知网 grid 接口搜索相关文献"""
    keyword = " ".join(keywords[:3])
    referer_kw = urllib.parse.quote(keyword)
    headers = {
        **GRID_HEADERS,
        "Referer": f"{CNKI_SEARCH_PAGE_URL}?crossids={urllib.parse.quote(KUA_KU_CODE)}&korder=SU&kw={referer_kw}",
    }
    data = _build_grid_data(keyword, max_results)

    try:
        await asyncio.sleep(random.uniform(CRAWL_DELAY_MIN, CRAWL_DELAY_MAX))
        async with httpx.AsyncClient(
            headers=headers,
            cookies=BASE_COOKIES,
            timeout=CRAWL_TIMEOUT,
            follow_redirects=True,
            verify=False,
        ) as client:
            response = await client.post(CNKI_GRID_URL, data=data)

        if response.status_code == 200 and len(response.text) > 500:
            results = _parse_grid_html(response.text, max_results)
            if results:
                return results

    except Exception:
        pass

    return _fallback_results(keywords, max_results)


def _fallback_results(keywords: List[str], max_results: int) -> List[Dict]:
    """接口调用失败时，返回知网搜索页跳转链接"""
    query = " ".join(keywords[:3])
    encoded = urllib.parse.quote(query)
    search_url = f"{CNKI_SEARCH_PAGE_URL}?dbcode=SCDB&kw={encoded}"
    return [{
        "rec_title": f"关于'{query}'的相关研究（请点击链接查看知网检索结果）",
        "rec_authors": "",
        "rec_year": "",
        "rec_source": "知网",
        "rec_url": search_url,
        "rec_abstract": f"点击链接可查看知网中与'{query}'相关的全部文献。",
    }]
