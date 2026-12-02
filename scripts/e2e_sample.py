"""Run against a live server: ./run.sh, then .venv/bin/python scripts/e2e_sample.py (from repo root)."""
import re, html, sys, urllib.request, uuid
BASE = "http://127.0.0.1:8000"
def post(path, data, name="f.csv"):
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: text/csv\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(BASE + path, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try:
        r = urllib.request.build_opener(NoRedir).open(req); return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
def approve(code, date):
    req = urllib.request.Request(f"{BASE}/doctor/{code}/{date}/approve", data=b"", method="POST")
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try: urllib.request.build_opener(NoRedir).open(req)
    except urllib.error.HTTPError as e:
        if e.code != 303: raise
def rows():
    t = urllib.request.urlopen(BASE + "/clients").read().decode()
    out = []
    for tr in re.findall(r"<tr>\s*(<td class=\"code\">.*?)</tr>", t, re.S):
        code = html.unescape(re.sub(r"<.*?>", "", re.search(r'<td class="code">(.*?)</td>', tr, re.S).group(1))).strip()
        date = re.search(r'<td class="date">(.*?)</td>', tr).group(1).strip()
        status = re.sub(r"<.*?>", "", re.search(r'<span class="badge[^"]*">(.*?)</span>', tr, re.S).group(1)).strip()
        reason = " | ".join(html.unescape(re.sub(r"<.*?>", "", x)).strip() for x in re.findall(r"<div[^>]*>(.*?)</div>", re.search(r'<td class="reason">(.*?)</td>', tr, re.S).group(1), re.S))
        out.append((code, date, status, reason))
    return out, t
if __name__ == "__main__":
    st, _ = post("/import", open("data/lab_batch.csv", "rb").read())
    print("POST /import ->", st)
    rs, _ = rows()
    for r in rs: print("  ", r)
    for code, date in [("BGT-001","2026-11-20"),("BGT-003","2026-11-22"),("BGT-004","2026-11-22")]:
        approve(code, date)
        t = urllib.request.urlopen(f"{BASE}/report/{code}/{date}").read().decode()
        bio = re.search(r'meter bio.*?<span class="val">([\d,]+)', t, re.S).group(1)
        chrono = re.search(r'meter chrono.*?<span class="val">([\d,]+)', t, re.S).group(1)
        flags = re.findall(r"<li>(.*?)</li>", t)
        print(f"  report {code}: tuổi {chrono}, tuổi sinh học {bio}, mục bác sĩ: {flags}")
    try: urllib.request.urlopen(f"{BASE}/report/BGT-002/2026-11-21")
    except urllib.error.HTTPError as e: print("  report BGT-002 ->", e.code)
