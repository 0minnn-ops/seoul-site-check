"""종로구 건축자산 진흥구역 7곳 레이어를 만든다 (geopandas가 있는 파이썬).

  python _스크립트/build_heritage_zones.py

근거: 서울특별시고시 제2020-586호(2020-12-24, 서울시보 제3637호 407쪽) 결정조서 비고
"○○ 지구단위계획 구역계와 동일", 제2020-589호(북촌) "북촌지구단위계획구역과 동일함".
그래서 도면을 그리지 않고 열린데이터 지구단위계획구역(OA-21161) 도형을 쓴다.
주의: OA-21161은 2026년 9월판이라 2020년 이후 지구단위계획구역이 바뀐 곳은 고시 면적과 조금 다를 수 있다.
결과: 가공자료/종로구_건축자산진흥구역.gpkg
"""
import pathlib
import geopandas as gpd
import pandas as pd

RAW = pathlib.Path("원자료")
CRS = "EPSG:5186"
ZONES = [  # (진흥구역 이름, 지구단위계획구역 이름 앞부분, 고시 면적㎡, 고시)
    ("북촌 건축자산 진흥구역", "북촌", 1128372.7, "서울특별시고시 제2020-589호"),
    ("돈화문로 건축자산 진흥구역", "돈화문로", 147860, "서울특별시고시 제2020-586호"),
    ("익선 건축자산 진흥구역", "익선", 31121.5, "서울특별시고시 제2020-586호"),
    ("인사동 건축자산 진흥구역", "인사동", 124068, "서울특별시고시 제2020-586호"),
    ("운현궁 주변 건축자산 진흥구역", "운현궁주변", 147809, "서울특별시고시 제2020-586호"),
    ("조계사 주변 건축자산 진흥구역", "조계사주변", 66698, "서울특별시고시 제2020-586호"),
    ("경복궁 서측 건축자산 진흥구역", "경복궁서측", 582297, "서울특별시고시 제2020-586호"),
]


def main():
    dgm = gpd.read_file(next(RAW.glob("OA-21161_*/**/*.shp")), encoding="cp949").to_crs(CRS)
    key = dgm["DGM_NM"].astype(str).str.replace(" ", "")
    rows = []
    for name, prefix, area, notice in ZONES:
        g = dgm[key.str.startswith(prefix)]
        if g.empty:
            raise SystemExit(f"{prefix} 지구단위계획구역을 찾지 못함")
        geom = g.union_all() if hasattr(g, "union_all") else g.unary_union
        rows.append({"이름": name, "고시": notice, "고시면적": area, "도형면적": round(geom.area, 1),
                     "면적차이%": round((geom.area / area - 1) * 100, 2),
                     "도형출처": f"OA-21161 {g['DGM_NM'].iloc[0]} ({g['NTFC_SN'].iloc[0]})",
                     "근거": "고시 결정조서 비고: 지구단위계획 구역계와 동일", "geometry": geom})
    out = gpd.GeoDataFrame(rows, crs=CRS)
    path = pathlib.Path("가공자료/종로구_건축자산진흥구역.gpkg")
    out.to_file(path, driver="GPKG")
    print(pd.DataFrame(out.drop(columns="geometry")).to_string(index=False))
    print("->", path)


if __name__ == "__main__":
    main()
