import requests
import json
import urllib3
from html.parser import HTMLParser

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CNKI_COOKIES = {
    "Ecp_ClientId": "7f2893a378ab8ea8a1c8f75c70048cda0V0a8ixDaa",
    "drlang": "ch",
}

keyword = "java"
en_size = 5

# ========== 测试英文搜索 ==========
print(f"=== 搜索英文文献 [{keyword}] ===")

query_json = json.dumps({
    "Platform": "",
    "Resource": "CROSSDB",
    "Classid": "WD0FTY92",
    "Products": "CJFQ,CAPJ,WWJD,CJTL,CDFD,CMFD,CPFD,IPFD,CPVD,WWPD,CCND,SCSF,SCHF,SCSD,SOSD,SNAD,CCJD,WBFD,WWBD,CCVD,CJFN",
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
    "Rlang": "FOREIGN",
    "KuaKuCode": "YSTT4HG0,LSTPFY1C,JUP3MUPD,MPMFIG1A,WQ0UVIAA,BLZOG7CK,PWFIRAGL,EMRPGLPA,NLBO1Z6R,NN3FJMUV",
    "Expands": {},
    "SearchFrom": 12,
    "View": ""
}, ensure_ascii=False)

grid_headers = {
    "Host": "kns.cnki.net",
    "Pragma": "no-cache",
    "Cache-Control": "no-cache",
    "sec-ch-ua-platform": "\"Windows\"",
    "X-Requested-With": "XMLHttpRequest",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "sec-ch-ua": "\"Chromium\";v=\"146\", \"Not-A.Brand\";v=\"24\", \"Google Chrome\";v=\"146\"",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "sec-ch-ua-mobile": "?0",
    "Origin": "https://kns.cnki.net",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
    "Referer": f"https://kns.cnki.net/kns8s/defaultresult/index?crossids=YSTT4HG0%2CLSTPFY1C%2CJUP3MUPD%2CMPMFIG1A%2CWQ0UVIAA%2CBLZOG7CK%2CPWFIRAGL%2CEMRPGLPA%2CNLBO1Z6R%2CNN3FJMUV&korder=SU&kw={keyword}",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

grid_data = {
    "boolSearch": "true",
    "QueryJson": query_json,
    "pageNum": "1",
    "pageSize": str(en_size),
    "dstyle": "listmode",
    "boolSortSearch": "false",
    "productStr": "YSTT4HG0,LSTPFY1C,RMJLXHZ3,JQIRZIYA,JUP3MUPD,1UR4K4HZ,BPBAFJ5S,R79MZMCB,MPMFIG1A,WQ0UVIAA,NB3BWEHK,XVLO76FD,HR1YT1Z9,BLZOG7CK,PWFIRAGL,EMRPGLPA,J708GVCE,ML4DRIDX,NLBO1Z6R,NN3FJMUV,",
    "aside": f"主题：{keyword}",
    "searchFrom": "资源范围：总库",
    "subject": "",
    "turnpage": "1",
    "language": "",
    "uniplatform": "",
    "CurPage": "1",
}

resp = requests.post("https://kns.cnki.net/kns8s/brief/grid", headers=grid_headers, cookies=CNKI_COOKIES, data=grid_data, timeout=20, verify=False)
print(f"状态码: {resp.status_code}")
print(f"响应长度: {len(resp.text)}")
print(f"响应前500字: {resp.text[:500]}")
print()

# 解析
filenames = []
titles = []

class GridParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self._in_name_a = False
        self._current_title = ""
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "input" and d.get("class") == "cbItem":
            v = d.get("value", "")
            if v: filenames.append(v)
        if tag == "a" and "fz14" in d.get("class", ""):
            self._in_name_a = True
            self._current_title = ""
    def handle_endtag(self, tag):
        if tag == "a" and self._in_name_a:
            self._in_name_a = False
            if self._current_title.strip():
                titles.append(self._current_title.strip())
    def handle_data(self, data):
        if self._in_name_a:
            self._current_title += data

GridParser().feed(resp.text)
print(f"解析到 {len(filenames)} 条英文文献")
for i, (fn, t) in enumerate(zip(filenames, titles)):
    print(f"  [{i+1}] {t}")
print()

