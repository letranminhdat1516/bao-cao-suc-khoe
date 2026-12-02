# Independent "hidden file" check. Expected outcomes come from the exam brief (§4.1-4.4), not from the code.
"""Run against a live server: ./run.sh, then .venv/bin/python scripts/e2e_hidden.py [base_url]"""
import csv, io, os, sys, urllib.request, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2e_sample
if len(sys.argv) > 1: e2e_sample.BASE = sys.argv[1].rstrip("/")
from e2e_sample import post, rows, approve
BASE = e2e_sample.BASE
HDR = "client_code,full_name,phone,dob,sex,sample_date,albumin,albumin_unit,creatinine,creatinine_unit,glucose,glucose_unit,crp,crp_unit,lymph_pct,mcv_fl,rdw_pct,alp_u_l,wbc_10e3_ul".split(",")
BASE_ROW = dict(zip(HDR, "X,Khách Giả,+84-000,1968-04-12,F,2026-11-20,44,g/L,70,umol/L,5.2,mmol/L,1.2,mg/L,32,90,12.8,70,5.8".split(",")))
R, M, C = "Sẵn sàng", "Thiếu dữ liệu", "Cần kiểm tra lại"
cases = [  # code, changes, expected status, must-appear-in-reason / flag key (report) or None
 ("H01", {}, R, None),
 ("H02", {"albumin":"4.4","albumin_unit":"g/dL"}, R, None),
 ("H03", {"creatinine":"0.79","creatinine_unit":"mg/dL"}, R, None),
 ("H04", {"glucose":"93.7","glucose_unit":"mg/dL"}, R, None),
 ("H05", {"crp":" 1.2 ","crp_unit":" MG/L "}, R, None),
 ("H06", {"creatinine_unit":"µmol/L"}, R, None),
 ("H07", {"creatinine_unit":"μmol/L"}, R, None),
 ("H08", {"crp":"0.12","crp_unit":"mg/dL"}, R, None),
 ("H09", {"glucose":"126.112","glucose_unit":"mg/dL"}, R, "flag:Đường huyết cao"),
 ("H10", {"rdw_pct":"14.5"}, R, "flag:xem lại công thức máu"),
 ("H11", {"albumin":"35"}, R, "noflag"),
 ("H12", {"albumin":"34.9"}, R, "flag:Albumin thấp"),
 ("H13", {"crp":"5"}, R, "noflag"),
 ("H14", {"crp":"5.01"}, R, "flag:Chỉ số viêm tăng"),
 ("H15", {"albumin":"20"}, R, None),
 ("H16", {"albumin":"19.9"}, C, "Albumin"),
 ("H17", {"crp":"0.1"}, R, None),
 ("H18", {"crp":"0"}, C, "CRP"),
 ("H19", {"glucose_unit":"mg%"}, C, "mg%"),
 ("H20", {"glucose_unit":""}, C, "Glucose"),
 ("H21", {"wbc_10e3_ul":""}, M, "Bạch cầu"),
 ("H22", {"dob":""}, M, "Ngày sinh"),
 ("H23", {"dob":"1968-02-30"}, C, "Ngày sinh"),
 ("H24", {"sample_date":"2030-01-01"}, C, None),
 ("H25", {"sex":"Nam"}, C, "Nam"),
 ("H26", {"sex":""}, M, "Giới tính"),
 ("H27", {"lymph_pct":"32,5"}, C, "32,5"),
 ("H28", {"mcv_fl":">130"}, C, ">130"),
 ("H29", {"full_name":""}, M, "Họ tên"),
 ("H33", {"client_code":""}, C, None),
 ("H34", {"rdw_pct":"","glucose":"52"}, C, "Thiếu RDW"),
 ("H35", {"dob":"2020-01-01"}, C, "bất thường"),
 ("H36", {"glucose":"5.2.1"}, C, "5.2.1"),
 ("H37", {"alp_u_l":"1e3"}, C, "1e3"),
]
recs = []
for code, ch, *_ in cases:
    r = {**BASE_ROW, "client_code": code, **ch}
    if code == "H33": r["client_code"] = ""
    recs.append(r)
recs += [dict(BASE_ROW, client_code="H30"), dict(BASE_ROW, client_code="H30"),                       # identical duplicate -> merged, READY
         dict(BASE_ROW, client_code="H31"), dict(BASE_ROW, client_code="H31", albumin="45"),         # conflict -> CHECK
         dict(BASE_ROW, client_code="H32"), dict(BASE_ROW, client_code="H32", sample_date="2026-11-25")]  # two dates -> 2 READY
buf = io.StringIO(newline="")
w = csv.writer(buf, lineterminator="\r\n"); w.writerow([" " + h.upper() + " " for h in HDR])  # header case/space noise + CRLF
for r in recs: w.writerow([r[h] for h in HDR])
data = "﻿".encode() + buf.getvalue().encode("utf-8")  # BOM
st, _ = post("/import", data)
print("POST /import ->", st)
got, page = rows()
by = {}
for code, date, status, reason in got: by.setdefault("(blank)" if code.startswith("(dòng") else code.split(" ")[0], []).append((date, status, reason))
fails = 0
def check(label, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else "  <-- " + detail))
    fails += not ok
for code, ch, exp, must in cases:
    key = code if code != "H33" else "(blank)"
    entries = by.get(key, [])
    if not entries: check(code, False, "missing from list"); continue
    date, status, reason = entries[0]
    ok = status == exp
    detail = f"got {status} / {reason}"
    if ok and must and not must.startswith(("flag:", "noflag")): ok = must in reason
    if ok and must and must.startswith(("flag:", "noflag")):
        approve(code, date)
        t = urllib.request.urlopen(f"{BASE}/report/{code}/{date}").read().decode()
        items = re.findall(r"<li>(.*?)</li>", t)
        ok = (must[5:] in " ".join(items)) if must.startswith("flag:") else items[0].startswith("Báo cáo này chưa có")
        detail = f"talk points {items}"
    check(f"{code} {ch} -> {exp}", ok, detail)
check("H30 identical dup merged, READY, noted", len(by.get("H30", [])) == 1 and by["H30"][0][1] == R and "đã gộp" in by["H30"][0][2], str(by.get("H30")))
check("H31 conflicting dup -> CHECK", len(by.get("H31", [])) == 1 and by["H31"][0][1] == C and "albumin 44 / 45" in by["H31"][0][2], str(by.get("H31")))
check("H32 two dates -> 2 READY", sorted(e[0] for e in by.get("H32", [])) == ["2026-11-20", "2026-11-25"] and all(e[1] == R for e in by["H32"]), str(by.get("H32")))
approve("H01", "2026-11-20")
h01 = urllib.request.urlopen(f"{BASE}/report/H01/2026-11-20").read().decode()
check("H01 bio age 48,4 (same values as BGT-001)", re.search(r'meter bio.*?<span class="val">48,4', h01, re.S) is not None)
check("no name/phone in any report link", "Khách Giả" not in " ".join(re.findall(r'href="([^"]*)"', page)))
print(f"\n{len(cases)+5} checks, {fails} failed")
sys.exit(1 if fails else 0)
