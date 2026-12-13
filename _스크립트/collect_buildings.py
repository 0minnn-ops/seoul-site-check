"""VWorld GIS건물통합정보 WFS로 종로구 건물 윤곽 + 건축물대장 속성을 받는다. (2026-12-09, 앱 '건물 연혁' 지도를 건물 단위로)

주제 폴더에서 실행:
  python _스크립트/collect_buildings.py run     # 법정동 단위로 받기 (끊기면 이어서)
  python _스크립트/collect_buildings.py make    # 합치기 → 가공자료/종로구_건물윤곽_v1.gpkg

- API: https://api.vworld.kr/ned/wfs/getBldgisSpceWFS (브이월드 부동산 개방데이터 'GIS건물통합WFS조회')
  typename=dt_d010, output=application/json, srsName=EPSG:5186, pnu=법정동 10자리 → 그 동 건물(한 번에 최대 1,000)
  startIndex는 무시됨(둘째 쪽도 같은 1,000건) → 첫 쪽이 1,000건으로 꽉 차면 동 범위(bbox, x, y 순)를 4등분해 가며 받고 그 동 pnu만 남김
  (pnu와 bbox를 같이 주면 bbox가 무시되므로 범위 요청에는 pnu를 넣지 않음)
- GIS건물통합정보 = 연속지적 기반 건물 도형 + 세움터 건축물대장 속성(건물 단위). 대장이 없는 건물도 도형은 있고 속성이 비어 있음.
- 주요 칸: gis_idntfc_no(GIS건물통합식별번호) · pnu · use_confm_de(사용승인일) · buld_prpos_code(건물용도코드) · ground_floor_co(지상층수)
  · buld_nm · dong_nm · totar(연면적) · buld_idntfc_no(건축물대장 식별번호) · violt_bild(위반건축물)

인증키: ~/.config/vworld_key.txt, 등록 URL: ~/.config/vworld_domain.txt (키는 화면·파일에 남기지 않는다)
결과: 원자료/API_GIS건물통합정보_종로구/<법정동10자리>.geojson, _완료.txt
"""
import json, pathlib, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구)

URL = "https://api.vworld.kr/ned/wfs/getBldgisSpceWFS"
OUT = sg.raw("API_GIS건물통합정보")
CONF = pathlib.Path.home() / ".config"
PAGE = 1000


def creds():
    return ((CONF / "vworld_key.txt").read_text(encoding="ascii").strip(),
            (CONF / "vworld_domain.txt").read_text(encoding="utf-8").strip())


def dongs():
    if not sg.JONGNO:
        return sg.dongs10()
    import pyogrio
    p = pyogrio.read_dataframe("가공자료/종로구_필지지표_v2.gpkg", columns=["pnu"], read_geometry=False)
    return sorted(set(p["pnu"].astype(str).str[:10]))


class TooMany(Exception):
    """pnu 조건으로는 2,000건(1,000 × 2쪽)까지만 받을 수 있음 → 범위(bbox)로 나눠 받기"""


def call(dong, start, k, d, tries=6, bbox=None):
    prm = {"bbox": ",".join(f"{v:.1f}" for v in bbox)} if bbox else {"pnu": dong, "startIndex": start}
    q = urllib.parse.urlencode({"key": k, "domain": d, "typename": "dt_d010", "output": "application/json", "srsName": "EPSG:5186",
                                "maxFeatures": PAGE, **prm})
    for i in range(tries):
        try:
            with urllib.request.urlopen(f"{URL}?{q}", timeout=120) as r:
                if "serviceNotice" in r.geturl():
                    raise SystemExit("브이월드 점검 중 — 나중에 다시 돌리면 이어서 받는다")
                b = r.read().decode("utf-8", "replace")
            if b.lstrip().startswith("{"):
                return json.loads(b)["features"]
            m = re.search(r'code="([^"]+)"', b)
            code = m.group(1) if m else "?"
            if code in ("INCORRECT_KEY", "INVALID_KEY", "LIMIT_EXCEEDED", "UNREGISTERED_DOMAIN"):
                raise SystemExit(f"중단(인증 · 한도): {code}")
            if code == "INVALID_RANGE" and start >= 2 * PAGE:
                raise TooMany()
            raise RuntimeError(f"응답 오류 {code}")
        except (SystemExit, TooMany):
            raise
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"{dong} {start} 요청 실패: {type(e).__name__} {e}".replace(k, "<KEY>")) from None
            time.sleep(min(3 * 2 ** i, 60))


def dong_bbox(dong):
    import pyogrio
    p = pyogrio.read_dataframe(sg.gd("필지지표_v2.gpkg"), columns=["pnu"])
    x0, y0, x1, y1 = p[p["pnu"].astype(str).str[:10] == dong].to_crs(5186).total_bounds
    return (x0 - 30, y0 - 30, x1 + 30, y1 + 30)


def run():
    k, d = creds()
    OUT.mkdir(parents=True, exist_ok=True)
    done_p = OUT / "_완료.txt"
    done = set(done_p.read_text(encoding="utf-8").split()) if done_p.exists() else set()
    ds = [x for x in dongs() if x not in done]
    print(f"법정동 {len(ds)}곳 받기", flush=True)
    for dong in ds:
        feats, seen, start, dup = [], set(), 0, 0
        def add(f):
            nonlocal dup
            for x in f:
                key = x["properties"].get("gis_idntfc_no") or x.get("id")
                if key in seen:
                    dup += 1
                    continue
                seen.add(key)
                feats.append({"type": "Feature", "geometry": x["geometry"], "properties": x["properties"]})
        try:
            while True:
                f = call(dong, start, k, d)
                if len(f) >= PAGE:
                    raise TooMany()  # startIndex가 무시되므로 다음 쪽을 받을 수 없음
                add(f)
                if len(f) < PAGE:
                    break
                start += PAGE
                time.sleep(0.2)
        except TooMany:
            # 2,000건이 넘는 동: 동 범위를 4등분해 가며 받고(1,000건이 꽉 차면 다시 4등분), 이 동 pnu인 건물만 남김
            feats, seen, dup, nq = [], set(), 0, 0
            stack = [dong_bbox(dong)]
            while stack:
                b = stack.pop()
                f = call(dong, 0, k, d, bbox=b)
                nq += 1
                if len(f) >= PAGE:
                    mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                    stack += [(b[0], b[1], mx, my), (mx, b[1], b[2], my), (b[0], my, mx, b[3]), (mx, my, b[2], b[3])]
                    continue
                add([x for x in f if str(x["properties"].get("pnu") or "").startswith(dong)])
                time.sleep(0.2)
            dup = 0
            print(f"  {dong}: 2,000건 넘어 범위로 나눠 받음(요청 {nq}번)", flush=True)
        (OUT / f"{dong}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False), encoding="utf-8")
        with open(done_p, "a", encoding="utf-8") as fh:
            fh.write(dong + "\n")
        print(f"{dong}: 건물 {len(feats):,}{f' (겹친 {dup}건 뺌)' if dup else ''}", flush=True)
        time.sleep(0.2)


def make():
    import geopandas as gpd, pandas as pd
    parts = [gpd.read_file(f) for f in sorted(OUT.glob("*.geojson"))]
    for x in parts:  # 동마다 날짜 칸이 날짜 · 글 · 시간 간격으로 다르게 읽힐 수 있음 → 글로 맞춤(앱은 앞 10자리만 씀)
        for c in x.columns:
            if c != "geometry" and (pd.api.types.is_datetime64_any_dtype(x[c]) or pd.api.types.is_timedelta64_dtype(x[c])):
                x[c] = x[c].astype(str).where(x[c].notna(), None)
    g = pd.concat([x for x in parts if len(x)], ignore_index=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs=5186).drop_duplicates("gis_idntfc_no")
    g.to_file(sg.gd("건물윤곽_v1.gpkg"), driver="GPKG")
    print(f"건물 {len(g):,} · 사용승인일 있음 {g['use_confm_de'].notna().sum():,} → {sg.gd('건물윤곽_v1.gpkg')}")


if __name__ == "__main__":
    {"run": run, "make": make}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
