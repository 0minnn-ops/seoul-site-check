"""밀도 v2: 현재 용적률 · 건폐율을 '건물 대지' 단위로 다시 계산한다. (2026-12-09)

v1(compute_density.py)은 건축물대장 표제부를 대표 지번 한 필지에만 붙였다. 건물이 여러 필지에 걸치면
나머지 필지(부속지번)는 '대장 없음'이 되고, 대장에 용적률이 없어 연면적 ÷ 필지면적으로 계산한 대표 지번은
대지 일부 면적으로 나눠 현재 용적률이 부풀었다.

v2
  - 대지 = 대표 지번 + 부속지번(건축물대장 부속지번 getBrAtchJibunInfo). 한 필지가 여러 대지에 걸리면 하나로 합친다.
  - 대지의 현재 값: 대장 건폐율 · 용적률(0보다 큰 것 중 최댓값)이 있으면 그 값('대장'),
    없으면 Σ건축면적 · Σ용적률산정연면적(없으면 연면적) ÷ 대지 필지 면적 합('계산' · '계산(연면적)')
  - 대지의 모든 필지에 같은 현재 값을 붙인다. 상한(법정)은 필지마다 v1 값 그대로.
  - 새 칸: 대표지번(자기 표제부가 없는 필지에만, 대지에서 연면적이 가장 큰 건물의 지번) · 대지필지수
  - 대장 지번이 지적도에 없는 것(분할 · 합병 뒤 옛 지번)은 면적에 넣지 않는다.

주제 폴더에서 실행:
  python _스크립트/collect_archhub.py atch    # 먼저(원자료/API_건축물대장_부속지번_종로구)
  python _스크립트/compute_density_v02.py
입력: 가공자료/종로구_필지밀도_v1.csv(상한 · 획지), 가공자료/종로구_필지지표_v2.gpkg(필지 면적),
      원자료/API_건축물대장_표제부_종로구, 원자료/API_건축물대장_부속지번_종로구
출력: 가공자료/종로구_필지밀도_v2.csv (v1과 같은 칸 + 대표지번 · 대지필지수)
"""
import glob, json, pathlib
import numpy as np
import pandas as pd
import geopandas as gpd
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
ROAD = ("도", "천", "구")


def pnu(bjdong, platgb, bun, ji):
    return sg.GU + str(bjdong) + ("2" if str(platgb) == "1" else "1") + str(int(bun)).zfill(4) + str(int(ji)).zfill(4)


def jsonl(folder):
    for f in glob.glob(str(pathlib.Path(folder) / "*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            for it in (r.get("items") or [r]):
                if isinstance(it, dict):
                    yield it


def main():
    p = gpd.read_file(sg.gd("필지지표_v2.gpkg"), columns=["pnu", "면적", "지목"], ignore_geometry=True)
    v1 = pd.read_csv(sg.gd("필지밀도_v1.csv"), encoding="utf-8-sig", dtype={"pnu": str}, keep_default_na=False)
    assert (v1["pnu"].to_numpy() == p["pnu"].to_numpy()).all(), "필지 순서가 지표 v2와 다름"
    area = dict(zip(p["pnu"], p["면적"].astype(float)))

    # 표제부: 대표 지번별 레코드
    title = []
    for it in jsonl(sg.raw("API_건축물대장_표제부")):
        try:
            title.append((pnu(it["bjdongCd"], it.get("platGbCd"), it["bun"], it["ji"]), it))
        except (KeyError, TypeError, ValueError):
            continue
    own = {k for k, _ in title}

    # 대지 묶기(union-find): 대표 지번 ↔ 부속지번
    par = {}
    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[rb] = ra
    for k in own:
        find(k)
    n_atch = n_other = 0
    for it in jsonl(sg.raw("API_건축물대장_부속지번")):
        try:
            if str(it.get("atchSigunguCd") or sg.GU) != sg.GU:
                n_other += 1
                continue
            a = pnu(it["bjdongCd"], it.get("platGbCd"), it["bun"], it["ji"])
            b = pnu(it["atchBjdongCd"], it.get("atchPlatGbCd"), it["atchBun"], it["atchJi"])
        except (KeyError, TypeError, ValueError):
            continue
        union(a, b)
        n_atch += 1
    print(f"표제부 {len(title):,}건 · 대표 지번 {len(own):,} · 부속지번 {n_atch:,}건(다른 구 {n_other})")

    # 대지별 합계
    S = {}
    for k, it in title:
        r = find(k)
        s = S.setdefault(r, {"bc": 0.0, "vl": 0.0, "arch": 0.0, "vla": 0.0, "tot": 0.0, "main": (k, -1.0)})
        g = lambda c: float(it.get(c) or 0)
        s["bc"], s["vl"] = max(s["bc"], g("bcRat")), max(s["vl"], g("vlRat"))
        s["arch"] += g("archArea"); s["vla"] += g("vlRatEstmTotArea"); s["tot"] += g("totArea")
        if g("totArea") > s["main"][1]:
            s["main"] = (k, g("totArea"))
    members = {}
    for x in par:
        if x in area:
            members.setdefault(find(x), []).append(x)

    nbc, nfar, nsrc, rep, cnt = [], [], [], [], []
    for k in p["pnu"]:
        r = find(k) if k in par else None
        s = S.get(r) if r else None
        if not s:
            nbc.append(np.nan); nfar.append(np.nan); nsrc.append("대장 없음"); rep.append(""); cnt.append(0); continue
        ms = members.get(r, [k])
        ar = max(sum(area[m] for m in ms), 1.0)
        if s["bc"] > 0 or s["vl"] > 0:
            nbc.append(s["bc"] or np.nan); nfar.append(s["vl"] or np.nan); nsrc.append("대장")
        else:
            nbc.append(s["arch"] / ar * 100 if s["arch"] > 0 else np.nan)
            v = s["vla"] or s["tot"]
            nfar.append(v / ar * 100 if v > 0 else np.nan); nsrc.append("계산" + ("(연면적)" if not s["vla"] else ""))
        rep.append("" if k in own else s["main"][0]); cnt.append(len(ms))

    o = v1.copy()
    o["현재_건폐율"], o["현재_용적률"], o["현재_근거"] = np.round(nbc, 1), np.round(nfar, 1), nsrc
    cap_bc, cap_far = pd.to_numeric(o["상한_건폐율"], errors="coerce"), pd.to_numeric(o["상한_용적률"], errors="coerce")
    o["여유_건폐율"], o["여유_용적률"] = np.round(cap_bc - o["현재_건폐율"], 1), np.round(cap_far - o["현재_용적률"], 1)
    o["대표지번"], o["대지필지수"] = rep, cnt
    o.to_csv(sg.gd("필지밀도_v2.csv"), index=False, encoding="utf-8-sig")

    land = ~p["지목"].isin(ROAD).to_numpy()
    a, b = v1[land], o[land]
    f = lambda d: (pd.to_numeric(d["여유_용적률"], errors="coerce") < 0).sum()
    print(f"땅 필지 {land.sum():,}: 대장 없음 v1 {(a['현재_근거'] == '대장 없음').sum():,} → v2 {(b['현재_근거'] == '대장 없음').sum():,}"
          f" · 부속지번으로 새로 붙은 필지 {(b['대표지번'] != '').sum():,} · 이미 넘음 v1 {f(a):,} → v2 {f(b):,}")
    print("현재 근거 v2:", b["현재_근거"].value_counts().to_dict())
    print(f"→ {sg.gd('필지밀도_v2.csv')}")


if __name__ == "__main__":
    main()
