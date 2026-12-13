"""받은 원자료에서 종로구 안에 실제로 있는 규제·시설·사업 종류를 뽑는다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/jongno_inventory.py
결과:
  가공자료/종로구_경계_지적도기준.gpkg  연속지적도에서 시군구코드(A7)=11110인 필지를 합친 경계
                                       (지적도가 없으면 비오톱의 자치구=종로구로 만든 _비오톱기준 경계를 쓴다)
  가공자료/종로구_규제목록.csv         레이어별 항목 이름, 개수, 종로구 안 면적
  가공자료/종로구_규제종류.csv         UPIS 레이어를 레이어표 코드로 풀어 종류별로 묶은 표
면적은 EPSG:5186(GRS80 중부원점)으로 잰다.
"""
import re, sys, pathlib
import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xlsx_lite import read_rows
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구)

RAW = pathlib.Path("원자료")
OUT = pathlib.Path("가공자료")
GU = sg.NAME
GU_CODE = sg.GU
MIN_AREA = 100.0  # ㎡. 경계에 살짝 걸친 조각은 없는 것으로 본다
CRS = "EPSG:5186"

NAME_COLS = ["DGM_NM", "NAME", "지정구역", "ALIAS"]
# 비오톱유형(개별비오톱과 같은 도형), 등고선, 지적도 자체는 목록 대상 아님
SKIP = ("OA-21145", "OA-22241", "VWorld_연속지적도")


def boundary():
    OUT.mkdir(exist_ok=True)
    cad = next(RAW.glob("VWorld_연속지적도_*/**/*.shp"), None)
    if cad is not None:
        path = sg.gd("경계_지적도기준.gpkg")
        if path.exists():
            return gpd.read_file(path)
        parcels = gpd.read_file(cad, encoding="cp949", columns=["A1", "A7"], where=f"A7 = '{GU_CODE}'")
        print(f"{GU} 필지 {len(parcels):,}개")
        gu = parcels.to_crs(CRS).dissolve()[["geometry"]]
        gu["geometry"] = gu.buffer(0.5).buffer(-0.5)  # 필지 사이 틈 메우기
        gu["이름"] = GU
        gu["필지수"] = len(parcels)
        gu.to_file(path, driver="GPKG")
        return gu
    path = OUT / f"{GU}_경계_비오톱기준.gpkg"
    if path.exists():
        return gpd.read_file(path).to_crs(CRS)
    shp = next(RAW.glob("OA-21126_*/**/*.shp"))
    bio = gpd.read_file(shp, encoding="cp949", columns=["자치구"]).to_crs(CRS)
    gu = bio[bio["자치구"] == GU].dissolve()[["geometry"]]
    gu["geometry"] = gu.buffer(0.5).buffer(-0.5)  # 비오톱 사이 틈 메우기
    gu["이름"] = GU
    gu.to_file(path, driver="GPKG")
    return gu


def read_layer(shp):
    g = gpd.read_file(shp, encoding="cp949")
    g = g[g.geometry.notna() & ~g.geometry.is_empty]
    if g.crs is None:  # 가로구역별 최고높이: 좌표 범위로 판단
        y = g.total_bounds[1]
        g = g.set_crs("EPSG:5186" if y > 500000 else "EPSG:5174")
    g = g.to_crs(CRS)
    if g.has_z.any():
        g = g.set_geometry(g.force_2d())
    return g


def code_names():
    """모든 레이어표 xlsx에서 (이름, 코드) 짝을 모아 코드 → 이름 사전을 만든다."""
    names = {}
    code = re.compile(r"^[A-Z]{2,4}\d{2,4}$")
    tables = list(RAW.glob("*/**/레이어표_*.xlsx")) + list(RAW.glob("*/**/*코드정의표*.xlsx"))
    for x in tables:
        for row in read_rows(x):
            vals = [str(v).strip() for v in row.values() if v]
            for a, b in zip(vals, vals[1:]):
                if code.match(b) and not code.match(a):
                    names[b] = a
    return names


def main():
    names = code_names()
    kinds = []
    gu = boundary()
    area = gu.area.iloc[0]
    print(f"{GU} 경계 면적 {area/1e6:.2f} ㎢ (공식 23.91 ㎢와 비교)")
    gu_geom = gu.geometry.iloc[0]
    rows = []
    for d in sorted(RAW.iterdir()):
        if not d.is_dir() or d.name.startswith(SKIP):
            continue
        for shp in sorted(d.rglob("*.shp")):
            g = read_layer(shp)
            g = g[g.intersects(gu_geom)].copy()
            if g.empty:
                rows.append({"자료": d.name, "항목": "(종로구에 없음)", "개수": 0, "종로구안_면적㎡": 0})
                continue
            inter = g.geometry.intersection(gu_geom)
            g["면적"] = inter.area
            g["길이"] = inter.length
            poly = g.geom_type.str.contains("Polygon").any()
            if poly:
                g = g[g["면적"] >= MIN_AREA]
            if d.name.startswith("OA-21126"):
                key = g["비오톱유형"].astype(str) + " / 개별평가 " + g["개별평가"].astype(str)
            else:
                col = next((c for c in NAME_COLS if c in g.columns), None)
                if col:
                    key = g[col].astype(object)
                    if "REMARK" in g.columns:  # VWorld: 이름이 비면 비고를 쓴다
                        key = key.where(key.notna(), g["REMARK"].astype(object))
                    key = key.fillna("(이름 없음)").astype(str)
                else:
                    key = pd.Series("(이름 속성 없음)", index=g.index)
            for k, sub in g.groupby(key):
                rows.append({"자료": d.name, "항목": k, "개수": len(sub),
                             "종로구안_면적㎡": round(sub["면적"].sum()) if poly else None,
                             "종로구안_길이m": None if poly else round(sub["길이"].sum())})
            if "ATRB_SE" in g.columns and poly:
                big = g["LCLAS_CL"].map(names).fillna(g["LCLAS_CL"]).astype(str)
                kind = g["ATRB_SE"].map(names).fillna(g["ATRB_SE"]).astype(str)
                for (b, k), sub in g.groupby([big, kind]):
                    kinds.append({"자료": d.name, "대분류": b, "종류": k, "개수": len(sub),
                                  "종로구안_면적㎡": round(sub["면적"].sum())})
            print(f"{d.name}: {g.shape[0]}개, 항목 {key.nunique()}종")
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"{GU}_규제목록.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(kinds).to_csv(OUT / f"{GU}_규제종류.csv", index=False, encoding="utf-8-sig")
    print(f"-> {OUT / f'{GU}_규제목록.csv'} ({len(df)}행), {GU}_규제종류.csv ({len(kinds)}행)")


if __name__ == "__main__":
    main()
