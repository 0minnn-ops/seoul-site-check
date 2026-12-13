"""밀도(건폐율 · 용적률)와 지구단위계획 획지: 필지마다 법정 상한 · 현재 이용 · 남은 여유, 획지별 결정값 · 용도. (2026-12-02 · 샘플)

상한(적용 순서)
  1) 지구단위계획 획지(토지이음 UQ162 build_des): 건폐율, 용적률 = 허용 → 없으면 기준 (상한용적률은 산식 글이라 따로 보임)
  2) 용도지역(서울시 도시계획조례, 세분화_항목표_v2): 서울도심(4대문 안) 상업지역은 용적률_역사도심
현재(건축물대장 표제부, 필지 = PNU)
  - 대장에 적힌 건폐율 · 용적률(0보다 큰 것 중 최댓값)이 있으면 그 값('대장')
  - 없으면 Σ건축면적 / 필지면적, Σ용적률산정연면적(없으면 연면적) / 필지면적('계산' · 연면적이면 지하 포함이라 크게 나올 수 있음)
여유 = 상한 − 현재(음수면 이미 넘음 · 기존 건축물이거나 완화 · 대장 오류)

UQ162 build_des 칸 순서(값으로 확인): 상한용적률(산식);기준용적률;허용용적률;최고높이;(비움);건폐율
UQ162 build_use '/' 칸: 0 불허 · 1 권장 · 2 지정 · 3 허용 (코드 뜻 = CSV KP_DSPL_*_PPOS, psts_dgm_no = 구역 번호)

주제 폴더에서 실행:
  python _스크립트/compute_density.py
입력: 원자료/토지이음_지구단위계획구역_20261111(SHP/서울 · CSV/풀림), 가공자료/종로구_필지지표_v2.gpkg, 가공자료/종로구_필지세부_v2.csv,
      가공자료/세분화_항목표_v2.csv, 원자료/API_건축물대장_표제부_종로구
출력: 가공자료/종로구_필지밀도_v1.csv, 가공자료/종로구_지구단위획지_v1.gpkg, 가공자료/종로구_지구단위용도_v1.json
"""
import glob, json, pathlib, re, warnings
import numpy as np
import pandas as pd
import geopandas as gpd
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

warnings.filterwarnings("ignore")
RAW, OUT = pathlib.Path("원자료"), pathlib.Path("가공자료")
DUP = RAW / "토지이음_지구단위계획구역_20261111"
PCT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
ROAD = ("도", "천", "구")


def pct(s):
    m = PCT.search(s or "")
    return float(m.group(1)) if m else np.nan


def lots(bnd5174):
    z = gpd.read_file(DUP / "SHP/서울/KLIP_C_UQ161.shp", encoding="cp949").set_crs(5174, allow_override=True)
    z = z[z.intersects(bnd5174) & (z.intersection(bnd5174).area > 0.5 * z.area)]
    print("  번호가 비어 획지와 이을 수 없는 구역:", sorted(z.loc[z["present_sn"].isna(), "remark"].fillna(z["alias"]).dropna().unique().tolist()))
    z = z[z["present_sn"].notna()].drop_duplicates("present_sn")
    nm = lambda r: next((str(x).strip() for x in (r["remark"], r["alias"]) if isinstance(x, str) and x.strip()), r["present_sn"])
    zname = {r["present_sn"]: nm(r) for _, r in z.iterrows()}
    # 이름이 비어 번호만 남는 구역은 서울 열린데이터 OA-21161(같은 PRESENT_SN)의 DGM_NM으로 채움
    import sys; sys.path.insert(0, str(pathlib.Path(__file__).parent))
    import compute_indicators as ci, jongno_inventory as ji
    oa = ji.read_layer(ci.shp("OA-21161")); oan = dict(zip(oa["PRESENT_SN"], oa["DGM_NM"].astype(str).str.strip(" ?")))
    zname = {k: (oan.get(k, v) if v == k else v) for k, v in zname.items() if isinstance(k, str)}
    h = gpd.read_file(DUP / "SHP/서울/KLIP_C_UQ162.shp", encoding="cp949").set_crs(5174, allow_override=True)
    h = h[h["present_sn"].isin(zname)].copy()
    d = h["build_des"].fillna("").str.split(";", expand=True).reindex(columns=range(6)).fillna("")
    h["상한글"], h["기준글"], h["허용글"], h["높이"], h["건폐글"] = d[0].str.strip(), d[1].str.strip(), d[2].str.strip(), d[3].str.strip(), d[5].str.strip()
    h["기준"], h["허용"], h["건폐"] = h["기준글"].map(pct), h["허용글"].map(pct), h["건폐글"].map(pct)
    u = h["build_use"].fillna("").str.split("/", expand=True).reindex(columns=range(5)).fillna("")
    h["불허"], h["권장"], h["지정"], h["허용용도"] = u[0].str.strip(), u[1].str.strip(), u[2].str.strip(), u[3].str.strip()
    h["구역"] = h["present_sn"].map(zname)
    h["개발규모"] = h["dev_scale"].fillna("").str.strip("/ ")
    # 용도 코드 → 글(구역 번호 + 코드)
    uses = {}
    for t, c, k in [("NPMS", "npms", "불허"), ("RCMD", "rcmd", "권장"), ("APNM", "apnm", "지정"), ("PMSN", "pmsn", "허용용도")]:
        df = pd.read_csv(DUP / f"CSV/풀림/KP_DSPL_{t}_PPOS.csv", encoding="cp949", dtype=str, on_bad_lines="skip").fillna("")
        df = df[df["psts_dgm_no"].isin(zname)]
        for ps, code, dc in zip(df["psts_dgm_no"], df[f"{c}_ppos_ty_stcd"].str.strip(), df["ppos_dc"]):
            key = f"{ps}|{k}|{code}"
            uses[key] = (uses.get(key, "") + "\n" + dc.strip().strip("'")).strip()
    keep = ["present_sn", "구역", "restrict_n", "상한글", "기준글", "허용글", "기준", "허용", "높이", "건폐글", "건폐",
            "불허", "권장", "지정", "허용용도", "개발규모", "build_des", "build_use", "geometry"]
    return h[keep].to_crs(5186).reset_index(drop=True), uses, zname


def current(p):
    """건축물대장 표제부 → 필지별 현재 건폐율 · 용적률"""
    agg = {}
    for f in glob.glob(str(sg.raw("API_건축물대장_표제부") / "*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            for it in (r.get("items") or [r]):
                if not isinstance(it, dict):
                    continue
                try:
                    pnu = sg.GU + it["bjdongCd"] + ("2" if str(it.get("platGbCd")) == "1" else "1") + \
                        str(int(it["bun"])).zfill(4) + str(int(it["ji"])).zfill(4)
                except (KeyError, TypeError, ValueError):
                    continue
                a = agg.setdefault(pnu, {"bc": 0.0, "vl": 0.0, "arch": 0.0, "vla": 0.0, "tot": 0.0})
                g = lambda k: float(it.get(k) or 0)
                a["bc"], a["vl"] = max(a["bc"], g("bcRat")), max(a["vl"], g("vlRat"))
                a["arch"] += g("archArea"); a["vla"] += g("vlRatEstmTotArea"); a["tot"] += g("totArea")
    bc, vl, src = [], [], []
    for pnu, area in zip(p["pnu"], p["면적"]):
        a = agg.get(pnu)
        if not a:
            bc.append(np.nan); vl.append(np.nan); src.append("대장 없음"); continue
        if a["bc"] > 0 or a["vl"] > 0:
            bc.append(a["bc"] or np.nan); vl.append(a["vl"] or np.nan); src.append("대장"); continue
        ar = max(float(area), 1.0)
        b = a["arch"] / ar * 100 if a["arch"] > 0 else np.nan
        v = (a["vla"] or a["tot"]) / ar * 100 if (a["vla"] or a["tot"]) > 0 else np.nan
        bc.append(b); vl.append(v); src.append("계산" + ("(연면적)" if not a["vla"] else ""))
    return np.round(bc, 1), np.round(vl, 1), src


def main():
    p = gpd.read_file(sg.gd("필지지표_v2.gpkg"))[["pnu", "면적", "지목", "geometry"]].to_crs(5186)
    sub = pd.read_csv(sg.gd("필지세부_v2.csv"), encoding="utf-8-sig", dtype={"pnu": str}, keep_default_na=False)
    assert (sub["pnu"].to_numpy() == p["pnu"].to_numpy()).all()
    tab = pd.read_csv(sg.item_table(), encoding="utf-8-sig", dtype=str, keep_default_na=False).set_index("key")
    bnd = gpd.read_file(sg.gd("경계_지적도기준.gpkg")).to_crs(5174).geometry.union_all()

    h, uses, zname = lots(bnd)
    print(f"지구단위계획 구역 {len(zname)}곳 · 획지 {len(h):,}개(구역 {h['present_sn'].nunique()}곳) · 허용 {h['허용'].notna().sum():,} · 기준 {h['기준'].notna().sum():,} · 건폐 {h['건폐'].notna().sum():,}")

    # 필지 × 획지: 가장 많이 겹친 획지(필지 면적의 30% 이상)
    tmp = gpd.GeoDataFrame({"i": np.arange(len(p)), "a": np.maximum(p.area.to_numpy(), 1e-6)}, geometry=p.geometry.values, crs=5186)
    lg = gpd.GeoDataFrame({"lot": np.arange(len(h))}, geometry=h.geometry.make_valid().buffer(0).values, crs=5186)
    ov = gpd.overlay(tmp, lg, how="intersection", keep_geom_type=True)
    ov["r"] = ov.area / ov["a"]
    ov = ov.sort_values(["i", "r"], ascending=[True, False]).drop_duplicates("i")
    ov = ov[ov["r"] >= 0.3]
    lot = np.full(len(p), -1); lot[ov["i"].to_numpy()] = ov["lot"].to_numpy()

    # 용도지역(가장 많이 겹친 것) · 서울도심
    ycols = [c for c in sub.columns if c.startswith("r_용도지역/")]
    Y = sub[ycols].astype(float).to_numpy()
    yk = np.array([c[2:] for c in ycols])[Y.argmax(1)]
    yk = np.where(Y.max(1) > 0, yk, "")
    hist = (sub["r_역사도심/4대문 안"].astype(float).to_numpy() >= 0.05) if "r_역사도심/4대문 안" in sub else np.zeros(len(sub), bool)
    zbc = np.array([pct(tab.loc[k, "건폐율"]) if k else np.nan for k in yk])
    zfar = np.array([pct(tab.loc[k, "용적률_역사도심"] if (k and hc and tab.loc[k, "용적률_역사도심"]) else (tab.loc[k, "용적률"] if k else "")) for k, hc in zip(yk, hist)])

    lbc = np.where(lot >= 0, h["건폐"].to_numpy()[np.maximum(lot, 0)], np.nan)
    lfar = np.where(lot >= 0, h["허용"].fillna(h["기준"]).to_numpy()[np.maximum(lot, 0)], np.nan)
    cap_bc = np.where(~np.isnan(lbc), lbc, zbc)
    cap_far = np.where(~np.isnan(lfar), lfar, zfar)
    src_bc = np.where(~np.isnan(lbc), "지구단위 획지", np.where(~np.isnan(zbc), "용도지역", ""))
    src_far = np.where(~np.isnan(lfar), "지구단위 획지", np.where(~np.isnan(zfar), "용도지역" + np.where(hist & (zfar < np.array([pct(tab.loc[k, "용적률"]) if k else np.nan for k in yk])), "(서울도심)", ""), ""))

    nbc, nfar, nsrc = current(p)
    out = pd.DataFrame({"pnu": p["pnu"], "용도지역": [k.split("/", 1)[1] if k else "" for k in yk],
                        "상한_건폐율": cap_bc, "상한_건폐율_근거": src_bc, "상한_용적률": cap_far, "상한_용적률_근거": src_far,
                        "현재_건폐율": nbc, "현재_용적률": nfar, "현재_근거": nsrc,
                        "여유_건폐율": np.round(cap_bc - nbc, 1), "여유_용적률": np.round(cap_far - nfar, 1), "획지": lot})
    out.to_csv(sg.gd("필지밀도_v1.csv"), index=False, encoding="utf-8-sig")
    h.to_file(sg.gd("지구단위획지_v1.gpkg"), driver="GPKG")
    (sg.gd("지구단위용도_v1.json")).write_text(json.dumps({"구역": zname, "용도": uses}, ensure_ascii=False, indent=1), encoding="utf-8")

    land = ~p["지목"].isin(ROAD).to_numpy()
    o = out[land]
    print(f"필지 {len(p):,}(도로 등 뺀 {land.sum():,}) · 획지에 든 필지 {(o['획지'] >= 0).sum():,} · 상한 용적률 있음 {o['상한_용적률'].notna().sum():,}")
    print("현재 근거:", o["현재_근거"].value_counts().to_dict())
    print("상한 용적률 근거:", o["상한_용적률_근거"].value_counts().to_dict())
    print("여유 용적률(중앙값) %:", float(np.nanmedian(o["여유_용적률"])), "· 이미 넘음 필지:", int((o["여유_용적률"] < 0).sum()))
    print(f"→ {sg.gd('필지밀도_v1.csv')}, {sg.gd('지구단위획지_v1.gpkg')}")


if __name__ == "__main__":
    main()
