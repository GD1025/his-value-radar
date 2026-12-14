#!/usr/bin/env python3
# HIS Radar, hosted research dashboard. Public market data only.
# Private portfolio and research notes never reach this server.
import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import tempfile
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE=Path(__file__).resolve().parent
DATA=Path(os.environ.get("HIS_DATA_DIR",str(BASE/"data")))
DATA.mkdir(parents=True,exist_ok=True)
SNAP=DATA/"snapshot.json"
LOG=DATA/"refresh.log"
UNIVERSE=os.environ.get("HIS_UNIVERSE","seed")
if UNIVERSE not in ("seed","all"):
    raise ValueError("HIS_UNIVERSE must be seed or all")
LOCK=threading.Lock()
STATE={"running":False,"message":"尚未更新","started":None,"finished":None,"next_allowed":0}
def now():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")
def read_snapshot():
    try:
        return json.loads(SNAP.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"rows":[],"meta":{}}
def status():
    with LOCK:
        s=dict(STATE)
    s["cooldown"]=max(0,int(s.pop("next_allowed")-time.monotonic()))
    s["universe"]=UNIVERSE
    try:
        with LOG.open("rb") as f:
            f.seek(0,2); f.seek(max(0,f.tell()-6000))
            s["logs"]=f.read().decode("utf-8","replace").splitlines()[-14:]
    except OSError:
        s["logs"]=[]
    return s
def validate_snapshot(work):
    meta=json.loads((work/"数据来源和参数.json").read_text(encoding="utf-8"))
    if meta.get("mode")!="live API fetch":
        raise ValueError("拒绝非真实接口快照")
    with (work/"全部结果.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    if not rows or not any(r.get("最新价_原币","").strip() for r in rows):
        raise ValueError("行情为空，拒绝替换快照")
    if any(r.get("数据模式")!="接口抓取" for r in rows):
        raise ValueError("拒绝非接口数据")
    return {"rows":rows,"meta":meta}
def update():
    ok=False
    try:
        # Separate work directory: a failed job never overwrites a good snapshot.
        with tempfile.TemporaryDirectory(prefix="his-fetch-",dir=DATA) as tmp:
            work=Path(tmp)
            cmd=[sys.executable,"-u",str(BASE/"his_screener.py"),"--universe",UNIVERSE,"--out",str(work)]
            with LOG.open("w",encoding="utf-8") as f:
                subprocess.run(cmd,cwd=BASE,stdout=f,stderr=subprocess.STDOUT,
                    env={**os.environ,"PYTHONIOENCODING":"utf-8"},
                    check=True,timeout=1200)
            data=validate_snapshot(work)
            # Refuse to replace a usable previous snapshot with a wholly unavailable forecast.
            def coverage(d):
                return sum(1 for r in d.get("rows",[]) if r.get("三年预测平均EPS_CNY","").strip())
            if coverage(data)==0 and coverage(read_snapshot())>0:
                raise ValueError("盈利预测接口全部缺失，保留旧快照")
            path=DATA/"snapshot.tmp"
            path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding="utf-8")
            path.replace(SNAP)
            ok=True
            message=f"更新完成：{len(data['rows'])} 条证券记录（含未达标与缺数据）"
    except Exception as e:
        message=f"更新失败：{type(e).__name__}: {str(e)[:220]}。未替换旧快照。"
    finally:
        with LOCK:
            STATE.update(running=False,finished=now(),message=message,
                next_allowed=time.monotonic()+(1800 if ok else 300))
class Handler(BaseHTTPRequestHandler):
    def respond(self,content,mime,code=200):
        self.send_response(code)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'self'; form-action 'self'")
        self.end_headers()
        self.wfile.write(content)
    def j(self,obj,code=200):
        self.respond(json.dumps(obj,ensure_ascii=False,allow_nan=False).encode("utf-8"),"application/json; charset=utf-8",code)
    def do_GET(self):
        p=urlsplit(self.path).path
        if p in ("/","/index.html"):
            self.respond((BASE/"index.html").read_bytes(),"text/html; charset=utf-8")
        elif p=="/healthz":
            self.j({"ok":True})
        elif p=="/api/pool":
            try:self.j({**read_snapshot(),"state":status()})
            except Exception:self.j({"error":"快照读取失败"},503)
        elif p=="/api/status":
            self.j(status())
        elif p=="/robots.txt":
            self.respond(b"User-agent: *\nDisallow: /\n","text/plain; charset=utf-8")
        elif p=="/favicon.ico":
            self.respond(b"","image/x-icon",204)
        else:self.j({"error":"Not found"},404)
    def do_POST(self):
        if urlsplit(self.path).path!="/api/refresh":
            return self.j({"error":"Not found"},404)
        # One bounded job per service, plus cooldown. Prevent browser cross-origin requests.
        origin=self.headers.get("Origin")
        host=self.headers.get("Host","")
        allowed={host,os.environ.get("RENDER_EXTERNAL_HOSTNAME","")}
        if self.headers.get("Sec-Fetch-Site")=="cross-site" or (
            origin and (urlsplit(origin).scheme not in ("https","http") or urlsplit(origin).netloc not in allowed)
        ):
            return self.j({"error":"不允许跨站更新请求"},403)
        if "application/json" not in self.headers.get("Content-Type",""):
            return self.j({"error":"请使用网站更新按钮"},415)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=2048:raise ValueError()
            payload=json.loads(self.rfile.read(size))
            if not isinstance(payload,dict):raise ValueError()
        except Exception:return self.j({"error":"无效请求"},400)
        # Scope and market assumptions on the public snapshot are set by the owner.
        # Ignore visitor parameters, so one user cannot change another's data snapshot.
        with LOCK:
            if STATE["running"]:
                return self.j({"ok":True,"already_running":True},202)
            remaining=STATE["next_allowed"]-time.monotonic()
            if remaining>0:
                return self.j({"error":f"公共数据刚更新过，请 {int(remaining/60)+1} 分钟后再试。可继续使用现有快照。"},429)
            STATE.update(running=True,started=now(),finished=None,message="云端正在抓取公开数据")
        threading.Thread(target=update,daemon=True).start()
        self.j({"ok":True},202)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=int(os.environ.get("PORT","10000")))
    p.add_argument("--host",default="0.0.0.0")
    a=p.parse_args()
    server=ThreadingHTTPServer((a.host,a.port),Handler)
    print(f"HIS Radar HTTP listening on {a.host}:{a.port}; universe={UNIVERSE}",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
