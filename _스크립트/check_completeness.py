"""전수조사 검증: 받은 자료가 정말 '빠짐없이' 다 받은 것인지 개수로 맞춰 본다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/check_completeness.py          # 파일만으로 확인
  python _스크립트/check_completeness.py --api    # 건축HUB 총건수를 API에 다시 물어 대조(키: ~/.config/datagokr_key.txt)
확인하는 것
  1 필지: 연속지적도 서울 필지(PNU 19자리) = 토지이용계획 API로 조회한 필지인지, 법정동마다 집합으로 대조
  2 코드 없는 필지: 조회는 했지만 지역 · 지구가 하나도 없는 필지 수(응답 오류 의심 신호)
  3 규제 종류: 종로구 토지이용계획에 나온 코드가 모두 규제 목록(자료구조_시각화_v03.html)에 들어갔는지
  4 건축HUB: 법정동마다 받은 건수와 rnum(1..N 연속), --api면 지금 API 총건수와 비교
  5 파일 자료: 수집목록 · VWorld 수집목록의 결과
결과: 가공자료/전수조사_검증.json
"""
import sys, csv, gzip, json, pathlib
from collections import defaultdict
import pyogrio

sys.path.insert(0, str(pathlib.Path(__file__).parent))

RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
HTML = pathlib.Path("자료구조_시각화_v03.html")


def parcels_seoul():
    shp = next(RAW.glob("VWorld_연속지적도_서울/**/*.shp"))
    df = pyogrio.read_dataframe(shp, encoding="cp949", read_geometry=False, columns=["A1"])
    a1 = df["A1"][df["A1"].str.len() == 19]
    g = defaultdict(set)
    for p in a1:
        g[p[:10]].add(p)
    return g, len(df)


def luris_seoul():
    got, empty, codes_jongno = defaultdict(set), defaultdict(set), set()
    for f in sorted((RAW / "API_토지이용계획_서울").glob("*/*.csv.gz")):
        for r in csv.DictReader(gzip.open(f, "rt", encoding="utf-8")):
            got[f.name[:10]].add(r["pnu"])
            if not r["code"]:
                empty[f.name[:10]].add(r["pnu"])
            elif f.name.startswith("11110"):
                codes_jongno.add(r["code"])
    return got, empty, codes_jongno


def html_codes():
    line = next(l for l in HTML.read_text(encoding="utf-8").splitlines() if l.startswith("const DATA = "))
    d = json.loads(line[len("const DATA = "):].rstrip().rstrip(";"))
    return {it["code"] for c in d["views"]["c"]["jongno"]["cats"] for it in c["items"] if it.get("code")}


def archhub(check_api):
    res = {}
    for name, folder, op in [("건축인허가 기본개요", "API_건축인허가_기본개요_종로구", "pms"),
                             ("건축물대장 표제부", "API_건축물대장_표제부_종로구", "title")]:
        rows = {}
        for f in sorted((RAW / folder).glob("*.jsonl")):
            recs = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
            rn = sorted(int(r.get("rnum", 0)) for r in recs)
            rows[f.stem] = {"받은 건수": len(recs), "rnum 1..N 연속": rn == list(range(1, len(recs) + 1))}
        if check_api:
            import collect_archhub as ca
            k = ca.key()
            api_op = ca.OPS[op][0]
            for code in rows:
                total, _ = ca.items_of(ca.call(api_op, code, 1, k))
                rows[code]["API 총건수(지금)"] = total
        res[name] = rows
    return res


def main():
    check_api = "--api" in sys.argv
    out = {}
    cad, n_all = parcels_seoul()
    got, empty, codes_j = luris_seoul()
    dongs = sorted(set(cad) | set(got))
    miss = {d: len(cad.get(d, set()) - got.get(d, set())) for d in dongs}
    extra = {d: len(got.get(d, set()) - cad.get(d, set())) for d in dongs}
    jd = [d for d in dongs if d.startswith("11110")]
    out["필지"] = {
        "연속지적도 서울 필지(행)": n_all, "PNU 19자리": sum(len(v) for v in cad.values()),
        "토지이용계획 조회 필지": sum(len(v) for v in got.values()),
        "법정동": len(dongs), "빠진 필지": sum(miss.values()), "지적도에 없는 필지": sum(extra.values()),
        "빠진 법정동": [d for d in dongs if miss[d]][:20],
        "종로구 지적도 필지": sum(len(cad[d]) for d in jd), "종로구 조회 필지": sum(len(got[d]) for d in jd),
        "종로구 법정동": len(jd),
        "코드 없는 필지(서울)": sum(len(v) for v in empty.values()),
        "코드 없는 필지(종로구)": sum(len(empty[d]) for d in jd),
    }
    hc = html_codes()
    out["규제 종류"] = {"종로구 토지이용계획 코드": len(codes_j), "목록에 들어간 코드": len(codes_j & hc),
                     "목록에 없는 코드": sorted(codes_j - hc)}
    ah = archhub(check_api)
    out["건축HUB"] = {}
    for name, rows in ah.items():
        s = {"법정동": len(rows), "받은 건수": sum(r["받은 건수"] for r in rows.values()),
             "rnum 끊긴 동": [c for c, r in rows.items() if not r["rnum 1..N 연속"]]}
        if check_api:
            s["API 총건수(지금)"] = sum(r["API 총건수(지금)"] for r in rows.values())
            s["건수 다른 동"] = {c: [r["받은 건수"], r["API 총건수(지금)"]] for c, r in rows.items()
                             if r["받은 건수"] != r["API 총건수(지금)"]}
        out["건축HUB"][name] = s
    for nm, p in [("열린데이터광장", RAW / "수집목록.csv"), ("VWorld", RAW / "VWorld_수집목록.csv")]:
        rs = list(csv.DictReader(open(p, encoding="utf-8-sig")))
        res = [r.get("결과") for r in rs]
        out.setdefault("파일 자료", {})[nm] = {"목록": len(rs), "결과 ok": sum(x == "ok" for x in res) if any(res) else None}
    (OUT / "전수조사_검증.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
