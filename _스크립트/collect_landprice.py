"""VWorld 개별공시지가 속성조회로 종로구 필지의 공시지가(원/㎡)를 받는다. (2026-12-09, 앱 '공시지가 지도'용)

주제 폴더에서 실행 (geopandas/pyogrio가 있는 파이썬):
  python _스크립트/collect_landprice.py run      # 법정동 단위로 받기 (끊기면 이어서)
  python _스크립트/collect_landprice.py make     # 필지 표 만들기 → 가공자료/종로구_필지공시지가_v1.csv

- API: https://api.vworld.kr/ned/data/getIndvdLandPriceAttr
  pnu에 법정동 10자리를 넣으면 그 동 필지가 한꺼번에 온다(1,000줄씩 쪽 나눔).
- 같은 필지가 갱신일(lastUpdtDt)만 다른 줄로 두 번 오는 일이 있어, make에서 필지마다 한 줄만 남긴다
  (기준월이 늦은 것 → 갱신일이 늦은 것).
- 올해(YEAR) 값이 없는 필지는 전년(YEAR-1) 값을 쓰고 '기준연도'에 그 해를 적는다.

인증키: ~/.config/vworld_key.txt, 등록 URL: ~/.config/vworld_domain.txt (키는 화면·파일에 남기지 않는다)
결과: 원자료/API_개별공시지가_종로구/<연도>/<법정동10자리>.csv, _완료.txt
"""
import csv, json, pathlib, sys, time, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구)

URL = "https://api.vworld.kr/ned/data/getIndvdLandPriceAttr"
OUT = sg.raw("API_개별공시지가")
YEAR = 2026
CONF = pathlib.Path.home() / ".config"
FATAL = ("INCORRECT_KEY", "INVALID_KEY", "LIMIT_EXCEEDED", "UNREGISTERED_DOMAIN")
COLS = ["pnu", "stdrYear", "stdrMt", "pblntfPclnd", "pblntfDe", "stdLandAt", "regstrSeCodeNm", "lastUpdtDt"]


def creds():
    return ((CONF / "vworld_key.txt").read_text(encoding="ascii").strip(),
            (CONF / "vworld_domain.txt").read_text(encoding="utf-8").strip())


def dongs():
    if not sg.JONGNO:
        return sg.dongs10()
    import pyogrio
    p = pyogrio.read_dataframe("가공자료/종로구_필지지표_v2.gpkg", columns=["pnu"], read_geometry=False)
    return sorted(set(p["pnu"].astype(str).str[:10]))


def fetch(dong, year, k, d, tries=6):
    rows, page = [], 1
    while True:
        q = urllib.parse.urlencode({"key": k, "domain": d, "pnu": dong, "stdrYear": year, "format": "json",
                                    "numOfRows": 1000, "pageNo": page})
        for i in range(tries):
            try:
                with urllib.request.urlopen(f"{URL}?{q}", timeout=60) as r:
                    if "serviceNotice" in r.geturl():
                        raise SystemExit("브이월드 점검 중 — 나중에 다시 돌리면 이어서 받는다")
                    body = json.loads(r.read().decode("utf-8", "replace"))["indvdLandPrices"]
                if body.get("resultCode") in FATAL:
                    raise SystemExit(f"중단(인증 문제): {body.get('resultCode')}")
                break
            except SystemExit:
                raise
            except Exception as e:
                if i == tries - 1:
                    raise RuntimeError(f"{dong} {year} 요청 실패: {type(e).__name__}") from None
                time.sleep(min(3 * 2 ** i, 60))
        f = body.get("field") or []
        f = f if isinstance(f, list) else [f]
        rows += f
        if len(rows) >= int(body.get("totalCount") or 0) or not f:
            return rows
        page += 1


def run():
    k, d = creds()
    done_p = OUT / "_완료.txt"
    OUT.mkdir(parents=True, exist_ok=True)
    done = set(done_p.read_text(encoding="utf-8").split()) if done_p.exists() else set()
    ds = dongs()
    for year in (YEAR, YEAR - 1):
        todo = [x for x in ds if f"{year}/{x}" not in done]
        print(f"{year}년: 법정동 {len(todo)}/{len(ds)}곳 받기", flush=True)
        for i, dong in enumerate(todo, 1):
            rows = fetch(dong, year, k, d)
            path = OUT / str(year) / f"{dong}.csv"
            path.parent.mkdir(exist_ok=True)
            with open(path, "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.DictWriter(fh, COLS, extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
            with open(done_p, "a", encoding="utf-8") as fh:
                fh.write(f"{year}/{dong}\n")
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)} {dong} {len(rows):,}줄", flush=True)
    print("완료")


def make():
    import pandas as pd
    import pyogrio
    p = pyogrio.read_dataframe(sg.gd("필지지표_v2.gpkg"), columns=["pnu"], read_geometry=False)
    p["pnu"] = p["pnu"].astype(str)

    def year_table(year):
        fs = sorted((OUT / str(year)).glob("*.csv"))
        df = pd.concat([pd.read_csv(f, dtype=str, encoding="utf-8-sig") for f in fs], ignore_index=True)
        df = df[df["pblntfPclnd"].fillna("").str.match(r"^\d+$")]
        df["stdrMt"] = df["stdrMt"].astype(int)
        df = df.sort_values(["pnu", "stdrMt", "lastUpdtDt"]).drop_duplicates("pnu", keep="last")
        return df.set_index("pnu")

    cur, prev = year_table(YEAR), year_table(YEAR - 1)
    out = p[["pnu"]].copy()
    for col, src in (("공시지가", "pblntfPclnd"), ("기준연도", "stdrYear"), ("기준월", "stdrMt"),
                     ("공시일", "pblntfDe"), ("표준지", "stdLandAt")):
        out[col] = out["pnu"].map(cur[src])
        miss = out[col].isna()
        out.loc[miss, col] = out.loc[miss, "pnu"].map(prev[src])
    out["전년공시지가"] = out["pnu"].map(prev["pblntfPclnd"])
    dst = sg.gd("필지공시지가_v1.csv")
    out.to_csv(dst, index=False, encoding="utf-8-sig")
    n = len(out)
    has = out["공시지가"].notna()
    print(f"필지 {n:,} · {YEAR}년 값 {(out['기준연도'] == str(YEAR)).sum():,} · 전년 값으로 채움 "
          f"{(has & (out['기준연도'] != str(YEAR))).sum():,} · 값 없음 {(~has).sum():,} → {dst}")
    v = pd.to_numeric(out["공시지가"])
    print("원/㎡ 분위:", {q: int(v.quantile(q)) for q in (0, .1, .25, .5, .75, .9, 1)})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    {"run": run, "make": make}[cmd]()
