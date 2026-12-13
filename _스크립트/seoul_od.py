"""서울 열린데이터광장 파일 데이터셋 조회·내려받기 도우미.

사용:
  python _스크립트/seoul_od.py info OA-21136 [OA-...]      # 이름과 최신 파일 보기
  python _스크립트/seoul_od.py get  OA-21136 원자료/용도지역  # 최신 파일 내려받기
주제 폴더(기말프로젝트_개발여건진단)에서 실행한다. 경로는 모두 상대경로.
"""
import re, sys, time, html, pathlib, urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0"}
PAGE = "https://data.seoul.go.kr/dataList/{oa}/F/1/datasetView.do"
DOWN = "https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false"


def fetch(url, data=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            return urllib.request.urlopen(req, timeout=120)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def info(oa):
    h = fetch(PAGE.format(oa=oa)).read().decode("utf-8", "replace")
    t = re.search(r'og:title"\s+content="([^"]+)"', h)
    name = html.unescape(t.group(1)) if t else ""
    inf_seq = re.search(r'name="frmFile".*?name="infSeq" value="(\d+)"', h, re.S)
    rows = []
    for m in re.finditer(r'<tr id="fileTr_\d+">(.*?)</tr>', h, re.S):
        cells = [re.sub(r"<[^>]+>|\s+", " ", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", m.group(1), re.S)]
        seq = re.search(r"downloadFile\('(\d+)'\)", m.group(1))
        if seq and len(cells) >= 5:
            rows.append({"file": html.unescape(cells[2]), "mb": cells[3], "date": cells[4], "seq": seq.group(1)})
    return {"oa": oa, "name": name, "infSeq": inf_seq.group(1) if inf_seq else "", "files": rows}


def get(oa, outdir):
    d = info(oa)
    if not d["files"]:
        raise SystemExit(f"{oa}: 파일 없음")
    f = d["files"][0]  # 표 맨 위가 최신
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f["file"]
    if target.exists():
        print(f"{oa}: 이미 있음 {target}")
        return d, f, target
    body = urllib.parse.urlencode({"infId": oa, "seqNo": "", "seq": f["seq"], "infSeq": d["infSeq"]}).encode()
    r = fetch(DOWN, data=body)
    tmp = target.with_suffix(target.suffix + ".part")
    with open(tmp, "wb") as fh:
        while chunk := r.read(1 << 20):
            fh.write(chunk)
    tmp.rename(target)
    print(f"{oa}: {d['name']} -> {target} ({target.stat().st_size/1e6:.2f} MB)")
    return d, f, target


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "info":
        for oa in args:
            d = info(oa)
            top = d["files"][0] if d["files"] else {}
            print(oa, "|", d["name"], "|", top.get("file", "-"), "|", top.get("mb", ""), "MB |", top.get("date", ""))
    elif cmd == "get":
        get(args[0], args[1])
