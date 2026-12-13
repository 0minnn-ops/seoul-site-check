"""지원사업(기회 축) 자료 목록: 서울플랜+ 도시계획사업(OA-22712) 27종을 서울·종로구로 집계한다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/support_inventory.py

입력: 원자료/OA-22712_도시계획사업_서울플랜플러스 (shp, 코드정의표 xlsx 1·2시트)
      가공자료/종로구_경계_지적도기준.gpkg, 원자료/VWorld_연속지적도_서울 (종로구 필지)
      가공자료/서울_규제종류_분류.csv (토지이용계획 코드 중 사업·지구 성격인 것)
출력: 가공자료/서울_지원사업_종류.csv        서울플랜+ 소분류별 서울·종로구 건수와 면적
      가공자료/종로구_지원사업_구역.gpkg/.csv  종로구와 겹치는 사업 구역(이름, 추진단계, 종로구 안 면적)
      가공자료/서울_지원사업_토지이용계획코드.csv  토지이용계획 코드 중 사업·지구 성격인 것
종로구 판정은 시군구 코드가 아니라 도형으로 한다(중구 코드로 적힌 세운·정동 등이 종로구에 걸친다).
"""
import sys, pathlib
import geopandas as gpd
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import xlsx_lite

SRC = pathlib.Path("원자료/OA-22712_도시계획사업_서울플랜플러스")
OUT = pathlib.Path("가공자료")
MIN_AREA = 100  # ㎡. 종로구 안 면적이 이보다 작으면 경계 오차로 본다 (jongno_inventory.py와 같음)
THETA = 0.05     # 필지 겹침 비율 기준(제안서 예시 θ = 5%)


def codebook():
    xl = next(SRC.rglob("*코드정의표*.xlsx"))
    kinds, big = {}, None
    for r in xlsx_lite.read_rows(xl, 1)[1:]:
        big = (r.get("A") or big or "").strip()
        kinds[r["E"]] = {"대분류": big, "소분류": (r.get("D") or "").strip()}
    stages, mid = {}, None
    for r in xlsx_lite.read_rows(xl, 2)[1:]:
        mid = (r.get("B") or mid or "").replace("\n", " ").strip()
        if r.get("C"):
            stages[r["C"]] = (r.get("D") or "").strip()
    return kinds, stages


def main():
    kinds, stages = codebook()
    shp = next(SRC.rglob("UPIS_C_UQ120.shp"))
    g = gpd.read_file(shp, encoding="cp949").to_crs(5186)
    g["대분류"] = g["SCLAS_CL"].map(lambda c: kinds.get(c, {}).get("대분류", "코드표에 없음"))
    g["소분류"] = g["SCLAS_CL"].map(lambda c: kinds.get(c, {}).get("소분류", c))
    g["추진단계"] = g["PROPEL_CD"].map(lambda c: stages.get(c, c))
    g["면적"] = g.area

    jb = gpd.read_file(sg.gd("경계_지적도기준.gpkg")).to_crs(5186)
    inter = gpd.overlay(g[["PRESENT_SN", "geometry"]], jb[["geometry"]], how="intersection")
    inter["종로구안면적"] = inter.area  # 칸 이름은 그대로 둠(다른 구에서는 '이 구 안 면적')
    a = inter.groupby("PRESENT_SN")["종로구안면적"].sum()
    g["종로구안면적"] = g["PRESENT_SN"].map(a).fillna(0)
    j = g[g["종로구안면적"] >= MIN_AREA].copy()

    # 1) 소분류별 서울·종로구
    km2 = lambda x: round(x.sum() / 1e6, 3)
    s = g.groupby(["대분류", "소분류", "SCLAS_CL"]).agg(**{"서울_건수": ("PRESENT_SN", "size"),
                                                     "서울_면적㎢": ("면적", km2)}).reset_index()
    t = j.groupby("SCLAS_CL").agg(**{"종로구_건수": ("PRESENT_SN", "size"), "종로구_면적㎢": ("종로구안면적", km2)})
    s = s.merge(t, left_on="SCLAS_CL", right_index=True, how="left").fillna({"종로구_건수": 0, "종로구_면적㎢": 0})
    s["종로구_건수"] = s["종로구_건수"].astype(int)
    s = s.rename(columns={"SCLAS_CL": "코드"}).sort_values("코드")
    if sg.JONGNO:  # 서울 집계 표는 종로구 실행에서만 씀(다른 구는 구역 파일만)
        s.to_csv(OUT / "서울_지원사업_종류.csv", index=False, encoding="utf-8-sig")

    # 2) 종로구 구역 목록
    cols = ["대분류", "소분류", "SCLAS_CL", "DGM_NM", "추진단계", "PROPEL_CD", "SIGNGU_SE", "면적", "종로구안면적", "CREATE_DAT"]
    j = j[cols + ["geometry"]].rename(columns={"SCLAS_CL": "코드", "DGM_NM": "이름", "PROPEL_CD": "단계코드",
                                               "SIGNGU_SE": "시군구", "CREATE_DAT": "갱신일"})
    j["면적"] = j["면적"].round(1); j["종로구안면적"] = j["종로구안면적"].round(1)
    j = j.sort_values(["코드", "이름"])
    j.to_file(sg.gd("지원사업_구역.gpkg"), driver="GPKG")
    j.drop(columns="geometry").to_csv(sg.gd("지원사업_구역.csv"), index=False, encoding="utf-8-sig")

    # 3) 종로구 필지 중 사업 구역에 θ 이상 걸린 필지
    import pyogrio
    cad = next(pathlib.Path("원자료").glob("VWorld_연속지적도_서울/**/*.shp"))
    p = pyogrio.read_dataframe(cad, encoding="cp949", columns=["A1", "A7"], where=f"A7 = '{sg.GU}'")
    p = p.set_crs(5186, allow_override=True) if p.crs is None else p.to_crs(5186)
    p["필지면적"] = p.area
    ov = gpd.overlay(p[["A1", "필지면적", "geometry"]], j[["코드", "geometry"]], how="intersection")
    ov["r"] = ov.area / ov["필지면적"]
    hit = ov[ov["r"] >= THETA]
    n_all = p["A1"].nunique()
    print(f"종로구 필지 {n_all:,}개 중 서울플랜+ 사업 구역에 {THETA:.0%} 이상 걸린 필지 {hit['A1'].nunique():,}개 "
          f"({hit['A1'].nunique() / n_all:.1%})")
    per = hit.groupby("코드")["A1"].nunique()
    s2 = s.set_index("코드")
    for c, n in per.sort_values(ascending=False).items():
        print(f"  {s2.loc[c, '소분류']}: {n:,}필지")
    s["종로구_필지"] = s["코드"].map(per).fillna(0).astype(int)  # θ 이상 걸린 종로구 필지 수
    if sg.JONGNO:
        s.to_csv(OUT / "서울_지원사업_종류.csv", index=False, encoding="utf-8-sig")
    import json
    (sg.gd("지원사업_요약.json")).write_text(json.dumps(
        {"종로구_필지": n_all, "구역에_걸린_필지": int(hit["A1"].nunique()), "theta": THETA,
         "종로구_구역": len(j), "서울_구역": len(g)}, ensure_ascii=False, indent=1), encoding="utf-8")

    if not sg.JONGNO:
        return
    # 4) 토지이용계획 코드 중 사업·지구 성격인 것
    lu = pd.read_csv(OUT / "서울_규제종류_분류.csv", dtype={"코드": str})
    keep = lu["분류"].isin(["정비 · 재생", "개발사업 지구", "산업 · 특구"]) | \
        lu["코드"].isin(["UQN160", "UQN100", "UQN170", "UOH100", "UQP130", "UQR100"])
    lu[keep].to_csv(OUT / "서울_지원사업_토지이용계획코드.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 200)
    print(s.to_string(index=False))
    print(f"\n서울 {len(g):,}건 · 종로구에 걸친 것 {len(j)}건(시군구 코드 11110은 {int((g['SIGNGU_SE'] == '11110').sum())}건)")
    print(f"토지이용계획 코드 중 사업·지구 성격: 서울 {int(keep.sum())}종, 종로구 {int((keep & lu['종로구에 있음']).sum())}종")


if __name__ == "__main__":
    main()
