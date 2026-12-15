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
SEED=[dict(x) for x in UNIVERSE]
CODES={x['code']:x for x in UNIVERSE}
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
def symbol(c):
    return ("sh" if c.startswith("6") else "bj" if c.startswith(("4","8","92")) else "sz")+c
def ashare(c):return bool(re.fullmatch(r"(?:60[0135]|68[89]|00[0123]|30[01]|43[0-9]|83[0-9]|87[0-9]|88[0-9]|92[0-9])\d{3}",str(c)))
def code6(v):
    s=re.sub(r"\.0$","",str(v or "").strip()).zfill(6)
    return s if ashare(s) else None
def set_universe(items):
    global UNIVERSE,CODES
    UNIVERSE=items
    CODES={x["code"]:x for x in items}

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
def parse_quotes(raw,allowed=None):
    allowed=set(CODES) if allowed is None else set(allowed)
    result={}
    for sym,body in re.findall(r'v_((?:sh|sz|bj)\d{6})="([^"]*)"',raw):
        f=body.split("~");c=sym[2:]
        if c not in allowed or sym!=symbol(c) or len(f)<47 or f[2]!=c:continue
        p=n(f[3]);d=date(f[30][:4]+"-"+f[30][4:6]+"-"+f[30][6:8])
        if not positive(p) or not d or not 0<=(TODAY-d).days<=10:continue
        cap=n(f[45]);flt=n(f[44])
        if not (positive(cap) and good(flt) and 0<=flt<=cap*1.01 and 1e6<=cap*1e8/p<=1e12):cap=None
        result[c]={"price":p,"cap":cap,"name":f[1],"date":d.isoformat(),"time":f[30],"pe_feed":n(f[39]),"pb_feed":n(f[46]),"source":"腾讯财经A股公开报价"}
    return result
def quotes(codes=None,backup=True):
    wanted=list(dict.fromkeys(codes or CODES));a={}
    deadline=time.monotonic()+55
    for i in range(0,len(wanted),65):
        if time.monotonic()>deadline:break
        block=wanted[i:i+65]
        try:a.update(parse_quotes(http("https://qt.gtimg.cn/q="+",".join(map(symbol,block)),referer="https://gu.qq.com/",timeout=7).decode("gb18030",errors="replace"),block))
        except Exception as e:
            print("Tencent batch unavailable:",str(e)[:150],flush=True)
            if i>=65:break
    missing=[c for c in wanted if c not in a]
    if backup and missing:
        for i in range(0,len(missing),65):
            block=missing[i:i+65]
            try:
                raw=http("https://hq.sinajs.cn/list="+",".join(map(symbol,block)),referer="https://finance.sina.com.cn/",timeout=7).decode("gb18030",errors="replace")
                for sym,body in re.findall(r'var hq_str_((?:sh|sz|bj)\d{6})="([^"]*)"',raw):
                    c=sym[2:];f=body.split(",")
                    if c not in block or sym!=symbol(c) or len(f)<32:continue
                    p=n(f[3]);d=date(f[30])
                    if positive(p) and d and 0<=(TODAY-d).days<=10:a[c]={"price":p,"cap":None,"name":f[0],"date":d.isoformat(),"time":f[31],"source":"新浪备用报价（无市值）"}
            except Exception as e:
                print("Sina batch unavailable:",str(e)[:150],flush=True);break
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
    jobs.sort(key=lambda j: (str(fund.get(j[0],{}).get(j[1]+"_date") or ""), j[1]=="cash"))
    # Do not repeatedly call endpoints that already succeeded today.
    jobs=[j for j in jobs if fund.get(j[0],{}).get(j[1]+"_date")!=TODAY.isoformat()]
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
    ss=load(statepath,{})
    set_universe(ss.get("universe",SEED))
    old=ss.get("history",{})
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
def forecast_child(output,statepath=None):
    import akshare as ak
    if statepath:set_universe(load(statepath,{}).get("universe",SEED))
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
def valuation_rank(hist,metric,profit,current=None,current_date=None):
    col=1 if metric=="PE" else 2
    dated=sorted([x for x in hist.get("points",[]) if len(x)>=4 and date(x[0]) and 0<=age(x[0])<=365*5+15 and good(x[col])],key=lambda x:x[0])
    last=dated[-1] if dated else None
    positive_pts=[[x[0],x[col]] for x in dated if x[col]>0]
    vals=[x[1] for x in positive_pts]
    span=(date(dated[-1][0])-date(dated[0][0])).days if len(dated)>1 else 0
    # Current estimates are compared against actual historical ratios, with time/source disclosed.
    live=good(current) and current_date and 0<=age(current_date)<=10
    value=current if live else last[col] if last else None
    asof=current_date if live else last[0] if last else None
    rank=None
    if last and positive(value) and 0<=age(last[0])<=21 and span>=365*4.5 and len(vals)>=200 and asof and 0<=age(asof)<=21:
        rank=100*(sum(v<value for v in vals)+.5*sum(v==value for v in vals))/len(vals)
    invalid=(metric=="PE" and ((good(profit) and profit<=0) or (good(value) and value<=0))) or (metric=="PB" and good(value) and value<=0)
    return {"metric":metric,"rank":None if invalid else rank,"date":asof,"history_date":last[0] if last else None,"count":len(vals),"value":value,"span_days":span,
            "level":"red" if invalid else test_high(rank,40,75),"quantiles":{str(k):quantile(vals,k/100) for k in (10,25,50,75,90)},"points":positive_pts,
            "basis":"当前行情/财报估算" if live else "BaoStock最近样本","invalid":bool(invalid)}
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
    pe=ratio(p,eps_ttm) if latest_key and age(latest_key)<=185 else None
    if not latest_key or age(latest_key)>185:pb=None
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
    valuation_both={k:valuation_rank(history_data,k,tprofit,pe if k=="PE" else pb,quote_date) for k in ("PE","PB")}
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
    recent=[ratio(x["profit"],shares) for x in five[-3:]]
    recent_base=median(recent) if all(good(x) for x in recent) else None
    conservative=None
    if good(recent_base) and good(normal):
        anchors=[recent_base,normal]
        if good(eps_ttm):anchors.append(eps_ttm)
        if good(fe):anchors.append(fe)
        low=min(anchors)
        conservative=low*(.7 if cyc else .8) if low>0 else low
    upside=quantile(es,.75) if es else None
    if good(upside) and good(normal):upside=max(upside,normal)
    deep=min([conservative]+es) if es and good(conservative) else None
    scenarios={}
    for key,e,pa in (("conservative",conservative,cpay),("normal",normal,npay),("upside",upside,min(.85,npay+.05) if good(npay) else None),("stress",deep,cpay*.8 if good(cpay) else None)):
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
    div_years=three if cyc else [last]
    dvals=[x["ordinary"] for x in div_years]
    compare_shares=[ratio(x["profit"],x["eps"]) for x in div_years]+[shares]
    div_share_change=any(positive(a) and positive(b) and abs(b/a-1)>.15 for a,b in zip(compare_shares,compare_shares[1:]))
    div_suspect=any(positive(a["ordinary"]) and positive(b["ordinary"]) and b["ordinary"]>2*a["ordinary"] and good(b["payout"]) and b["payout"]>100 and not b["special"] for a,b in zip(div_years,div_years[1:]))
    div_base=avg(dvals) if all(good(x) for x in dvals) and not any(x["transfer"] for x in div_years) and not div_share_change and not div_suspect else None
    # No imputation of unobserved dividend payments.
    recent_items=[x for x in f.get("div",{}).get("items",[]) if date(x.get("ex")) and 0<=age(x["ex"])<365]
    ttm_dps=sum(x["dps"] for x in recent_items) if recent_items and 0<=age(f.get("div_date"))<=35 and not any(x["transfer"] for x in recent_items) and not div_share_change else None
    return {**u,"reference_dps":div_base,"reference_years":[x["year"] for x in div_years],"reference_note":"按已实施普通分红估算；所选财年分红缺失或股本不可比则不估算" if div_base is None else "周期行业近三年普通分红均值；其他行业最近完整财年普通分红","reference_yield":ratio(div_base*100,p) if good(div_base) else None,"ttm_dps":ttm_dps,"ttm_yield":ratio(ttm_dps*100,p) if good(ttm_dps) else None,"quote":q,"quote_current":fresh,"price":p,"cap":cap,"pb":pb,"pe":pe,"eps_ttm":eps_ttm,"ttm_profit":tprofit,"ttm_previous":prevprofit,"ttm_revenue":trev,"ttm_revenue_previous":prevrev,"ttm_change":ttm_change,"ttm_date":ttmdate,"roe5":roe5,"latest_period":latest_key or None,"debt":debt,"book":bps,"hist":hist,"lamps":lights,"valuation":vr,"valuation_both":valuation_both,"scenarios":scenarios,"returns":returns,"normal_years":len(ros),"forecast":forecast if good(fe) else None,"status":status,"reasons":reasons,"missing":missing+grays,"risk":reds,"signals":signals,"question":question,"dates":{k:f.get(k+"_date") for k in ("reports","cash","div")}}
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

# V6.1 defaults are explicit research assumptions in percentage points, not market facts.
PREMIUM={"煤炭":4.5,"油气":4.0,"有色金属":4.5,"集运":5.0,"油运":5.0,"油运/干散货":5.0,
         "水电":2.5,"电力":2.5,"核电":2.5,"火电":2.5,"通信":3.0,"铁路":2.8,"港口":2.8,"高速公路":2.8,
         "公用事业":2.5,"钢铁":4.5,"化工":4.5,"建材":4.0}
SW_ALLOWED={"煤炭开采":"煤炭","焦炭":"煤炭","油气开采":"油气","炼化及贸易":"油气","油服工程":"油气",
            "工业金属":"有色金属","贵金属":"有色金属","小金属":"有色金属","能源金属":"有色金属",
            "电力":"电力","燃气":"公用事业","通信服务":"通信","航运港口":"集运","铁路公路":"铁路",
            "普钢":"钢铁","特钢":"钢铁","冶钢原料":"钢铁","化学原料":"化工","水泥":"建材"}
CYCLIC.update({"钢铁","化工","建材"})
UTILITY.update({"公用事业"})
def clean_industry(v):return str(v or "").strip().replace("Ⅱ","").replace("II","").removesuffix("(申万)").removesuffix("（申万）")
def parse_bond_html(html):
    # Match the named curve and the actual 10-year column, not table positions.
    for table in re.findall(r"<table\b[^>]*>(.*?)</table>",html,re.I|re.S):
        rows=[[plain(x) for x in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>",row,re.I|re.S)] for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",table,re.I|re.S)]
        ix=None; candidates=[]
        for cells in rows:
            if "10年" in cells and "日期" in cells and "曲线名称" in cells:
                ix=(cells.index("曲线名称"),cells.index("日期"),cells.index("10年"));continue
            if not ix or len(cells)<=max(ix):continue
            name,day,val=(cells[i] for i in ix)
            if name not in ("中债国债收益率曲线","中债国债收益率曲线(到期)","中债国债收益率曲线（到期）"):continue
            d=date(day);v=n(val)
            if d and 0<=age(d)<=20 and good(v) and 0<v<15:
                candidates.append({"value":v,"date":d.isoformat(),"source":"中国债券信息网·中债国债收益率曲线","url":"https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/historyQuery"})
        if candidates:return max(candidates,key=lambda x:x["date"])
    raise ValueError("未识别到带日期的中债国债10年期曲线")
def update_bond(state):
    try:
        raw=http("https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/historyQuery",
                 {"startDate":(TODAY-dt.timedelta(days=14)).isoformat(),"endDate":TODAY.isoformat(),"gjqx":"0","qxId":"ycqx","locale":"cn_ZH"},timeout=7)
        for enc in ("utf-8","gb18030"):
            try:
                v=parse_bond_html(raw.decode(enc,errors="replace"));break
            except ValueError:v=None
        if not v:raise ValueError("曲线表未能可靠解析")
        if v["date"]>=state.get("bond",{}).get("date",""):state["bond"]=v
    except Exception as e:print("BOND: retaining previous dated observation:",str(e)[:150],flush=True)
def membership_child(output,statepath):
    import akshare as ak
    state=load(statepath,{})
    wanted=set(x["code"] for x in state.get("universe",SEED))|set(state.get("pending_add",[]))
    groups={}
    # Read the official current classification history and intersect with the active A-share list.
    # Names/column definitions checked; if unavailable, use the official industry-index membership.
    try:
        hist=ak.stock_industry_clf_hist_sw()
        required={"股票代码","行业代码","计入日期"}
        if not required.issubset(hist.columns):raise ValueError("申万分类历史字段变更")
        active=ak.stock_info_a_code_name()
        if not {"code","name"}.issubset(active.columns):raise ValueError("在市股票列表字段变更")
        names={code6(x["code"]):str(x["name"]) for x in active.to_dict("records") if code6(x["code"])}
        if len(names)<4000:raise ValueError("在市股票覆盖异常")
        current={}
        for x in hist.to_dict("records"):
            c=code6(x.get("股票代码"));d=date(x.get("计入日期"));ic=re.sub(r"\.0$","",str(x.get("行业代码","")))
            if c not in names or not d or d>TODAY or not re.fullmatch(r"\d{6}",ic):continue
            rank=(d.isoformat(),str(x.get("更新日期","")))
            if c not in current or rank>current[c][0]:current[c]=(rank,ic[:4])
        if len(current)<len(names)*.85:raise ValueError("官方分类覆盖不足")
        by={}
        for c,(_,g) in current.items():by.setdefault(g,{})[c]=names[c]
        # Identify exact industry groups from initial approved traditional sectors.
        sector_prefix={}
        for u in SEED:
            if u["code"] in current:
                g=current[u["code"]][1];sector_prefix.setdefault(g,[]).append(u["sector"])
        # All groups containing approved seeds are eligible; no automatic technology expansion.
        for g,sec in sector_prefix.items():
            unique=list(dict.fromkeys(sec))
            # Label classification with actual known research sectors, retaining the exact SW code.
            label="/".join(unique)
            mapped=unique[0] if len(unique)==1 else "电力" if all(x in UTILITY and x not in {"铁路","港口","高速公路"} for x in unique) else "集运" if any(x in {"集运","油运","油运/干散货","港口"} for x in unique) else "铁路" if any(x in {"铁路","高速公路"} for x in unique) else unique[0]
            groups["SW"+g]={"name":"申万分类 "+g+" · "+label,"code":"SW"+g,"sector":mapped,"members":by[g],"date":TODAY.isoformat(),"scope":"申万最新分类×在市A股名单","full":True}
        if len(groups)<5:raise ValueError("初始行业分类覆盖不足")
        save(output,groups)
        print("SW full classification groups",len(groups),flush=True)
        return
    except Exception as e:print("SW full classification unavailable:",str(e)[:150],flush=True)
    # Fallback: explicitly identified as index constituent scope, not all listed stocks.
    try:
        idx=ak.index_spot_sw(symbol="二级行业")
        for r in idx.to_dict("records"):
            name=clean_industry(r.get("指数名称"));code=str(r.get("指数代码","")).split(".")[0]
            if name not in SW_ALLOWED or not re.fullmatch(r"\d{6}",code):continue
            try:
                df=ak.index_component_sw(symbol=code)
                members={code6(x.get("证券代码")):str(x.get("证券名称","")) for x in df.to_dict("records") if code6(x.get("证券代码"))}
                if not members or not (set(members)&wanted):continue
                groups["IDX"+code]={"name":name,"code":code,"sector":SW_ALLOWED[name],"members":members,"date":TODAY.isoformat(),"scope":"申万二级行业指数成分（非全行业）","full":False}
                save(output,groups)
            except Exception as e:print("SW component",name,str(e)[:120],flush=True)
    except Exception as e:print("SW fallback unavailable:",str(e)[:150],flush=True)
def group_for(code,groups):
    found=[g for g in groups.values() if code in g.get("members",{}) and 0<=age(g.get("date"))<=45]
    full=[g for g in found if g.get("full")]
    a=full or found
    # Inconsistent duplicate classifications must not produce a made-up ranking.
    return a[0] if len(a)==1 else None
def parse_code_input(text):
    vals=re.split(r"[\s,，、;；]+",str(text or "").strip())
    return list(dict.fromkeys(v for v in vals if ashare(v)))
def reconcile_universe(state,add,remove,reset):
    current=[dict(x) for x in (SEED if reset else state.get("universe",SEED))]
    rm=set(remove)
    pending=list(dict.fromkeys(state.get("pending_add",[])+add))
    if reset:pending=add
    current=[x for x in current if x["code"] not in rm]
    cur={x["code"] for x in current};remain=[];groups=state.get("groups",{})
    for c in pending:
        if c in cur or c in rm:continue
        if len(current)>=80:remain.append(c);continue
        seed=next((x for x in SEED if x["code"]==c),None)
        g=group_for(c,groups)
        if seed:current.append(dict(seed));cur.add(c)
        elif g:
            sec=g["sector"]
            # For added shipping-port or railway-road names, retain conservative premium and classify using
            # the company name only when unambiguous; otherwise disclose the broader industry.
            name=g["members"][c]
            if sec=="集运" and "港" in name:sec="港口"
            if sec=="铁路" and ("高速" in name or "公路" in name):sec="高速公路"
            current.append({"code":c,"name":name,"sector":sec,"moat":"行业成员 · 待证实护城河","basis":"自动归入已研究的申万行业；规模、成本、经营结构与定价权须分别判断。"});cur.add(c)
        else:remain.append(c)
    state["universe"]=current
    state["pending_add"]=remain[:80]
    set_universe(current)
    if remain:print("UNCONFIRMED ADDITIONS",",".join(remain),flush=True)
def peer_finance_rows(codes,fy):
    # Targeted requests; avoid downloading annual statements for the whole market.
    result={}
    deadline=time.monotonic()+95
    for i in range(0,len(codes),45):
        if time.monotonic()>=deadline:break
        block=codes[i:i+45]
        filt=f"(REPORTDATE='{fy}-12-31')(SECURITY_CODE in ("+",".join("'"+c+"'" for c in block)+"))"
        params={"reportName":"RPT_LICO_FN_CPD","columns":"ALL","filter":filt,"pageSize":"100","pageNumber":"1","sortColumns":"UPDATE_DATE,SECURITY_CODE","sortTypes":"-1,-1"}
        try:
            d=json.loads(http("https://datacenter-web.eastmoney.com/api/data/v1/get",params,referer="https://data.eastmoney.com/",timeout=8)).get("result")
            if not isinstance(d,dict) or not isinstance(d.get("data"),list) or int(d.get("pages") or 1)>1:raise ValueError("定向业绩报表结构异常")
            for x in d["data"]:
                c=code6(x.get("SECURITY_CODE"));report=date(x.get("REPORTDATE"));notice=date(x.get("NOTICE_DATE") or x.get("UPDATE_DATE"))
                if c not in block or not report or report.isoformat()!=period(fy) or (notice and notice>TODAY):continue
                val={"year":fy,"revenue":n(x.get("TOTAL_OPERATE_INCOME")),"profit":n(x.get("PARENT_NETPROFIT")),"roe":n(x.get("WEIGHTAVG_ROE")),"margin":n(x.get("XSMLL")),"eps":n(x.get("BASIC_EPS")),"book":n(x.get("BPS"))}
                if good(val["revenue"]) and val["revenue"]>=0 and good(val["profit"]):result.setdefault(c,val)
            if not any(c in result for c in block):raise ValueError("定向查询未返回目标代码")
        except Exception as e:
            print("PEER financial",str(e)[:150],flush=True)
            # A batch failure is not treated as full industry coverage.
            if i==0:break
    return result
def peer_refresh(state):
    groups=state.get("groups",{})
    matched=[group_for(c,groups) for c in CODES];matched=[g for g in matched if g]
    codes=sorted(set(c for g in matched for c in g["members"]))
    if not codes:return
    # One bounded batch series per weekly update; daily uses these saved comparisons.
    q=quotes(codes,backup=False);old=state.setdefault("peer_quotes",{})
    for c,v in q.items():
        if v["date"]>=old.get(c,{}).get("date",""):old[c]=v
    # Save annual financials on a uniform report period; fill only missing/new report-year rows.
    fin=state.setdefault("peer_fin",{})
    due=[c for c in codes if fin.get(c,{}).get("year")!=FY or age(fin.get(c,{}).get("fetched"))>28]
    for c,v in peer_finance_rows(due,FY).items():fin[c]={**v,"fetched":TODAY.isoformat()}
    # Retain only the selected industries; no personal data in the public cache.
    state["peer_quotes"]={c:old[c] for c in codes if c in old}
    state["peer_fin"]={c:fin[c] for c in codes if c in fin}
    state["peer_attempt"]=TODAY.isoformat()
    # Additional top-5 details (outside the pool) are fetched gradually, not for every industry member.
    need=set()
    for g in matched:
        ss=sorted((c for c in g["members"] if positive(old.get(c,{}).get("cap")) and 0<=age(old.get(c,{}).get("date"))<=10),key=lambda c:-old[c]["cap"])
        need.update(ss[:5])
    need-=set(CODES)
    details=state.setdefault("peer_details",{})
    jobs=[]
    for c in sorted(need):
        for k in ("reports","div"):
            if age(details.get(c,{}).get(k+"_date"))>28:jobs.append((c,k))
    jobs.sort(key=lambda j:(str(details.get(j[0],{}).get(j[1]+"_date") or ""),j[0],j[1]))
    deadline=time.monotonic()+95
    fail=0
    for c,k in jobs[:36]:
        if time.monotonic()>deadline or fail>=4:break
        try:
            data=emrows(c,k)
            f=details.setdefault(c,{})
            f[k]=parse_reports(data,k) if k=="reports" else parse_div(data)
            f[k+"_date"]=TODAY.isoformat()
            fail=0
        except Exception as e:
            fail+=1;print("PEER DETAIL",c,k,str(e)[:110],flush=True)
    state["peer_details"]={c:v for c,v in details.items() if c in codes}
def rank_same(rows,c,key):
    eligible=[x for x in rows if good(x.get(key))]
    own=next((x for x in eligible if x["code"]==c),None)
    return {"rank":1+sum(x[key]>own[key] for x in eligible) if own else None,"n":len(eligible),"total":len(rows),"complete":len(eligible)==len(rows)}
def peer_analysis(r,state,rows):
    g=group_for(r["code"],state.get("groups",{}))
    if not g:return {"available":False,"reason":"尚未取得唯一且有效的行业分类，等待完整刷新。"}
    own=r["code"];fin=state.get("peer_fin",{});quotes_all=state.get("peer_quotes",{})
    # Weekly cohort uses a common quote date: do not mix newer daily price and prior-week peer prices.
    dates=[quotes_all.get(c,{}).get("date") for c in g["members"]]
    dates=[d for d in dates if d and 0<=age(d)<=21]
    day=max(set(dates),key=lambda d:(dates.count(d),d)) if dates else None
    allrows=[]
    for c,name in g["members"].items():
        q=quotes_all.get(c,{})
        f=fin.get(c,{})
        # Core annual financials from the existing same-period company cache can fill gaps.
        known=state.get("fund",{}).get(c,{}).get("reports",{}).get(period(FY),{})
        f=f if f.get("year")==FY else {}
        f={k:f.get(k) if good(f.get(k)) else known.get(k) for k in ("revenue","profit","roe","margin","eps","book")}
        same_date=q.get("date")==day and day is not None
        p=q.get("price") if same_date else None;cap=q.get("cap") if same_date else None
        pe=q.get("pe_feed") if same_date else None;pb=q.get("pb_feed") if same_date else None
        row={"code":c,"name":name,"cap":cap,"price":p,"pe":pe if positive(pe) else None,"pb":pb if positive(pb) else None,**f}
        # Annual cash-flow/earnings and dividend for companies already in the research universe.
        # Additional companies have only verified annual reporting fields; no fabricated ratios.
        core=rows.get(c,{})
        a=(core.get("hist") or [{}])[-1]
        row["roe5"]=core.get("roe5")
        row["dy"]=ratio(core.get("reference_dps")*100,p) if good(core.get("reference_dps")) else None
        row["debt"]=core.get("debt");row["ocf_ratio"]=ratio(a.get("ocf"),a.get("profit"))
        if not core:
            det=state.get("peer_details",{}).get(c,{})
            reports=det.get("reports",{})
            if reports and 0<=age(det.get("reports_date"))<=35:
                lastdate=max(reports)
                row["debt"]=reports[lastdate].get("debt") if age(lastdate)<=185 else None
                row["roe5"]=avg([reports.get(period(y),{}).get("roe") for y in range(FY-4,FY+1)])
                # Same sector group; the yield shown for a peer is the last FY ordinary cash dividend,
                # kept distinct from pool 3-year normalized dividends by using one uniform peer measure.
            if 0<=age(det.get("div_date"))<=35:
                div=annual_div(det,FY,reports.get(period(FY),{}))
                row["last_dps"]=div["ordinary"] if not div["transfer"] else None
        else:
            row["last_dps"]=a.get("ordinary") if not a.get("transfer") else None
        row["last_yield"]=ratio(row["last_dps"]*100,p) if good(row.get("last_dps")) else None
        allrows.append(row)
    ranks={key:rank_same(allrows,own,key) for key in ("cap","revenue","profit","roe","margin")}
    sorted_rows=sorted([x for x in allrows if positive(x.get("cap"))],key=lambda x:(-x["cap"],x["code"]))
    top=sorted_rows[:5]
    ownrow=next((x for x in allrows if x["code"]==own),None)
    if ownrow and own not in {x["code"] for x in top}:top.append(ownrow)
    caprank=ranks["cap"]
    summary=("同分类样本市值第一。" if caprank["rank"]==1 else f"同分类样本市值第{caprank['rank']}位。" if caprank["rank"] else "尚无可比市值。")
    if not caprank["complete"]:summary+=" 市值覆盖不完整，不能认定为整个行业排名。"
    if ranks["profit"]["rank"] is not None:summary+=f" {FY}年归母净利润在有数据样本中第{ranks['profit']['rank']}位。"
    summary+=" 市值、利润规模不等于市场份额或定价权。"
    return {"available":True,"name":g["name"],"industry_code":g["code"],"scope":g["scope"],"full":g["full"],"membership_date":g["date"],"quote_date":day,"year":FY,"count":len(allrows),"rank":ranks,"top":top,"summary":summary}
def candidate(r,bond):
    y=r.get("reference_yield");target=(bond["value"]+PREMIUM.get(r["sector"],3.5)) if good(bond.get("value")) and 0<=age(bond.get("date"))<=14 else None
    r["target_yield"]=target
    r["reference_price"]=ratio(r["reference_dps"]*100,target) if good(r.get("reference_dps")) else None
    # Valuation reds are price warnings; not business failure.
    risk=[l["title"] for l in r["lamps"][:4] if l["level"]=="red"]
    r["business_risks"]=risk
    if risk:r["status"]="风险关注"
    elif not r["quote_current"] or any(age(r["dates"].get(k))>35 for k in ("reports","cash","div")) or not all(good(x) for x in (y,target,r.get("cap"),r.get("roe5"),r.get("valuation",{}).get("rank"))) or any(l["level"]=="gray" for l in r["lamps"]):r["status"]="数据待补"
    elif r["cap"]>=300 and r["roe5"]>=8 and y>=target and r["lamps"][-1]["level"]!="red":r["status"]="估值观察"
    else:r["status"]="暂不达标"
    return r
def main():
    parser=argparse.ArgumentParser(description="HIS V6.1 A-share automatic research")
    parser.add_argument("--mode",choices=["auto","daily","fundamentals"],default="auto")
    parser.add_argument("--state",default="state.json")
    parser.add_argument("--out",default="_site")
    parser.add_argument("--demo",action="store_true")
    parser.add_argument("--add",default="")
    parser.add_argument("--remove",default="")
    parser.add_argument("--reset",action="store_true")
    parser.add_argument("--history-child",nargs=2,help=argparse.SUPPRESS)
    parser.add_argument("--forecast-child",nargs=2,help=argparse.SUPPRESS)
    parser.add_argument("--membership-child",nargs=2,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.history_child:return weekly_history_child(*args.history_child)
    if args.forecast_child:return forecast_child(*args.forecast_child)
    if args.membership_child:return membership_child(*args.membership_child)
    old=load(args.state,{})
    if old.get("version")!=6 or old.get("demo"):old={"version":6}
    state=demo_state() if args.demo else old
    set_universe(state.get("universe",SEED))
    add=parse_code_input(args.add);remove=parse_code_input(args.remove)
    # First V6.1 update forces migration; later daily jobs do not install/fetch full history.
    mode=args.mode
    if mode=="auto":mode="fundamentals" if not state.get("v61_full_attempt") else "daily"
    if add or remove or args.reset:mode="fundamentals"
    state["revision"]=61
    work=Path(args.out).parent
    if not args.demo and mode=="fundamentals":
        state["pending_add"]=list(dict.fromkeys(state.get("pending_add",[])+add))[:80]
        save(args.state,state)
        p=work/"membership_update.json";p.unlink(missing_ok=True)
        # Cache successful classifications for four weeks; retry missing groups on each full update.
        g=state.get("groups",{})
        if add or not g or any(group_for(c,g) is None for c in CODES) or age(max((x.get("date","") for x in g.values()),default=""))>28:
            run_child(["--membership-child",str(p),args.state],180)
            newg=load(p,{})
            if newg:
                if any(x.get("full") for x in newg.values()):state["groups"]=newg
                else:state.setdefault("groups",{}).update(newg)
        reconcile_universe(state,add,remove,args.reset)
        if not UNIVERSE:
            print("Empty universe prevented; restoring initial research set.")
            state["universe"]=SEED;set_universe(SEED)
        save(args.state,state)
    else:state["universe"]=UNIVERSE
    new=state["quotes"] if args.demo else quotes()
    q=state.setdefault("quotes",{})
    for c,v in new.items():
        if str(v["date"])>=str(q.get(c,{}).get("date","")):q[c]=v
    new={c:v for c,v in new.items() if q.get(c)==v}
    if not args.demo:
        update_bond(state)
        if mode=="fundamentals":
            state["last_fund_attempt"]=TODAY.isoformat()
            state["v61_full_attempt"]=TODAY.isoformat()
            refresh_finance(state);save(args.state,state)
            p=work/"history_update.json";p.unlink(missing_ok=True)
            run_child(["--history-child",args.state,str(p)],190)
            state.setdefault("history",{}).update(load(p,{}));save(args.state,state)
            p=work/"forecast_update.json";p.unlink(missing_ok=True)
            run_child(["--forecast-child",str(p),args.state],65)
            state.setdefault("forecasts",{}).update(load(p,{}))
            peer_refresh(state);save(args.state,state)
            industry_refresh(state);nbs_refresh(state)
    if args.demo:
        state["bond"]={"date":TODAY.isoformat(),"value":1.6,"source":"虚构演示"}
        members={x["code"]:x["name"] for x in UNIVERSE if x["sector"]=="煤炭"}
        state["groups"]={"DEMO":{"name":"煤炭","code":"DEMO","sector":"煤炭","members":members,"date":TODAY.isoformat(),"scope":"虚构演示","full":False}}
        state["peer_quotes"]={c:{**state["quotes"][c],"pe_feed":8,"pb_feed":1.2} for c in members}
    rows=[candidate(evaluate(u,state,new),state.get("bond",{})) for u in UNIVERSE]
    mapped={r["code"]:r for r in rows}
    for r in rows:r["peer"]=peer_analysis(r,state,mapped)
    prev=state.setdefault("decisions61",{});events=state.setdefault("events61",[])
    if not args.demo:
        for r in rows:
            c=r["code"];s=r["status"]
            if r["quote_current"] and s!="数据待补" and good(r.get("reference_yield")) and good(r.get("target_yield")):
                if c in prev and prev[c]!=s:events.append({"date":TODAY.isoformat(),"code":c,"name":r["name"],"from":prev[c],"to":s})
                prev[c]=s
        state["events61"]=events[-100:]
    snapshot={"version":6,"revision":61,"generated":NOW,"mode":mode,"demo":args.demo,"quote_coverage":len(new),"universe_count":len(UNIVERSE),"last_fund_attempt":state.get("last_fund_attempt"),"rows":rows,"universe":UNIVERSE,"seed":SEED,"pending_add":state.get("pending_add",[]),"bond":state.get("bond",{}),"premiums":PREMIUM,"industries":industry_summary(rows,state),"industry_prices":state.get("industry",{}),"nbs":state.get("nbs",{}),"events":state.get("events61",[]),"peer_attempt":state.get("peer_attempt")}
    if not args.demo:save(args.state,state)
    save(Path(args.out)/"snapshot.json",snapshot)
    print("V6.1 SNAPSHOT",json.dumps({"mode":mode,"universe":len(rows),"quotes":len(new),"roe5":sum(good(r["roe5"]) for r in rows),"reference_dividend":sum(good(r["reference_dps"]) for r in rows),"peer":sum(bool(r["peer"].get("available")) for r in rows),"bond":state.get("bond",{}).get("date")},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
