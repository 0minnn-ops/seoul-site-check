"""세분화: 레이어를 세부 항목(등급 · 종류 · 높이 구역)으로 나눠 필지마다 항목별 겹침 비율 r과 세부 정보를 낸다. (2026-11-30)

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/compute_subitems.py

원칙
  - 규칙이나 등급이 다른 것(비오톱 1·2·3등급, 용도지역 종류, 고도지구 높이 구역, 경관지구 종류 …)은 '항목'으로 나눈다.
    항목마다 도형 · 겹침 비율 r · 기본 강도를 따로 갖는다.
  - 같은 종류인데 장소만 다른 것(지구단위계획 46개 구역, 문화유산 이름, 도시자연공원 이름 …)은 항목으로 나누지 않고
    필지마다 '세부 정보'(이름 · 겹침)로 남긴다.
  - 항목 도형은 compute_indicators.layers()와 같은 원자료 · 같은 처리(버퍼 등)를 쓴다. 지표 v2의 레이어 = 항목들의 합.

입력: 가공자료/종로구_필지지표_v2.gpkg(필지 순서 · 도형), 원자료 레이어, 원자료/API_토지이용계획_서울/11110
출력:
  가공자료/종로구_세부항목_v1.gpkg   항목 도형(항목마다 한 행: key · 그룹 · 형태)
  가공자료/종로구_필지세부_v1.csv    필지(pnu)마다 항목별 r(0~1, 소수 셋째 자리)과 세부 정보 칸(d_*)
항목 이름 · 기본 강도 · 건폐율 · 용적률 · 높이 같은 규정 값은 가공자료/세분화_항목표_v1.csv(손으로 정리, 출처 포함)에 있다.
"""
import csv, gzip, pathlib, sys
import numpy as np
import pandas as pd
import geopandas as gpd
import shapely

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import compute_indicators as ci
import jongno_inventory as ji

RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
VER = "v1"
MINR = 0.01  # 세부 정보(이름)에 남길 최소 겹침. 걸림 판정(θ)은 앱 · 지표에서 따로 한다


def valid(g):
    if isinstance(g, gpd.GeoSeries):
        return g.make_valid().buffer(0)
    return shapely.make_valid(g).buffer(0)


def lu_sets():
    """토지이용계획 포함 · 저촉: 코드 → 필지 pnu 집합"""
    lu = []
    for f in sorted((RAW / "API_토지이용계획_서울/11110").glob("*.csv.gz")):
        lu += list(csv.DictReader(gzip.open(f, "rt", encoding="utf-8")))
    lu = pd.DataFrame(lu)
    lu = lu[lu["cnflc"].isin(["1", "2"])]
    return lu.groupby("code")["pnu"].apply(set)


def items(box):
    """항목 목록: (key, 그룹, 형태, 도형 또는 토지이용계획 코드)"""
    names = ji.code_names()
    I = []

    def geo(key, group, g):
        g = g[g.intersects(box)]
        I.append({"key": key, "group": group, "kind": "도형",
                  "geom": valid(g.geometry.union_all()).intersection(box) if len(g) else None})

    def codes(key, group, cs):
        I.append({"key": key, "group": group, "kind": "토지이용계획", "codes": set(cs)})

    # 용도지역: 종류별(7층이하는 토지이용계획에 따로 없어 도형으로 가른다)
    uz = ji.read_layer(ci.shp("OA-21136"))
    uz["kind"] = uz["ATRB_SE"].map(names).fillna(uz["ATRB_SE"])
    for k in ["제1종전용주거지역", "제1종일반주거지역", "제2종일반주거지역(7층이하)", "제2종일반주거지역", "제3종일반주거지역",
              "준주거지역", "일반상업지역", "자연녹지지역"]:
        geo(f"용도지역/{k}", "용도지역", uz[uz["kind"] == k])

    geo("개발제한구역", "개발제한구역", ji.read_layer(ci.shp("OA-21123")))
    geo("도시자연공원구역", "도시자연공원구역", ji.read_layer(ci.shp("OA-21135")))

    # 비오톱: 개별평가 1 · 2 · 3등급(지표 v2와 같이 자치구 = 종로구 도형만)
    bio = gpd.read_file(ci.shp("OA-21126"), encoding="cp949").to_crs(5186)
    bio = bio[bio["자치구"] == "종로구"]
    for gr in ("1등급", "2등급", "3등급"):
        geo(f"비오톱/개별평가 {gr}", "비오톱", bio[bio["개별평가"] == gr])

    # 문화유산 지정구역: VWorld 국가유산보호(UO301)의 코드별
    uo = ji.read_layer(ci.shp("VWorld_UO301"))
    uo["code"] = uo["MNUM"].str[20:26]
    for c, nm in [("UOC510", "국가지정문화유산구역"), ("UOC520", "시도지정문화유산구역"), ("UOC100", "문화유산보호구역"),
                  ("UOC400", "등록문화유산구역"), ("UOC200", "그 밖의 문화유산")]:
        geo(f"문화유산/{nm}", "문화유산 지정구역", uo[uo["code"] == c])

    # 역사문화환경 보존지역: 지정구역 바깥 국가지정 100 m · 시도지정 50 m(지표 v2와 같은 버퍼)
    nat, sido = uo[uo["code"] == "UOC510"], uo[uo["code"] == "UOC520"]
    geo("역사문화환경/국가지정 100m", "역사문화환경 보존지역", gpd.GeoDataFrame(geometry=nat.buffer(100), crs=5186))
    geo("역사문화환경/시도지정 50m", "역사문화환경 보존지역", gpd.GeoDataFrame(geometry=sido.buffer(50), crs=5186))

    # 고도지구: 고시 도면 번호별(높이는 항목표에서 붙임). 종로구와 실제로 겹치는 것만(북한산 주변은 경계 밖)
    bnd = gpd.read_file(OUT / "종로구_경계_지적도기준.gpkg").to_crs(5186).geometry.union_all()
    hd = ji.read_layer(ci.shp("OA-21128"))
    hd = hd[hd.intersection(bnd).area > 1].copy()
    hd["id"] = np.where(hd["DGM_NM"].str.contains("구기"), "구기·평창",
                        "경복궁 주변 " + hd["DRAWING_NO"].fillna("2014").astype(str).str.replace(r"\.0$", "", regex=True))
    for k in sorted(hd["id"].unique()):
        geo(f"고도지구/{k}", "고도지구", hd[hd["id"] == k])

    # 지구단위계획: 역사 · 한옥 지구(건축자산 진흥구역 7곳), 지구단위계획구역 전체, 특별계획구역
    geo("지구단위계획/역사·한옥 지구", "지구단위계획", gpd.read_file(OUT / "종로구_건축자산진흥구역.gpkg").to_crs(5186))
    dup = ji.read_layer(ci.shp("OA-21161"))
    geo("지구단위계획/지구단위계획구역", "지구단위계획", dup[dup["ATRB_SE"].map(names).fillna(dup["ATRB_SE"]) == "지구단위계획구역"])
    geo("지구단위계획/특별계획구역", "지구단위계획", ji.read_layer(ci.shp("OA-21164")))

    # 경관지구: 종류별(평창지구는 자연경관지구 안의 별도 구역)
    lk = ji.read_layer(ci.shp("OA-21127"))
    lk["kind"] = lk["ATRB_SE"].map(names).fillna(lk["ATRB_SE"])
    geo("경관지구/자연경관지구", "경관지구", lk[(lk["kind"] == "자연경관지구") & (lk["DGM_NM"] != "평창지구")])
    geo("경관지구/자연경관지구(평창지구)", "경관지구", lk[(lk["kind"] == "자연경관지구") & (lk["DGM_NM"] == "평창지구")])
    geo("경관지구/역사문화특화경관지구", "경관지구", lk[lk["kind"] == "역사문화특화경관지구"])

    zq = ji.read_layer(ci.shp("VWorld_ZQ001"))
    zq["kind"] = np.where(zq["ALIAS"].str.contains("역사도심"), "역사도심", "주요산 주변")
    for k in ("역사도심", "주요산 주변"):
        geo(f"중점경관관리구역/{k}", "중점경관관리구역", zq[zq["kind"] == k])

    # 역사도심(4대문 안): 상업지역 용적률을 낮춰 적용(서울시 도시계획조례 제55조) · 정보로 표시
    # VWorld 서울시조례 ZA001 중 코드 ZA0014 '서울도심'(종로구 안 두 도형 = 4대문 안 약 11㎢, 토지이용계획 ZA0014와 같은 것)
    za = ji.read_layer(ci.shp("VWorld_ZA001"))
    geo("역사도심/4대문 안", "역사도심", za[za["MNUM"].str[20:26] == "ZA0014"])

    geo("방화지구", "방화지구", ji.read_layer(ci.shp("OA-21140")))
    fl = ji.read_layer(ci.shp("OA-15636"))
    geo("침수흔적", "침수흔적", fl[fl.geom_type.isin(["Polygon", "MultiPolygon"])])

    # 도형이 없어 토지이용계획 '포함 · 저촉'으로 보는 것
    codes("건축허가 · 착공제한지역", "건축허가 · 착공제한지역", ["UDX100"])
    codes("군사기지 보호구역/통제보호구역", "군사기지 보호구역", ["UNE110", "UNE112", "UNE113"])
    codes("군사기지 보호구역/제한보호구역", "군사기지 보호구역", ["UNE120", "UNE122", "UNE124", "UNE129"])
    codes("교육환경보호구역/절대보호구역", "교육환경보호구역", ["UOA110"])
    codes("교육환경보호구역/상대보호구역", "교육환경보호구역", ["UOA120"])
    codes("가로구역별 최고높이 제한지역", "가로구역별 최고높이 제한지역", ["UDX200"])

    # 기회(서울플랜+): 단계별 소분류
    z = gpd.read_file(OUT / "종로구_지원사업_구역.gpkg").to_crs(5186)
    for s, (_, _, cs) in ci.O_GROUPS.items():
        zz = z[z["코드"].isin(cs)]
        for k in sorted(zz["소분류"].unique()):
            geo(f"O{s}/{k}", f"O{s}", zz[zz["소분류"] == k])
    return I, uo, dup, bio, fl


def overlay_r(p, g, idcol):
    """필지 × 도형 겹침: (필지 번호 i, idcol 값, r) 표"""
    tmp = gpd.GeoDataFrame({"i": np.arange(len(p)), "a": np.maximum(p.geometry.area.to_numpy(), 1e-6)}, geometry=p.geometry.values, crs=5186)
    g = g[[idcol, "geometry"]].copy()
    g["geometry"] = valid(g.geometry)
    ov = gpd.overlay(tmp, g, how="intersection", keep_geom_type=True)
    ov["r"] = (ov.area / ov["a"]).clip(0, 1)
    return ov.groupby(["i", idcol], as_index=False)["r"].sum().assign(r=lambda d: d["r"].clip(0, 1))


def main():
    p = gpd.read_file(OUT / "종로구_필지지표_v2.gpkg")[["pnu", "geometry"]].to_crs(5186)
    N = len(p)
    box = gpd.GeoSeries(p.geometry.values, crs=5186).union_all().envelope.buffer(200)
    print(f"필지 {N:,}개 · 항목 도형 만드는 중")
    I, uo, dup, bio, fl = items(box)
    lu = lu_sets()

    # ── 항목별 r: 도형은 한 번의 overlay로, 토지이용계획 항목은 포함 · 저촉 = 1
    gi = [x for x in I if x["kind"] == "도형" and x["geom"] is not None and not x["geom"].is_empty]
    G = gpd.GeoDataFrame({"key": [x["key"] for x in gi]}, geometry=[x["geom"] for x in gi], crs=5186)
    ov = overlay_r(p, G, "key")
    R = pd.DataFrame(0.0, index=range(N), columns=[x["key"] for x in I])
    for k, sub in ov.groupby("key"):
        R.loc[sub["i"].to_numpy(), k] = sub["r"].to_numpy()
    for x in I:
        if x["kind"] == "토지이용계획":
            R[x["key"]] = p["pnu"].isin(set().union(*[lu.get(c, set()) for c in x["codes"]])).astype(float).to_numpy()
    out = pd.DataFrame({"pnu": p["pnu"]})
    for k in R.columns:
        out[f"r_{k}"] = R[k].round(3)

    # ── 세부 정보: 이름 · 등급(같은 종류의 여러 장소)
    def details(g, idcol, col):
        o = overlay_r(p, g, idcol)
        o = o[o["r"] >= MINR].sort_values(["i", "r"], ascending=[True, False])
        o["s"] = o[idcol].astype(str) + "|" + (o["r"] * 1000).round().astype(int).astype(str)
        out[col] = o.groupby("i")["s"].agg(";".join).reindex(range(N)).fillna("").to_numpy()

    # 지구단위계획 구역 이름 · 특별계획구역 이름
    d = dup[dup.intersects(box)].copy()
    d["nm"] = d["DGM_NM"].fillna("이름 없음").str.strip()
    details(d.dissolve(by="nm").reset_index(), "nm", "d_지구단위계획구역")
    sp = ji.read_layer(ci.shp("OA-21164"))
    sp = sp[sp.intersects(box)].copy()
    sp["nm"] = sp["DGM_NM"].fillna("이름 없음").str.strip()
    details(sp.dissolve(by="nm").reset_index(), "nm", "d_특별계획구역")
    # 문화유산 지정구역 이름(코드:이름)
    u = uo[uo.intersects(box) & uo["code"].isin(["UOC510", "UOC520", "UOC100", "UOC400", "UOC200"])].copy()
    u["nm"] = u["code"] + ":" + u["ALIAS"].fillna(u["REMARK"]).fillna("이름 없음").astype(str).str.strip()
    details(u.dissolve(by="nm").reset_index(), "nm", "d_문화유산")
    # 역사문화환경 보존지역: 어느 유산의 버퍼인지
    bu = u[u["code"].isin(["UOC510", "UOC520"])].copy()
    bu["geometry"] = bu.geometry.buffer(np.where(bu["code"] == "UOC510", 100.0, 50.0))
    bu["nm"] = np.where(bu["code"] == "UOC510", "국가:", "시도:") + bu["nm"].str[7:]
    details(bu.dissolve(by="nm").reset_index(), "nm", "d_역사문화환경")
    # 도시자연공원구역 이름
    np_ = ji.read_layer(ci.shp("OA-21135"))
    np_ = np_[np_.intersects(box)].copy()
    np_["nm"] = np_["DGM_NM"].fillna("이름 없음")
    details(np_.dissolve(by="nm").reset_index(), "nm", "d_도시자연공원구역")
    # 비오톱: 필지와 가장 많이 겹친 비오톱 하나의 유형 · 평가(유형평가 1~5 · 개별평가)
    b = bio.reset_index(drop=True).copy()
    b["bid"] = np.arange(len(b))
    ob = overlay_r(p, b[["bid", "geometry"]], "bid").sort_values(["i", "r"], ascending=[True, False]).drop_duplicates("i")
    a = b.set_index("bid").loc[ob["bid"].to_numpy()]
    s = pd.Series([f"{t}|{lg}|{veg}|{tp}|{iv}|{int(round(r * 1000))}" for t, lg, veg, tp, iv, r in
                   zip(a["비오톱유형"], a["비오톱범례"], a["식생범례"], a["유형평가"], a["개별평가"], ob["r"])], index=ob["i"].to_numpy())
    out["d_비오톱"] = s.reindex(range(N)).fillna("").to_numpy()
    # 침수흔적: 피해일시 · 침수심 · 유형
    f = fl[fl.geom_type.isin(["Polygon", "MultiPolygon"]) & fl.intersects(box)].copy()
    f["nm"] = f["피해일시"].astype(str).str[:8] + " · 침수심 " + f["F_SHIM"].astype(str) + "m · " + f["TYPE"].astype(str)
    details(f.dissolve(by="nm").reset_index(), "nm", "d_침수흔적")

    out.to_csv(OUT / f"종로구_필지세부_{VER}.csv", index=False, encoding="utf-8-sig")
    gpd.GeoDataFrame({"key": [x["key"] for x in gi], "group": [x["group"] for x in gi]},
                     geometry=[x["geom"] for x in gi], crs=5186).to_file(OUT / f"종로구_세부항목_{VER}.gpkg", driver="GPKG")

    # ── 요약: 항목별 θ 5% 이상 필지 수(도로 · 하천 제외)
    jm = gpd.read_file(OUT / "종로구_필지지표_v2.gpkg", columns=["지목"], ignore_geometry=True)["지목"]
    land = ~jm.isin(ci.ROAD).to_numpy()
    print(f"\n항목 {len(I)}개 (도형 {len(gi)} · 토지이용계획 {sum(x['kind'] == '토지이용계획' for x in I)})")
    for x in I:
        n = int(((R[x["key"]] >= ci.THETA).to_numpy() & land).sum())
        print(f"  {x['key']:40s} {x['kind']:6s} θ 이상 {n:6,}필지")
    for c in [c for c in out.columns if c.startswith("d_")]:
        print(f"  {c}: {int((out[c] != '').sum()):,}필지")
    print(f"→ {OUT / f'종로구_필지세부_{VER}.csv'}, {OUT / f'종로구_세부항목_{VER}.gpkg'}")


if __name__ == "__main__":
    main()
