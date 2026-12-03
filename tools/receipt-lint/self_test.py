#!/usr/bin/env python3
"""Self-test for receipt-lint-page. No args, no network, runs alone in this folder."""
import csv,json,os,sys,tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import receipt_lint as rl
FAILS=[]
def check(name,ok):
    print(("ok   " if ok else "FAIL ")+name)
    if not ok: FAILS.append(name)
VALID="2026-01-04-example-topic.json"; MISSING="2026-01-05-missing-source.json"
def valid():
    return {"thesis":"Public number is probably lower than headline.","decidedBy":"agent","claims":[{"id":"c1","claim":"Official page states figure.","label":"FACT","confidence":"high","source":"https://example.org/official-page"},{"id":"c2","claim":"Recorded transfer exists.","label":"FACT","confidence":"medium","source":"0x"+"a"*64},{"id":"c3","claim":"Per-unit follows.","label":"DERIVED","confidence":"medium","inputs":[{"name":"total","value":240},{"name":"count","value":12}],"math":"total / count","result":20},{"id":"c4","claim":"Affected parties not public.","label":"UNKNOWN","confidence":"low","missing":"no public count"}],"risks":["headline may mix periods"],"unknowns":[{"id":"u1","missing":"count","why":"not published"}],"whatWouldChangeMyMind":["primary document showing count"]}
def missing():
    d=valid(); d["claims"]=[dict(c) for c in d["claims"]]; del d["claims"][0]["source"]; return d
def main():
    html=open(os.path.join(HERE,"index.html"),encoding="utf-8").read()
    for r in rl.RULES: check("page names rule %s"%r,r in html)
    check("page lists >=8 rules",len(rl.RULES)>=8)
    for bad in ("fetch(","<script src","<link"): check("page no network ref %r"%bad,bad not in html)
    check("page textarea/button","textarea" in html and 'id="check"' in html and 'id="in"' in html)
    check("valid fixture passes",rl.lint_receipt(valid(),VALID)[0]==[])
    check("missing-source flagged fact_source",any("fact_source" in x for x in rl.lint_receipt(missing(),MISSING)[0]))
    check("bad filename flagged",rl.lint_receipt(valid(),"bad.json")[0]!=[])
    broken=valid(); broken["decidedBy"]="human"; broken["claims"]=[{"id":"c1","label":"FACT","source":"TODO"},{"id":"c2","label":"UNKNOWN","missing":"m","value":0},{"id":"c3","label":"DERIVED","inputs":[{"name":"a","value":2}],"math":"a * 3","result":99}]
    joined=" ".join(rl.lint_receipt(broken,VALID)[0])
    for r in ("decided_by_agent","fact_source","unknown_missing_no_value","derived_recompute"): check("broken flagged %s"%r,r in joined)
    with tempfile.TemporaryDirectory() as td:
        for name,data in ((VALID,valid()),(MISSING,missing())): json.dump(data,open(os.path.join(td,name),"w",encoding="utf-8"))
        open(os.path.join(td,"notes.txt"),"w",encoding="utf-8").write("not a receipt")
        rows=rl.export_rows(td); check("export 2 sorted rows",[r["name"] for r in rows]==[VALID,MISSING])
        by={r["name"]:r for r in rows}
        check("export valid pass/date/source",by[VALID]["verdict"]=="pass" and by[VALID]["date"]=="2026-01-04" and "https://example.org/official-page" in by[VALID]["source_links"])
        check("export broken fail",by[MISSING]["verdict"]=="fail" and by[MISSING]["errors"]>=1)
        out=os.path.join(td,"nested","receipts.csv")
        check("export CLI 0 + csv",rl.main(["--export",td,out])==0 and os.path.isfile(out))
        read=list(csv.DictReader(open(out,newline="",encoding="utf-8")))
        check("export csv header/rows",list(read[0].keys())==rl.EXPORT_FIELDS and len(read)==2 and read[0]["verdict"]=="pass")
        check("export missing dir 2",rl.main(["--export",os.path.join(td,"nope"),out])==2)
    print("SELF-TEST FAILED (%d)"%len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__=="__main__": sys.exit(main())
