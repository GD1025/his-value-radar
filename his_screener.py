#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HIS 动态价值选股池 v5.0（传统行业研究白名单）
运行: python his_screener.py --help
依赖: pip install -U akshare pandas
离线测试: python his_screener.py --demo
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import re
import statistics
import time
import urllib.request
from pathlib import Path

import pandas as pd

# 预设研究名单；所属集团和行业仅为初始标签，须核验最新控制人、
# 重大资产重组、上市状态及A/H普通股权利。不是已经达标的推荐名单。
# A股代码, H股代码(同一发行人), 名称, 行业, 初始属性
SEED = [
    ('601088', '01088', '中国神华', '煤炭', '央企'),
    ('601898', '01898', '中煤能源', '煤炭', '央企'),
    ('601225', '', '陕西煤业', '煤炭', '地方国企'),
    ('600188', '01171', '兖矿能源', '煤炭', '地方国企'),
    ('000983', '', '山西焦煤', '煤炭', '地方国企'),
    ('601857', '00857', '中国石油', '油气', '央企'),
    ('600938', '00883', '中国海油', '油气', '央企'),
    ('600028', '00386', '中国石化', '油气', '央企'),
    ('601919', '01919', '中远海控', '集运', '央企'),
    ('600026', '01138', '中远海能', '油运', '央企'),
    ('601872', '', '招商轮船', '油运/干散货', '央企'),
    ('600941', '00941', '中国移动', '通信', '央企'),
    ('601728', '00728', '中国电信', '通信', '央企'),
    ('600050', '', '中国联通', '通信', '央企'),
    ('600900', '', '长江电力', '水电', '央企'),
    ('600025', '', '华能水电', '水电', '央企'),
    ('600886', '', '国投电力', '电力', '央企'),
    ('600795', '', '国电电力', '电力', '央企'),
    ('601985', '', '中国核电', '核电', '央企'),
    ('003816', '01816', '中国广核', '核电', '央企'),
    ('600011', '00902', '华能国际', '火电', '央企'),
    ('600027', '01071', '华电国际', '火电', '央企'),
    ('601600', '02600', '中国铝业', '有色金属', '央企'),
    ('600362', '00358', '江西铜业', '有色金属', '地方国企'),
    ('601899', '02899', '紫金矿业', '有色金属', '地方国企'),
    ('601006', '', '大秦铁路', '铁路', '央企'),
    ('601816', '', '京沪高铁', '铁路', '央企'),
    ('601298', '06198', '青岛港', '港口', '地方国企'),
    ('600018', '', '上港集团', '港口', '地方国企'),
    ('600377', '00177', '宁沪高速', '高速公路', '地方国企'),
    ('600350', '', '山东高速', '高速公路', '地方国企'),
]
MOAT = {'601088': {'type': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, '601898': {'type': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, '601225': {'type': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, '600188': {'type': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, '000983': {'type': '周期竞争优势', 'basis': '资源储量、开采成本、规模和长协；煤价由市场及政策共同决定'}, '601857': {'type': '周期竞争优势', 'basis': '资源权益、储量、低成本或一体化；国际油价不可由单一企业决定'}, '600938': {'type': '周期竞争优势', 'basis': '资源权益、储量、低成本或一体化；国际油价不可由单一企业决定'}, '600028': {'type': '周期竞争优势', 'basis': '资源权益、储量、低成本或一体化；国际油价不可由单一企业决定'}, '601919': {'type': '周期竞争优势', 'basis': '航线网络、规模、联盟与成本；运价由供需及运力周期决定'}, '600026': {'type': '周期竞争优势', 'basis': '船队规模、客户与航线；运价高度周期性'}, '601872': {'type': '周期竞争优势', 'basis': '船队、运营和客户规模；运价高度周期性'}, '600941': {'type': '结构性壁垒', 'basis': '频谱许可、全国通信网络和规模；资费竞争与监管约束'}, '601728': {'type': '结构性壁垒', 'basis': '频谱许可、全国通信网络和规模；资费竞争与监管约束'}, '600050': {'type': '结构性壁垒', 'basis': '频谱许可、全国通信网络和规模；资费竞争与监管约束'}, '600900': {'type': '结构性壁垒', 'basis': '流域资源、工程及调度壁垒；来水、电价与债务风险'}, '600025': {'type': '结构性壁垒', 'basis': '流域资源、工程及调度壁垒；来水、电价与债务风险'}, '600886': {'type': '结构性壁垒', 'basis': '电源布局、资产规模、项目获取；电价和燃料成本约束'}, '600795': {'type': '结构性壁垒', 'basis': '电源布局、资产规模、项目获取；电价和燃料成本约束'}, '601985': {'type': '结构性壁垒', 'basis': '核安全许可、技术运营经验及重资产门槛；电价、建设与监管风险'}, '003816': {'type': '结构性壁垒', 'basis': '核安全许可、技术运营经验及重资产门槛；电价、建设与监管风险'}, '600011': {'type': '结构性壁垒', 'basis': '电源布局、规模及存量资产；煤价、电价及容量机制风险'}, '600027': {'type': '结构性壁垒', 'basis': '电源布局、规模及存量资产；煤价、电价及容量机制风险'}, '601600': {'type': '周期竞争优势', 'basis': '矿产资源、成本和规模；商品价格由全球市场决定'}, '600362': {'type': '周期竞争优势', 'basis': '矿产资源、成本和规模；商品价格由全球市场决定'}, '601899': {'type': '周期竞争优势', 'basis': '矿产资源、成本和规模；商品价格由全球市场决定'}, '601006': {'type': '结构性壁垒', 'basis': '路网、区位、重资产和特许经营；运价政策与替代风险'}, '601816': {'type': '结构性壁垒', 'basis': '路网、区位、重资产和特许经营；运价政策与替代风险'}, '601298': {'type': '结构性壁垒', 'basis': '稀缺岸线、区位、集疏运网络；吞吐量及费率约束'}, '600018': {'type': '结构性壁垒', 'basis': '稀缺岸线、区位、集疏运网络；吞吐量及费率约束'}, '600377': {'type': '结构性壁垒', 'basis': '通道区位、收费权和路网；收费期限、政策与车流风险'}, '600350': {'type': '结构性壁垒', 'basis': '通道区位、收费权和路网；收费期限、政策与车流风险'}}
NAN = float("nan")

def num(x):
    try:
        v = float(str(x).replace(",", "").replace("%", "").strip())
        return v if math.isfinite(v) else NAN
    except (ValueError, TypeError):
        return NAN

def valid(x):
    return math.isfinite(num(x))

def col(df, *names, required=True):
    for name in names:
        if name in df.columns:
            return name
    if required:
        raise ValueError(f"缺少字段 {names}；接口返回字段: {list(df.columns)}")
    return None

def codeval(x, width=6):
    s = str(x).strip()
    s = re.sub(r"\.0$", "", s)
    s = re.sub(r"^(sh|sz|bj|hk)(?=\d+$)", "", s, flags=re.I)
    return s.zfill(width) if s.isdigit() else s

def records(df, width=6):
    key = col(df, "代码", "股票代码", "证券代码", "code")
    data = df.copy()
    data[key] = data[key].map(lambda x: codeval(x, width))
    return {r[key]: r for r in data.to_dict("records")}

def val(row, *names):
    for n in names:
        if n in row:
            return num(row[n])
    return NAN

def get_api(ak, names):
    for n in names:
        f = getattr(ak, n, None)
        if callable(f):
            return f
    raise RuntimeError(f"AKShare版本缺少接口: {names}。请更新库。")

class Loader:
    def __init__(self, ak, cache, hours):
        self.ak, self.cache, self.hours = ak, cache, hours
        cache.mkdir(parents=True, exist_ok=True)
        self.sources = []
        self.focus = False
        self.force_financial = False
        self.financial_ages = {}
    def fetch(self, names, **kwargs):
        if isinstance(names, str):
            names = [names]
        ident = names[0] + json.dumps(kwargs, sort_keys=True, ensure_ascii=False)
        path = self.cache / (hashlib.sha256(ident.encode()).hexdigest()[:18] + ".csv")
        ttl=self.hours
        finance=names[0] in {"stock_profit_forecast_em","stock_yjbb_em","stock_fhps_em","stock_zcfz_em"}
        if self.focus and finance:
            ttl=0 if self.force_financial else (72 if names[0]=="stock_profit_forecast_em" else 168 if names[0]=="stock_zcfz_em" else 336)
        if ttl > 0 and path.exists() and 0<=time.time()-path.stat().st_mtime<=ttl*3600:
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
            stamp = dt.datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
            self.sources.append({"接口": names[0], "参数": kwargs, "抓取时间": stamp, "缓存": True})
            if finance:self.financial_ages[ident]={"interface":names[0],"params":kwargs,"fetched":stamp,"cached":True}
            print(f"缓存 {names[0]} {kwargs}: {len(df)} 行", flush=True)
            return df
        f = get_api(self.ak, names)
        last = None
        for i in range(1):
            try:
                print(f"读取 {f.__name__} {kwargs}", flush=True)
                df = f(**kwargs)
                if not isinstance(df, pd.DataFrame) or df.empty:
                    raise ValueError("接口返回空数据")
                if self.focus and finance:
                    ck=col(df,"代码","股票代码","证券代码","code")
                    df=df[df[ck].map(codeval).isin({c for c,*_ in SEED})].copy()
                    if df.empty: raise ValueError("白名单股票数据为空")
                temp=path.with_suffix(".tmp")
                df.to_csv(temp,index=False,encoding="utf-8")
                temp.replace(path)
                if finance:self.financial_ages[ident]={"interface":names[0],"params":kwargs,"fetched":dt.datetime.now().isoformat(timespec="seconds"),"cached":False}
                self.sources.append({"接口": f.__name__, "参数": kwargs,
                                     "抓取时间": dt.datetime.now().isoformat(timespec="seconds"), "缓存": False})
                time.sleep(0.35)
                return df
            except Exception as e:
                last = e
                self.sources.append({"接口": names[0], "参数": kwargs,
                                     "状态":"失败", "错误":str(e)[:240],
                                     "抓取时间":dt.datetime.now().isoformat(timespec="seconds")})
        raise RuntimeError(f"接口 {names[0]} {kwargs} 失败: {last}") from last

def forecast_map(df, years):
    code = col(df, "代码", "股票代码")
    cols = {}
    for y in years:
        matches = [c for c in df.columns if re.search(rf"(?<!\d){y}(?!\d)", str(c)) and ("预测每股收益" in str(c) or "预测EPS" in str(c).upper() or ("每股收益" in str(c) and "预测" in str(c)))]
        if len(matches) == 1:
            cols[y] = matches[0]
    report = col(df, "研报数", "机构数", required=False)
    result = {}
    for r in df.to_dict("records"):
        k = codeval(r[code])
        result[k] = ([num(r.get(cols.get(y))) for y in years], num(r.get(report)))
    return result, cols

def dividend_map(df):
    # 东方财富字段为每10股现金分红（税前）；只取实施方案。
    key = col(df, "代码", "股票代码")
    cash = col(df, "现金分红-现金分红比例", "每10股派息", "每10股派现金")
    state = col(df, "方案进度")
    date = col(df, "除权除息日", required=False)
    send = col(df, "送转股份-送转总比例", required=False)
    result = {}
    for r in df.to_dict("records"):
        status = str(r.get(state, ""))
        if "实施" not in status or "取消" in status or "未实施" in status:
            continue
        k = codeval(r[key])
        dps = num(r[cash]) / 10
        s = num(r.get(send))
        # 若存在多个实施记录，保留供人工复核；不重复累计同一报告期。
        record = (dps, str(r.get(date, "")), bool(valid(s) and s > 0))
        result.setdefault(k, []).append(record)
    return result

def last_full_year(today):
    # 保守地等年报披露季结束，再切换完整年度。
    return today.year - (1 if (today.month, today.day) >= (5, 1) else 2)

def balance_period(today):
    y, m, d = today.year, today.month, today.day
    if m >= 11: return f"{y}0930"
    if m >= 9: return f"{y}0630"
    if m >= 5: return f"{y}0331"
    return f"{y-1}0930"

def quote_records(df, width, provider):
    code = col(df,"代码","股票代码","证券代码","code")
    price = col(df,"最新价","现价","最新","price")
    name = col(df,"名称","中文名称","股票简称","name",required=False)
    stamp = col(df,"日期时间","时间戳","日期","时间",required=False)
    result={}
    for row in df.to_dict("records"):
        k=codeval(row[code],width)
        v=num(row[price])
        # Never turn a suspended security's zero price or missing quote into a real valuation.
        if not re.fullmatch(rf"\d{{{width}}}",k) or not valid(v) or v<=0:
            continue
        result[k]={"代码":k,"名称":str(row.get(name,"")),"最新价":v,
                   "_quote_source":provider,"_quote_stamp":str(row.get(stamp,""))}
    return result


def targeted_quotes_parse(raw,today):
    a,h={},{}
    expected={tencent_symbol(c):(c,n,"A") for c,hk,n,*_ in SEED}
    expected.update({"hk"+hk:(hk,n,"H") for c,hk,n,*_ in SEED if hk})
    for sym,body in re.findall(r'v_((?:sh|sz|bj)\d{6}|hk\d{5})="([^"]*)"',raw):
        if sym not in expected: continue
        code,name,market=expected[sym]
        f=body.split("~")
        if len(f)<31 or codeval(f[2],6 if market=="A" else 5)!=code: continue
        px=num(f[3])
        # Tencent A uses YYYYMMDDhhmmss; H may use YYYY/MM/DD hh:mm:ss.
        raw_date=f[30].strip()
        match=re.match(r"^(\d{4})[/-]?(\d{2})[/-]?(\d{2})(?:\D|\d|$)",raw_date)
        d=parse_day("-".join(match.groups())) if match else None
        if not (valid(px) and px>0 and d and 0<=(today-d).days<=7): continue
        row={"代码":code,"名称":name,"最新价":px,"_quote_source":"腾讯财经白名单批量报价（可能延时）","_quote_stamp":d.isoformat()+" "+raw_date}
        if market=="A" and len(f)>45:
            cap,flt=num(f[45]),num(f[44])
            if valid(cap) and cap>0 and valid(flt) and 0<=flt<=cap*1.01 and 1e6<=cap*1e8/px<=1e12:
                row.update(_cap_yi=cap,_cap_source="腾讯A股总市值（亿人民币；A/H共用）",_cap_date=d.isoformat())
        (a if market=="A" else h)[code]=row
    return a,h

def load_focus_quotes(ld,today):
    import requests
    symbols=[tencent_symbol(c) for c,*_ in SEED]+["hk"+hk for _,hk,*_ in SEED if hk]
    a,h={},{}
    with requests.Session() as session:
        for i in range(0,len(symbols),40):
            try:
                response=session.get("https://qt.gtimg.cn/q="+",".join(symbols[i:i+40]),
                    headers={"Referer":"https://gu.qq.com/","User-Agent":"Mozilla/5.0"},timeout=(4,8))
                response.raise_for_status()
                aa,hh=targeted_quotes_parse(response.content.decode("gb18030",errors="replace"),today)
                a.update(aa);h.update(hh)
            except Exception as e:
                print("FOCUS QUOTE batch failed:",str(e)[:160],flush=True)
                ld.sources.append({"接口":"腾讯白名单批量行情","状态":"失败","错误":str(e)[:160]})
                break
            time.sleep(.35)
    # Limited targeted Sina A-share fallback, not an all-market request.
    missing=[c for c,*_ in SEED if c not in a]
    if missing:
        try:
            names={c:n for c,hk,n,*_ in SEED}
            r=requests.get("https://hq.sinajs.cn/list="+",".join(map(tencent_symbol,missing)),
                headers={"Referer":"https://finance.sina.com.cn/","User-Agent":"Mozilla/5.0"},timeout=(4,8))
            r.raise_for_status()
            for sym,body in re.findall(r'var hq_str_((?:sh|sz|bj)\d{6})="([^"]*)"',r.content.decode("gb18030",errors="replace")):
                code=sym[2:];f=body.split(",")
                if code not in missing or len(f)<32:continue
                px=num(f[3]);d=parse_day(f[30])
                if valid(px) and px>0 and d and 0<=(today-d).days<=7:
                    a[code]={"代码":code,"名称":names[code],"最新价":px,"_quote_source":"新浪白名单备用报价（市值未核实）","_quote_stamp":d.isoformat()+" "+f[31]}
        except Exception as e:
            print("FOCUS Sina fallback unavailable:",str(e)[:150],flush=True)
    ld.sources.append({"接口":"腾讯白名单批量行情及新浪定向A股备用","A有效报价":len(a),"H有效报价":len(h),"目标证券数":len(symbols)})
    print("FOCUS QUOTES:",len(a),len(h),"/",len(symbols),flush=True)
    return a,h


def load_quotes(ld, universe, today):
    if universe=='seed':return load_focus_quotes(ld,today)
    # AKShare renamed these endpoints in 1.20.46. Support old and new names.
    # Do not invoke Eastmoney push2: it returned Push2RateLimitError in the hosted runner.
    a,h={},{}
    def once(names,width,provider):
        try:
            result=quote_records(ld.fetch(names),width,provider)
            print(f"QUOTE {provider}: {len(result)} valid prices",flush=True)
            return result
        except Exception as e:
            print(f"QUOTE {provider} unavailable: {e}",flush=True)
            return {}
    a=once(["stock_zh_a_spot_sina","stock_zh_a_spot"],6,"新浪财经 A股")
    # Tencent's A+H list returns HKD H-share quotes, not the corresponding A-share price.
    h=once(["stock_zh_ah_spot_tx","stock_zh_ah_spot"],5,"腾讯财经 A/H港股行情（延时）")
    h_codes={hk for _,hk,*_ in SEED if hk}
    if h_codes-set(h):
        fallback=once(["stock_hk_spot_sina","stock_hk_spot"],5,"新浪财经 港股行情（延时）")
        for k in (fallback if universe=="all" else h_codes):
            if k not in h and k in fallback:
                h[k]=fallback[k]
    # If the bulk Sina source was unavailable or incomplete, use Tencent's
    # documented per-security unadjusted daily history only for missing seed securities.
    # Bound this work and stop after three consecutive failures; no IP/proxy rotation.
    missing=[(code,name) for code,hk,name,sector,owner in SEED if code not in a]
    if missing:
        failures=0
        for code,name in missing:
            if failures>=3:
                print("Tencent daily source stopped after three consecutive failures",flush=True)
                break
            try:
                symbol=("sh" if code.startswith("6") else "sz")+code
                data=ld.fetch("stock_zh_a_hist_tx",symbol=symbol,
                              start_date=(today-dt.timedelta(days=12)).strftime("%Y%m%d"),
                              end_date=today.strftime("%Y%m%d"),adjust="")
                date_col=col(data,"date","日期")
                close_col=col(data,"close","收盘")
                d=data.copy()
                d["_date"]=pd.to_datetime(d[date_col],errors="coerce")
                d=d[d["_date"].notna()].sort_values("_date")
                if d.empty: raise ValueError("No dated closing prices")
                r=d.iloc[-1]
                date=r["_date"].date()
                px=num(r[close_col])
                if not valid(px) or px<=0 or not 0<=(today-date).days<=7:
                    raise ValueError("Missing, invalid or stale daily closing price")
                a[code]={"代码":code,"名称":name,"最新价":px,
                         "_quote_source":"腾讯财经 不复权日线收盘价",
                         "_quote_stamp":date.isoformat()}
                failures=0
                time.sleep(.5)
            except Exception as e:
                failures+=1
                print(f"QUOTE {code} daily fallback unavailable: {e}",flush=True)
    a_count=sum(c in a for c,_,*rest in SEED)
    h_count=sum(c in h for c in h_codes)
    print(f"QUOTE COVERAGE: seed A {a_count}/{len(SEED)}, H {h_count}/{len(h_codes)}",flush=True)
    if universe=="all" and len(a)<1000:
        print("WARNING: all-market Sina unavailable; only partial A-share data collected.",flush=True)
    if not a and not h:
        print("WARNING: all quote sources unavailable; financial fields may still be collected.",flush=True)
    return a,h

def load_fx(loader, override):
    if override is not None:
        return override,"手工输入"
    url="https://api.frankfurter.dev/v2/rate/HKD/CNY"
    try:
        req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"HIS-Radar/1.2"})
        with urllib.request.urlopen(req,timeout=12) as response:
            data=json.loads(response.read(65536))
        rate=num(data.get("rate"))
        date=dt.date.fromisoformat(data["date"])
        today=dt.date.today()
        if (data.get("base")!="HKD" or data.get("quote")!="CNY" or
            not valid(rate) or not .5<rate<1.5 or not 0<=(today-date).days<=7):
            raise ValueError("Invalid or stale HKD/CNY reference rate")
        source="Frankfurter 参考汇率 "+date.isoformat()
        loader.sources.append({"接口":"Frankfurter v2 HKD/CNY","数据日期":date.isoformat(),
                              "抓取时间":dt.datetime.now().isoformat(timespec="seconds"),
                              "缓存":False})
        print("FX:",source,rate,flush=True)
        return rate,source
    except Exception as e:
        print(f"FX unavailable: {e}",flush=True)
        loader.sources.append({"接口":"Frankfurter v2 HKD/CNY","状态":"失败","错误":str(e)[:240]})
    return NAN,"缺失（可在网页设置中手动输入核实的汇率）"

def calculate(row, args):
    eps = row["eps"]
    price = row["price_cny"]
    payout = row["payout"]
    debt = row["debt"]
    ocf = row["ocf"]
    historical_eps = row["historical_eps"]
    reports = row["reports"]
    tax = row["tax"]
    missing = []
    failed = []
    for cond, name in [
        (valid(price) and price > 0, "价格/汇率"),
        (len(eps)==3 and all(valid(v) for v in eps), "三年预测EPS"),
        (valid(payout), "三年历史派息率或人工派息假设"),
        (valid(debt), "最新资产负债率"),
        (len(ocf)==3 and all(valid(v) for v in ocf), "三年每股经营现金流"),
        (len(historical_eps)==3 and all(valid(v) for v in historical_eps), "三年历史EPS"),
        (valid(reports), "研报数"),
    ]:
        if not cond:
            missing.append(name)
    avg = statistics.mean(eps) if len(eps)==3 and all(valid(v) for v in eps) else NAN
    pe = price/avg if valid(price) and price>0 and valid(avg) and avg>0 else NAN
    dps = avg*payout if valid(avg) and avg>0 and valid(payout) else NAN
    dy = dps/price*100 if valid(dps) and valid(price) and price>0 else NAN
    net = dy*(1-tax) if valid(dy) else NAN
    stress = dy*(1-args.haircut/100) if valid(dy) else NAN
    stress_net = stress*(1-tax) if valid(stress) else NAN
    stress_dps = dps*(1-args.haircut/100) if valid(dps) else NAN
    # 财务筛选只基于税前股息率，税后另列以便A/H比较。
    if not missing:
        if any(v <= 0 for v in eps): failed.append("预测年度有非正盈利")
        if any(v <= 0 for v in historical_eps): failed.append("历史年度有非正盈利")
        if not valid(pe) or pe >= args.max_pe: failed.append("动态PE不达标")
        if not valid(dy) or dy <= args.min_yield: failed.append("动态股息率不达标")
        if debt >= args.max_debt or debt < 0: failed.append("资产负债率不达标")
        if any(v <= 0 for v in ocf): failed.append("经营现金流并非连续三年为正")
        if sum(historical_eps)>0 and sum(ocf)/sum(historical_eps)<args.min_cash_cover:
            failed.append("经营现金流/净利润的每股近似比值偏低")
        if reports < args.min_reports: failed.append("研报覆盖不足")
        if eps[-1] < eps[0]*(1-args.max_eps_drop/100): failed.append("预测末年盈利下滑过大")
        if stress < args.stress_yield: failed.append("悲观股息率不达标")
    if row["finance"]: failed.append("金融行业另行分析")
    if row["st"]: failed.append("ST或退市标记")
    review = row.get("review", {})
    verdict = str(review.get("industry_review", "")).strip().upper()
    ownership = row["owner"]
    # 没有经人工确认的控制人、竞争优势与行业前景，绝不标为已完成研究。
    if missing:
        status = "缺数据"
    elif failed or verdict == "FAIL":
        status = "不达标"
    else:
        approved = verdict=="PASS" and str(review.get("ownership_verified","")).upper()=="YES" and str(review.get("quality_verified","")).upper()=="YES"
        if ownership != "央企" and not args.include_local:
            status = "扩展观察（非央企或待核实）"
        elif not approved:
            status = "财务初筛通过·待人工研判"
        elif dy>5 and pe<10 and debt<40:
            status = "重点研究（理想财务阈值）"
        else:
            status = "研究池（最低财务阈值）"
    return {
        "筛选状态": status, "失败原因": "；".join(failed), "缺失字段": "；".join(missing),
        "三年预测平均EPS_CNY":avg, "动态PE":pe, "预测每股分红_CNY":dps,
        "动态股息率_税前_pct":dy, "动态股息率_税后_pct":net,
        "悲观股息率_税前_pct":stress, "悲观股息率_税后_pct":stress_net,
        "5pct股息率参考价_CNY":dps/.05 if valid(dps) else NAN,
        "6pct股息率参考价_CNY":dps/.06 if valid(dps) else NAN,
        "8pct股息率参考价_CNY":dps/.08 if valid(dps) else NAN,
        "悲观情景6pct参考价_CNY":stress_dps/.06 if valid(stress_dps) else NAN,
    }

def read_reviews(path):
    if not path:
        return {}
    frame = pd.read_csv(path, dtype={"a_code":str}, keep_default_na=False)
    return {codeval(r["a_code"]):r for r in frame.to_dict("records")}


def mainland_code(value):
    k=codeval(value)
    return k if re.fullmatch(r"(?:60|68|00|30|43|83|87|88|92)\d{4}",k) else ""

def hk_code(value):
    k=codeval(value,5)
    return k if re.fullmatch(r"\d{5}",k) and k!="00000" else ""

def clean_name(value):
    v=str(value or "").strip()
    return "" if v.lower() in {"nan","none","-",""} else v

def previous_data(path):
    if path and path.is_file():
        try:
            data=json.loads(path.read_text(encoding="utf-8"))
            if data.get("meta",{}).get("mode")=="live API fetch" and isinstance(data.get("rows"),list):
                return data
        except Exception as e:
            print("PREVIOUS SNAPSHOT:",type(e).__name__,flush=True)
    return {}

def listed_universe(a, previous, today, sources):
    # The exchange-derived list is independently fetched with a wall-clock bound.
    # If unavailable, use current quote universe; never present it as a verified full exchange census.
    quotes={k:clean_name(v.get("名称")) for k,v in a.items() if mainland_code(k)}
    listing={}
    method="当前新浪/腾讯可得A股行情"
    date=today.isoformat()
    try:
        f=timed_detail("stock_info_a_code_name",35)
        ck=col(f,"code","证券代码","A股代码")
        nk=col(f,"name","证券简称","A股简称")
        listing={mainland_code(r[ck]):clean_name(r[nk]) for r in f.to_dict("records") if mainland_code(r[ck])}
        # Broad census sanity threshold, not a claim about the exact number listed.
        if len(listing)<3000: raise ValueError("交易所代码名单覆盖异常")
        method="AKShare 沪深京交易所代码名单 + 当前报价"
        sources.append({"接口":"stock_info_a_code_name","记录数":len(listing),"数据日期":date})
    except Exception as e:
        listing={}
        print("EXCHANGE LIST unavailable:",str(e)[:200],flush=True)
        sources.append({"接口":"stock_info_a_code_name","状态":"失败","错误":str(e)[:180]})
        # Reuse only a recently verified broad listing and keep the original reference date.
        old=previous.get("meta",{}).get("market_scan",{})
        d=parse_day(old.get("listing_date"))
        if d is not None and 0<=(today-d).days<=14 and old.get("exchange_listing_count",0)>=3000:
            listing={mainland_code(r.get("代码")):clean_name(r.get("名称"))
                     for r in previous.get("rows",[]) if r.get("市场")=="A" and mainland_code(r.get("代码"))}
            if len(listing)>=3000:
                method="上次交易所名单（缓存）+ 当前报价"
                date=d.isoformat()
            else: listing={}
    universe={**listing,**{k:v for k,v in quotes.items() if v}}
    for code,_,name,*_ in SEED: universe.setdefault(code,name)
    coverage={"requested":"all","universe_source":method,"listing_date":date if listing else "",
              "exchange_listing_count":len(listing),"universe_a":len(universe),
              "quoted_a":sum(k in a and valid(a[k].get("最新价")) and a[k]["最新价"]>0 for k in universe)}
    coverage["quote_coverage_pct"]=round(100*coverage["quoted_a"]/max(1,len(universe)),2)
    print("MARKET SCAN:",json.dumps(coverage,ensure_ascii=False),flush=True)
    return universe,coverage

def ah_pairs(a,h,universe,previous,today,sources):
    # Only explicit A/H code pairs. Never join by company name.
    seed={c:hk for c,hk,*_ in SEED if hk}
    mapping={c:(hk,"原研究名单（股权待核实）") for c,hk in seed.items()}
    old=previous.get("meta",{}).get("ah_mapping",{})
    d=parse_day(old.get("checked_date"))
    old_pairs=old.get("pairs",{})
    mapped_dates={}
    if isinstance(old_pairs,dict):
        for c,v in old_pairs.items():
            md=parse_day(v.get("mapped_date") or old.get("checked_date")) if isinstance(v,dict) else None
            if md is not None and 0<=(today-md).days<=30 and mainland_code(c)==c and isinstance(v,dict) and hk_code(v.get("h")) and c in universe:
                if c not in mapping:
                    mapping[c]=(hk_code(v["h"]),"已发布明确代码配对缓存 "+md.isoformat())
                    mapped_dates[c]=md.isoformat()
    fresh=False
    # Optional A/H code table only, at most weekly; no retry or use as the main price feed.
    # If push2 refuses a request, skip it and keep the independent Tencent quotes.
    if d is None or (today-d).days>=7 or (today-d).days<0:
        try:
            f=timed_detail("stock_zh_ah_spot_em",22)
            ac=col(f,"A股代码","A股-代码","A股证券代码")
            hc=col(f,"H股代码","H股-代码","H股证券代码")
            pairs={}
            duplicate=set()
            for r in f.to_dict("records"):
                c,k=mainland_code(r[ac]),hk_code(r[hc])
                if not c or not k or c not in universe: continue
                if c in pairs and pairs[c]!=k: duplicate.add(c)
                pairs[c]=k
            for c in duplicate: pairs.pop(c,None)
            if len(pairs)<30: raise ValueError("A/H代码配对覆盖异常")
            by_h={}
            for c,k in pairs.items(): by_h.setdefault(k,[]).append(c)
            for c,k in pairs.items():
                if len(by_h[k])!=1 or (c in seed and seed[c]!=k): continue
                if k in seed.values() and seed.get(c)!=k: continue
                mapping[c]=(k,"东方财富明确A/H代码字段（权利待核实）")
                mapped_dates[c]=today.isoformat()
            fresh=True
            sources.append({"接口":"stock_zh_ah_spot_em","用途":"可选代码配对，不使用其报价","记录数":len(pairs)})
        except Exception as e:
            print("OPTIONAL AH MAP unavailable:",str(e)[:200],flush=True)
            sources.append({"接口":"stock_zh_ah_spot_em","状态":"失败","用途":"代码配对","错误":str(e)[:180]})
    # Record even a failed optional check, so the mapping endpoint is not retried every day.
    # Old mapping retains original data date, not the unsuccessful check time.
    attempt=today.isoformat() if (d is None or (today-d).days>=7 or (today-d).days<0) else d.isoformat()
    # Ensure no H code can be attached to two distinct A issuers.
    rev={}
    for c,(k,src) in mapping.items(): rev.setdefault(k,[]).append(c)
    result={c:(k,src) for c,(k,src) in mapping.items() if len(rev[k])==1 and c in universe}
    meta={"checked_date":attempt,"new_explicit_mapping":fresh,
          "pairs":{c:{"h":k,"source":src,"mapped_date":mapped_dates.get(c,"")} for c,(k,src) in result.items()},
          "paired_issuers":len(result),"paired_with_h_quote":sum(k in h for k,_ in result.values()),
          "pure_hk_covered":False}
    print("AH MAPPING:",len(result),"explicit pairs;",meta["paired_with_h_quote"],"H quotes",flush=True)
    return result,meta



def cagr(values):
    if len(values)!=3 or not all(valid(x) and x>0 for x in values): return NAN
    return ((values[-1]/values[0])**.5-1)*100

def tencent_symbol(code):
    if code.startswith(("60","68")): return "sh"+code
    if code.startswith(("00","30")): return "sz"+code
    if code.startswith(("43","83","87","88","92")): return "bj"+code
    return ""

def parse_cap_response(raw,a,today):
    count=0
    for sym,body in re.findall(r'v_((?:sh|sz|bj)\d{6})="([^"]*)"',raw):
        f=body.split("~")
        code=sym[2:]
        if code not in a or len(f)<46 or f[2]!=code: continue
        p,cap,flt=num(f[3]),num(f[45]),num(f[44])
        d=parse_day(f[30][:8]) if len(f[30])>=8 else None
        ref=num(a[code].get("最新价"))
        # Reject invalid dates, implausible share counts and inconsistent quote fields.
        if not (d and 0<=(today-d).days<=7 and valid(p) and p>0 and valid(ref) and ref>0
                and abs(p/ref-1)<=.08 and valid(cap) and cap>0 and valid(flt) and 0<=flt<=cap*1.01
                and 1e6<=cap*1e8/p<=1e12): continue
        a[code].update(_cap_yi=cap*ref/p,_cap_source="腾讯A股总市值（亿人民币，按主行情价格同比例调整；A/H共用A股口径）",_cap_date=d.isoformat())
        count+=1
    return count

def market_cap_enrich(a,today,sources,forecasts):
    import requests
    start=time.monotonic()
    # Prioritize covered forecasts, then other issuers; no retries on provider refusal.
    codes=sorted((c for c in a if tencent_symbol(c)),key=lambda c:(c not in forecasts,c))
    n=0; errors=0; batches=0
    with requests.Session() as session:
        for i in range(0,len(codes),100):
            if time.monotonic()-start>=85 or errors>=2: break
            batch=codes[i:i+100]
            try:
                r=session.get("https://qt.gtimg.cn/q="+",".join(map(tencent_symbol,batch)),
                              headers={"Referer":"https://gu.qq.com/","User-Agent":"Mozilla/5.0"},timeout=(3,5))
                r.raise_for_status()
                ok=parse_cap_response(r.content.decode("gb18030",errors="replace"),a,today)
                batches+=1;n+=ok
                if not ok: errors+=1
                else: errors=0
            except Exception as e:
                errors+=1
                print("CAP batch unavailable:",str(e)[:150],flush=True)
            time.sleep(.35)
    sources.append({"接口":"腾讯公开批量A股行情","用途":"市值补充；不覆盖主行情","成功证券":n,"尝试批次":batches})
    print("CAP COVERAGE:",n,"/",len(codes),flush=True)

# Public-domain EIA spot series via FRED; independent from stock scan.
INDUSTRY_SERIES={
    "DCOILBRENTEU":("布伦特原油","USD/bbl","EIA / FRED"),
    "DCOILWTICO":("WTI原油","USD/bbl","EIA / FRED"),
}
def parse_series_csv(raw,code,today):
    import csv,io
    points={}
    for r in csv.DictReader(io.StringIO(raw)):
        date=parse_day(r.get("observation_date") or r.get("DATE"))
        x=num(r.get(code))
        if date and date<=today and date>=today-dt.timedelta(days=400) and valid(x):
            points[date.isoformat()]=x
    return [{"date":d,"value":v} for d,v in sorted(points.items())][-260:]

def industry_data(today,previous,sources,demo=False):
    if demo: return {}
    import requests
    old=previous.get("meta",{}).get("industry_series",{})
    result={}
    for code,(label,unit,source) in INDUSTRY_SERIES.items():
        url="https://fred.stlouisfed.org/graph/fredgraph.csv"
        link="https://fred.stlouisfed.org/series/"+code
        try:
            r=requests.get(url,params={"id":code,"cosd":(today-dt.timedelta(days=400)).isoformat()},timeout=(3,6))
            r.raise_for_status()
            if len(r.content)>2_000_000: raise ValueError("response too large")
            points=parse_series_csv(r.text,code,today)
            if len(points)<10: raise ValueError("insufficient dated observations")
            result[code]={"label":label,"unit":unit,"source":source,"url":link,"points":points,"fetched":today.isoformat(),"cached":False}
        except Exception as e:
            if isinstance(old,dict) and isinstance(old.get(code),dict):
                result[code]={**old[code],"cached":True}
            else:
                result[code]={"label":label,"unit":unit,"source":source,"url":link,"points":[],"cached":False}
            result[code]["error"]="接口本次未更新"
            print("INDUSTRY",code,"unavailable:",str(e)[:160],flush=True)
    return result


def build_rows(args, years, historical_years, a, h, forecasts, annual, dividends, debt, fx, fx_source, reviews, asof, bp, demo=False, universe_names=None, pair_map=None):
    seed = {r[0]:r for r in SEED}
    codes = list(seed) if args.universe=="seed" or demo else sorted(set(universe_names or {}) | {k for k in a if mainland_code(k)} | set(seed))
    universe_names=universe_names or {}
    pair_map=pair_map or {c:(hk,"原研究名单") for c,hk,*_ in SEED if hk}
    out = []
    for code in codes:
        pair = seed.get(code, (code,"",str(a.get(code,{}).get("名称","")),"待分类","待核实"))
        _, hk, name, sector, owner = pair
        hk,pair_source=pair_map.get(code,(hk,"原研究名单" if hk else ""))
        name=clean_name(a.get(code,{}).get("名称")) or clean_name(universe_names.get(code)) or name or code
        info = reviews.get(code,{})
        owner = str(info.get("owner","")).strip() or owner
        sector = str(info.get("sector","")).strip() or sector
        a_row = a.get(code,{})
        if not name: name = str(a_row.get("名称",""))
        forecast, reports = forecasts.get(code,([NAN]*3,NAN))
        override_eps = [num(info.get(f"eps_{y}")) for y in years]
        override_reports = all(valid(x) for x in override_eps)
        if override_reports:
            forecast = override_eps
        hist, ocf, ratios, roes, margins, revenues, profits = [], [], [], [], [], [], []
        notes = []
        for y in historical_years:
            r = annual.get(y,{}).get(code,{})
            ep = val(r,"每股收益","基本每股收益")
            roes.append(val(r,"净资产收益率","加权净资产收益率"))
            margins.append(val(r,"销售毛利率","毛利率"))
            revenues.append(val(r,"营业收入-营业收入","营业总收入-营业总收入","营业总收入","营业收入"))
            profits.append(val(r,"净利润-净利润","归母净利润","归属于母公司股东的净利润"))
            hist.append(ep)
            ocf.append(val(r,"每股经营现金流量","每股经营现金流","每股经营现金流量净额"))
            ds_map = dividends.get((y,"0630"))
            de_map = dividends.get((y,"1231"))
            if ds_map is None or de_map is None:
                notes.append(f"{y}分红接口缺失")
                ratios.append(NAN)
                continue
            ds = ds_map.get(code,[])
            de = de_map.get(code,[])
            entries = ds+de
            # 缺失分红记录不等于零；不使用多项或送转期间的估值比率。
            if (len(ds)>1 or len(de)>1 or any(x[2] for x in entries)):
                notes.append(f"{y}分红多项/送转待核")
                ratios.append(NAN)
            elif (not entries or not valid(ep) or ep<=0 or any(not valid(x[0]) for x in entries)):
                ratios.append(NAN)
            else:
                r = sum(x[0] for x in entries)/ep
                if r<0 or r>1.2:
                    notes.append(f"{y}派息率异常")
                    ratios.append(NAN)
                else:
                    ratios.append(r)
        p_manual = num(info.get("payout_pct"))
        if valid(p_manual) and 0<=p_manual<=100:
            payout = p_manual/100
            payout_src = "人工假设"
        elif len(ratios)==3 and all(valid(x) for x in ratios):
            payout = min(statistics.median(ratios), args.payout_cap/100)
            payout_src = "近三年派息率中位数（封顶）"
        else:
            payout = NAN
            payout_src = "缺失·需核实分红"
        debt_r = debt.get(code,{})
        dr = val(debt_r,"资产负债率","ZCFZL")
        if not valid(dr):
            assets = val(debt_r,"资产-总资产","总资产")
            liab = val(debt_r,"负债-总负债","总负债")
            if valid(assets) and assets>0 and valid(liab):
                dr = 100*liab/assets
        latest=annual.get(historical_years[-1],{}).get(code,{})
        a_ind=next((clean_name(latest.get(k)) for k in ("所处行业","所属行业","行业") if clean_name(latest.get(k))),"")
        if sector=="待分类" and a_ind:
            sector=a_ind
        cap=val(a_row,"_cap_yi")
        book=val(latest,"每股净资产")
        roe3=statistics.mean(roes) if len(roes)==3 and all(valid(v) for v in roes) else NAN
        rev_cagr=cagr(revenues)
        eps_cagr=cagr(hist)
        financial = any(s in (sector+" "+a_ind) for s in ["银行","保险","证券","信托","金融服务","多元金融"])
        st = bool(re.search(r"(^\*?ST|退市)", name,re.I))
        legs = [("A", code, val(a_row,"最新价"), 1., args.tax_a/100)]
        if hk:
            legs.append(("H", hk, val(h.get(hk,{}),"最新价"), fx,args.tax_h/100))
        for market, k, px, rate, tax in legs:
            price = px*rate if valid(px) and px>0 and valid(rate) and rate>0 else NAN
            metrics = calculate(dict(eps=forecast,price_cny=price,payout=payout,debt=dr,ocf=ocf,historical_eps=hist,
                                     reports=reports,tax=tax,finance=financial,st=st,owner=owner,review=info), args)
            if sector=="待分类" or not clean_name(sector):
                metrics["筛选状态"]="缺数据"
                metrics["缺失字段"]="；".join(filter(None,[metrics["缺失字段"],"行业分类"]))
            if market=="H" and str(info.get("ah_rights_verified","")).upper()!="YES":
                notes_h = "A股一致预期与分红为同发行人估算；须核对H股普通股权利、EPS及股息币种"
                if metrics["筛选状态"] in ["重点研究（理想财务阈值）","研究池（最低财务阈值）"]:
                    metrics["筛选状态"] = "财务初筛通过·待人工研判"
            else:
                notes_h = ""
            if metrics["筛选状态"]=="缺数据":
                # 即使失败项有缺失，也保留异常原因供排查。
                pass
            quote_row=a_row if market=="A" else h.get(k,{})
            quote_source=quote_row.get("_quote_source","虚构演示" if demo else "缺失")
            quote_stamp=quote_row.get("_quote_stamp","")
            quote_note=f"行情来源：{quote_source}"+(f"；原始行情日期/时间：{quote_stamp}" if quote_stamp else "")
            d = {"数据模式":"虚构演示" if demo else "接口抓取",
                 "生成时间":asof,"市场":market,"代码":k,"A股代码":code,"名称":name,
                 "行业":sector,"所有权_待核实":owner,"原币": "CNY" if market=="A" else "HKD",
                 "发现来源":"传统龙头白名单" if code in seed else "全市场自动发现","A/H配对来源":pair_source,
                 "护城河类型":MOAT.get(code,{}).get("type","待核实"),"护城河依据_待核实":MOAT.get(code,{}).get("basis","待核实"),
                 "最新价_原币":px,"行情来源":quote_source,"行情原始时间":quote_stamp,
                 "A股口径总市值_亿元":cap,"市值来源":a_row.get("_cap_source",""),"市值日期":a_row.get("_cap_date",""),
                 "三年平均ROE_pct":roe3,"最近年ROE_pct":roes[-1],
                 "最近年毛利率_pct":margins[-1],"最近年净利润_亿元":profits[-1]/1e8 if valid(profits[-1]) else NAN,
                 "营收两年CAGR_pct":rev_cagr,"EPS两年CAGR_pct":eps_cagr,
                 "最近年每股净资产":book,"年报PB":price/book if valid(price) and valid(book) and book>0 else NAN,
                 **{f"ROE_pct_{y}":v for y,v in zip(historical_years,roes)},
                 **{f"毛利率_pct_{y}":v for y,v in zip(historical_years,margins)},
                 **{f"营业收入_亿元_{y}":v/1e8 if valid(v) else NAN for y,v in zip(historical_years,revenues)},
                 **{f"净利润_亿元_{y}":v/1e8 if valid(v) else NAN for y,v in zip(historical_years,profits)},
                 "HKD兑CNY":rate if market=="H" else NAN,
                 "汇率来源":fx_source if market=="H" else "",
                 "折合人民币股价":price,"预测年份":"/".join(map(str,years)),
                 **{f"EPS预测_{y}":v for y,v in zip(years,forecast)},
                 "EPS来源":"人工覆盖" if override_reports else "东方财富一致预期",
                 "研报数":reports,
                 "历史年度":"/".join(map(str,historical_years)),
                 **{f"历史EPS_{y}":v for y,v in zip(historical_years,hist)},
                 **{f"每股经营现金流_{y}":v for y,v in zip(historical_years,ocf)},
                 **{f"历史派息率_pct_{y}":v*100 for y,v in zip(historical_years,ratios)},
                 "估计派息率_pct":payout*100 if valid(payout) else NAN,
                 "派息率来源":payout_src,"资产负债率_pct":dr,"负债率报告期":bp,
                 "现金流利润比_近似":sum(ocf)/sum(hist) if all(valid(v) for v in hist+ocf) and sum(hist)>0 else NAN,
                 "假设股息税率_pct":tax*100,"人工行业审查":info.get("industry_review","未审核"),
                 "人工备注":info.get("notes",""),"数据备注":"；".join([quote_note]+notes+([notes_h] if notes_h else []))}
            d.update(metrics)
            for y in [5,6,8]:
                v=d[f"{y}pct股息率参考价_CNY"]
                d[f"{y}pct股息率参考价_原币"]=v/rate if valid(v) and valid(rate) and rate>0 else NAN
            out.append(d)
    return pd.DataFrame(out)

def demo_data(years,hist):
    # 独立、明确虚构的测试数据；不应被解读为任何公司的实际指标。
    seeds = SEED[:4]
    a,h,forecasts,annual,dividends,debt = {},{},{},{},{},{}
    for i,(c,hk,name,sector,owner) in enumerate(seeds):
        a[c]={"名称":name,"最新价":[20,10,16,30][i],"_cap_yi":[500,80,300,120][i],"_cap_source":"虚构演示"}
        if hk: h[hk]={"最新价":[17,9,15,26][i]}
        forecasts[c]=([2,2.1,2.2] if i!=3 else [NAN,2,1], 12)
        debt[c]={"资产负债率":[35,60,30,45][i]}
        for y in hist:
            annual.setdefault(y,{})[c]={"每股收益":2, "每股经营现金流量":2.4, "所处行业":"煤炭","净资产收益率":12,"销售毛利率":30,"营业收入-营业收入":2e10,"净利润-净利润":2e9,"每股净资产":10}
            dividends.setdefault((y,"0630"),{})[c]=[(0.4,"",False)]
            dividends.setdefault((y,"1231"),{})[c]=[(0.8,"",False)]
    return a,h,forecasts,annual,dividends,debt

def args_parser():
    p=argparse.ArgumentParser(description="HIS动态价值选股池：A股初筛及指定A/H同发行人比较")
    p.add_argument("--universe",choices=["seed","all"],default="seed",help="传统行业白名单（默认）；all仅供旧版兼容，不用于V5云端发布")
    p.add_argument("--max-pe",type=float,default=15)
    p.add_argument("--min-yield",type=float,default=4,help="税前百分数")
    p.add_argument("--max-debt",type=float,default=50,help="百分数")
    p.add_argument("--haircut",type=float,default=20,help="盈利压力折减百分数")
    p.add_argument("--stress-yield",type=float,default=3,help="压力情景税前股息率下限")
    p.add_argument("--min-reports",type=int,default=3)
    p.add_argument("--min-cash-cover",type=float,default=0.8,help="三年每股经营现金流/每股收益之和的近似下限")
    p.add_argument("--max-eps-drop",type=float,default=20,help="预测末年相对首年EPS允许最大降幅")
    p.add_argument("--payout-cap",type=float,default=80,help="自动估算的派息率上限")
    p.add_argument("--tax-a",type=float,default=0,help="A股假设税率，非自动税务判定")
    p.add_argument("--tax-h",type=float,default=20,help="H股假设税率，按个人实际情况修改")
    p.add_argument("--hkd-cny",type=float,default=None,help="每港元折合人民币，可手工覆盖")
    p.add_argument("--include-local",action="store_true",help="允许非央企进入人工审核后的研究池")
    p.add_argument("--cache-hours",type=float,default=0,help="默认每次重新抓取；可开启本地缓存")
    p.add_argument("--refresh-financials",action="store_true",help="忽略财务缓存，强制更新")
    p.add_argument("--previous",type=Path,help="Previous published snapshot; public data only")
    p.add_argument("--review",type=Path,help="人工审核CSV，格式由程序输出")
    p.add_argument("--out",type=Path,default=Path("his_output"))
    p.add_argument("--demo",action="store_true",help="仅运行虚构数据测试，不联网")
    return p


# --- V2.0 research enrichment: recent institutional detail + implemented dividends.
# Values are estimates until checked against the issuer's announcements.
def parse_day(x):
    try:
        t=pd.to_datetime(x,errors="coerce")
        return t.date() if pd.notna(t) else None
    except Exception:
        return None

def institution_detail(frame, years, today):
    org=col(frame,"机构名称","机构")
    date=col(frame,"报告日期","日期")
    fields=[]
    for y in years:
        matches=[c for c in frame.columns if re.search(rf"(?<!\d){y}(?!\d)",str(c))
                 and ("每股收益" in str(c) or "盈利预测-收益" in str(c))]
        if len(matches)!=1:
            raise ValueError(f"{y} EPS 明细字段未确认")
        fields.append(matches[0])
    latest={}
    for r in frame.to_dict("records"):
        name=str(r.get(org,"")).strip()
        d=parse_day(r.get(date))
        if not name or name.lower() in {"nan","none","-"} or d is None or not 0<=(today-d).days<=180:
            continue
        values=[num(r.get(c)) for c in fields]
        # Latest report per institution, even if incomplete: do not revive its older forecast.
        if name not in latest or d>latest[name][0]:
            latest[name]=(d,values)
        elif d==latest[name][0] and values!=latest[name][1]:
            # Conflicting reports on same date: exclude rather than choose arbitrarily.
            latest[name]=(d,[NAN]*3)
    records=[{"org":k,"date":d.isoformat(),"eps":vs}
             for k,(d,vs) in latest.items() if len(vs)==3 and all(valid(v) for v in vs)]
    records.sort(key=lambda r:(r["date"],r["org"]),reverse=True)
    n=len(records)
    if n<3:
        return {"n":n,"records":records,"median":NAN,"low":NAN,"high":NAN,"spread":NAN,
                "year_medians":[],"year_low":[],"year_high":[]}
    # Compare each fiscal year across the SAME set of institutions; count loss forecasts too.
    cols=list(zip(*(r["eps"] for r in records)))
    med=[statistics.median(v) for v in cols]
    lo=[min(v) for v in cols]
    hi=[max(v) for v in cols]
    avg=statistics.mean(med)
    spread=(statistics.mean(hi)-statistics.mean(lo))/avg*100 if avg>0 else NAN
    return {"n":n,"records":records,"median":avg,"low":statistics.mean(lo),
            "high":statistics.mean(hi),"spread":spread,
            "year_medians":med,"year_low":lo,"year_high":hi}

def dividend_detail(frame,today):
    cash=col(frame,"现金分红-现金分红比例","每10股派息","每10股派现金")
    date=col(frame,"除权除息日")
    state=col(frame,"方案进度")
    send=col(frame,"送转股份-送转总比例")
    period=col(frame,"报告期")
    # Reported A-share cash distribution in RMB/10 shares, with implementation status.
    try: start=today.replace(year=today.year-1)
    except ValueError: start=today.replace(year=today.year-1,day=28)
    records={}
    ambiguous=False
    for r in frame.to_dict("records"):
        status=str(r.get(state,""))
        if "实施" not in status or "取消" in status or "未实施" in status:
            continue
        d=parse_day(r.get(date))
        if d is None:
            # Recent fiscal period with missing ex-date: cannot certify the trailing window.
            rp=parse_day(r.get(period))
            if rp is None or rp>=start-dt.timedelta(days=365):
                ambiguous=True
            continue
        if not start<d<=today:
            continue
        v=num(r.get(cash))
        split=num(r.get(send))
        # An in-window split/bonus issue changes per-share comparability.
        if valid(split) and split>0:
            ambiguous=True
        if not valid(v) or v<0:
            ambiguous=True
            continue
        if v==0: continue
        key=d.isoformat()
        rec={"date":key,"dps":v/10,"period":str(r.get(period,""))[:10]}
        if key in records and records[key]!=rec:
            ambiguous=True
        records[key]=rec
    entries=sorted(records.values(),key=lambda r:r["date"])
    # A successful response with no relevant cash record is not proof of zero payout.
    total=sum(r["dps"] for r in entries) if entries and not ambiguous else NAN
    return total,entries,("送转/重复/缺日期，待核验" if ambiguous else
                         "东财A股已实施分红明细（除息日口径）" if entries else "无可确认的近12月派息")

def _detail_worker(conn, name, kwargs):
    try:
        import akshare as ak
        df=get_api(ak,[name])(**kwargs)
        conn.send(("ok",df))
    except Exception as exc:
        conn.send(("error",str(exc)[:220]))
    finally:
        conn.close()

def timed_detail(name, seconds, **kwargs):
    # Optional provider requests must never hold up the known-working core scan.
    import multiprocessing as mp
    ctx=mp.get_context("fork" if "fork" in mp.get_all_start_methods() else "spawn")
    recv,send=ctx.Pipe(duplex=False)
    job=ctx.Process(target=_detail_worker,args=(send,name,kwargs),daemon=True)
    job.start()
    send.close()
    try:
        if not recv.poll(seconds):
            raise TimeoutError(f"{name} optional request exceeded limit")
        tag,value=recv.recv()
        if tag!="ok": raise RuntimeError(value)
        if not isinstance(value,pd.DataFrame) or value.empty:
            raise ValueError("empty detail")
        return value
    finally:
        recv.close()
        if job.is_alive(): job.terminate()
        job.join(timeout=1)
        if job.is_alive(): job.kill(); job.join(timeout=1)

def add_detail(df, years, today, sources, demo=False, previous=None, focus=False):
    numeric=["机构完整样本数","机构中位EPS","机构最低EPS均值","机构最高EPS均值","机构分歧度_pct","A股TTM每股分红_CNY"]
    strings=["机构明细_JSON","机构预测来源","TTM分红明细_JSON","TTM来源","机构明细更新日","TTM明细更新日"]
    for c in numeric: df[c]=NAN
    for c in strings: df[c]=""
    if demo: return df
    previous=previous or {}
    prev_by_a={r.get("A股代码"):r for r in previous.get("rows",[]) if r.get("市场")=="A"}
    forecast_cols=numeric[:5]+["机构明细_JSON","机构预测来源","机构明细更新日"]
    div_cols=[numeric[-1],"TTM分红明细_JSON","TTM来源","TTM明细更新日"]
    detail_date={}
    same_years=previous.get("meta",{}).get("forecast_years")==years
    for code,p in prev_by_a.items():
        ages=[]
        for kind,keys,dk,valid_period in [
            ("forecast",forecast_cols,"机构明细更新日",same_years),
            ("dividend",div_cols,"TTM明细更新日",True)
        ]:
            d=parse_day(p.get(dk))
            age=(today-d).days if d else 999
            if valid_period and 0<=age<=(14 if focus and kind=="forecast" else 7):
                mask=df["A股代码"]==code
                for key in keys:
                    if key in numeric: df.loc[mask,key]=num(p.get(key))
                    else: df.loc[mask,key]=str(p.get(key,"") or "")
                ages.append(age)
            else: ages.append(999)
        detail_date[code]=max(ages)
    ranked=df.sort_values("动态股息率_税前_pct",ascending=False,na_position="last")
    acceptable=~ranked["筛选状态"].isin(["不达标","缺数据"])
    # Keep the original watchlist as a lower-priority detail universe.
    original={x[0] for x in SEED}
    codes=list(dict.fromkeys(ranked.loc[acceptable | ranked["A股代码"].isin(original),"A股代码"]))
    codes=[c for c in codes if (not focus and c in original) or detail_date.get(c,999)>=(2 if focus else 1)]
    # Prefer full-market preliminary candidates, rotate older/missing detail first.
    eligible=set(ranked.loc[acceptable,"A股代码"])
    codes.sort(key=lambda c:(-detail_date.get(c,999),c not in eligible) if focus else (c not in eligible,-detail_date.get(c,999)))
    end=time.monotonic()+(60 if focus else 180)
    failures={"forecast":0,"dividend":0}
    attempts=0
    for code in codes[:(5 if focus else 18)]:
        if time.monotonic()>=end: break
        mask=df["A股代码"]==code
        for kind in ["forecast","dividend"]:
            remaining=end-time.monotonic()
            if remaining<3 or failures[kind]>=3: continue
            attempts+=1
            try:
                if kind=="forecast":
                    if not df.loc[mask,"三年预测平均EPS_CNY"].notna().any(): continue
                    name="stock_profit_forecast_ths"
                    d=timed_detail(name,min(10,remaining),symbol=code,indicator="业绩预测详表-机构")
                    q=institution_detail(d,years,today)
                    for k,v in [("机构完整样本数",q["n"]),("机构中位EPS",q["median"]),("机构最低EPS均值",q["low"]),
                                ("机构最高EPS均值",q["high"]),("机构分歧度_pct",q["spread"])]:
                        df.loc[mask,k]=v
                    df.loc[mask,"机构明细_JSON"]=json.dumps(q["records"],ensure_ascii=False,allow_nan=False)
                    df.loc[mask,"机构明细更新日"]=today.isoformat()
                    df.loc[mask,"机构预测来源"]="同花顺机构明细·近180日·每机构最新一份"
                    print(f"DETAIL EPS {code}: {q['n']} complete institutions",flush=True)
                else:
                    name="stock_fhps_detail_em"
                    d=timed_detail(name,min(10,remaining),symbol=code)
                    total,entries,source=dividend_detail(d,today)
                    df.loc[mask,"A股TTM每股分红_CNY"]=total
                    df.loc[mask,"TTM分红明细_JSON"]=json.dumps(entries,ensure_ascii=False,allow_nan=False)
                    df.loc[mask,"TTM来源"]=source
                    df.loc[mask,"TTM明细更新日"]=today.isoformat()
                    print(f"DETAIL DIV {code}: {len(entries)} implemented entries",flush=True)
                failures[kind]=0
                sources.append({"接口":name,"股票":code,"抓取时间":dt.datetime.now().isoformat(timespec="seconds")})
            except Exception as e:
                failures[kind]+=1
                print(f"DETAIL {kind} {code} unavailable: {e}",flush=True)
                sources.append({"接口":kind,"股票":code,"状态":"失败","错误":str(e)[:200]})
            time.sleep(.25)
    print("DETAIL COVERAGE:",int(df["机构中位EPS"].notna().sum()),"median securities;",
          int(df["A股TTM每股分红_CNY"].notna().sum()),"TTM-equivalent securities; attempts",attempts,flush=True)
    return df

def conservative_values(avg,median,hist,payout,sector,cny,tax,haircut=20):
    # All coefficients below are explicitly chosen stress scenarios, not forecasts or hard floors.
    strong=bool(re.search(r"煤|油|气|航运|集运|油运|干散|有色|钢铁|水泥|化工",str(sector)))
    stable=bool(re.search(r"通信|水电|核电|高速|港口|铁路",str(sector))) and not strong
    cut,pcut,cap,deep=(40,20,2.0,45) if strong else ((15,10,1.6,25) if stable else (30,15,1.8,35))
    cut=max(cut,haircut)
    vals=[NAN]*6
    if not(valid(avg) and avg>0 and len(hist)==3 and all(valid(v) for v in hist)
           and valid(payout) and 0<=payout<=100 and valid(cny) and cny>0):
        return vals
    anchor=statistics.median(hist)
    base=min(avg,median) if valid(median) else avg
    # A loss case may imply zero sustainable dividend; never erase negative reports from samples.
    ce=max(0,min(base*(1-cut/100),max(0,anchor*cap)))
    cp=payout*(1-pcut/100)
    severe=max(0,min(ce*(1-deep/100),min(hist))) if strong else max(0,ce*(1-deep/100))
    dps=ce*cp/100
    y=dps/cny*100
    stress=severe*(cp*.75)/cny
    return [ce,cp,cny/ce if ce>0 else NAN,y,y*(1-tax/100),stress]

def append_scenarios(df, historical_years, args):
    for i,row in df.iterrows():
        vals=conservative_values(num(row["三年预测平均EPS_CNY"]),num(row["机构中位EPS"]),
             [num(row.get(f"历史EPS_{y}")) for y in historical_years],num(row["估计派息率_pct"]),
             row["行业"],num(row["折合人民币股价"]),num(row["假设股息税率_pct"]),args.haircut)
        for k,v in zip(["保守EPS","保守派息率_pct","保守PE","保守股息率_pct",
                        "保守税后股息率_pct","深度压力股息率_pct"],vals):
            df.loc[i,k]=v
        if str(row["筛选状态"]) in ["不达标","缺数据"]: continue
        ce,cp,pe,y,net,stress=vals
        reasons=[]
        if not valid(pe) or pe>=args.max_pe: reasons.append("保守PE偏高")
        if not valid(y) or y<=args.min_yield: reasons.append("保守股息率偏低")
        if not valid(stress) or stress<args.stress_yield: reasons.append("深度压力股息率偏低")
        if reasons:
            df.loc[i,"筛选状态"]="估值复核（保守不足）"
            df.loc[i,"失败原因"]="；".join(reasons)
    return df


def main():
    parser=args_parser()
    args=parser.parse_args()
    for name in ["min_yield","max_debt","haircut","stress_yield","max_eps_drop","payout_cap","tax_a","tax_h"]:
        if not 0<=getattr(args,name)<=100: parser.error(f"{name} 必须在0到100之间")
    if args.max_pe<=0 or args.min_reports<0 or args.min_cash_cover<0 or args.cache_hours<0:
        parser.error("参数超出范围")
    if args.hkd_cny is not None and not 0.5<args.hkd_cny<1.5:
        parser.error("请使用每港元折合人民币的正确汇率")
    today=dt.date.today()
    fy=last_full_year(today)
    historical_years=list(range(fy-2,fy+1))
    years=list(range(today.year,today.year+3))
    bp=balance_period(today)
    stamp=dt.datetime.now().astimezone().isoformat(timespec="seconds")
    reviews=read_reviews(args.review)
    args.out.mkdir(parents=True,exist_ok=True)
    sources=[]
    previous=previous_data(args.previous)
    market_scan={"requested":"moat" if args.universe=="seed" else "all","universe_source":"传统龙头研究白名单","exchange_listing_count":0,
                 "whitelist_codes":[c for c,*_ in SEED],"whitelist_h_codes":[hk for _,hk,*_ in SEED if hk]}
    financial_ages={}
    ah_meta={"pure_hk_covered":False,"pairs":{}}
    universe_names={}
    pair_map=None
    if args.demo:
        a,h,forecasts,annual,dividends,debt=demo_data(years,historical_years)
        fx,fx_source=.9,"虚构演示"
    else:
        import akshare as ak
        ld=Loader(ak,args.out/"cache",args.cache_hours)
        ld.focus=args.universe=="seed"
        ld.force_financial=args.refresh_financials
        a,h=load_quotes(ld,args.universe,today)
        try:
            f=ld.fetch("stock_profit_forecast_em")
            forecasts,found=forecast_map(f,years)
        except Exception as e:
            print(f"盈利预测缺数据: {e}",flush=True)
            forecasts,found={},{}
        print("预测字段:",found,flush=True)
        if len(found)!=3:
            print("缺少完整未来三年预测：相关股票会标为缺数据，不用静态PE填补。")
        def optional(label, fn, fallback=None):
            try:
                return fn()
            except Exception as e:
                print(f"{label} 缺数据: {e}", flush=True)
                return fallback if fallback is not None else {}
        annual={}; dividends={}
        for y in historical_years:
            annual[y]=optional(f"{y}年报", lambda: records(ld.fetch("stock_yjbb_em",date=f"{y}1231")))
            for suffix in ["0630","1231"]:
                try:
                    dividends[(y,suffix)]=dividend_map(ld.fetch("stock_fhps_em",date=f"{y}{suffix}"))
                except Exception as e:
                    print(f"{y}{suffix}分红接口缺失: {e}",flush=True)
                    dividends[(y,suffix)]=None
        debt=optional("资产负债表", lambda: records(ld.fetch("stock_zcfz_em",date=bp)))
        fx,fx_source=load_fx(ld,args.hkd_cny)
        sources=ld.sources
        financial_ages=ld.financial_ages
        if args.universe=="all":market_cap_enrich(a,today,sources,forecasts)
        if args.universe=="all":
            universe_names,market_scan=listed_universe(a,previous,today,sources)
            pair_map,ah_meta=ah_pairs(a,h,universe_names,previous,today,sources)
    if not universe_names:
        market_scan.update(universe_a=len(SEED),quoted_a=sum(c in a for c,*_ in SEED))
        market_scan["quote_coverage_pct"]=round(market_scan["quoted_a"]*100/max(1,len(SEED)),2)
        market_scan["universe_h"]=sum(bool(hk) for _,hk,*_ in SEED)
        market_scan["quoted_h"]=sum(hk in h for _,hk,*_ in SEED if hk)
    sector_series=industry_data(today,previous,sources,demo=args.demo)
    df=build_rows(args,years,historical_years,a,h,forecasts,annual,dividends,debt,fx,fx_source,reviews,stamp,bp,args.demo,
                  universe_names=universe_names,pair_map=pair_map)
    if args.demo:
        df=df[df["A股代码"].isin(a)].copy()
        df["名称"] = df["A股代码"].map({c:f"虚构测试公司{i+1}" for i,c in enumerate(a)})
    df=add_detail(df,years,today,sources,demo=args.demo,previous=previous,focus=args.universe=="seed")
    df=append_scenarios(df,historical_years,args)
    df["自动池层级"]=df["筛选状态"].map({
        "重点研究（理想财务阈值）":"候选池","研究池（最低财务阈值）":"候选池",
        "财务初筛通过·待人工研判":"候选池","扩展观察（非央企或待核实）":"候选池",
        "估值复核（保守不足）":"估值复核","不达标":"不达标","缺数据":"缺数据"}).fillna("缺数据")
    ar=df[df["市场"]=="A"]
    market_scan["complete_a"]=int((ar["自动池层级"]!="缺数据").sum())
    market_scan["candidate_a"]=int((ar["自动池层级"]=="候选池").sum())
    market_scan["candidate_all"]=int((df["自动池层级"]=="候选池").sum())
    market_scan["review_all"]=int((df["自动池层级"]=="估值复核").sum())
    market_scan["median_coverage"]=int(df["机构中位EPS"].notna().sum())
    market_scan["ttm_coverage"]=int(df["A股TTM每股分红_CNY"].notna().sum())
    market_scan["cap_coverage_a"]=int(ar["A股口径总市值_亿元"].notna().sum())
    market_scan["roe_coverage_a"]=int(ar["三年平均ROE_pct"].notna().sum())
    print("SCAN SUMMARY:",json.dumps(market_scan,ensure_ascii=False),flush=True)
    order={"重点研究（理想财务阈值）":0,"研究池（最低财务阈值）":1,
           "财务初筛通过·待人工研判":2,"扩展观察（非央企或待核实）":3,"估值复核（保守不足）":4,"不达标":5,"缺数据":6}
    df["_sort"]=df["筛选状态"].map(order)
    df=df.sort_values(["_sort","保守税后股息率_pct"],ascending=[True,False],na_position="last").drop(columns="_sort")
    prefix="DEMO_" if args.demo else ""
    df.to_csv(args.out/f"{prefix}全部结果.csv",index=False,encoding="utf-8-sig",float_format="%.4f")
    shortlist=df[df["筛选状态"].isin(list(order)[:5])]
    shortlist.to_csv(args.out/f"{prefix}初筛观察池.csv",index=False,encoding="utf-8-sig",float_format="%.4f")
    template=pd.DataFrame([{"a_code":c,"name":name,"owner":owner,"sector":sector,"ownership_verified":"",
                            "industry_review":"","quality_verified":"","ah_rights_verified":"",
                            "payout_pct":"",**{f"eps_{y}":"" for y in years},"notes":""}
                           for c,hk,name,sector,owner in SEED])
    if args.universe=="all":
        existing=set(template["a_code"])
        extra=shortlist[~shortlist["A股代码"].isin(existing)].drop_duplicates("A股代码")
        template=pd.concat([template,pd.DataFrame([{"a_code":r["A股代码"],"name":r["名称"],
                                                    "owner":r["所有权_待核实"],"sector":r["行业"],
                                                    "ownership_verified":"","industry_review":"","quality_verified":"",
                                                    "ah_rights_verified":"","payout_pct":"",
                                                    **{f"eps_{y}":"" for y in years},"notes":""}
                                                   for r in extra.to_dict("records")])],ignore_index=True)
    review_file=args.out/f"{prefix}人工审核模板.csv"
    if not review_file.exists():
        template.to_csv(review_file,index=False,encoding="utf-8-sig")
    meta={"mode":"synthetic demo" if args.demo else "live API fetch","generated":stamp,
          "engine_version":"5.0","financial_refresh":list(financial_ages.values()),"industry_series":sector_series,"market_scan":market_scan,"ah_mapping":ah_meta,"quote_coverage":{"A":len(a),"H":len(h)},
          "scenario_model":"2.0: sector haircut + historical EPS cap + payout haircut + deep stress; not a profit floor",
          "forecast_years":years,"historical_years":historical_years,"balance_period":bp,
          "fx_source":fx_source,"fx_hkd_cny":fx if valid(fx) else None,
          "params":{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},"sources":sources,
          "limitations":["V5默认仅扫描传统龙头白名单，不自动发现名单外公司；初始行业与护城河标签为研究假设，非已经验证的定价权。",
                         "每次更新白名单报价；盈利预测缓存72小时，负债率168小时，年报及历史分红336小时。缓存时间不代表财报发布日期。冷启动仍需批量下载财务表。",
                         "新增市值与三年ROE等筛选由浏览器本地设置；公开默认历史仍采用原V3财务规则。",
                         "A/H市值采用同发行人A股总市值口径，非两地市值相加；字段缺失不估造。年报PB基于最近完整年度每股净资产，并非实时PB。",
                         "行业雷达首版自动油价与上市公司年度财务趋势，不把价格走势当作行业全面景气结论。",
                         "年报EPS与经营现金流采用每股口径，股本变化可影响比值。",
                         "分红估算使用财年中报与年报实施方案，季度/特别分红、送转或重复记录须人工复核。",
                         "一致预期不是保守盈利底线，近三年派息率不等于未来承诺。",
                         "可选机构明细仅用近180天且三个预测年度完整的每机构最新报告，至少3家计算中位数；缺失时不伪造。",
                         "TTM是A股近12月已实施除息记录，H股仅为人民币等值估算，送转或明细不确定则留空。",
                         "保守与深压模型的行业折减和历史上限为研究假设，不是经验证的盈利下限。",
                         "自动派息率仍使用历史每股口径近似，并非已经核实的现金分红总额/归母净利润。",
                         "H股覆盖明确A/H代码配对，原名单及可选配对接口；不覆盖无A股对应的纯港股，须核实同股权利及币种。",
                         "行业景气、竞争优势、控制人和趋势未由自动财务指标替代。",
                         "新浪/腾讯行情可能延时；备用日线使用不复权收盘价，不是实时价。",
                         "港币汇率为独立参考汇率，可能与证券报价时点不同。",
                         "全市场报价失败时仅对预设A股做有限备用日线查询；名单或报价缺口显式标记，不代表退市。",
                         "上游接口可能限流、改字段或返回滞后数据；不保证行情实时性。"]}
    (args.out/f"{prefix}数据来源和参数.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
    if args.demo: print("\n注意：以下全部为虚构测试数据，不是任何真实证券的行情或估值。")
    print("\n筛选状态统计：")
    print(df["筛选状态"].value_counts().to_string())
    print("\n观察池预览：")
    show=["市场","代码","名称","筛选状态","动态PE","动态股息率_税前_pct","保守税后股息率_pct","深度压力股息率_pct"]
    print(shortlist[show].head(30).round(2).to_string(index=False))
    print("\n输出目录:",args.out.resolve())
    if args.demo:
        assert "不达标" in set(df["筛选状态"])
        assert "缺数据" in set(df["筛选状态"])
        sample=df[(df["A股代码"]=="601088")&(df["市场"]=="A")].iloc[0]
        assert math.isclose(sample["动态PE"],20/2.1)
        assert math.isclose(sample["动态股息率_税前_pct"],6.3)
        assert math.isclose(sample["悲观股息率_税前_pct"],5.04)
        print("离线演算与筛选逻辑自测通过。所有演示数据均为虚构。")
if __name__=="__main__":
    main()
