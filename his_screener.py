#!/usr/bin/env python3
# HIS V6: A-share research only. All prices and financial inputs are dated.
# No fake live rows. Daily jobs never download financial history.
import argparse, csv, datetime as dt, io, json, math, re, statistics, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen
from urllib.parse import urlencode

UNIVERSE = [{'code': '601088', 'name': '中国神华', 'sector': '煤炭', 'moat': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, {'code': '601898', 'name': '中煤能源', 'sector': '煤炭', 'moat': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, {'code': '601225', 'name': '陕西煤业', 'sector': '煤炭', 'moat': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, {'code': '600188', 'name': '兖矿能源', 'sector': '煤炭', 'moat': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, {'code': '000983', 'name': '山西焦煤', 'sector': '煤炭', 'moat': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, {'code': '601857', 'name': '中国石油', 'sector': '油气', 'moat': '周期竞争优势', 'basis': '资源权益、储量、低成本或一体化；国际油价不可由单一企业决定'}, {'code': '600938', 'name': '中国海油', 'sector': '油气', 'moat': '周期竞争优势', 'basis': '资源权益、储量、低成本或一体化；国际油价不可由单一企业决定'}, {'code': '600028', 'name': '中国石化', 'sector': '油气', 'moat': '周期竞争优势', 'basis': '资源权益、储量、低成本或一体化；国际油价不可由单一企业决定'}, {'code': '601919', 'name': '中远海控', 'sector': '集运', 'moat': '周期竞争优势', 'basis': '航线网络、规模、联盟与成本；运价由供需及运力周期决定'}, {'code': '600026', 'name': '中远海能', 'sector': '油运', 'moat': '周期竞争优势', 'basis': '船队规模、客户与航线；运价高度周期性'}, {'code': '601872', 'name': '招商轮船', 'sector': '油运/干散货', 'moat': '周期竞争优势', 'basis': '船队、运营和客户规模；运价高度周期性'}, {'code': '600941', 'name': '中国移动', 'sector': '通信', 'moat': '结构性壁垒', 'basis': '频谱许可、全国通信网络和规模；资费竞争与监管约束'}, {'code': '601728', 'name': '中国电信', 'sector': '通信', 'moat': '结构性壁垒', 'basis': '频谱许可、全国通信网络和规模；资费竞争与监管约束'}, {'code': '600050', 'name': '中国联通', 'sector': '通信', 'moat': '结构性壁垒', 'basis': '频谱许可、全国通信网络和规模；资费竞争与监管约束'}, {'code': '600900', 'name': '长江电力', 'sector': '水电', 'moat': '结构性壁垒', 'basis': '流域资源、工程及调度壁垒；来水、电价与债务风险'}, {'code': '600025', 'name': '华能水电', 'sector': '水电', 'moat': '结构性壁垒', 'basis': '流域资源、工程及调度壁垒；来水、电价与债务风险'}, {'code': '600886', 'name': '国投电力', 'sector': '电力', 'moat': '结构性壁垒', 'basis': '电源布局、资产规模、项目获取；电价和燃料成本约束'}, {'code': '600795', 'name': '国电电力', 'sector': '电力', 'moat': '结构性壁垒', 'basis': '电源布局、资产规模、项目获取；电价和燃料成本约束'}, {'code': '601985', 'name': '中国核电', 'sector': '核电', 'moat': '结构性壁垒', 'basis': '核安全许可、技术运营经验及重资产门槛；电价、建设与监管风险'}, {'code': '003816', 'name': '中国广核', 'sector': '核电', 'moat': '结构性壁垒', 'basis': '核安全许可、技术运营经验及重资产门槛；电价、建设与监管风险'}, {'code': '600011', 'name': '华能国际', 'sector': '火电', 'moat': '结构性壁垒', 'basis': '电源布局、规模及存量资产；煤价、电价及容量机制风险'}, {'code': '600027', 'name': '华电国际', 'sector': '火电', 'moat': '结构性壁垒', 'basis': '电源布局、规模及存量资产；煤价、电价及容量机制风险'}, {'code': '601600', 'name': '中国铝业', 'sector': '有色金属', 'moat': '周期竞争优势', 'basis': '矿产资源、成本和规模；商品价格由全球市场决定'}, {'code': '600362', 'name': '江西铜业', 'sector': '有色金属', 'moat': '周期竞争优势', 'basis': '矿产资源、成本和规模；商品价格由全球市场决定'}, {'code': '601899', 'name': '紫金矿业', 'sector': '有色金属', 'moat': '周期竞争优势', 'basis': '矿产资源、成本和规模；商品价格由全球市场决定'}, {'code': '601006', 'name': '大秦铁路', 'sector': '铁路', 'moat': '结构性壁垒', 'basis': '路网、区位、重资产和特许经营；运价政策与替代风险'}, {'code': '601816', 'name': '京沪高铁', 'sector': '铁路', 'moat': '结构性壁垒', 'basis': '路网、区位、重资产和特许经营；运价政策与替代风险'}, {'code': '601298', 'name': '青岛港', 'sector': '港口', 'moat': '结构性壁垒', 'basis': '稀缺岸线、区位、集疏运网络；吞吐量及费率约束'}, {'code': '600018', 'name': '上港集团', 'sector': '港口', 'moat': '结构性壁垒', 'basis': '稀缺岸线、区位、集疏运网络；吞吐量及费率约束'}, {'code': '600377', 'name': '宁沪高速', 'sector': '高速公路', 'moat': '结构性壁垒', 'basis': '通道区位、收费权和路网；收费期限、政策与车流风险'}, {'code': '600350', 'name': '山东高速', 'sector': '高速公路', 'moat': '结构性壁垒', 'basis': '通道区位、收费权和路网；收费期限、政策与车流风险'}]
CODES={x["code"]:x for x in UNIVERSE}
TODAY=dt.datetime.now(ZoneInfo("Asia/Shanghai")).date()
NOW=dt.datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
FY=TODAY.year-(1 if TODAY.month>=5 else 2)
CYCLIC={"煤炭","油气","集运","油运","油运/干散货","有色金属"}
UTILITY={"水电","电力","核电","火电","铁路","港口","高速公路"}
HEAD={"User-Agent":"Mozilla/5.0","Accept":"*/*"}
def n(x):
    try:
        if x is None or isinstance(x,bool):return None
        y=float(str(x).replace(",","").replace("%",""))
        return y if math.isfinite(y) else None
    except (ValueError,TypeError):return None
def good(x):return x is not None and isinstance(x,(int,float)) and math.isfinite(x)
def positive(x):return good(x) and x>0
def date(x):
    try:return dt.date.fromisoformat(str(x)[:10])
    except (ValueError,TypeError):return None
def age(x):
    d=date(x)
    return (TODAY-d).days if d else 99999
def ratio(a,b):return a/b if good(a) and positive(b) else None
def avg(xs):return statistics.mean(xs) if xs and all(good(x) for x in xs) else None
def median(xs):return statistics.median(xs) if xs and all(good(x) for x in xs) else None
def quantile(xs,q):
    if not xs or not all(good(x) for x in xs):return None
    a=sorted(xs);i=(len(a)-1)*q;j=int(i)
    return a[j]+(a[min(j+1,len(a)-1)]-a[j])*(i-j)
def fmt(x,d=2):return f"{x:.{d}f}" if good(x) else "缺数据"
def symbol(c):return ("sh" if c.startswith("6") else "sz")+c
def save(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(",",":")),encoding="utf-8")
    temp.replace(path)
def load(path,default):
    try:return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError,ValueError):return default
def http(url,params=None,referer=None,timeout=8):
    if params:url+="?"+urlencode(params)
    headers={**HEAD}
    if referer:headers["Referer"]=referer
    with urlopen(Request(url,headers=headers),timeout=timeout) as r:
        b=r.read(8_000_001)
        if len(b)>8_000_000:raise ValueError("响应过大")
        return b
def parse_quotes(raw):
    result={}
    for sym,body in re.findall(r'v_((?:sh|sz)\d{6})="([^"]*)"',raw):
        f=body.split("~");c=sym[2:]
        if c not in CODES or sym!=symbol(c) or len(f)<31 or f[2]!=c:continue
        p=n(f[3]);d=date(f[30][:4]+"-"+f[30][4:6]+"-"+f[30][6:8])
        if not positive(p) or not d or not 0<=(TODAY-d).days<=10:continue
        cap=n(f[45]) if len(f)>45 else None;flt=n(f[44]) if len(f)>44 else None
        if not (positive(cap) and good(flt) and 0<=flt<=cap*1.01 and 1e6<=cap*1e8/p<=1e12):cap=None
        result[c]={"price":p,"cap":cap,"date":d.isoformat(),"time":f[30],"source":"腾讯财经公开A股报价"}
    return result
def quotes():
    a={}
    try:a=parse_quotes(http("https://qt.gtimg.cn/q="+",".join(map(symbol,CODES)),referer="https://gu.qq.com/").decode("gb18030",errors="replace"))
    except Exception as e:print("Tencent quote unavailable:",str(e)[:180],flush=True)
    missing=[c for c in CODES if c not in a]
    if missing:
        try:
            raw=http("https://hq.sinajs.cn/list="+",".join(map(symbol,missing)),referer="https://finance.sina.com.cn/").decode("gb18030",errors="replace")
            for sym,body in re.findall(r'var hq_str_((?:sh|sz)\d{6})="([^"]*)"',raw):
                c=sym[2:];f=body.split(",")
                if c not in missing or len(f)<32:continue
                p=n(f[3]);d=date(f[30])
                if positive(p) and d and 0<=(TODAY-d).days<=10:
                    a[c]={"price":p,"cap":None,"date":d.isoformat(),"time":f[31],"source":"新浪A股备用报价（无市值）"}
        except Exception as e:print("Sina quote unavailable:",str(e)[:180],flush=True)
    return a
# Targeted F10 public-data requests; no whole-market quote pagination.
def emrows(code,kind):
    sec=code+"."+symbol(code)[:2].upper()
    if kind=="div":
        url="https://datacenter-web.eastmoney.com/api/data/v1/get"
        params={"reportName":"RPT_SHAREBONUS_DET","columns":"ALL","filter":f'(SECURITY_CODE="{code}")',"pageSize":100,"pageNumber":1,"sortColumns":"REPORT_DATE","sortTypes":"-1","source":"WEB","client":"WEB"}
    else:
        url="https://datacenter.eastmoney.com/securities/api/data/v1/get"
        report="RPT_F10_FINANCE_MAINFINADATA" if kind=="reports" else "RPT_F10_FINANCE_GCASHFLOW"
        params={"reportName":report,"columns":"ALL","filter":f'(SECUCODE="{sec}")',"pageSize":100,"pageNumber":1,"sortColumns":"REPORT_DATE","sortTypes":"-1","source":"HSF10","client":"PC"}
    result=[]
    for page in range(1,4):
        params["pageNumber"]=page
        j=json.loads(http(url,params,referer="https://data.eastmoney.com/",timeout=9))
        r=j.get("result")
        if not isinstance(r,dict) or not isinstance(r.get("data"),list):raise ValueError("财务响应结构异常")
        for x in r["data"]:
            if str(x.get("SECURITY_CODE") or str(x.get("SECUCODE","")).split(".")[0]).zfill(6)==code:result.append(x)
        if page>=int(r.get("pages") or 1):break
    else:
        raise ValueError("结果页数超限，未使用截断数据")
    if not result:raise ValueError("无可验证证券数据")
    return result
def parse_reports(rows,kind):
    out={}
    fields=({"profit":"PARENTNETPROFIT","eps":"EPSJB","roe":"ROEJQ","book":"BPS","revenue":"TOTALOPERATEREVE","deduct":"KCFJCXSYJLR","debt":"ZCFZL","ocfps":"MGJYXJJE","margin":"XSMLL","interest_cover":"INTSTCOVRATE"} if kind=="reports" else {"ocf":"NETCASH_OPERATE","capex":"CONSTRUCT_LONG_ASSET"})
    for r in rows:
        d=date(r.get("REPORT_DATE"));notice=date(r.get("NOTICE_DATE") or r.get("UPDATE_DATE"))
        if not d or d>TODAY or d.year<FY-10 or (notice and notice>TODAY) or (d.month,d.day) not in ((3,31),(6,30),(9,30),(12,31)):continue
        x={k:n(r.get(f)) for k,f in fields.items()}
        if kind=="reports":
            if x["profit"] is None or x["eps"] is None:continue
            if x["debt"] is not None and not 0<=x["debt"]<=300:x["debt"]=None
        elif x["ocf"] is None or (good(x["capex"]) and x["capex"]<0):continue
        x["notice"]=notice.isoformat() if notice else None
        key=d.isoformat()
        if key not in out or str(x["notice"] or "")>str(out[key]["notice"] or ""):out[key]=x
    if not out:raise ValueError("核心财务字段未取得")
    return out
def parse_div(rows):
    result={};pending=set();unresolved=set()
    for r in rows:
        fiscal=date(r.get("REPORT_DATE"));ex=date(r.get("EX_DIVIDEND_DATE"))
        if not fiscal or fiscal.year<FY-10 or fiscal>TODAY:continue
        status=str(r.get("ASSIGN_PROGRESS") or "")
        desc=str(r.get("IMPL_PLAN_PROFILE") or r.get("PREPLAN_PROFILE") or "")
        amt=n(r.get("PRETAX_BONUS_RMB"))
        if "取消" in status or "终止" in status:continue
        if any(t in desc for t in ("不派发现金","不进行利润分配","不分配","不派现")) and not positive(amt) and ("股东大会" in status or "实施" in status):
            result[(fiscal.isoformat(),"no") ]={"year":fiscal.year,"period":fiscal.isoformat(),"ex":None,"dps":0,"shares":None,"special":False,"transfer":False,"zero":True}
            continue
        if "实施" not in status or "未实施" in status or not ex or ex>TODAY:
            if positive(amt):pending.add(fiscal.year)
            continue
        if not good(amt) or amt<0:
            unresolved.add(fiscal.year);continue
        # PRETAX_BONUS_RMB is per ten shares. Validate against plan wording when available.
        match=re.search(r"(?:每)?10\s*股?派(?:发现金(?:红利|股利)?)?\s*([\d.]+)",desc)
        if match and abs(float(match.group(1))-amt)>max(.001,abs(amt)*.002):
            unresolved.add(fiscal.year);continue
        sh=n(r.get("TOTAL_SHARES"))
        if not (positive(sh) and 1e6<=sh<=1e12):sh=None
        transfer=any(positive(n(r.get(k))) for k in ("BONUS_RATIO","TRANSFER_RATIO","BONUS_IT_RATIO"))
        special=any(t in desc for t in ("特别","特殊","一次性"))
        item={"year":fiscal.year,"period":fiscal.isoformat(),"ex":ex.isoformat(),"dps":amt/10,"shares":sh,"special":special,"transfer":transfer,"zero":False}
        key=(fiscal.isoformat(),ex.isoformat())
        if key in result and result[key]!=item:unresolved.add(fiscal.year)
        result[key]=item
    if not result and not pending and not unresolved:raise ValueError("未取得可验证分红状态")
    return {"items":list(result.values()),"pending":sorted(pending),"unresolved":sorted(unresolved)}
def merge_reports(old,new):
    # Keep previous valid historical fields if a temporary provider response omits them.
    for d,v in new.items():
        if d not in old:old[d]=v
        else:
            old[d]={**old[d],**{k:x for k,x in v.items() if x is not None}}
    return old
def refresh_finance(state):
    fund=state.setdefault("fund",{})
    jobs=[]
    for c in CODES:
        for kind in ("reports","cash","div"):
            jobs.append((c,kind))
    jobs.sort(key=lambda j: str(fund.get(j[0],{}).get(j[1]+"_date") or ""))
    # Small batches; stop attempting a provider after repeated failures, retain prior snapshot.
    failed=0;deadline=time.monotonic()+420
    def get(j):
        c,k=j
        try:
            rows=emrows(c,k)
            return c,k,parse_div(rows) if k=="div" else parse_reports(rows,k),None
        except Exception as e:return c,k,None,str(e)[:170]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i in range(0,len(jobs),3):
            if time.monotonic()>=deadline or failed>=9:break
            for c,k,v,err in pool.map(get,jobs[i:i+3]):
                if err:
                    failed+=1;print("FIN",c,k,err,flush=True);continue
                failed=0;f=fund.setdefault(c,{})
                if k=="div":
                    prev_div=f.get("div",{});prev_items=prev_div.get("items",[])
                    if prev_items and v.get("items"):
                        earliest=min(x["year"] for x in v["items"])
                        v["items"]=[x for x in prev_items if x["year"]<earliest]+v["items"]
                        for fld in ("pending","unresolved"):
                            v[fld]=sorted(set(v.get(fld,[])+[y for y in prev_div.get(fld,[]) if y<earliest]))
                    f[k]=v
                else:f[k]=merge_reports(f.get(k,{}),v)
                f[k+"_date"]=TODAY.isoformat()
            time.sleep(.45)
    print("FIN coverage",sum(bool(fund.get(c,{}).get("reports")) for c in CODES),"/31",flush=True)
def weekly_history_child(statepath,output):
    import baostock as bs
    old=load(statepath,{}).get("history",{})
    result={}
    login=bs.login()
    if str(login.error_code)!="0":raise RuntimeError("BaoStock 登录失败")
    try:
        for c in CODES:
            prior=old.get(c,{}).get("points",[])
            start=(TODAY-dt.timedelta(days=365*5+30)).isoformat()
            if prior and age(prior[-1][0])<60:start=(date(prior[-1][0])-dt.timedelta(days=7)).isoformat()
            try:
                q=bs.query_history_k_data_plus(symbol(c)[:2]+"."+c,"date,code,close,peTTM,pbMRQ,tradestatus",start_date=start,end_date=TODAY.isoformat(),frequency="d",adjustflag="3")
                if q.error_code!="0":raise ValueError(q.error_msg)
                bydate={x[0]:x for x in prior}
                new=0
                while q.next():
                    d,code,p,pe,pb,tr=q.get_row_data()
                    if code!=symbol(c)[:2]+"."+c or tr!="1" or not date(d) or date(d)>TODAY or not positive(n(p)):continue
                    bydate[d]=[d,n(pe),n(pb),n(p)]
                    new+=1
                if q.error_code!="0" or not new:continue
                byweek={}
                for d,x in sorted(bydate.items()):
                    if age(d)>365*5+15 or age(d)<0:continue
                    y,w,_=date(d).isocalendar();byweek[(y,w)]=x
                result[c]={"points":list(byweek.values()),"fetched":TODAY.isoformat(),"source":"BaoStock peTTM / pbMRQ，不复权交易日周末样本"}
                save(output,result)
            except Exception as e:print("HISTORY",c,str(e)[:140],flush=True)
    finally:bs.logout()
def forecast_child(output):
    import akshare as ak
    df=ak.stock_profit_forecast_em()
    years=list(range(TODAY.year,TODAY.year+3))
    cols={}
    for y in years:
        matches=[c for c in df.columns if re.search(rf"(?<!\d){y}(?!\d)",str(c)) and ("预测每股收益" in str(c) or ("每股收益" in str(c) and "预测" in str(c)) or "预测EPS" in str(c).upper())]
        if len(matches)==1:cols[y]=matches[0]
    key=next((x for x in ("代码","股票代码") if x in df.columns),None)
    if key is None or len(cols)!=3:raise ValueError("一致预期字段不完整")
    # '研报数' is not number of independent institutions.
    result={}
    for r in df.to_dict("records"):
        c=re.sub(r"\.0$","",str(r.get(key,""))).zfill(6)
        vals=[n(r.get(cols[y])) for y in years]
        if c in CODES and all(good(x) for x in vals):
            result[c]={"years":years,"eps":vals,"reports":n(r.get("研报数")),"date":TODAY.isoformat()}
    save(output,result)
def run_child(args,limit):
    try:
        subprocess.run([sys.executable,__file__,*args],timeout=limit,check=True)
    except Exception as e:print("Optional data job stopped:",str(e)[:180],flush=True)
def industry_refresh(state):
    result=state.setdefault("industry",{})
    for code,label in (("DCOILBRENTEU","布伦特原油"),("DCOILWTICO","WTI原油")):
        try:
            data=http("https://fred.stlouisfed.org/graph/fredgraph.csv",{"id":code,"cosd":(TODAY-dt.timedelta(days=400)).isoformat()},timeout=8).decode()
            points=[]
            for r in csv.DictReader(io.StringIO(data)):
                d=r.get("observation_date") or r.get("DATE");v=n(r.get(code))
                if date(d) and 0<=age(d)<=400 and good(v):points.append([d,v])
            points.sort()
            if len(points)<20:raise ValueError("历史不足")
            last=points[-1];ref=next((p for p in reversed(points) if (date(last[0])-date(p[0])).days>=90),None)
            result[code]={"name":label,"date":last[0],"value":last[1],"unit":"美元/桶","change90":(last[1]/ref[1]-1)*100 if ref and positive(ref[1]) else None,"points":points[-100:],"url":"https://fred.stlouisfed.org/series/"+code,"fetched":TODAY.isoformat()}
        except Exception as e:print("FRED",code,str(e)[:120],flush=True)


def plain(html):
    import html as H
    return re.sub(r"\s+","",H.unescape(re.sub(r"<[^>]+>","",html))).replace("\xa0","")
def nbs_links(html):
    from urllib.parse import urljoin,urlparse
    import html as H
    result={}
    for m in re.finditer(r'<a\b([^>]*)>(.*?)</a>',html,re.I|re.S):
        attrs=m[1];hh=re.search(r'href\s*=\s*["\']([^"\']+)["\']',attrs,re.I)
        if not hh:continue
        title=plain(m[2]+" "+attrs)
        for key,needle in (("energy","能源生产情况"),("materials","流通领域重要生产资料市场价格变动情况")):
            if key in result or needle not in title:continue
            url=urljoin("https://www.stats.gov.cn/sj/zxfb/",H.unescape(hh[1]))
            if urlparse(url).netloc=="www.stats.gov.cn" and re.search(r"/\d{6}/t\d{8}_\d+\.html$",url):
                result[key]=url
    return result
def parse_nbs_energy(html,url):
    t=plain(html);m=re.search(r"(\d{4})年(\d{1,2})(?:[—－-](\d{1,2}))?月份能源生产情况",t)
    if not m:raise ValueError("能源标题未匹配")
    period=m[1]+"年"+m[2]+("—"+m[3] if m[3] else "")+"月"
    release=re.search(r"/t(\d{4})(\d{2})(\d{2})_",url)
    if not release:raise ValueError("发布日期缺失")
    d="-".join(release.groups())
    if not 0<=age(d)<=100:raise ValueError("能源发布过旧")
    metrics=[]
    for label in ("原煤产量","原油产量","天然气产量","发电量"):
        # First exact quantity +同比 pair corresponds to report-period value, not annual accumulation.
        z=re.search(label+r"([\d.]+)(亿吨|万吨|亿立方米|亿千瓦时)[，,]同比(?:增长|上涨|下降|降低)([\d.]+)%",t)
        if z:
            seg=z[0];v=n(z[1]);y=n(z[3])
            if good(v) and good(y):metrics.append({"name":label,"value":v,"unit":z[2],"change":-y if "下降" in seg or "降低" in seg else y,"change_label":"同比"})
    if len(metrics)<2:raise ValueError("能源数量字段不完整")
    return {"title":"规模以上工业能源生产","period":period,"date":d,"url":url,"metrics":metrics,"fetched":TODAY.isoformat()}
def parse_nbs_materials(html,url):
    t=plain(html);m=re.search(r"(\d{4}年\d{1,2}月[上中下]旬)流通领域重要生产资料市场价格变动情况",t)
    if not m:raise ValueError("价格标题未匹配")
    release=re.search(r"/t(\d{4})(\d{2})(\d{2})_",url)
    if not release:raise ValueError("发布日期缺失")
    d="-".join(release.groups())
    if not 0<=age(d)<=90:raise ValueError("价格发布过旧")
    metrics=[]
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",html,re.I|re.S):
        cells=[plain(x) for x in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>",row,re.I|re.S)]
        if len(cells)!=5 or cells[1]!="吨":continue
        name=cells[0]
        if not any(x in name for x in ("山西优混","焦煤","电解铜","铝锭","液化天然气","柴油")):continue
        v,chg,pc=map(n,cells[2:5])
        if not positive(v) or not good(chg) or not good(pc):continue
        if positive(v-chg) and abs(chg/(v-chg)*100-pc)>.25:continue
        metrics.append({"name":name,"value":v,"unit":"元/吨","change":pc,"change_label":"较上期"})
    unique={x["name"]:x for x in metrics}
    if len(unique)<3:raise ValueError("重要生产资料价格表未完整解析")
    return {"title":"流通领域生产资料价格","period":m[1],"date":d,"url":url,"metrics":list(unique.values()),"fetched":TODAY.isoformat()}
def nbs_refresh(state):
    try:
        links=nbs_links(http("https://www.stats.gov.cn/sj/zxfb/",timeout=8).decode("utf-8",errors="replace"))
    except Exception as e:
        print("NBS index unavailable:",str(e)[:120],flush=True);return
    store=state.setdefault("nbs",{})
    for k,parse in (("energy",parse_nbs_energy),("materials",parse_nbs_materials)):
        if k not in links or store.get(k,{}).get("url")==links[k]:continue
        try:store[k]=parse(http(links[k],timeout=8).decode("utf-8",errors="replace"),links[k])
        except Exception as e:print("NBS",k,str(e)[:130],flush=True)

def period(y):return f"{y}-12-31"
def annual_div(f,y,annual):
    d=f.get("div",{})
    if y in d.get("pending",[]) or y in d.get("unresolved",[]):return {"dps":None,"ordinary":None,"total":None,"special":False,"transfer":False,"why":"方案待实施或记录不明确"}
    items=[x for x in d.get("items",[]) if x["year"]==y]
    if not items:return {"dps":None,"ordinary":None,"total":None,"special":False,"transfer":False,"why":"未取得该财年分红记录"}
    # A completed annual distribution/explicit non-distribution is required, not just interim payments.
    if not any(x["period"]==period(y) for x in items):
        return {"dps":None,"ordinary":None,"total":None,"special":False,"transfer":False,"why":"仅有期中或特殊分红，年度方案尚未确认"}
    if any(x["transfer"] for x in items):transfer=True
    else:transfer=False
    ordinary=sum(x["dps"] for x in items if not x["special"]);total=sum(x["dps"] for x in items)
    a=annual or {};shares=ratio(a.get("profit"),a.get("eps"))
    # Plan share counts are estimated cash-distribution bases, not exact amounts paid.
    def cash(x):
        if x["dps"]==0:return 0
        sh=x["shares"]
        return x["dps"]*sh if positive(sh) and positive(shares) and .75<=sh/shares<=1.25 else None
    cashes=[cash(x) for x in items]
    return {"dps":total,"ordinary":ordinary,"total":sum(cashes) if all(good(x) for x in cashes) else None,"special":any(x["special"] for x in items),"transfer":transfer,"why":"已实施财年记录；总额为方案股本估算"}
def ttm(reports,field):
    if not reports:return None,None,None
    latest=max(reports);d=date(latest);v=reports[latest].get(field)
    if d.month==12:
        return v,reports.get(period(d.year-1),{}).get(field),latest
    def roll(y):
        a=reports.get(period(y-1),{}).get(field)
        b=reports.get(f"{y}-{latest[5:]}",{}).get(field)
        c=reports.get(f"{y-1}-{latest[5:]}",{}).get(field)
        return a+b-c if all(good(x) for x in (a,b,c)) else None
    return roll(d.year),roll(d.year-1),latest
def test_low(v,g,y):
    return "gray" if not good(v) else "green" if v>=g else "yellow" if v>=y else "red"
def test_high(v,g,y):
    return "gray" if not good(v) else "green" if v<=g else "yellow" if v<=y else "red"
def lamp(title, checks, notes=None):
    # Known adverse signals are not suppressed by missing data; green requires all core checks.
    levels=[x["level"] for x in checks]
    level="red" if "red" in levels else "gray" if "gray" in levels else "yellow" if "yellow" in levels else "green"
    return {"title":title,"level":level,"checks":checks,"notes":notes or []}
def check(name,v,level,rule):
    return {"name":name,"value":v,"level":level,"rule":rule}
def pct_change(a,b):return (a/b-1)*100 if good(a) and positive(b) else None
def valuation_rank(hist,metric,profit):
    pts=hist.get("points",[])
    col=1 if metric=="PE" else 2
    dated=[x for x in pts if len(x)>=4 and date(x[0]) and 0<=age(x[0])<=365*5+15 and good(x[col])]
    if not dated:return {"metric":metric,"rank":None,"date":None,"count":0,"value":None,"level":"red" if good(profit) and profit<0 else "gray"}
    last=dated[-1]
    # compare positive observations only; negative PE is not a cheap stock.
    eligible=[x[col] for x in dated[:-1] if x[col]>0]
    span=(date(last[0])-date(dated[0][0])).days
    value=last[col];rank=None
    if age(last[0])<=21 and span>=365*4.5 and len(eligible)>=200 and value>0:
        rank=100*(sum(x<value for x in eligible)+.5*sum(x==value for x in eligible))/len(eligible)
    level="red" if (good(profit) and profit<0) or (metric=="PE" and value<=0 and age(last[0])<=21) else test_high(rank,40,75)
    return {"metric":metric,"rank":rank,"date":last[0],"count":len(eligible),"value":value,"span_days":span,"level":level}
def scenario_return(roe,pay,k,pb,book,limited):
    if not (good(roe) and good(pay) and positive(pb) and positive(book)):return None
    # cash payout only. No future rerating, no buyback double counting.
    growth=roe*(1-pay)*k
    if roe<0:growth=roe # negative profitability is not sustainable; no positive dividend
    dy=max(roe,0)*pay/pb
    result={"roe":roe,"payout":pay*100,"k":k*100,"growth":growth,"distribution":dy,"total":growth+dy,"prices":{}}
    for target in (8,10,12,15):
        result["prices"][str(target)]=book*max(roe,0)*pay/(target-growth) if not limited and target>growth and roe>0 and pay>0 else None
    return result
def evaluate(u,state,new_quotes):
    c=u["code"];f=state.get("fund",{}).get(c,{});reports=f.get("reports",{});cash=f.get("cash",{})
    q=state.get("quotes",{}).get(c,{});quote_date=q.get("date");fresh=bool(q and 0<=age(quote_date)<=7 and c in new_quotes)
    p=q.get("price") if 0<=age(quote_date)<=10 else None;cap=q.get("cap") if positive(p) else None
    shares=cap*1e8/p if positive(cap) and positive(p) else None
    latest_key=max(reports,default="");latest=reports.get(latest_key,{})
    tprofit,prevprofit,ttmdate=ttm(reports,"profit")
    trev,prevrev,_=ttm(reports,"revenue")
    ttm_change=pct_change(tprofit,prevprofit)
    bps=latest.get("book");pb=ratio(p,bps);eps_ttm=ratio(tprofit,shares)
    pe=ratio(p,eps_ttm)
    cyc=u["sector"] in CYCLIC
    hist=[]
    for y in range(FY-9,FY+1):
        a=reports.get(period(y),{});cf=cash.get(period(y),{});d=annual_div(f,y,a)
        pay=ratio(d["dps"],a.get("eps"));regular_pay=ratio(d["ordinary"],a.get("eps"))
        fc=cf.get("ocf")-cf["capex"] if good(cf.get("ocf")) and good(cf.get("capex")) else None
        hist.append({"year":y,"profit":a.get("profit"),"eps":a.get("eps"),"roe":a.get("roe"),"book":a.get("book"),"revenue":a.get("revenue"),"deduct":a.get("deduct"),"margin":a.get("margin"),"ocf":cf.get("ocf"),"fcf":fc,"capex":cf.get("capex"),"dps":d["dps"],"ordinary":d["ordinary"],"divcash":d["total"],"special":d["special"],"transfer":d["transfer"],"div_note":d["why"],"payout":pay*100 if good(pay) else None,"regular_payout":regular_pay*100 if good(regular_pay) else None})
    five=hist[-5:];three=hist[-3:];last=five[-1];roe5=avg([x["roe"] for x in five])
    # Any known cash stress is preserved; missing data is never assumed zero.
    divcash=[x["divcash"] for x in three];ocfs=[x["ocf"] for x in three];fcfs=[x["fcf"] for x in three]
    cover=ratio(sum(ocfs),sum(divcash)) if all(good(x) for x in ocfs+divcash) else None
    fcover=ratio(sum(fcfs),sum(divcash)) if all(good(x) for x in fcfs+divcash) else None
    payout=last["payout"]
    pl="red" if good(last["dps"]) and last["dps"]>0 and good(last["eps"]) and last["eps"]<=0 else test_high(payout,80,100)
    lights=[lamp("分红能力",[check("最近完整财年现金派息率",payout,pl,"≤80% 绿；≤100% 黄；超过或亏损仍分红红"),check("三年经营现金流覆盖（估算）",cover,test_low(cover,1.5,1),"≥1.5倍绿；≥1倍黄")],[f"自由现金流覆盖 {fmt(fcover)} 倍：独立提示，扩张投资可能降低该比率；分红总额为方案股本估算。"])]
    prof=[x["profit"] for x in five]
    falls=[pct_change(b,a) for a,b in zip(prof,prof[1:])]
    fallcount=sum(x is not None and x<-10 for x in falls)
    known=len([x for x in falls if x is not None])
    lastfall=falls[-1]
    run3=all(good(x) and x<0 for x in falls[-3:])
    ql="red" if fallcount>=2 or (good(lastfall) and lastfall<-30) or any(good(x) and x<0 for x in prof[-1:]) else "gray" if known!=4 else "yellow" if fallcount or run3 else "green"
    ocf_ratio=ratio(sum(ocfs),sum(x["profit"] for x in three)) if all(good(x) for x in ocfs+[x["profit"] for x in three]) else None
    tlevel="red" if (good(tprofit) and tprofit<0) or (good(ttm_change) and ttm_change<-40) else "gray" if not good(ttm_change) else "yellow" if ttm_change<-15 else "green"
    lights.append(lamp("盈利质量",[check("五年平均加权ROE",roe5,test_low(roe5,10,6),"≥10%绿；≥6%黄"),check("五年明显利润下降次数",fallcount if known==4 else None,ql,"下降超过10%计一次；≥2次或最近年降超30%红"),check("三年经营现金流/归母净利润",ocf_ratio,test_low(ocf_ratio,.8,.5),"≥0.8倍绿；≥0.5倍黄（合并现金流代理）"),check("最新滚动归母利润同比%",ttm_change,tlevel,"降超15%黄；降超40%或亏损红")]))
    ds=[x["ordinary"] for x in five]
    dchange=[pct_change(b,a) for a,b in zip(ds,ds[1:])]
    complete=all(good(x) for x in ds)
    transfers=any(x["transfer"] for x in five)
    # share changes can make per-share history non-comparable; suppress a potentially spurious decline.
    approx_sh=[ratio(x["profit"],x["eps"]) for x in five]
    capital_change=any(positive(a) and positive(b) and abs(b/a-1)>.15 for a,b in zip(approx_sh,approx_sh[1:])) or (positive(shares) and positive(approx_sh[-1]) and abs(shares/approx_sh[-1]-1)>.15)
    suspicious=any(positive(a) and positive(b) and b>2*a and good(x["payout"]) and x["payout"]>100 and not x["special"] for a,b,x in zip(ds,ds[1:],five[1:]))
    decline=sum(good(x) and x<-10 for x in dchange)
    consecutive=0
    for x in reversed(ds):
        if positive(x):consecutive+=1
        else:break
    stable="gray"
    if complete and not (transfers or capital_change or suspicious):
        stable="red" if any(good(x) and x<=-25 for x in dchange) or all(good(x) and x<-10 for x in dchange[-2:]) or decline>=3 or consecutive<3 else "yellow" if decline or consecutive<5 or any(x["special"] for x in five) else "green"
        # Older decline recovered to 95% of pre-decline DPS and last two years stable.
        if stable=="red" and consecutive>=3 and positive(max(ds)) and ds[-1]>=.95*max(ds) and all(good(x) and x>=-10 for x in dchange[-2:]) and good(payout) and payout<=80:
            stable="yellow"
    lights.append(lamp("分红稳定",[check("连续分红年数（近五年）",consecutive if complete else None,stable,"5年且无明显下降绿；3–4年或轻度下降黄；大幅或连续下降红")],[f"明显下降次数：{decline if complete else '待核实'}；特别分红有明示时剔除；疑似特别分红、送转或股本显著变化时不作错误比较。"]+(["存在股本变化、送转或疑似特别分红，历史可比性不足。"] if transfers or capital_change or suspicious else [])))
    debt=latest.get("debt") if latest_key and age(latest_key)<=185 else None;g,y=(60,75) if u["sector"] in UTILITY else (50,70)
    lights.append(lamp("财务安全",[check("最近报告期资产负债率%",debt,test_high(debt,g,y),f"≤{g}%绿；≤{y}%黄；更高红")],[f"利息保障倍数（如有）：{fmt(latest.get('interest_cover'))}；资产负债率不是全部偿债能力。"]))
    history_data=state.get("history",{}).get(c,{})
    valuation_both={k:valuation_rank(history_data,k,tprofit) for k in ("PE","PB")}
    vr=valuation_both["PB" if cyc else "PE"]
    lights.append(lamp("历史估值",[check(f"近五年{vr['metric']}分位%",vr["rank"],vr["level"],"≤40%绿；≤75%黄；更高或亏损红")],[f"BaoStock 最近有效交易日 {vr['date'] or '无'}，正值历史样本 {vr['count']}；不足约五年不评级，非当日估值。"]))
    # Models use contiguous complete annual ROE and earnings, current share count, cash payout.
    longhist=hist if cyc else five
    validhist=[x for x in longhist if good(x["profit"]) and good(x["roe"])]
    history_ok=all(good(x["profit"]) and good(x["roe"]) for x in five)
    es=[ratio(x["profit"],shares) for x in validhist] if history_ok else []
    ros=[x["roe"] for x in validhist] if history_ok else []
    if es and not all(good(x) for x in es):es=[]
    # Exclude special or above-100% distributions from normal cash payout estimator, not from health alerts.
    payhist=[x["regular_payout"]/100 for x in five if good(x["regular_payout"]) and 0<=x["regular_payout"]<=100 and not x["transfer"]]
    npay=min(.8,median(payhist[-3:])) if len(payhist)>=3 and not suspicious else None
    cpay=min(.65,npay*.8) if good(npay) else None
    # If operating cash fails to cover dividends, haircut scenario payout rather than masking risk.
    if good(cpay) and good(cover) and cover<1:cpay*=max(0,cover)
    forecast=state.get("forecasts",{}).get(c,{})
    fe=median(forecast.get("eps",[])) if 0<=age(forecast.get("date"))<=21 and forecast.get("years")==list(range(TODAY.year,TODAY.year+3)) and len(forecast.get("eps",[]))==3 and (forecast.get("reports") or 0)>=3 else None
    normal=median(es) if es else None
    if good(normal) and good(fe):normal=(normal+fe)/2
    conservative=quantile(es,.25) if es else None
    if good(conservative):
        haircut=.7 if cyc else .8
        bounds=[conservative*haircut if conservative>0 else conservative,normal*haircut if normal>0 else normal]
        if good(fe):bounds.append(fe*haircut if fe>0 else fe)
        if good(eps_ttm):bounds.append(eps_ttm*haircut if eps_ttm>0 else eps_ttm)
        conservative=min(bounds)
    upside=quantile(es,.75) if es else None
    if good(upside) and good(normal):upside=max(upside,normal)
    scenarios={}
    for key,e,pa in (("conservative",conservative,cpay),("normal",normal,npay),("upside",upside,min(.85,npay+.05) if good(npay) else None),("stress",conservative*.7 if positive(conservative) else conservative,cpay*.8 if good(cpay) else None)):
        dps=max(0,e)*pa if good(e) and good(pa) else None
        scenarios[key]={"eps":e,"payout":pa*100 if good(pa) else None,"dps":dps,"yield":ratio(dps*100,p) if good(dps) else None,"pe":ratio(p,e)}
    rn=median(ros) if ros else None
    rc=quantile(ros,.25) if ros else None
    if good(rc) and rc>0:rc*=.8
    # Stress current capital base as well; historical ROE is not a guaranteed floor.
    current_roe=ratio(tprofit,shares*bps)*100 if good(tprofit) and positive(shares) and positive(bps) else None
    if good(rc) and good(current_roe):rc=min(rc,current_roe*.8 if current_roe>0 else current_roe)
    ru=quantile(ros,.75) if ros else None
    returns={}
    for key,roe,pa,k in (("conservative",rc,cpay,0),("normal",rn,npay,.4 if cyc else .5),("upside",ru,min(.85,npay+.05) if good(npay) else None,.65 if cyc else .75)):
        returns[key]=scenario_return(roe,pa,k,pb,bps,u["sector"]=="高速公路")
    # Historical sample count and current fundamental freshness gate. No manual sign-off.
    reasons=[]; missing=[]
    cs=scenarios["conservative"];nr=returns["normal"];cr=returns["conservative"]
    tests=[("总市值不足300亿元",cap,300,">="),("五年ROE不足8%",roe5,8,">="),("保守PE超过15倍",cs["pe"],15,"<="),("保守股息率不足4%",cs["yield"],4,">="),("正常总回报不足10%",nr["total"] if nr else None,10,">="),("保守总回报不足6%",cr["total"] if cr else None,6,">=")]
    for label,value,limit,op in tests:
        if not good(value):missing.append(label.split("不足")[0].split("超过")[0]+"缺数据")
        elif (value<limit if op==">=" else value>limit):reasons.append(label)
    if not fresh:missing.append("本次未取得有效报价")
    if good(tprofit) and tprofit<=0:reasons.append("最新TTM归母利润非正")
    if not 0<=age(f.get("reports_date"))<=21 or not 0<=age(f.get("div_date"))<=21 or not 0<=age(f.get("cash_date"))<=21:missing.append("财务或分红更新超期")
    if not latest_key or age(latest_key)>185:missing.append("最新报告期过旧")
    if not history_ok:missing.append("五个完整财年盈利/ROE不足")
    if good(conservative) and conservative<=0:reasons.append("保守盈利非正")
    if capital_change:missing.append("历史股本变化显著，跨期模型仅供参考")
    reds=[x["title"] for x in lights if x["level"]=="red"]
    grays=[x["title"] for x in lights if x["level"]=="gray"]
    if reds:status="风险关注"
    elif reasons:status="暂不达标"
    elif missing or grays:status="数据待补"
    else:status="估值候选"
    # Some caution flags may coexist with missing data, never hide them.
    signals=[]
    if good(ttm_change):signals.append(f"滚动归母利润同比 {ttm_change:+.1f}%")
    if good(last["deduct"]) and positive(last["profit"]):
        signals.append(f"最近完整财年扣非/归母利润 {last['deduct']/last['profit']*100:.1f}%")
    if good(fcover) and fcover<1:signals.append("三年简化自由现金流估算不足以覆盖现金分红")
    if capital_change:signals.append("股本变化较大，盈利与每股历史可能不可比；勿将历史值视为未来底线")
    if u["sector"] in CYCLIC:question="供给会否扩张、产品价差收窄？历史低谷利润能否重复出现？"
    elif u["sector"] in UTILITY:question="监管价格、利用小时或收费期限变化，能否抵消资本开支和融资成本？"
    else:question="资费、用户增长和资本开支能否带来持续现金回报？"
    return {**u,"quote":q,"quote_current":fresh,"price":p,"cap":cap,"pb":pb,"pe":pe,"eps_ttm":eps_ttm,"ttm_profit":tprofit,"ttm_previous":prevprofit,"ttm_revenue":trev,"ttm_revenue_previous":prevrev,"ttm_change":ttm_change,"ttm_date":ttmdate,"roe5":roe5,"latest_period":latest_key or None,"debt":debt,"book":bps,"hist":hist,"lamps":lights,"valuation":vr,"valuation_both":valuation_both,"scenarios":scenarios,"returns":returns,"normal_years":len(ros),"forecast":forecast if good(fe) else None,"status":status,"reasons":reasons,"missing":missing+grays,"risk":reds,"signals":signals,"question":question,"dates":{k:f.get(k+"_date") for k in ("reports","cash","div")}}
def industry_summary(rows,state):
    items=[]
    for sec in dict.fromkeys(x["sector"] for x in UNIVERSE):
        group=[x for x in rows if x["sector"]==sec]
        periods={x["ttm_date"] for x in group if x["ttm_date"]}
        p=max(periods,default=None)
        matched=[x for x in group if x["ttm_date"]==p and all(good(x[k]) for k in ("ttm_profit","ttm_previous","ttm_revenue","ttm_revenue_previous"))]
        pr=pct_change(sum(x["ttm_profit"] for x in matched),sum(x["ttm_previous"] for x in matched)) if matched else None
        rev=pct_change(sum(x["ttm_revenue"] for x in matched),sum(x["ttm_revenue_previous"] for x in matched)) if matched else None
        if not good(pr) or not good(rev) or len(matched)<max(1,math.ceil(len(group)*.6)):trend="数据不足"
        elif pr>=10 and rev>=0:trend="样本盈利改善"
        elif pr<-10:trend="样本盈利承压"
        else:trend="样本盈利变化温和/分化"
        items.append({"sector":sec,"count":len(group),"matched":len(matched),"period":p,"profit_change":pr,"revenue_change":rev,"trend":trend})
    return items
def demo_state():
    # Explicit synthetic fixtures, never publish to the live workflow.
    state={"version":6,"fund":{},"quotes":{},"history":{},"forecasts":{}}
    for i,u in enumerate(UNIVERSE):
        c=u["code"];p=20+i/2;sh=5e9;cap=p*sh/1e8
        state["quotes"][c]={"price":p,"cap":cap,"date":TODAY.isoformat(),"source":"虚构演示"}
        f={"reports":{},"cash":{},"div":{"items":[],"pending":[],"unresolved":[]},"reports_date":TODAY.isoformat(),"cash_date":TODAY.isoformat(),"div_date":TODAY.isoformat()}
        for y in range(FY-9,FY+1):
            f["reports"][period(y)]={"profit":sh*(3+.06*(y-FY)),"eps":3+.06*(y-FY),"roe":15+i/10,"book":20,"revenue":sh*10,"deduct":sh*2.5,"debt":38+i%4*9,"notice":None}
            f["cash"][period(y)]={"ocf":sh*4,"capex":sh,"notice":None}
            f["div"]["items"].append({"year":y,"period":period(y),"ex":f"{y+1}-04-01","dps":1.9,"shares":sh,"special":False,"transfer":False,"zero":False})
        # Construct a disclosed latest cumulative report matching prior year.
        m=9 if TODAY.month>=11 else 6 if TODAY.month>=9 else 3 if TODAY.month>=5 else 9
        yy=TODAY.year if TODAY.month>=5 else TODAY.year-1
        day={3:31,6:30,9:30}[m]
        for y in (yy,yy-1):
            key=f"{y}-{m:02}-{day}"
            f["reports"][key]={"profit":sh*3*m/12,"eps":3*m/12,"roe":15*m/12,"book":20,"revenue":sh*10*m/12,"deduct":sh*2.5*m/12,"debt":38+i%4*9,"notice":None}
        state["fund"][c]=f
        points=[]
        for j in range(261):
            d=TODAY-dt.timedelta(days=(260-j)*7)
            points.append([d.isoformat(),8+(j%40)/5,1+(j%20)/20,p])
        state["history"][c]={"points":points,"fetched":TODAY.isoformat(),"source":"虚构演示"}
    return state
def main():
    parser=argparse.ArgumentParser(description="HIS V6 A-share automatic research")
    parser.add_argument("--mode",choices=["auto","daily","fundamentals"],default="auto")
    parser.add_argument("--state",default="state.json")
    parser.add_argument("--out",default="_site")
    parser.add_argument("--demo",action="store_true")
    parser.add_argument("--history-child",nargs=2,help=argparse.SUPPRESS)
    parser.add_argument("--forecast-child",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.history_child:return weekly_history_child(*args.history_child)
    if args.forecast_child:return forecast_child(args.forecast_child)
    old=load(args.state,{})
    if old.get("version")!=6 or old.get("demo"):old={"version":6}
    state=demo_state() if args.demo else old
    new=state["quotes"] if args.demo else quotes()
    mode=args.mode
    if mode=="auto":mode="fundamentals" if not state.get("last_fund_attempt") else "daily"
    if not args.demo:
        q=state.setdefault("quotes",{})
        for c,v in new.items():
            if str(v["date"])>=str(q.get(c,{}).get("date","")):q[c]=v
        new={c:v for c,v in new.items() if q.get(c)==v}
        if mode=="fundamentals":
            state["last_fund_attempt"]=TODAY.isoformat()
            refresh_finance(state)
            save(args.state,state)
            p=Path(args.out).parent/"history_update.json"
            if p.exists():p.unlink()
            run_child(["--history-child",args.state,str(p)],210)
            state.setdefault("history",{}).update(load(p,{}))
            save(args.state,state)
            p=Path(args.out).parent/"forecast_update.json"
            if p.exists():p.unlink()
            run_child(["--forecast-child",str(p)],100)
            state.setdefault("forecasts",{}).update(load(p,{}))
            industry_refresh(state)
            nbs_refresh(state)
    rows=[evaluate(u,state,new) for u in UNIVERSE]
    for r in rows:
        same=[x for x in rows if x["sector"]==r["sector"] and x["code"]!=r["code"]]
        own=(r.get("hist") or [{}])[-1]
        margins=[x["hist"][-1]["margin"] for x in same if x.get("hist") and good(x["hist"][-1].get("margin"))]
        roes=[x["roe5"] for x in same if good(x.get("roe5"))]
        r["peer_evidence"]={"year":own.get("year"),"margin":own.get("margin"),"margin_median":median(margins),"margin_samples":len(margins),"roe5_median":median(roes),"roe_samples":len(roes)}
    # Do not mark a stale/partial refresh as an exit. Only compare known, complete research decisions.
    prev=state.get("decisions",{});events=state.get("events",[])
    if len(new)>=25 and not args.demo:
        comparable={"估值候选","暂不达标","风险关注"}
        for r in rows:
            c=r["code"];status=r["status"]
            if r["quote_current"] and not r["missing"] and status in comparable:
                if c in prev and prev[c]!=status:
                    events.append({"date":TODAY.isoformat(),"code":c,"name":r["name"],"from":prev[c],"to":status,"reason":r["reasons"]+r["risk"]})
                prev[c]=status
            elif r["quote_current"] and r["risk"] and prev.get(c)=="估值候选" and not r["missing"]:
                events.append({"date":TODAY.isoformat(),"code":c,"name":r["name"],"from":prev[c],"to":"风险关注","reason":r["risk"]})
                prev[c]="风险关注"
        state["decisions"]=prev
        state["events"]=events[-100:]
    snapshot={"version":6,"generated":NOW,"mode":mode,"demo":args.demo,"quote_coverage":len(new),"universe_count":len(UNIVERSE),"last_fund_attempt":state.get("last_fund_attempt"),"rows":rows,"industries":industry_summary(rows,state),"industry_prices":state.get("industry",{}),"nbs":state.get("nbs",{}),"events":state.get("events",[])}
    if not args.demo:save(args.state,state)
    save(Path(args.out)/"snapshot.json",snapshot)
    print("V6 SNAPSHOT",json.dumps({"mode":mode,"quote_coverage":len(new),"reports":sum(bool(r["latest_period"]) for r in rows),"roe5":sum(good(r["roe5"]) for r in rows),"historical_valuation":sum(good(r["valuation"]["rank"]) for r in rows),"candidates":sum(r["status"]=="估值候选" for r in rows)},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
