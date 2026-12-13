"""세분화 v02: '내 땅에 걸린 규제 전부'를 보이도록 항목을 넓힌다. (2026-12-01, v1 = compute_subitems.py 2026-11-30)

v1에서 바뀐 것
  - 국가유산 현상변경 허용기준 구역(국가유산청, 종로구 64건): 구역 번호별 항목 + 필지별 '유산 이름 N구역'(d_허용기준).
  - 등급이 있는 규제는 모든 등급을 항목으로: 비오톱 유형평가 1~5등급(개별평가 1~3등급은 그대로), 침수흔적 침수심 4단계.
  - 토지이용계획에 걸린 지역 · 지구 중 v1 항목이 다루지 않던 코드를 모두 항목으로(가공자료/토지이용계획_항목설명_v1.csv):
    산지 구분, 국립공원 용도지구, 생태 · 경관보전지역, 개발행위허가제한, 하천 · 재해, 도시계획시설(도로 류별 등), 정비 · 재생, 서울 전역 공통 …
  - 토지이용계획 항목의 값: 포함 1.0, 저촉 0.5(겹친 면적이 아니라 관계 표시. 앱은 '포함 · 저촉'으로 보인다).
    둘 다 θ(최대 30%)보다 커서 v1의 걸림 판정과 같다.
  - 새 항목의 기본 강도는 '–'(계산에서 뺌)이라 C · O는 v1과 같다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/compute_subitems_v02.py

원칙
  - 규칙이나 등급이 다른 것(비오톱 1·2·3등급, 용도지역 종류, 고도지구 높이 구역, 경관지구 종류 …)은 '항목'으로 나눈다.
    항목마다 도형 · 겹침 비율 r · 기본 강도를 따로 갖는다.
  - 같은 종류인데 장소만 다른 것(지구단위계획 46개 구역, 문화유산 이름, 도시자연공원 이름 …)은 항목으로 나누지 않고
    필지마다 '세부 정보'(이름 · 겹침)로 남긴다.
  - 항목 도형은 compute_indicators.layers()와 같은 원자료 · 같은 처리(버퍼 등)를 쓴다. 지표 v2의 레이어 = 항목들의 합.

입력: 가공자료/종로구_필지지표_v2.gpkg(필지 순서 · 도형), 원자료 레이어, 원자료/API_토지이용계획_서울/11110
      가공자료/토지이용계획_항목설명_v1.csv(토지이용계획 코드 → 이름 · 묶음 · 설명)
출력:
  가공자료/종로구_세부항목_v2.gpkg   항목 도형(항목마다 한 행: key · 그룹 · 형태)
  가공자료/종로구_필지세부_v2.csv    필지(pnu)마다 항목별 r(0~1, 소수 셋째 자리)과 세부 정보 칸(d_*)
항목 이름 · 기본 강도 · 건폐율 · 용적률 · 높이 같은 규정 값은 가공자료/세분화_항목표_v2.csv(손으로 정리, 출처 포함)에 있다.
"""
import csv, gzip, pathlib, sys
import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import compute_indicators as ci
import jongno_inventory as ji

RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
VER = "v2"
LU_TAB = sg.lu_table()  # 종로구 = v1 그대로, 다른 구 = 서울판
LU_HERE = set()
MINR = 0.01  # 세부 정보(이름)에 남길 최소 겹침. 걸림 판정(θ)은 앱 · 지표에서 따로 한다


def valid(g):
    if isinstance(g, gpd.GeoSeries):
        return g.make_valid().buffer(0)
    return shapely.make_valid(g).buffer(0)


def lu_sets():
    """토지이용계획 포함 · 저촉: 코드 → {pnu: 값}(포함 1.0, 저촉 0.5. 같은 필지에 둘 다 있으면 포함)"""
    lu = []
    for f in sorted((RAW / "API_토지이용계획_서울" / sg.GU).glob("*.csv.gz")):
        lu += list(csv.DictReader(gzip.open(f, "rt", encoding="utf-8")))
    lu = pd.DataFrame(lu)
    lu = lu[lu["cnflc"].isin(["1", "2"])].copy()
    lu["v"] = np.where(lu["cnflc"] == "1", 1.0, 0.5)
    lu = lu.groupby(["code", "pnu"], as_index=False)["v"].max()
    return {c: dict(zip(g["pnu"], g["v"])) for c, g in lu.groupby("code")}


def items(box):
    """항목 목록: (key, 그룹, 형태, 도형 또는 토지이용계획 코드)"""
    names = ji.code_names()
    I = []

    bnd = gpd.read_file(sg.gd("경계_지적도기준.gpkg")).to_crs(5186).geometry.union_all()

    def geo(key, group, g):
        g = g[g.intersects(box)]
        if not sg.JONGNO:  # 다른 구: 구 경계와 1 ㎡ 이상 겹치는 도형이 없으면 항목을 만들지 않음
            g = g[g.intersection(bnd).area > 1] if len(g) else g
            if not len(g):
                return
        I.append({"key": key, "group": group, "kind": "도형",
                  "geom": valid(g.geometry.union_all()).intersection(box) if len(g) else None})

    def codes(key, group, cs):
        if not sg.JONGNO and not any(c in LU_HERE for c in cs):  # 다른 구: 이 구 필지에 걸린 코드가 없으면 뺌
            return
        I.append({"key": key, "group": group, "kind": "토지이용계획", "codes": set(cs)})

    # 용도지역: 종류별(7층이하는 토지이용계획에 따로 없어 도형으로 가른다)
    uz = ji.read_layer(ci.shp("OA-21136"))
    uz["kind"] = uz["ATRB_SE"].map(names).fillna(uz["ATRB_SE"])
    YK = ["제1종전용주거지역", "제1종일반주거지역", "제2종일반주거지역(7층이하)", "제2종일반주거지역", "제3종일반주거지역",
          "준주거지역", "일반상업지역", "자연녹지지역"]
    if not sg.JONGNO:  # 서울 조례에 규정 값이 있는 나머지 용도지역
        YK = ["제1종전용주거지역", "제2종전용주거지역", "제1종일반주거지역", "제2종일반주거지역(7층이하)", "제2종일반주거지역", "제3종일반주거지역",
              "준주거지역", "중심상업지역", "일반상업지역", "근린상업지역", "유통상업지역", "준공업지역", "보전녹지지역", "생산녹지지역", "자연녹지지역"]
    for k in YK:
        geo(f"용도지역/{k}", "용도지역", uz[uz["kind"] == k])

    geo("개발제한구역", "개발제한구역", ji.read_layer(ci.shp("OA-21123")))
    geo("도시자연공원구역", "도시자연공원구역", ji.read_layer(ci.shp("OA-21135")))

    # 비오톱: 유형평가 1~5등급(종로구 전체를 덮음) + 개별평가 1 · 2 · 3등급(유형평가 1~3등급 땅에만 매김).
    # 지표 v2와 같이 자치구 = 종로구 도형만. 개별평가 1등급이 조례의 보전 대상(강 3)
    bio = gpd.read_file(ci.shp("OA-21126"), encoding="cp949").to_crs(5186)
    bio = bio[bio["자치구"] == sg.NAME]
    for gr in ("1등급", "2등급", "3등급", "4등급", "5등급"):
        geo(f"비오톱/유형평가 {gr}", "비오톱", bio[bio["유형평가"] == gr])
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

    # 현상변경 허용기준 구역(국가유산청 국가유산공간정보서비스, 종로구 64건 · 2026-12-01 받음): 구역 번호별.
    # 2-1 · 2-2 …는 2구역에 넣고 원래 이름은 세부 정보(d_허용기준)에 남긴다. 구역별 허용 높이는 유산마다 고시로 다름
    hyp = RAW / ("국가유산청_현상변경허용기준_종로구" if sg.JONGNO else "국가유산청_현상변경허용기준_서울")  # 서울 전체 140건(2026-12-10 받음) · 구 경계와 겹치는 구역만 항목이 됨
    if hyp.exists():
        hy = gpd.read_file(next(hyp.rglob("*.shp")), encoding="cp949").to_crs(5186)
        hy["no"] = hy["구역명"].str.extract(r"^(\d+)")[0].astype(int)
    else:
        hy = gpd.GeoDataFrame({"no": [], "국가유산명": [], "구역명": []}, geometry=[], crs=5186)
    for n in sorted(hy["no"].unique()):
        geo(f"허용기준/{n}구역", "현상변경 허용기준 구역", hy[hy["no"] == n])

    # 고도지구: 고시 도면 번호별(높이는 항목표에서 붙임). 종로구와 실제로 겹치는 것만(북한산 주변은 경계 밖)
    hd = ji.read_layer(ci.shp("OA-21128"))
    hd = hd[hd.intersection(bnd).area > 1].copy()
    if sg.JONGNO:
        hd["id"] = np.where(hd["DGM_NM"].str.contains("구기"), "구기·평창",
                            "경복궁 주변 " + hd["DRAWING_NO"].fillna("2014").astype(str).str.replace(r"\.0$", "", regex=True))
    else:  # 다른 구: 고시 이름(띄어쓰기 · 오타 맞춤) + 도면 번호. 높이 값은 항목표에 없으면 '고시 확인'
        nm = hd["DGM_NM"].fillna("고도지구").str.replace(" ", "").str.replace("경북궁", "경복궁").str.replace("주변", " 주변").str.strip()
        nm = nm.where(~nm.str.contains("구기"), "구기·평창").where(nm != "고도지구", "고도지구(이름 없음)")
        dn = hd["DRAWING_NO"].astype(str).str.replace(r"\.0$", "", regex=True)
        hd["id"] = np.where(hd["DRAWING_NO"].notna() & (nm != "구기·평창"), nm + " " + dn, nm)
        import height_zone_fix  # 12-12: 이태원 · 한남동 남산 주변 도형 → 2024 고시 구역 번호(7~14)
        hd["id"] = height_zone_fix.fix_ids(hd["PRESENT_SN"], hd["id"])
    for k in sorted(hd["id"].unique()):
        geo(f"고도지구/{k}", "고도지구", hd[hd["id"] == k])

    # 지구단위계획: 역사 · 한옥 지구(건축자산 진흥구역 7곳), 지구단위계획구역 전체, 특별계획구역
    if sg.JONGNO:  # 건축자산 진흥구역은 종로구만 손으로 만듦
        geo("지구단위계획/역사·한옥 지구", "지구단위계획", gpd.read_file(sg.gd("건축자산진흥구역.gpkg")).to_crs(5186))
    dup = ji.read_layer(ci.shp("OA-21161"))
    geo("지구단위계획/지구단위계획구역", "지구단위계획", dup[dup["ATRB_SE"].map(names).fillna(dup["ATRB_SE"]) == "지구단위계획구역"])
    geo("지구단위계획/특별계획구역", "지구단위계획", ji.read_layer(ci.shp("OA-21164")))

    # 경관지구: 종류별(평창지구는 자연경관지구 안의 별도 구역)
    lk = ji.read_layer(ci.shp("OA-21127"))
    lk["kind"] = lk["ATRB_SE"].map(names).fillna(lk["ATRB_SE"])
    geo("경관지구/자연경관지구", "경관지구", lk[(lk["kind"] == "자연경관지구") & (lk["DGM_NM"] != "평창지구")])
    geo("경관지구/자연경관지구(평창지구)", "경관지구", lk[(lk["kind"] == "자연경관지구") & (lk["DGM_NM"] == "평창지구")])
    geo("경관지구/역사문화특화경관지구", "경관지구", lk[lk["kind"] == "역사문화특화경관지구"])
    if not sg.JONGNO:
        for k in ("조망가로특화경관지구", "시가지경관지구(일반)"):
            geo(f"경관지구/{k}", "경관지구", lk[lk["kind"] == k])

    zq = ji.read_layer(ci.shp("VWorld_ZQ001"))
    zq["kind"] = np.where(zq["ALIAS"].str.contains("역사도심"), "역사도심", "주요산 주변")
    if not sg.JONGNO:
        zq["kind"] = np.where(zq["ALIAS"].str.contains("한강"), "한강변", zq["kind"])
    for k in (("역사도심", "주요산 주변") if sg.JONGNO else ("역사도심", "주요산 주변", "한강변")):
        geo(f"중점경관관리구역/{k}", "중점경관관리구역", zq[zq["kind"] == k])

    # 역사도심(4대문 안): 상업지역 용적률을 낮춰 적용(서울시 도시계획조례 제55조) · 정보로 표시
    # VWorld 서울시조례 ZA001 중 코드 ZA0014 '서울도심'(종로구 안 두 도형 = 4대문 안 약 11㎢, 토지이용계획 ZA0014와 같은 것)
    za = ji.read_layer(ci.shp("VWorld_ZA001"))
    geo("역사도심/4대문 안", "역사도심", za[za["MNUM"].str[20:26] == "ZA0014"])

    geo("방화지구", "방화지구", ji.read_layer(ci.shp("OA-21140")))
    # 침수흔적: 침수심(F_SHIM) 단계별. 단계를 합치면 v1의 '침수흔적' 하나와 같다
    fl = ji.read_layer(ci.shp("OA-15636"))
    flp = fl[fl.geom_type.isin(["Polygon", "MultiPolygon"])]
    for d in sorted(flp["F_SHIM"].dropna().unique()):
        geo(f"침수흔적/침수심 {d:g} m", "침수흔적", flp[flp["F_SHIM"] == d])

    # 도형이 없어 토지이용계획 '포함 · 저촉'으로 보는 것
    codes("건축허가 · 착공제한지역", "건축허가 · 착공제한지역", ["UDX100"])
    codes("군사기지 보호구역/통제보호구역", "군사기지 보호구역", ["UNE110", "UNE112", "UNE113"])
    codes("군사기지 보호구역/제한보호구역", "군사기지 보호구역", ["UNE120", "UNE122", "UNE124", "UNE129"])
    codes("교육환경보호구역/절대보호구역", "교육환경보호구역", ["UOA110"])
    codes("교육환경보호구역/상대보호구역", "교육환경보호구역", ["UOA120"])
    codes("가로구역별 최고높이 제한지역", "가로구역별 최고높이 제한지역", ["UDX200"])
    # v02: 위 항목이 다루지 않던 토지이용계획 코드 전부(코드 하나 = 항목 하나, 묶음은 설명표에서)
    for _, t in pd.read_csv(LU_TAB, encoding="utf-8-sig", dtype=str).iterrows():
        codes(f"LU/{t['코드']}", t["묶음"], [t["코드"]])

    # 기회(서울플랜+): 단계별 소분류
    z = gpd.read_file(sg.gd("지원사업_구역.gpkg")).to_crs(5186)
    for s, (_, _, cs) in ci.O_GROUPS.items():
        zz = z[z["코드"].isin(cs)]
        for k in sorted(zz["소분류"].unique()):
            geo(f"O{s}/{k}", f"O{s}", zz[zz["소분류"] == k])
    return I, uo, dup, bio, fl, hy


def overlay_r(p, g, idcol):
    """필지 × 도형 겹침: (필지 번호 i, idcol 값, r) 표"""
    tmp = gpd.GeoDataFrame({"i": np.arange(len(p)), "a": np.maximum(p.geometry.area.to_numpy(), 1e-6)}, geometry=p.geometry.values, crs=5186)
    g = g[[idcol, "geometry"]].copy()
    g["geometry"] = valid(g.geometry)
    ov = gpd.overlay(tmp, g, how="intersection", keep_geom_type=True)
    ov["r"] = (ov.area / ov["a"]).clip(0, 1)
    return ov.groupby(["i", idcol], as_index=False)["r"].sum().assign(r=lambda d: d["r"].clip(0, 1))


def main():
    p = gpd.read_file(sg.gd("필지지표_v2.gpkg"))[["pnu", "geometry"]].to_crs(5186)
    N = len(p)
    box = gpd.GeoSeries(p.geometry.values, crs=5186).union_all().envelope.buffer(200)
    print(f"필지 {N:,}개 · 항목 도형 만드는 중")
    lu = lu_sets()
    LU_HERE.update(lu)  # 이 구 필지에 걸린 토지이용계획 코드(다른 구에서 항목을 고를 때 씀)
    I, uo, dup, bio, fl, hy = items(box)

    # ── 항목별 r: 도형은 한 번의 overlay로, 토지이용계획 항목은 포함 · 저촉 = 1
    gi = [x for x in I if x["kind"] == "도형" and x["geom"] is not None and not x["geom"].is_empty]
    G = gpd.GeoDataFrame({"key": [x["key"] for x in gi]}, geometry=[x["geom"] for x in gi], crs=5186)
    ov = overlay_r(p, G, "key")
    R = pd.DataFrame(0.0, index=range(N), columns=[x["key"] for x in I])
    for k, sub in ov.groupby("key"):
        R.loc[sub["i"].to_numpy(), k] = sub["r"].to_numpy()
    for x in I:
        if x["kind"] == "토지이용계획":
            m = {}
            for c in x["codes"]:
                for k, v in lu.get(c, {}).items():
                    m[k] = max(m.get(k, 0.0), v)
            R[x["key"]] = p["pnu"].map(m).fillna(0.0).to_numpy()
    out = pd.DataFrame({"pnu": p["pnu"]})
    for k in R.columns:
        out[f"r_{k}"] = R[k].round(3)

    # ── 세부 정보: 이름 · 등급(같은 종류의 여러 장소)
    def details(g, idcol, col):
        if not len(g):
            out[col] = ""
            return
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
    # 현상변경 허용기준: '유산 이름 구역명'
    h = hy[hy.intersects(box)].copy() if len(hy) else hy
    h["nm"] = h["국가유산명"].astype(str).str.strip() + " " + h["구역명"].astype(str).str.strip()
    h["geometry"] = valid(h.geometry)
    details(h.dissolve(by="nm").reset_index(), "nm", "d_허용기준")
    # v02: 전통사찰 이름 · 문화지구 이름 · 집단취락지구 이름(토지이용계획 항목 줄에 붙임)
    ts = ji.read_layer(ci.shp("VWorld_UO501"))
    ts = ts[ts.intersects(box)].copy()
    ts["nm"] = ts["ALIAS"].fillna("이름 없음").astype(str).str.strip()
    details(ts.dissolve(by="nm").reset_index(), "nm", "d_전통사찰")
    for src, col in (("OA-21133", "d_문화지구"), ("OA-21162", "d_집단취락지구")):
        g = ji.read_layer(ci.shp(src))
        g = g[g.intersects(box)].copy()
        g["nm"] = g["DGM_NM"].fillna("이름 없음").astype(str).str.strip()
        details(g.dissolve(by="nm").reset_index(), "nm", col)

    out.to_csv(sg.gd(f"필지세부_{VER}.csv"), index=False, encoding="utf-8-sig")
    gpd.GeoDataFrame({"key": [x["key"] for x in gi], "group": [x["group"] for x in gi]},
                     geometry=[x["geom"] for x in gi], crs=5186).to_file(sg.gd(f"세부항목_{VER}.gpkg"), driver="GPKG")

    # ── 요약: 항목별 θ 5% 이상 필지 수(도로 · 하천 제외)
    jm = gpd.read_file(sg.gd("필지지표_v2.gpkg"), columns=["지목"], ignore_geometry=True)["지목"]
    land = ~jm.isin(ci.ROAD).to_numpy()
    print(f"\n항목 {len(I)}개 (도형 {len(gi)} · 토지이용계획 {sum(x['kind'] == '토지이용계획' for x in I)})")
    for x in I:
        n = int(((R[x["key"]] >= ci.THETA).to_numpy() & land).sum())
        print(f"  {x['key']:40s} {x['kind']:6s} θ 이상 {n:6,}필지")
    for c in [c for c in out.columns if c.startswith("d_")]:
        print(f"  {c}: {int((out[c] != '').sum()):,}필지")
    print(f"→ {sg.gd(f'필지세부_{VER}.csv')}, {sg.gd(f'세부항목_{VER}.gpkg')}")


if __name__ == "__main__":
    main()
