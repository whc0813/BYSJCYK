import requests


headers = {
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
    "Referer": "https://kns.cnki.net/kns8s/defaultresult/index?crossids=YSTT4HG0%2CLSTPFY1C%2CJUP3MUPD%2CMPMFIG1A%2CWQ0UVIAA%2CBLZOG7CK%2CPWFIRAGL%2CEMRPGLPA%2CNLBO1Z6R%2CNN3FJMUV&korder=SU&kw=java",
    "Accept-Language": "zh-CN,zh;q=0.9"
}
cookies = {
    "_c_WBKFRo": "Jjuk6Aq6wuqX1z1m1wv94aunx8ndeailQrHsYZoW",
    "Ecp_ClientId": "7f2893a378ab8ea8a1c8f75c70048cda0V0a8ixDaa",
    "TDC_itoken": "1172187124%3A1773396755",
    "LID": "WEEvREcwSlJHSldTTEYyRGxtRkFmc2RqVklHbzhWQ0Ntb0svY2RmVjVnaz0=$9A4hF_YAuvQ5obgVAqNKPCYcEjKensW4IQMovwHtwkF4VYPoHbKxJw!!",
    "Ecp_notFirstLogin": "6OEyFn",
    "Ecp_LoginStuts": "{\"IsAutoLogin\":false,\"UserName\":\"CNKI_RNN85BTR\",\"ShowName\":\"173****2346\",\"UserType\":\"jf\",\"BUserName\":\"\",\"BShowName\":\"\",\"BUserType\":\"\",\"r\":\"6OEyFn\",\"Members\":[]}",
    "sensorsdata2015jssdkcross": "%7B%22distinct_id%22%3A%2219ce6af94d410bb-04ff5e2ec67aa08-26061f51-2073600-19ce6af94d51561%22%2C%22first_id%22%3A%22%22%2C%22props%22%3A%7B%7D%2C%22%24device_id%22%3A%2219ce6af94d410bb-04ff5e2ec67aa08-26061f51-2073600-19ce6af94d51561%22%7D",
    "Ecp_ClientIp": "14.213.20.12",
    "Ecp_loginuserjf": "CNKI_RNN85BTR",
    "cnkiUserKey": "8194cf0f-8d98-0d6a-c6a0-a257b1db0b6b",
    "SID_sug": "018106",
    "Ecp_session": "1",
    "kcmscanary": "always",
    "kcmscanarytag": "1773025405",
    "SID_kns_new": "kns15018108",
    "knsadv-searchtype": "%7B%22BLZOG7CK%22%3A%22gradeSearch%2CmajorSearch%22%2C%22MPMFIG1A%22%3A%22gradeSearch%2CmajorSearch%2CsentenceSearch%22%2C%22T2VC03OH%22%3A%22gradeSearch%2CmajorSearch%22%2C%22JQIRZIYA%22%3A%22gradeSearch%2CmajorSearch%2CsentenceSearch%22%2C%22S81HNSV3%22%3A%22gradeSearch%22%2C%22YSTT4HG0%22%3A%22gradeSearch%2CmajorSearch%2CauthorSearch%2CsentenceSearch%22%2C%22ML4DRIDX%22%3A%22gradeSearch%2CmajorSearch%22%2C%22WQ0UVIAA%22%3A%22gradeSearch%2CmajorSearch%22%2C%22VUDIXAIY%22%3A%22gradeSearch%2CmajorSearch%22%2C%22LIQN9Z3G%22%3A%22gradeSearch%22%2C%22NN3FJMUV%22%3A%22gradeSearch%2CmajorSearch%2CauthorSearch%2CsentenceSearch%22%2C%22LSTPFY1C%22%3A%22gradeSearch%2CmajorSearch%2CsentenceSearch%22%2C%22HHCPM1F8%22%3A%22gradeSearch%2CmajorSearch%22%2C%22OORPU5FE%22%3A%22gradeSearch%2CmajorSearch%22%2C%22WD0FTY92%22%3A%22gradeSearch%2CmajorSearch%2CauthorSearch%2CsentenceSearch%22%2C%22BPBAFJ5S%22%3A%22gradeSearch%2CmajorSearch%2CauthorSearch%2CsentenceSearch%22%2C%22EMRPGLPA%22%3A%22gradeSearch%2CmajorSearch%22%2C%22PWFIRAGL%22%3A%22gradeSearch%2CmajorSearch%2CsentenceSearch%22%2C%22U8J8LYLV%22%3A%22gradeSearch%2CmajorSearch%22%2C%22R79MZMCB%22%3A%22gradeSearch%22%2C%22J708GVCE%22%3A%22gradeSearch%2CmajorSearch%22%2C%228JBZLDJQ%22%3A%22gradeSearch%2CmajorSearch%2CsentenceSearch%22%2C%22HR1YT1Z9%22%3A%22gradeSearch%2CmajorSearch%22%2C%22JUP3MUPD%22%3A%22gradeSearch%2CmajorSearch%2CauthorSearch%2CsentenceSearch%22%2C%22NLBO1Z6R%22%3A%22gradeSearch%2CmajorSearch%22%2C%22RMJLXHZ3%22%3A%22gradeSearch%2CmajorSearch%2CsentenceSearch%22%2C%221UR4K4HZ%22%3A%22gradeSearch%2CmajorSearch%2CauthorSearch%2CsentenceSearch%22%2C%22NB3BWEHK%22%3A%22gradeSearch%2CmajorSearch%22%2C%22XVLO76FD%22%3A%22gradeSearch%2CmajorSearch%22%7D",
    "SID_restapi": "018109",
    "personsets": "result%20is%20empty",
    "KNS2COOKIE": "1773802228.132.144584.28953|b25e41a932fd162af3b8c5cff4059fc3",
    "c_m_LinID": "LinID=WEEvREcwSlJHSldTTEYyRGxtRkFmc2RqVklHbzhWQ0Ntb0svY2RmVjVnaz0=$9A4hF_YAuvQ5obgVAqNKPCYcEjKensW4IQMovwHtwkF4VYPoHbKxJw!!&ot=04%2F12%2F2026%2018%3A15%3A13",
    "c_m_expire": "2026-04-12%2018%3A15%3A13",
    "drlang": "ch"
}
url = "https://kns.cnki.net/kns8s/brief/grid"
data = {
    "boolSearch": "true",
    "QueryJson": "{\"Platform\":\"\",\"Resource\":\"CROSSDB\",\"Classid\":\"WD0FTY92\",\"Products\":\"\",\"QNode\":{\"QGroup\":[{\"Key\":\"Subject\",\"Title\":\"\",\"Logic\":0,\"Items\":[{\"Field\":\"SU\",\"Value\":\"java\",\"Operator\":\"TOPRANK\",\"Logic\":0,\"Title\":\"主题\"}],\"ChildItems\":[]}]},\"ExScope\":1,\"SearchType\":2,\"Rlang\":\"CHINESE\",\"KuaKuCode\":\"YSTT4HG0,LSTPFY1C,JUP3MUPD,MPMFIG1A,WQ0UVIAA,BLZOG7CK,PWFIRAGL,EMRPGLPA,NLBO1Z6R,NN3FJMUV\",\"Expands\":{},\"SearchFrom\":1}",
    "pageNum": "1",
    "pageSize": "20",
    "dstyle": "listmode",
    "boolSortSearch": "false",
    "productStr": "YSTT4HG0,LSTPFY1C,RMJLXHZ3,JQIRZIYA,JUP3MUPD,1UR4K4HZ,BPBAFJ5S,R79MZMCB,MPMFIG1A,WQ0UVIAA,NB3BWEHK,XVLO76FD,HR1YT1Z9,BLZOG7CK,PWFIRAGL,EMRPGLPA,J708GVCE,ML4DRIDX,NLBO1Z6R,NN3FJMUV,",
    "aside": "主题：java",
    "searchFrom": "资源范围：总库",
    "subject": "",
    "turnpage": "8Kf6r96aVUubfe4hUZXU-w!!",
    "language": "",
    "uniplatform": "",
    "CurPage": "1"
}
response = requests.post(url, headers=headers, cookies=cookies, data=data)

print(response.text)
print(response)
