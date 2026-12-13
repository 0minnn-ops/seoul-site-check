"""중간점검-2: 종로구 필지마다 겹침 비율 rᵢ, 제약 지수 C, 기회 지수 O, 2×2 진단 유형을 산출한다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/compute_indicators.py

지표 (제안서와 같음)
  rᵢ = A(P ∩ Lᵢ) / A(P)                     겹침 비율 (overlay, EPSG:5186 면적)
  C(P) = max{ sᵢ | i ∈ R, rᵢ ≥ θ }           제약 지수 (R = 제약 레이어)
  O(P) = max{ sⱼ | j ∈ S, rⱼ ≥ θ }           기회 지수 (S = 지원사업 레이어)
  θ = 5%   유형: C≤1·O=0 일반 개발 / C≤1·O≥1 추진 유리 / C≥2·O=0 개발 어려움 / C≥2·O≥1 기회 있음·절차 복잡
강도 s: 강 3 = 개발 자체를 막음 / 중 2 = 심의·허가를 거쳐야 함 / 약 1 = 설계에서 고려
용도지역(약 1)은 모든 필지에 걸리므로 C의 바닥값 1로 둔다.

강도표 v2 (2026-11-29 팀 검토로 v1에서 바꾼 것)
  - 지구단위계획구역: 약 1. 단, 역사 · 한옥 지구(건축자산 진흥구역 7곳: 북촌 · 인사동 · 돈화문로 등)는 중 2
  - 정비 사업구역(기회 3)을 제약 2로도 셈: 사업이 진행되는 동안 개별 필지 신축이 막힘
  - 토지이용계획에만 있는 규제 추가(포함 · 저촉이면 걸린 것으로 봄): 건축허가 · 착공제한지역 3,
    통제보호구역 3, 제한보호구역 2, 교육환경 절대보호구역 1
  v1 결과 파일(*_v1)은 그대로 두고 v2를 따로 쓴다.

공간분석: overlay(필지 × 레이어), buffer(국가지정문화유산 100m · 시도지정 50m → 역사문화환경 보존지역),
         인허가 지번 → PNU 결합(y), 토지이용계획 포함·저촉과 대조(검증)
출력: 가공자료/강도표_v2.csv, 종로구_필지지표_v2.gpkg/.csv, 지표_검증_v2.csv, 지표_민감도_v2.csv, 지표_요약_v2.json
"""
import csv, gzip, json, pathlib, sys
import geopandas as gpd
import pandas as pd
import pyogrio
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import jongno_inventory as ji

RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
VER = "v2"
THETA = 0.05
TYPES = ["일반 개발", "추진 유리", "개발 어려움", "기회 있음 · 절차 복잡"]
ROAD = ("도", "천", "구")  # 도로 · 하천 · 구거는 분포에서 뺀다

# (이름, 강도, 근거, 토지이용계획 대조 코드)
C_LAYERS = [
    ("개발제한구역", 3, "개발제한구역법: 건축 원칙적 금지", {"UDV100"}),
    ("도시자연공원구역", 3, "공원녹지법: 건축 원칙적 금지", {"UQQ810"}),
    ("비오톱 1등급", 3, "서울시 도시계획조례: 개별평가 1등급 보전", {"ZA0011"}),
    ("국가지정문화유산구역", 3, "문화유산법: 지정구역 현상변경 허가", {"UOC510"}),
    ("고도지구", 2, "국토계획법: 건축물 높이 최고한도", {"UQH100"}),
    ("역사문화환경 보존지역", 2, "문화유산법 · 서울시 조례: 국가지정 100m · 시지정 50m 현상변경 검토(버퍼로 산출)", {"UOC800", "ZA0006"}),
    ("지구단위계획구역 · 역사·한옥 지구", 2, "건축자산 진흥구역 7곳: 한옥 · 높이 지침과 심의(서울시 건축자산 조례)", set()),
    ("지구단위계획구역", 1, "국토계획법: 지구단위계획 지침 준수(역사 · 한옥 지구 밖)", {"UQQ300", "UQQ310"}),
    ("경관지구", 1, "국토계획법: 높이 · 형태 기준", {"UQF110", "UQF100", "UQF120", "UQF130", "UQF999", "ZA0104", "ZA0105"}),
    ("중점경관관리구역", 1, "서울시 경관조례: 경관 심의", {"ZQ0001"}),
    ("방화지구", 1, "건축법: 내화구조", {"UQI100"}),
    ("침수흔적", 1, "자연재해대책법: 침수 대비 설계(2025년까지 피해 지점)", set()),
]
# 도형이 없어 토지이용계획 '포함 · 저촉'으로 판정하는 제약 (r = 1 또는 0)
L_LAYERS = [
    ("건축허가 · 착공제한지역", 3, "국토계획법 제63조: 건축 허가 · 착공 제한", {"UDX100"}),
    ("통제보호구역", 3, "군사기지법: 건축 원칙적 금지", {"UNE110", "UNE112", "UNE113"}),
    ("제한보호구역", 2, "군사기지법: 군 협의", {"UNE120", "UNE122", "UNE124", "UNE129"}),
    ("교육환경 절대보호구역", 1, "교육환경법: 유해 용도 금지", {"UOA110"}),
]
# 정비 사업구역은 기회 3이면서 사업 중 개별 신축 제한이라 제약 2로도 셈
D_LAYER = ("정비 사업구역(사업 중)", 2, "도시정비법 · 소규모주택정비법: 사업 진행 중 개별 건축 제한")
# 서울플랜+ 소분류 → 강도
O_GROUPS = {
    3: ("정비 · 소규모 정비 사업구역", "사업 자체가 새로 짓는 일(재개발 · 재건축 · 재정비촉진구역 · 가로주택 · 소규모 · 자율주택)",
        {"BZ102", "BZ103", "BZ104", "BZ105", "BZ402", "BZ202", "BZ203", "BZ204", "BZ205"}),
    2: ("계획 · 후보 · 특례 구역", "개발을 유도하는 계획 · 공모 · 용도 상향(신속통합기획 · 모아타운 · 역세권 사업 · 공공주택 · 도시개발 등)",
        {"BZ101", "BZ201", "BZ301", "BZ302", "BZ303", "BZ304", "BZ305", "BZ306", "BZ501", "BZ502", "BZ601", "BZ602", "BZ603", "BZ606", "BZ108"}),
    1: ("지원 · 관리 구역", "마중물 · 집수리 같은 지원과 관리(도시재생활성화지역 · 주거환경관리 · 재정비촉진지구 · 존치구역)",
        {"BZ604", "BZ107", "BZ401", "BZ403", "BZ404"}),
}


def shp(prefix):
    return next(next(RAW.glob(prefix + "*")).rglob("*.shp"))


def parcels():
    cad = next(RAW.glob("VWorld_연속지적도_서울/**/*.shp"))
    p = pyogrio.read_dataframe(cad, encoding="cp949", columns=["A1", "A3", "A4", "A5", "A7"], where=f"A7 = '{sg.GU}'")  # where 칸은 columns에도 있어야 함
    p = p.set_crs(5186, allow_override=True) if p.crs is None else p.to_crs(5186)
    p = p.rename(columns={"A1": "pnu", "A3": "동", "A4": "지번"})
    p["지목"] = p["A5"].str.strip().str[-1]
    p["면적"] = p.area
    return p.drop(columns="A5")


def layers(box):
    names = ji.code_names()
    def upis(prefix, kind=None):
        g = ji.read_layer(shp(prefix))
        if kind:
            g = g[g["ATRB_SE"].map(names).fillna(g["ATRB_SE"]) == kind]
        return g
    uo = ji.read_layer(shp("VWorld_UO301"))
    code = uo["MNUM"].str[20:26]
    nat, sido = uo[code == "UOC510"], uo[code == "UOC520"]
    buf = pd.concat([nat.buffer(100), sido.buffer(50)])  # buffer: 지정구역 바깥 100m · 50m
    bio = gpd.read_file(shp("OA-21126"), encoding="cp949", columns=["자치구", "개별평가"])  # 한글 칸은 where에 못 씀
    bio = bio[(bio["자치구"] == sg.NAME) & (bio["개별평가"] == "1등급")].to_crs(5186)
    flood = ji.read_layer(shp("OA-15636"))
    flood = flood[flood.geom_type.isin(["Polygon", "MultiPolygon"])]
    G = {
        "개발제한구역": upis("OA-21123"), "도시자연공원구역": upis("OA-21135"), "비오톱 1등급": bio,
        "국가지정문화유산구역": nat, "고도지구": upis("OA-21128"),
        "역사문화환경 보존지역": gpd.GeoDataFrame(geometry=buf, crs=5186),
        # 건축자산 진흥구역(역사 · 한옥 지구)은 종로구만 손으로 만듦 · 다른 구는 빈 도형
        "지구단위계획구역 · 역사·한옥 지구": gpd.read_file(sg.gd("건축자산진흥구역.gpkg")).to_crs(5186) if sg.gd("건축자산진흥구역.gpkg", False).exists() else gpd.GeoDataFrame(geometry=[], crs=5186),
        "지구단위계획구역": upis("OA-21161", "지구단위계획구역"), "경관지구": upis("OA-21127"),
        "중점경관관리구역": ji.read_layer(shp("VWorld_ZQ001")), "방화지구": upis("OA-21140"), "침수흔적": flood,
    }
    z = gpd.read_file(sg.gd("지원사업_구역.gpkg")).to_crs(5186)
    for s, (nm, _, codes) in O_GROUPS.items():
        G[f"O{s}"] = z[z["코드"].isin(codes)]
    # 종로구 범위로 자르고 하나로 합친다(겹친 도형을 두 번 세지 않게)
    out = {}
    for k, g in G.items():
        g = g[g.intersects(box)]
        out[k] = g.geometry.union_all() if len(g) else None
    return out


def overlap(p, geom):
    if geom is None:
        return pd.Series(0.0, index=p.index)
    tmp = gpd.GeoDataFrame({"pnu": p["pnu"]}, geometry=p.geometry, crs=5186)
    hit = tmp[tmp.intersects(geom)]
    a = hit.intersection(geom).area
    return (a / p.loc[hit.index, "면적"]).reindex(p.index).fillna(0).clip(0, 1)


ALL_C = [(n, s) for n, s, _, _ in C_LAYERS] + [(n, s) for n, s, _, _ in L_LAYERS] + [D_LAYER[:2]]


def scores(R, theta, dupl="split", jeongbi=True, extra=True):
    """dupl: split = 역사·한옥 지구만 2(v2) · all2 = 지구단위계획 모두 2(v1) · all1 = 모두 1
    jeongbi: 정비 사업구역을 제약 2로도 셀지 · extra: 토지이용계획에만 있는 규제를 넣을지"""
    s = dict(ALL_C)
    if dupl == "all2":
        s["지구단위계획구역"] = 2
    if dupl == "all1":
        s["지구단위계획구역 · 역사·한옥 지구"] = 1
    if not jeongbi:
        s.pop(D_LAYER[0])
    if not extra:
        for n, *_ in L_LAYERS:
            s.pop(n)
    C = pd.Series(1, index=R.index)  # 용도지역 바닥값
    for n, st in s.items():
        C = C.where(~((R[n] >= theta) & (st > C)), st)
    O = pd.Series(0, index=R.index)
    for st in (1, 2, 3):
        O = O.where(~(R[f"O{st}"] >= theta), st)
    return C, O, (C >= 2) * 2 + (O >= 1)


def y_pnus():
    ys = set()
    for f in sorted(sg.raw("API_건축인허가_기본개요").glob("*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            for it in (r.get("items") or [r]):
                if it.get("archGbCdNm") != "신축" or str(it.get("archPmsDay", ""))[:4] not in {"2021", "2022", "2023", "2024", "2025"}:
                    continue
                try:
                    ys.add(sg.GU + it["bjdongCd"] + ("2" if str(it.get("platGbCd")) == "1" else "1")
                           + str(int(it["bun"])).zfill(4) + str(int(it["ji"])).zfill(4))
                except (KeyError, ValueError, TypeError):
                    pass
    return ys


def main():
    p = parcels()
    box = p.union_all().envelope.buffer(200)
    print(f"필지 {len(p):,}개 · 레이어 읽는 중")
    G = layers(box)
    R = pd.DataFrame(index=p.index)
    for k, geom in G.items():
        R[k] = overlap(p, geom)
        print(f"  {k}: θ 이상 {(R[k] >= THETA).sum():,}필지")
    # 토지이용계획 포함 · 저촉(검증과 도형 없는 규제에 씀)
    lu = []
    for f in sorted((RAW / "API_토지이용계획_서울" / sg.GU).glob("*.csv.gz")):
        lu += list(csv.DictReader(gzip.open(f, "rt", encoding="utf-8")))
    lu = pd.DataFrame(lu)
    lu = lu[lu["cnflc"].isin(["1", "2"])]
    by = lu.groupby("code")["pnu"].apply(set)
    for n, _, _, codes in L_LAYERS:
        R[n] = p["pnu"].isin(set().union(*[by.get(c, set()) for c in codes])).astype(float)
        print(f"  {n}(토지이용계획): {int(R[n].sum()):,}필지")
    R[D_LAYER[0]] = R["O3"]
    C, O, T = scores(R, THETA)
    land = ~p["지목"].isin(ROAD)

    # 근거 항목(필지마다 걸린 제약 · 기회)
    def why_c(i):
        return " / ".join(f"{n}({st})" for n, st in ALL_C if R.at[i, n] >= THETA)
    def why_o(i):
        return " / ".join(f"{O_GROUPS[s][0]}({s})" for s in (3, 2, 1) if R.at[i, f"O{s}"] >= THETA)
    ys = y_pnus()
    out = p.copy()
    for k in R.columns:
        out[f"r_{k}"] = R[k].round(3)
    out["C"], out["O"], out["유형"] = C, O, T.map(dict(enumerate(TYPES)))
    out["제약근거"] = [why_c(i) for i in out.index]
    out["기회근거"] = [why_o(i) for i in out.index]
    out["y_신축2125"] = out["pnu"].isin(ys).astype(int)
    out["면적"] = out["면적"].round(1)
    out.to_file(sg.gd(f"필지지표_{VER}.gpkg"), driver="GPKG")
    out.drop(columns="geometry").to_csv(sg.gd(f"필지지표_{VER}.csv"), index=False, encoding="utf-8-sig")

    # 강도표
    rows = [{"축": "제약 C", "레이어": "용도지역", "강도": 1, "근거": "국토계획법: 밀도 기준(모든 필지, C 바닥값)", "자료": "열린데이터 OA-21136"}]
    src = {"개발제한구역": "열린데이터 OA-21123", "도시자연공원구역": "열린데이터 OA-21135", "비오톱 1등급": "열린데이터 OA-21126",
           "국가지정문화유산구역": "VWorld UO301(UOC510)", "고도지구": "열린데이터 OA-21128", "역사문화환경 보존지역": "VWorld UO301 지정구역 + 버퍼",
           "지구단위계획구역 · 역사·한옥 지구": "서울시보 고시(건축자산 진흥구역 = 지구단위계획 구역계)",
           "지구단위계획구역": "열린데이터 OA-21161", "경관지구": "열린데이터 OA-21127", "중점경관관리구역": "VWorld ZQ001",
           "방화지구": "열린데이터 OA-21140", "침수흔적": "열린데이터 OA-15636"}
    rows += [{"축": "제약 C", "레이어": n, "강도": s, "근거": w, "자료": src[n]} for n, s, w, _ in C_LAYERS]
    rows += [{"축": "제약 C", "레이어": n, "강도": s, "근거": w, "자료": "VWorld 토지이용계획(포함 · 저촉)"} for n, s, w, _ in L_LAYERS]
    rows += [{"축": "제약 C", "레이어": D_LAYER[0], "강도": D_LAYER[1], "근거": D_LAYER[2], "자료": "서울플랜+ OA-22712(정비 사업구역)"}]
    rows += [{"축": "기회 O", "레이어": nm, "강도": s, "근거": w, "자료": "서울플랜+ OA-22712"} for s, (nm, w, _) in O_GROUPS.items()]
    if sg.JONGNO:  # 강도표는 서울 공통(종로구 실행에서만 씀)
        pd.DataFrame(rows).to_csv(OUT / f"강도표_{VER}.csv", index=False, encoding="utf-8-sig")

    # 검증: 도형 겹침(r ≥ θ) vs 토지이용계획 포함·저촉
    val = []
    for n, st, _, codes in C_LAYERS:
        if not codes:
            continue
        L = set().union(*[by.get(c, set()) for c in codes])
        mine = set(out.loc[R[n] >= THETA, "pnu"])
        both = len(L & mine)
        val.append({"레이어": n, "토지이용계획 필지": len(L), "도형 산출 필지": len(mine), "둘 다": both,
                    "재현율%": round(both / len(L) * 100, 1) if L else None,
                    "정밀도%": round(both / len(mine) * 100, 1) if mine else None})
    val = pd.DataFrame(val)
    val.to_csv((OUT / f"지표_검증_{VER}.csv" if sg.JONGNO else sg.gd(f"지표_검증_{VER}.csv")), index=False, encoding="utf-8-sig")

    # 민감도: θ와 강도표의 각 결정
    yv = out["y_신축2125"]
    cases = [("v2", 0.01, {}), ("v2", 0.05, {}), ("v2", 0.10, {}),
             ("v2에서 지구단위계획 모두 중 2", 0.05, {"dupl": "all2"}),
             ("v2에서 지구단위계획 모두 약 1", 0.05, {"dupl": "all1"}),
             ("v2에서 정비 사업구역 제약 빼기", 0.05, {"jeongbi": False}),
             ("v2에서 토지이용계획 규제 빼기", 0.05, {"extra": False}),
             ("v1 강도표", 0.05, {"dupl": "all2", "jeongbi": False, "extra": False})]
    sens = []
    for name, th, kw in cases:
        _, _, t = scores(R, th, **kw)
        dist = t[land].value_counts(normalize=True).reindex(range(4), fill_value=0)
        yr = yv[land].groupby(t[land]).mean().reindex(range(4))
        sens.append({"안": name, "θ": f"{th:.0%}", **{TYPES[i]: round(v * 100, 1) for i, v in dist.items()},
                     "신축%: 추진 유리": round(yr[1] * 100, 2), "신축%: 기회 · 절차": round(yr[3] * 100, 2)})
    sens = pd.DataFrame(sens)
    sens.to_csv((OUT / f"지표_민감도_{VER}.csv" if sg.JONGNO else sg.gd(f"지표_민감도_{VER}.csv")), index=False, encoding="utf-8-sig")

    # 요약
    dist = T[land].value_counts().reindex(range(4), fill_value=0)
    yy = out.loc[land].groupby("유형")["y_신축2125"].agg(["sum", "count"])
    summ = {
        "필지": int(len(p)), "필지_도로하천제외": int(land.sum()), "theta": THETA,
        "C_분포": {int(k): int(v) for k, v in C[land].value_counts().sort_index().items()},
        "O_분포": {int(k): int(v) for k, v in O[land].value_counts().sort_index().items()},
        "유형_분포": {TYPES[i]: int(v) for i, v in dist.items()},
        "유형별_신축": {k: {"신축필지": int(r["sum"]), "필지": int(r["count"]), "비율%": round(r["sum"] / r["count"] * 100, 2)} for k, r in yy.iterrows()},
        "y_필지": int(out.loc[land, "y_신축2125"].sum()),
        "레이어별_θ이상": {k: int((R.loc[land, k] >= THETA).sum()) for k in R.columns},
    }
    (OUT / f"지표_요약_{VER}.json" if sg.JONGNO else sg.gd(f"지표_요약_{VER}.json")).write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    pd.set_option("display.width", 200)
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    print(val.to_string(index=False))
    print(sens.to_string(index=False))


if __name__ == "__main__":
    main()
