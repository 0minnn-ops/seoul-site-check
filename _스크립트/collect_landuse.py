"""VWorld 토지이용계획 속성조회(getLandUseAttr)로 종로구 모든 필지에 걸린 지역·지구를 받는다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/collect_landuse.py test 20   # 필지 20개로 속도·응답 시험
  python _스크립트/collect_landuse.py run       # 전체 (법정동 단위로 저장, 끊기면 이어서)
  python _스크립트/collect_landuse.py summary   # 지역·지구 종류 집계

인증키: ~/.config/vworld_key.txt, 키에 등록한 서비스 URL: ~/.config/vworld_domain.txt
(VWorld는 요청에 등록 URL을 domain으로 함께 보내야 받아 준다). 키는 화면·파일에 남기지 않는다.
필지 목록: 원자료/VWorld_연속지적도_서울 의 A1(PNU), A7(시군구코드=11110).
결과: 원자료/API_토지이용계획_종로구/<법정동코드>.jsonl (한 줄 = 필지 하나: pnu, items)
"""
import json, sys, time, pathlib, threading, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

GU_CODE = "11110"
URL = "https://api.vworld.kr/ned/data/getLandUseAttr"
OUT = pathlib.Path("원자료/API_토지이용계획_종로구")
WORKERS = 4
CONF = pathlib.Path.home() / ".config"


def creds():
    k = (CONF / "vworld_key.txt").read_text(encoding="ascii").strip()
    d = (CONF / "vworld_domain.txt").read_text(encoding="utf-8").strip()
    return k, d


def pnus_by_dong():
    import pyogrio
    shp = next(pathlib.Path("원자료").glob("VWorld_연속지적도_서울/**/*.shp"))
    df = pyogrio.read_dataframe(shp, encoding="cp949", read_geometry=False,
                                columns=["A1", "A7"], where=f"A7 = '{GU_CODE}'")
    df["dong"] = df["A1"].str[5:10]
    return {d: sorted(g["A1"]) for d, g in df.groupby("dong")}


class Fatal(Exception):
    pass


def fetch(pnu, k, d, tries=4):
    items, page = [], 1
    while True:
        q = urllib.parse.urlencode({"key": k, "domain": d, "pnu": pnu, "format": "json",
                                    "numOfRows": 100, "pageNo": page})
        for i in range(tries):
            try:
                with urllib.request.urlopen(f"{URL}?{q}", timeout=30) as r:
                    j = json.loads(r.read().decode("utf-8", "replace"))
                break
            except Exception as e:
                if i == tries - 1:
                    raise RuntimeError(f"{pnu} 요청 실패: {type(e).__name__}") from None
                time.sleep(2 * (i + 1))
        lu = j.get("landUses", {})
        code = lu.get("resultCode")
        if code in ("INCORRECT_KEY", "INVALID_KEY", "LIMIT_EXCEEDED", "UNREGISTERED_DOMAIN"):
            raise Fatal(f"{code}: {lu.get('resultMsg')}")
        f = lu.get("field") or []
        items += f if isinstance(f, list) else [f]
        total = int(lu.get("totalCount") or len(items))
        if len(items) >= total or not f:
            return items
        page += 1


def run(limit=None):
    OUT.mkdir(parents=True, exist_ok=True)
    k, d = creds()
    done_path = OUT / "_완료.txt"
    done = set(done_path.read_text(encoding="utf-8").split()) if done_path.exists() else set()
    groups = pnus_by_dong()
    lock = threading.Lock()
    n_all = sum(len(v) for v in groups.values())
    n_done = sum(len(v) for kk, v in groups.items() if kk in done)
    t0 = time.time()
    for dong, pnus in groups.items():
        if dong in done:
            continue
        if limit:
            pnus = pnus[:limit]
        with ThreadPoolExecutor(WORKERS) as ex:
            results = list(ex.map(lambda p: (p, fetch(p, k, d)), pnus))
        if limit:
            el = time.time() - t0
            print(f"시험 {len(pnus)}필지 {el:.1f}초 ({len(pnus)/el:.1f}필지/초), 항목 {sum(len(r) for _, r in results)}개")
            return
        with open(OUT / f"{dong}.jsonl", "w", encoding="utf-8") as fh:
            for p, items in results:
                fh.write(json.dumps({"pnu": p, "items": items}, ensure_ascii=False) + "\n")
        with lock, open(done_path, "a", encoding="utf-8") as fh:
            fh.write(dong + "\n")
        n_done += len(pnus)
        el = time.time() - t0
        print(f"{dong}: {len(pnus)}필지 | 누적 {n_done:,}/{n_all:,} | {el/60:.1f}분", flush=True)
    print("-> 완료", OUT)


def summary():
    import pandas as pd
    rows = []
    for f in sorted(OUT.glob("*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if not r["items"]:
                rows.append({"pnu": r["pnu"], "코드": None, "이름": None, "저촉": None})
            for it in r["items"]:
                rows.append({"pnu": r["pnu"], "코드": it.get("prposAreaDstrcCode"),
                             "이름": it.get("prposAreaDstrcCodeNm"), "저촉": it.get("cnflcAtNm")})
    df = pd.DataFrame(rows)
    n = df["pnu"].nunique()
    g = (df.dropna(subset=["코드"]).groupby(["코드", "이름", "저촉"])["pnu"].nunique()
         .unstack("저촉", fill_value=0))
    g["필지수"] = df.dropna(subset=["코드"]).groupby(["코드", "이름"])["pnu"].nunique()
    g["필지비율%"] = (g["필지수"] / n * 100).round(2)
    g = g.sort_values("필지수", ascending=False).reset_index()
    out = pathlib.Path("가공자료/종로구_토지이용계획_지역지구집계.csv")
    g.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"필지 {n:,}개, 지역·지구 이름 {len(g)}종 -> {out}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    if cmd == "test":
        run(limit=int(sys.argv[2]) if len(sys.argv) > 2 else 20)
    elif cmd == "run":
        run()
    elif cmd == "summary":
        summary()
