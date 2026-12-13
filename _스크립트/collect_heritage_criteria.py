"""국가유산 현상변경 허용기준(구역별 높이)을 국가유산공간정보서비스에서 모은다. (2026-12-01)

국가유산공간정보서비스(gis-heritage.go.kr) 보존관리지도의 '허용기준 보기'와 같은 요청을 보낸다.
  1) /newSearchResult.do        유산 이름 검색 → 유산별 코드(cpCd, 예: 사적 창덕궁 13000122000000011)
  2) /user/gischa/NewGisChaSecGAcceptanceCriteria.do  cpCd → 구역별 표(구분 · 평지붕 · 경사지붕)
대상: 원자료/국가유산청_현상변경허용기준_종로구 의 유산 64건(구역 도형과 같은 이름).
검색 첫 쪽에 사적 본체가 안 나오는 궁궐은 코드를 직접 넣는다(OVERRIDE, 사적 지정번호로 만든 코드 · 조회 결과를 확인함).

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/collect_heritage_criteria.py
출력:
  원자료/국가유산청_현상변경허용기준_종로구/허용기준표_원문.json   유산별 코드 · 표 원문(조회일 포함)
  가공자료/허용기준_구역별높이_v2.csv                               유산 · 구역 · 평지붕 · 경사지붕 · 기준(글)
"""
import html, json, pathlib, re, time, urllib.parse, urllib.request
import geopandas as gpd
import pandas as pd

import sys
SEOUL = len(sys.argv) > 1 and sys.argv[1] == "서울"  # 2026-12-10: python _스크립트/collect_heritage_criteria.py 서울 → 서울 전체(140건)
RAW = pathlib.Path("원자료/국가유산청_현상변경허용기준_" + ("서울" if SEOUL else "종로구"))
DST = "허용기준_구역별높이_서울_v1.csv" if SEOUL else "허용기준_구역별높이_v2.csv"
OUT = pathlib.Path("가공자료")
BASE = "https://gis-heritage.go.kr"
OVERRIDE = {"경복궁": "13000117000000011", "창덕궁": "13000122000000011", "창경궁": "13000123000000011"}


def post(path, data):
    req = urllib.request.Request(BASE + path, data=urllib.parse.urlencode(data).encode("utf-8"),
                                 headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                                          "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def text(s):
    s = re.sub(r"<br\s*/?>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def norm(s):
    return re.sub(r"[\s(),]+", "", s or "")


def find_code(name):
    if name in OVERRIDE:
        return OVERRIDE[name], name
    kw = re.sub(r"\(.*\)", "", name).strip()
    h = post("/newSearchResult.do", {"searchKeyword": kw, "tabType": "s-heritage", "sidoList": "", "sggList": "",
                                    "jjgbList2": "99", "addrList": "", "jjgbList": "", "timeCdList": "",
                                    "clsaCdList": "", "mode": "map", "pagetab": "", "insertKeyword": kw})
    cands = []
    for blk in re.split(r'<div class="table-body">', h)[1:]:
        acc = re.search(r"acceptanceCriteria\('([^']+)'", blk)
        nm = re.search(r'class="more-in-box"[^>]*>\s*<a[^>]*>(.*?)</a>', blk, re.S)
        if acc and nm:
            cands.append((text(nm.group(1)), acc.group(1)))
    for n, c in cands:
        if norm(n) == norm(name):
            return c, n
    return (cands[0][1], cands[0][0]) if len(cands) == 1 else (None, None)


def criteria(code):
    h = post("/user/gischa/NewGisChaSecGAcceptanceCriteria.do", {"cpCd": code})
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S):
        cells = [text(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)]
        if cells and re.match(r"^\d+(-\d+)?구역$", cells[0]):
            rows.append(cells)
    return rows


H = re.compile(r"최고높이\s*(\d+(?:\.\d+)?)\s*m\s*이하")


def clean(s):
    return re.sub(r"^[ㅇ○◦·\s]+", "", re.sub(r"\s*[ㅇ○◦]\s*", " ", " " + s)).strip()


def parse(rows):
    """[구역, 범례(빈칸), 평지붕, (경사지붕), 이동] → (구역, 평지붕, 경사지붕, 기준)"""
    out = []
    for r in rows:
        zone, cells = r[0], [c for c in r[1:-1] if c]
        flat = slope = ""
        note = ""
        if len(cells) >= 2 and H.search(cells[0]) and H.search(cells[1]):
            flat, slope = H.search(cells[0]).group(1) + " m 이하", H.search(cells[1]).group(1) + " m 이하"
            rest = H.sub("", cells[0]).replace("건축물", "")
            note = clean(rest).strip(" ()")
        elif len(cells) == 1 and H.search(cells[0]) and len(H.sub("", cells[0]).strip(" ㅇ○()")) < 4:
            note = "최고높이 " + H.search(cells[0]).group(1) + " m 이하(지붕 형태 구분 없음)"
        else:
            note = clean(" ".join(cells))
        out.append((zone, flat, slope, note))
    return out


def main():
    g = gpd.read_file(next(RAW.rglob("*.shp")), encoding="cp949", ignore_geometry=True)
    names = sorted(g["국가유산명"].unique())
    shp_code = dict(zip(g["국가유산명"], g["유산코드"].astype(str)))
    raw, recs = {}, []
    for nm in names:
        code, matched = find_code(nm)
        if not code and SEOUL and shp_code.get(nm):  # 서울판: 이름 검색이 안 맞으면 도형 파일의 유산코드로
            code, matched = shp_code[nm], nm + "(도형 파일 유산코드)"
        if not code:
            print(f"  코드 못 찾음: {nm}")
            raw[nm] = {"code": None}
            continue
        rows = criteria(code)
        raw[nm] = {"code": code, "검색이름": matched, "rows": rows}
        for zone, flat, slope, note in parse(rows):
            recs.append({"국가유산명": nm, "구역": zone, "평지붕": flat, "경사지붕": slope, "기준": note,
                         "유산코드": code, "출처": "국가유산공간정보서비스 허용기준 조회", "조회일": time.strftime("%Y-%m-%d")})
        print(f"  {nm}: {code} · {len(rows)}구역")
        time.sleep(0.3)
    (RAW / "허용기준표_원문.json").write_text(json.dumps({"조회일": time.strftime("%Y-%m-%d"), "유산": raw},
                                                       ensure_ascii=False, indent=1), encoding="utf-8")
    df = pd.DataFrame(recs)
    df.to_csv(OUT / DST, index=False, encoding="utf-8-sig")
    print(f"유산 {df['국가유산명'].nunique()}/{len(names)} · 구역 {len(df)} · 높이 값 있는 구역 {(df['평지붕'] != '').sum()}")


if __name__ == "__main__":
    main()
