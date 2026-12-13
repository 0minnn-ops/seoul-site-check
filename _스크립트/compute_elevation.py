"""필지 지반고(해발 m): 1:5,000 등고선 · 표고점(열린데이터 OA-22241)을 선형 보간해 필지 대표점의 높이를 낸다. (2026-12-01)

쓰는 곳: 앱 v03의 대공방어협조구역 줄. 위탁고도는 해발 기준(지반 + 건물 높이)이라
'이 필지 지반고 + 계획 높이'가 위탁고도 하한(토지이용계획 표시 범위의 아래 값)을 넘는지 가늠한다.
지점별 위탁고도는 군사보안으로 공개되지 않아(군사기지법 시행규칙 별표 1) 정확한 값은 군 협의로만 확인된다.

주제 폴더에서 실행 (geopandas · scipy가 있는 파이썬):
  python _스크립트/compute_elevation.py
입력: 가공자료/종로구_필지지표_v2.gpkg, 원자료/OA-22241_등고선(등고선 N3L_F001 · 표고점 N3P_F002, EPSG:5174)
출력: 가공자료/종로구_필지지반고_v1.csv (pnu, 지반고_m: 소수 첫째 자리)
"""
import pathlib
import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")


def main():
    p = gpd.read_file(sg.gd("필지지표_v2.gpkg"), columns=["pnu"]).to_crs(5186)
    box = shapely.box(*p.total_bounds).buffer(500)
    d = next(RAW.glob("OA-22241*"))
    ct = gpd.read_file(next(d.rglob("N3L_F001.shp"))).set_crs(5174, allow_override=True).to_crs(5186)
    sp = gpd.read_file(next(d.rglob("N3P_F002.shp"))).set_crs(5174, allow_override=True).to_crs(5186)
    ct, sp = ct[ct.intersects(box)], sp[sp.intersects(box)]
    zcol = "CONT" if ct["CONT"].notna().any() else "HEIGHT"
    pz = next(c for c in ("NUME", "HEIGHT", "CONT") if c in sp.columns and sp[c].notna().any())
    # 등고선은 10 m 간격으로 꼭짓점을 늘려 보간 점으로 쓴다
    xs, ys, zs = [], [], []
    for g, z in zip(ct.geometry.segmentize(10), ct[zcol]):
        if g is None or not np.isfinite(z) or z <= 0:
            continue
        c = shapely.get_coordinates(g)
        xs.append(c[:, 0]); ys.append(c[:, 1]); zs.append(np.full(len(c), z))
    c = shapely.get_coordinates(sp.geometry)
    ok = sp[pz].to_numpy(float) > 0
    xs.append(c[ok, 0]); ys.append(c[ok, 1]); zs.append(sp[pz].to_numpy(float)[ok])
    X, Y, Z = np.concatenate(xs), np.concatenate(ys), np.concatenate(zs)
    print(f"보간 점 {len(Z):,}개(등고선 {len(ct):,} · 표고점 {ok.sum():,}) · 높이 {Z.min():.1f}~{Z.max():.1f} m")
    pts = np.column_stack([X, Y])
    lin, near = LinearNDInterpolator(pts, Z), NearestNDInterpolator(pts, Z)
    q = shapely.get_coordinates(p.geometry.representative_point())
    h = lin(q)
    h = np.where(np.isfinite(h), h, near(q))
    out = pd.DataFrame({"pnu": p["pnu"], "지반고_m": np.round(h, 1)})
    out.to_csv(sg.gd("필지지반고_v1.csv"), index=False, encoding="utf-8-sig")
    print(out["지반고_m"].describe().round(1).to_string())
    print(f"→ {sg.gd('필지지반고_v1.csv')}")


if __name__ == "__main__":
    main()
