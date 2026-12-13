"""지구단위계획 세부 결정(획지 밖 레이어): 건축선 · 통행 · 차량출입 · 공동개발 · 획지 분할 · 공개공지 + 배치 · 색채 · 형태 지침. (2026-12-06)

토지이음 데이터개방 '지구단위계획구역'(2026-11-11, SHP/서울 EPSG:5174 cp949)의 UQ163~169를 종로구 경계로 잘라
필지마다 '어떤 선 · 구역이 걸렸는지'를 붙인다. 획지(UQ162 · 밀도 · 용도)는 compute_density.py가 이미 처리.

레이어 뜻(매뉴얼 '토지이음개방용 KLIP 테이블 목록' · UPIS 설계서), dgm_lt = 지정 거리 · 폭(m, 0 = 값 없음)
  UQ163_LM 건축한계선 · AS 건축지정선 · WA 벽면한계선 · WS 벽면지정선
  UQ164_PC 보차혼용통로 · PW 공공보행통로 · PG 공동주차출입구 · RF 보행자우선도로 · RO 보행자전용도로 · RD 일반통행로 · PU 공동주차통로
  UQ166_LM 차량출입불허구간 · AL 차량출입허용구간 · PK 차량출입구
  UQ167_DS/DT 공동개발(지정) · RC/RT 공동개발(권장) · BA/BT 맞벽건축   (*T = 필지마다 찍은 기호, restrict_n이 테두리 선 번호와 같음)
  UQ168_DV 획지분할가능선 · EX 획지교환가능선
  UQ169 공개공지(위치지정)
지침: CSV KP_DSPL_PSTG(배치 AL*) · COLR(색채 CO*) · FORM(형태 SH*), 획지 build_info = 'AL;CO;SH' 코드. 인센티브 = KP_DSPL_INCT(고시 PDF 파일 이름만)

필지에 붙이는 규칙
  선: 필지 경계 1.5 m 띠 안에 1 m 이상 들어오면 걸림(길이 = 띠 안 길이)
  면(통로 · 공개공지 · 출입구): 필지와 겹친 면적 1 ㎡ 이상
  묶음(공동개발 · 맞벽): *T 도형은 묶음 필지마다 찍힌 약 0.8 ㎡ 기호 → 기호가 들어간 필지 = 그 묶음(선 DS · RC · BA = 묶음 테두리), 같은 묶음 필지 수를 셈

주제 폴더에서 실행:
  python _스크립트/compute_districtplan_detail.py
입력: 원자료/토지이음_지구단위계획구역_20261111, 가공자료/종로구_필지지표_v2.gpkg, 가공자료/종로구_경계_지적도기준.gpkg, 가공자료/종로구_필지밀도_v1.csv
출력: 가공자료/종로구_지구단위시설_v1.gpkg, 가공자료/종로구_필지_지구단위상세_v1.csv,
      가공자료/종로구_지구단위지침_v1.json(구역 번호 → 배치 · 색채 · 형태 코드별 원문 · 인센티브 고시 파일, '_획지' → 획지 restrict_n별 코드)
"""
import json, pathlib, warnings
import numpy as np
import pandas as pd
import geopandas as gpd
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

warnings.filterwarnings("ignore")
RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
DUP = RAW / "토지이음_지구단위계획구역_20261111"

# (파일, 이름, 묶음, 모양) — 모양: line / area / group / outline(그림용 묶음 테두리, 필지에는 안 붙임)
LAYERS = [
    ("UQ163_LM", "건축한계선", "건축선", "line"), ("UQ163_AS", "건축지정선", "건축선", "line"),
    ("UQ163_WA", "벽면한계선", "건축선", "line"), ("UQ163_WS", "벽면지정선", "건축선", "line"),
    ("UQ164_PC", "보차혼용통로", "보행 · 통로", "line"), ("UQ164_PW", "공공보행통로", "보행 · 통로", "area"),
    ("UQ164_RF", "보행자우선도로", "보행 · 통로", "area"), ("UQ164_RO", "보행자전용도로", "보행 · 통로", "area"),
    ("UQ164_RD", "일반통행로", "보행 · 통로", "line"), ("UQ164_PU", "공동주차통로", "보행 · 통로", "area"),
    ("UQ164_PG", "공동주차출입구", "차량출입", "area"),
    ("UQ166_LM", "차량출입불허구간", "차량출입", "line"), ("UQ166_AL", "차량출입허용구간", "차량출입", "area"),
    ("UQ166_PK", "차량출입구", "차량출입", "area"),
    ("UQ167_DT", "공동개발(지정)", "공동개발 · 맞벽", "group"), ("UQ167_RT", "공동개발(권장)", "공동개발 · 맞벽", "group"),
    ("UQ167_BT", "맞벽건축", "공동개발 · 맞벽", "group"),
    ("UQ167_DS", "공동개발(지정) 테두리", "공동개발 · 맞벽", "outline"), ("UQ167_RC", "공동개발(권장) 테두리", "공동개발 · 맞벽", "outline"),
    ("UQ167_BA", "맞벽건축 테두리", "공동개발 · 맞벽", "outline"),
    ("UQ168_DV", "획지분할가능선", "획지 분할 · 교환", "line"), ("UQ168_EX", "획지교환가능선", "획지 분할 · 교환", "line"),
    ("UQ169", "공개공지(위치지정)", "공개공지", "area"),
]
BAND, MIN_LEN, MIN_AREA = 1.5, 1.0, 1.0


def zones(bnd):
    """종로구 지구단위계획구역(번호 없는 구역 포함) 이름"""
    z = gpd.read_file(DUP / "SHP/서울/KLIP_C_UQ161.shp", encoding="cp949").set_crs(5174, allow_override=True).to_crs(5186)
    z = z[z.intersects(bnd) & (z.intersection(bnd).area > 0.5 * z.area)].copy()
    z["이름"] = [next((str(x).strip() for x in (r["remark"], r["alias"]) if isinstance(x, str) and x.strip()), str(r["present_sn"]))
                for _, r in z.iterrows()]
    import sys; sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import compute_indicators as ci, jongno_inventory as ji
    oa = ji.read_layer(ci.shp("OA-21161")); oan = dict(zip(oa["PRESENT_SN"], oa["DGM_NM"].astype(str).str.strip(" ?")))
    z["이름"] = [oan.get(sn, n) if n == str(sn) else n for sn, n in zip(z["present_sn"], z["이름"])]
    return z[["present_sn", "이름", "geometry"]].reset_index(drop=True)


def elements(bnd, z):
    rows = []
    for code, name, grp, kind in LAYERS:
        f = DUP / f"SHP/서울/KLIP_C_{code}.shp"
        g = gpd.read_file(f, encoding="cp949").set_crs(5174, allow_override=True).to_crs(5186)
        g = g[g.intersects(bnd)].copy()
        if not len(g):
            continue
        g["geometry"] = g.geometry.make_valid().intersection(bnd)
        g = g[~g.geometry.is_empty]
        g["코드"], g["종류"], g["묶음"], g["모양"] = code, name, grp, kind
        g["거리_m"] = pd.to_numeric(g.get("dgm_lt", pd.Series(np.nan, index=g.index)), errors="coerce").replace(0, np.nan)
        # 구역 이름: 대표점이 들어가는 구역(겹치면 첫째)
        pt = gpd.GeoDataFrame(geometry=g.geometry.representative_point(), crs=5186)
        j = gpd.sjoin(pt, z, how="left", predicate="within")
        j = j[~j.index.duplicated()]
        g["구역"] = j["이름"].reindex(g.index).fillna("")
        rows.append(g[["코드", "종류", "묶음", "모양", "거리_m", "restrict_n", "present_sn", "구역", "geometry"]])
    e = pd.concat(rows, ignore_index=True)
    return gpd.GeoDataFrame(e, geometry="geometry", crs=5186)


def per_parcel(p, e):
    n = len(p)
    P = gpd.GeoDataFrame({"i": np.arange(n), "a": np.maximum(p.area.to_numpy(), 1e-6)}, geometry=p.geometry.values, crs=5186)
    ring = gpd.GeoDataFrame({"i": np.arange(n)}, geometry=p.geometry.boundary.buffer(BAND).values, crs=5186)
    out = {}
    for name, sub in e.groupby("종류", sort=False):
        kind = sub["모양"].iloc[0]
        if kind == "outline":
            continue
        sub = sub.reset_index(drop=True)
        if kind == "line":
            j = gpd.sjoin(ring, sub[["거리_m", "geometry"]], predicate="intersects")
            if not len(j):
                continue
            L = np.array([ring.geometry.iloc[i].intersection(sub.geometry.iloc[k]).length for i, k in zip(j["i"], j["index_right"])])
            j = j.assign(L=L)
            j = j[j["L"] >= MIN_LEN]
            agg = j.groupby("i").agg(L=("L", "sum"), m=("거리_m", "max"))
            out[f"{name}_길이"] = agg["L"].round(1)
            if sub["거리_m"].notna().any():
                out[f"{name}_m"] = agg["m"]
        elif kind == "area":
            j = gpd.sjoin(P, sub[["거리_m", "geometry"]], predicate="intersects")
            if not len(j):
                continue
            A = np.array([P.geometry.iloc[i].intersection(sub.geometry.iloc[k]).area for i, k in zip(j["i"], j["index_right"])])
            j = j.assign(A=A)
            j = j[j["A"] >= MIN_AREA]
            agg = j.groupby("i").agg(A=("A", "sum"), m=("거리_m", "max"))
            out[f"{name}_면적"] = agg["A"].round(1)
            if sub["거리_m"].notna().any():
                out[f"{name}_m"] = agg["m"]
        else:  # group: *T 도형은 묶음 필지마다 찍힌 약 0.8 ㎡ 기호 → 기호 중심이 들어간 필지 = 그 묶음
            pt = gpd.GeoDataFrame({"restrict_n": sub["restrict_n"]}, geometry=sub.geometry.centroid, crs=5186)
            j = gpd.sjoin(P, pt, predicate="contains")
            if not len(j):
                continue
            j = j.drop_duplicates("i")
            cnt = j.groupby("restrict_n")["i"].nunique()
            out[f"{name}_묶음"] = j.set_index("i")["restrict_n"]
            out[f"{name}_필지수"] = j.set_index("i")["restrict_n"].map(cnt)
    df = pd.DataFrame(out).reindex(range(n))
    df.insert(0, "pnu", p["pnu"].to_numpy())
    return df


def guides(z_sn):
    g = {}
    for t, c, k in [("PSTG", "pstg", "배치"), ("COLR", "colr", "색채"), ("FORM", "form", "형태")]:
        df = pd.read_csv(DUP / f"CSV/풀림/KP_DSPL_{t}.csv", encoding="cp949", dtype=str, on_bad_lines="skip").fillna("")
        df = df[df["psts_dgm_no"].isin(z_sn)]
        for ps, code, tx in zip(df["psts_dgm_no"], df[f"{c}_ty_stcd"].str.strip(), df["chng_cn"]):
            g.setdefault(ps, {}).setdefault(k, {})[code] = tx.strip().strip("'").strip()
    inc = pd.read_csv(DUP / "CSV/풀림/KP_DSPL_INCT.csv", encoding="cp949", dtype=str, on_bad_lines="skip").fillna("")
    inc = inc[inc["psts_dgm_no"].isin(z_sn)]
    for ps, code, fn in zip(inc["psts_dgm_no"], inc["inct_ty_stcd"], inc["real_file_nm"]):
        g.setdefault(ps, {}).setdefault("인센티브", {})[code] = fn
    return g


def main():
    p = gpd.read_file(sg.gd("필지지표_v2.gpkg"))[["pnu", "geometry"]].to_crs(5186)
    bnd = gpd.read_file(sg.gd("경계_지적도기준.gpkg")).to_crs(5186).geometry.union_all()
    z = zones(bnd)
    print(f"종로구 지구단위계획구역 {len(z)}개(번호 있음 {z['present_sn'].notna().sum()})")
    e = elements(bnd, z)
    print("요소 수:", e["종류"].value_counts().to_dict())
    print("구역 번호 없는 요소:", int(e["present_sn"].isna().sum()))
    e.to_file(sg.gd("지구단위시설_v1.gpkg"), driver="GPKG")

    df = per_parcel(p, e)
    df.to_csv(sg.gd("필지_지구단위상세_v1.csv"), index=False, encoding="utf-8-sig")
    hit = df.drop(columns="pnu").notna()
    print("걸린 필지 수:", {c.rsplit("_", 1)[0]: int(hit[c].sum()) for c in df.columns if c.endswith(("_길이", "_면적", "_묶음"))})
    print("하나라도 걸린 필지:", int(hit.any(axis=1).sum()))

    gd = guides(set(z["present_sn"].dropna()))
    zn = dict(zip(z["present_sn"], z["이름"]))
    gd = {sn: {"구역": zn.get(sn, sn), **v} for sn, v in gd.items()}
    # 획지(UQ162 restrict_n)마다 붙는 지침 코드: build_info 'AL;CO;SH', incentive '1;' 없음 · '2;IN001' 있음
    h = gpd.read_file(DUP / "SHP/서울/KLIP_C_UQ162.shp", encoding="cp949", ignore_geometry=True)
    h = h[h["present_sn"].isin(zn)]
    lot = {}
    for rn, bi, inc in zip(h["restrict_n"], h["build_info"].fillna(""), h["incentive"].fillna("")):
        al, co, sh = (bi.split(";") + ["", "", ""])[:3]
        v = {k: c.strip() for k, c in (("배치", al), ("색채", co), ("형태", sh)) if c.strip()}
        ic = inc.split(";")[1].strip() if inc.startswith("2;") and ";" in inc else ""
        if ic:
            v["인센티브"] = ic
        if v:
            lot[rn] = v
    gd["_획지"] = lot
    (sg.gd("지구단위지침_v1.json")).write_text(json.dumps(gd, ensure_ascii=False, indent=1), encoding="utf-8")
    print("지침 있는 구역:", len(gd) - 1, {k: sum(1 for z, v in gd.items() if z != "_획지" and k in v) for k in ("배치", "색채", "형태", "인센티브")}, "· 지침 코드 붙은 획지", len(lot))


if __name__ == "__main__":
    main()
