"""서울 도로명 도로 구간 받기 · 지도 이름표 만들기 (2026-12-11, 사용자 요청: 지도에 도로 이름도)

1) run : VWorld 2D 데이터 API LT_L_SPRD(도로명주소 도로 구간, 속성 rn = 도로명)를 서울 범위 2.5 km 칸으로 받음
         → 원자료/VWorld_LT_L_SPRD_서울/<칸>.json (받은 칸은 건너뜀)
2) make: 도로명마다 선을 합쳐 이름표 자리(점 · 각도)를 뽑음 → ../../2026-12-09/부지진단_앱/데이터/도로명.js
         window.ROADS = [[이름, 등급, E, N, 각도(도)], ...]  (EPSG:5186 정수 · 등급 0 = ○○대로, 1 = ○○로, 2 = ○○길)
         간격: 대로 500 m · 로 300 m · 길 150 m(선이 간격보다 짧으면 가운데 한 곳)

인증키: ~/.config/vworld_key.txt · 등록 URL: ~/.config/vworld_domain.txt (키는 화면 · 파일에 남기지 않음)
주제 폴더에서 실행: python _스크립트/collect_roadnames.py run · python _스크립트/collect_roadnames.py make
"""
import json, math, pathlib, sys, time, urllib.parse, urllib.request

RAW = pathlib.Path("원자료/VWorld_LT_L_SPRD_서울")
OUT = pathlib.Path("../../2026-12-09/부지진단_앱/데이터/도로명.js")
X0, Y1, WX, HY, T = 179191, 566864, 37200, 30600, 2500  # 서울 범위(EPSG:5186) · 칸 크기
CONF = pathlib.Path.home() / ".config"


def key():
    return (CONF / "vworld_key.txt").read_text(encoding="ascii").strip(), (CONF / "vworld_domain.txt").read_text(encoding="utf-8").strip()


def run():
    RAW.mkdir(parents=True, exist_ok=True)
    k, d = key()
    nx, ny = math.ceil(WX / T), math.ceil(HY / T)
    for iy in range(ny):
        for ix in range(nx):
            f = RAW / f"{ix:02d}_{iy:02d}.json"
            if f.exists():
                continue
            x0, y0 = X0 + ix * T, Y1 - (iy + 1) * T
            feats, page = [], 1
            while True:
                q = {"service": "data", "request": "GetFeature", "data": "LT_L_SPRD", "key": k, "domain": d, "size": "1000", "page": str(page),
                     "format": "json", "crs": "EPSG:5186", "geometry": "true", "attribute": "true", "geomFilter": f"BOX({x0},{y0},{x0 + T},{y0 + T})"}
                for t in range(4):
                    try:
                        r = json.loads(urllib.request.urlopen("https://api.vworld.kr/req/data?" + urllib.parse.urlencode(q), timeout=60).read())["response"]
                        break
                    except Exception as e:
                        if t == 3:
                            raise RuntimeError(f"{f.name} 요청 실패: {type(e).__name__}") from None
                        time.sleep(3)
                if r.get("status") == "NOT_FOUND":
                    break
                if r.get("status") != "OK":
                    raise RuntimeError(f"{f.name}: {r.get('status')} {(r.get('error') or {}).get('text', '')}")
                feats += [{"rn": x["properties"].get("rn"), "g": x["geometry"]} for x in r["result"]["featureCollection"]["features"]]
                if page >= int(r["page"]["total"]):
                    break
                page += 1
            f.write_text(json.dumps(feats, ensure_ascii=False), encoding="utf-8")
            print(f.name, len(feats), flush=True)


def make():
    from shapely.geometry import shape
    from shapely.ops import linemerge, unary_union
    by = {}
    for f in sorted(RAW.glob("*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            if x["rn"]:
                by.setdefault(x["rn"].strip(), []).append(shape(x["g"]))
    STEP = {0: 500, 1: 300, 2: 150}
    out = []
    for rn, gs in by.items():
        rank = 0 if rn.endswith("대로") else 1 if rn.endswith("로") else 2
        u = unary_union(gs)
        m = linemerge(u) if u.geom_type == "MultiLineString" else u
        for ln in (m.geoms if hasattr(m, "geoms") else [m]):
            L = ln.length
            if L < 40:
                continue
            step = STEP[rank]
            ds = [L / 2] if L < step else [step / 2 + i * step for i in range(int(L // step))]
            for s in ds:
                p, a, b = ln.interpolate(s), ln.interpolate(max(0, s - 15)), ln.interpolate(min(L, s + 15))
                ang = math.degrees(math.atan2(-(b.y - a.y), b.x - a.x))  # 화면 기준(y 아래로)
                if ang > 90: ang -= 180
                if ang < -90: ang += 180
                out.append([rn, rank, round(p.x), round(p.y), round(ang)])
    out.sort(key=lambda r: r[1])
    OUT.write_text("window.ROADS=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"도로명 {len(by):,}개 · 이름표 자리 {len(out):,} → {OUT} {OUT.stat().st_size / 1e6:.1f}MB")


if __name__ == "__main__":
    {"run": run, "make": make}[sys.argv[1]]()
