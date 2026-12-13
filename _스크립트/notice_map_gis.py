"""고시 도면 자동 변환 - GIS 쪽 (geopandas가 있는 파이썬).

  python _스크립트/notice_map_gis.py prep <사례> <동이름> <정답이름앞부분|-> [여유m]
      기준 필지선(동 경계 + 여유)과 정답 도형(열린데이터 지구단위계획구역 OA-21161)을 내보낸다.
      정답이 없는 대상은 정답이름에 - 를 준다.
  python _스크립트/notice_map_gis.py eval <사례>
      자동 결과(자동결과.json)를 정답과 비교하고 gpkg로 저장한다.
도면 처리(notice_map_match.py)는 OpenCV·PyMuPDF가 있는 파이썬에서 돌린다.
결과 폴더: 가공자료/고시도면_시험/<사례>/
"""
import sys, json, pathlib
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon

RAW = pathlib.Path("원자료")
BASE = pathlib.Path("가공자료/고시도면_시험")
CRS = "EPSG:5186"


def cadastre():
    shp = next(RAW.glob("VWorld_연속지적도_서울/**/*.shp"))
    # where에 쓰는 열(A7)은 columns에도 넣어야 한다(빼면 0건이 된다)
    return gpd.read_file(shp, encoding="cp949", columns=["A1", "A3", "A5", "A7"], where="A7 = '11110'").to_crs(CRS)


def prep(case, dong_name, zone, margin=500):
    out = BASE / case
    out.mkdir(parents=True, exist_ok=True)
    cad = cadastre()
    dong = cad[cad["A3"].str.strip().str.endswith(" " + dong_name)]
    if dong.empty:
        raise SystemExit(f"{dong_name} 필지를 찾지 못함")
    x0, y0, x1, y1 = dong.total_bounds
    box = (x0 - margin, y0 - margin, x1 + margin, y1 + margin)
    near = cad.cx[box[0]:box[2], box[1]:box[3]]
    rings = []
    for g in near.geometry.boundary:
        for part in getattr(g, "geoms", [g]):
            rings.append(np.asarray(part.coords)[:, :2].round(2).tolist())
    json.dump({"box": box, "rings": rings}, open(out / "기준필지선.json", "w", encoding="utf-8"))
    msg = ""
    if zone != "-":
        gt = gpd.read_file(next(RAW.glob("OA-21161_*/**/*.shp")), encoding="cp949").to_crs(CRS)
        gt = gt[gt["DGM_NM"].astype(str).str.replace(" ", "").str.startswith(zone.replace(" ", ""))].dissolve()
        gt[["geometry"]].to_file(out / "정답.gpkg", driver="GPKG")
        msg = f", 정답 면적 {gt.area.iloc[0]:,.1f}㎡"
    print(f"[{case}] 기준 필지 {len(near):,}개{msg}")


def eval_(case):
    out = BASE / case
    auto = json.load(open(out / "자동결과.json", encoding="utf-8"))
    poly = Polygon(auto["polygon"]).buffer(0)
    row = {"사례": case, "고시면적": auto["target_area"], "자동면적": round(poly.area, 1),
           "매칭점수": round(auto["match_score"], 3), "축척보정": round(auto["scale_m_per_px"] / auto["scale_initial"], 3)}
    if (out / "정답.gpkg").exists():
        gt = gpd.read_file(out / "정답.gpkg").geometry.iloc[0]
        row["정답면적"] = round(gt.area, 1)
        row["IoU"] = round(poly.intersection(gt).area / poly.union(gt).area, 3)
        row["최대경계차m"] = round(poly.exterior.hausdorff_distance(gt.boundary), 1)
        # 평균 경계 차이: 자동 경계 위 점들에서 정답 경계까지 거리의 평균
        pts = [poly.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, 400)]
        row["평균경계차m"] = round(float(np.mean([gt.boundary.distance(p) for p in pts])), 2)
    gpd.GeoDataFrame([{"사례": case}], geometry=[poly], crs=CRS).to_file(out / "자동결과.gpkg", driver="GPKG")
    print(json.dumps(row, ensure_ascii=False))
    with open(BASE / "검증결과.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def parcels(case, out_path):
    """고시에 지번별 면적조서가 있을 때: 자동 도형을 필지별 지정면적과 비교하고, 조서로 보정한 최종 도형을 만든다.
    보정 = (전부 지정된 필지 전체) ∪ (일부 지정된 필지 ∩ 자동 도형). 조서에 없는 필지 위의 자동 도형은 버린다."""
    import pandas as pd
    out = BASE / case
    auto = Polygon(json.load(open(out / "자동결과.json", encoding="utf-8"))["polygon"]).buffer(0)
    tab = pd.read_csv(out / "지번조서.csv", encoding="utf-8-sig", dtype={"PNU": str})
    cad = cadastre()
    lst = cad[cad["A1"].isin(tab["PNU"])].merge(tab, left_on="A1", right_on="PNU")
    lst["자동겹침"] = lst.intersection(auto).area
    lst["차이"] = lst["자동겹침"] - lst["지정면적"]
    full = lst["지정면적"] >= lst["전체면적"] - 0.05
    near = cad[cad.intersects(auto) & ~cad["A1"].isin(tab["PNU"])]
    fp = near.intersection(auto).area.sum()
    print(f"[{case}] 조서 필지 {len(tab)}개 중 지적도에서 찾음 {len(lst)}개")
    print(f"  자동 도형 면적 {auto.area:,.1f}㎡ / 고시 {tab['지정면적'].sum():,.1f}㎡")
    print(f"  조서 필지 위 자동 겹침 합 {lst['자동겹침'].sum():,.1f}㎡, 필지별 지정면적과의 평균 절대 차이 {lst['차이'].abs().mean():.1f}㎡")
    print(f"  전부 지정 필지 {full.sum()}개의 자동 포함률 {lst.loc[full, '자동겹침'].sum() / lst.loc[full, '지정면적'].sum():.3f}")
    print(f"  조서에 없는 필지 위 자동 도형 {fp:,.1f}㎡ (자동 면적의 {fp / auto.area * 100:.2f}%)")
    geoms = list(lst.loc[full, "geometry"]) + list(lst.loc[~full].intersection(auto))
    fixed = gpd.GeoSeries(geoms, crs=CRS).union_all() if hasattr(gpd.GeoSeries, "union_all") else gpd.GeoSeries(geoms, crs=CRS).unary_union
    fixed = fixed.buffer(0.05).buffer(-0.05)
    print(f"  조서 보정 도형 면적 {fixed.area:,.1f}㎡ (고시 대비 {(fixed.area / tab['지정면적'].sum() - 1) * 100:+.2f}%)")
    lst[["A1", "A3", "A5", "지목", "전체면적", "지정면적", "자동겹침", "차이"]].to_csv(
        out / "필지별_검증.csv", index=False, encoding="utf-8-sig")
    gpd.GeoDataFrame([{"방법": "도면 자동 변환", "면적": round(auto.area, 1)},
                      {"방법": "자동 변환 + 지번조서 보정(최종)", "면적": round(fixed.area, 1)}],
                     geometry=[auto, fixed], crs=CRS).to_file(out_path, driver="GPKG")
    print("->", out_path)


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    if cmd == "prep":
        prep(a[0], a[1], a[2], float(a[3]) if len(a) > 3 else 500)
    elif cmd == "parcels":
        parcels(a[0], a[1])
    else:
        eval_(a[0])
