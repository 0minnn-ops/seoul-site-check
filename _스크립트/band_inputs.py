"""이웃 구 경계 띠 합치기(2026-12-11): 구 G의 가공자료에 이웃 구의 경계 근처(B m 안) 필지 자료를 붙인 '띠 입력'을 만든다.

사용자 요청: 구 경계에 걸친 필지를 한꺼번에 골라 보고서를 만들 수 있게(방식 ② 경계 띠).
build_app_live_v06.py가 BAND=1일 때 불러 쓴다: sg.gd(이름)이 가공자료/구별/_띠/<구코드>/ 안의 합친 파일을 가리키게 됨.

  - 필지 순서: G 필지 전부(0 … ng-1) → 이웃 구마다 띠 필지(경계에서 B m 안 · 대표점 기준)
  - 필지 단위 표(세부 · 지반고 · 밀도 · 지구단위 상세 · 공시지가 · 건물 추정가)는 같은 순서로 이어 붙임(없는 칸은 0 · 빈 칸)
  - 도형 자료(세부 항목 · 사업 구역 · 획지 · 지구단위 시설 · 건물 윤곽)는 띠 범위에 걸린 것만 붙임 · 밀도 표의 획지 번호는 새 번호로 고침
  - 지구단위 상세의 공동개발 묶음 번호는 구 코드를 앞에 붙여 구끼리 겹치지 않게 함
  - 띠 범위(띠 필지를 합친 도형)는 띠_범위.gpkg로 따로 씀 → 빌드가 도형을 자르는 범위를 넓힘
"""
import json, pathlib, shutil
import numpy as np, pandas as pd, geopandas as gpd
import seoul_gu as sg

B = 500  # 띠 너비 m


def gdp(code, name):
    """아무 구의 가공자료 경로(sg.gd와 같은 규칙)"""
    nm = sg.NAMES[code]
    return sg.GD / f"종로구_{name}" if code == "11110" else sg.GD / "구별" / nm / f"{nm}_{name}"


def rawp(code, kind):
    return sg.RAW / f"{kind}_종로구" if code == "11110" else sg.RAW / f"{kind}_서울" / code


def bnd(code):
    return gpd.read_file(gdp(code, "경계_지적도기준.gpkg")).to_crs(5186).geometry.union_all()


def neighbors(G, b=B):
    g = bnd(G)
    return [c for c in sg.NAMES if c != G and gdp(c, "필지지표_v2.gpkg").exists() and bnd(c).distance(g) < b]


def csv(path, **kw):
    return pd.read_csv(path, encoding="utf-8-sig", **kw)


def prepare(G, b=B):
    out = sg.GD / "구별" / "_띠" / G
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    dst = lambda name: out / f"{sg.NAMES[G]}_{name}"
    gG = bnd(G)
    nb = neighbors(G, b)
    print(f"띠: {sg.NAMES[G]} · 이웃 {len(nb)}구({', '.join(sg.NAMES[c] for c in nb)}) · 너비 {b} m")

    # 필지(지표 gpkg) · 띠 필지 고르기
    P = [gpd.read_file(gdp(G, "필지지표_v2.gpkg"))]
    sel = {G: None}
    for c in nb:
        pc = gpd.read_file(gdp(c, "필지지표_v2.gpkg")).to_crs(P[0].crs)
        d = pc.geometry.representative_point().distance(gG).to_numpy()
        m = (d <= b) & (d > 0)
        sel[c] = np.nonzero(m)[0]
        P.append(pc.iloc[sel[c]])
        print(f"  {sg.NAMES[c]} 띠 필지 {m.sum():,}")
    p = gpd.GeoDataFrame(pd.concat(P, ignore_index=True), crs=P[0].crs)
    p.to_file(dst("필지지표_v2.gpkg"), driver="GPKG")
    band = gpd.GeoSeries(pd.concat([x.geometry for x in P[1:]]) if nb else [], crs=P[0].crs).to_crs(5186)
    region = band.buffer(1).union_all() if len(band) else None
    gpd.GeoDataFrame(geometry=[region] if region is not None else [], crs=5186).to_file(dst("띠_범위.gpkg"), driver="GPKG")
    pnus = set(p["pnu"].astype(str))
    reg = region.buffer(30) if region is not None else None

    def rows(name, fix=None, **kw):
        """필지 순서 표: G 전부 + 이웃 띠 행(같은 순서) · 칸 합집합"""
        parts = []
        for c in [G] + nb:
            t = csv(gdp(c, name), **kw)
            if sel[c] is not None:
                t = t.iloc[sel[c]].reset_index(drop=True)
            if fix:
                t = fix(c, t)
            parts.append(t)
        t = pd.concat(parts, ignore_index=True)
        assert (t["pnu"].astype(str).to_numpy() == p["pnu"].astype(str).to_numpy()).all(), f"{name} 필지 순서가 다름"
        return t

    # 필지 세부: r_ 없는 칸 0 · d_ 없는 칸 빈 칸
    sub = rows("필지세부_v2.csv", dtype={"pnu": str}, keep_default_na=False)
    for col in sub.columns:
        if col.startswith("r_"):
            sub[col] = pd.to_numeric(sub[col], errors="coerce").fillna(0)
        elif col.startswith("d_"):
            sub[col] = sub[col].fillna("")
    sub.to_csv(dst("필지세부_v2.csv"), index=False, encoding="utf-8-sig")
    rows("필지지반고_v1.csv", dtype={"pnu": str}).to_csv(dst("필지지반고_v1.csv"), index=False, encoding="utf-8-sig")

    # 획지: 띠에 걸린 이웃 획지만 · 옛 번호 → 새 번호
    L, lmap = [], {}
    for c in [G] + nb:
        lt = gpd.read_file(gdp(c, "지구단위획지_v1.gpkg")).to_crs(5186)
        keep = np.arange(len(lt)) if c == G else np.nonzero(lt.intersects(reg).to_numpy())[0] if reg is not None else []
        base = sum(len(x) for x in L)
        lmap[c] = {int(o): base + n for n, o in enumerate(keep)}
        L.append(lt.iloc[keep])
    lots = gpd.GeoDataFrame(pd.concat(L, ignore_index=True), crs=5186)
    lots.to_file(dst("지구단위획지_v1.gpkg"), driver="GPKG")

    def fix_dens(c, t):
        t = t.copy()
        t["획지"] = [lmap[c].get(int(v), -1) if int(v) >= 0 else -1 for v in t["획지"].astype(int)]
        return t
    rows("필지밀도_v2.csv", fix=fix_dens, dtype={"pnu": str, "대표지번": str}, keep_default_na=False).to_csv(dst("필지밀도_v2.csv"), index=False, encoding="utf-8-sig")

    def fix_dp(c, t):
        if c == G:
            return t
        t = t.copy()
        for col in [x for x in t.columns if x.endswith("_묶음")]:
            t[col] = t[col].map(lambda v: f"{c}:{v}" if pd.notna(v) else v)
        return t
    rows("필지_지구단위상세_v1.csv", fix=fix_dp, dtype={"pnu": str}).to_csv(dst("필지_지구단위상세_v1.csv"), index=False, encoding="utf-8-sig")

    # pnu로 찾는 표: 합친 필지만
    for name in ("필지공시지가_v1.csv", "필지건물추정가_v1.csv"):
        t = pd.concat([csv(gdp(c, name), dtype=str) for c in [G] + nb], ignore_index=True)
        t[t["pnu"].isin(pnus)].drop_duplicates("pnu").to_csv(dst(name), index=False, encoding="utf-8-sig")

    # 세부 항목 도형: 같은 key는 G 도형 + 이웃 도형(띠 범위 안)
    gi = {}
    for c in [G] + nb:
        t = gpd.read_file(gdp(c, "세부항목_v2.gpkg")).to_crs(5186)
        for k, g in zip(t["key"], t.geometry):
            if g is None or g.is_empty:
                continue
            if c != G:
                g = g.intersection(reg)
                if g.is_empty:
                    continue
            gi[k] = g if k not in gi else gi[k].union(g)
    gpd.GeoDataFrame({"key": list(gi)}, geometry=list(gi.values()), crs=5186).to_file(dst("세부항목_v2.gpkg"), driver="GPKG")

    def geo_concat(name, dedupe=None):
        parts = []
        for c in [G] + nb:
            f = gdp(c, name)
            if not f.exists():
                continue
            t = gpd.read_file(f).to_crs(5186)
            if c != G:
                t = t[t.intersects(reg)] if reg is not None else t.iloc[0:0]
            parts.append(t)
        t = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=5186)
        if dedupe:
            t = t.drop_duplicates(dedupe).reset_index(drop=True)
        t.to_file(dst(name), driver="GPKG")
    geo_concat("지원사업_구역.gpkg", dedupe=["이름", "코드", "추진단계"])
    geo_concat("지구단위시설_v1.gpkg")
    geo_concat("건물윤곽_v1.gpkg")

    # 지구단위 용도 · 지침: 사전 합치기(G 우선)
    for name in ("지구단위용도_v1.json", "지구단위지침_v1.json"):
        m = {}
        for c in reversed([G] + nb):
            d = json.loads(gdp(c, name).read_text(encoding="utf-8"))
            for k, v in d.items():
                if isinstance(v, dict) and k in ("구역", "용도", "_획지"):
                    m.setdefault(k, {}).update(v)
                else:
                    m[k] = v
        dst(name).write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")

    # 그대로 쓰는 것
    shutil.copy(gdp(G, "경계_지적도기준.gpkg"), dst("경계_지적도기준.gpkg"))
    sp = gdp(G, "지원사업_내용_v2.json")
    if sp.exists():
        shutil.copy(sp, dst("지원사업_내용_v2.json"))
    print(f"  합친 필지 {len(p):,}(구 {len(P[0]):,} + 띠 {len(p) - len(P[0]):,}) · 획지 {len(lots):,} · 세부 항목 도형 {len(gi)} → {out}")
    return out, nb, len(P[0])
