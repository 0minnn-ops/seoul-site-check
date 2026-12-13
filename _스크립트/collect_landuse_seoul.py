"""VWorld 토지이용계획 속성조회로 서울 모든 필지(약 89만 개)에 걸린 지역·지구를 받는다.

주제 폴더에서 실행 (geopandas/pyogrio가 있는 파이썬):
  python _스크립트/collect_landuse_seoul.py test       # 법정동 1곳으로 시험
  python _스크립트/collect_landuse_seoul.py run        # 전체 (법정동 단위로 저장, 끊기면 이어서)
  python _스크립트/collect_landuse_seoul.py summary    # 서울 지역·지구 종류 집계

종로구용(collect_landuse.py)과 다른 점
- 저장을 줄였다: 필지마다 원본 응답(JSON) 대신 'PNU, 코드, 포함/저촉/접함(1·2·3)'만
  법정동별 gzip CSV로 쓴다(종로구 원본 294MB → 서울 전체도 수백 MB 안쪽).
  코드 → 이름은 _코드표.json에 모은다. 걸린 것이 없는 필지는 코드를 비운 한 줄로 남긴다.
- 종로구(11110)는 이미 받은 원자료/API_토지이용계획_종로구/*.jsonl을 변환해 쓴다(다시 조회하지 않음).
- 서비스가 잠시 멈추면(연속 실패) 기다렸다가 다시 시도하고, 오래 멈추면 기록을 남기고 끝낸다.

인증키: ~/.config/vworld_key.txt, 등록 URL: ~/.config/vworld_domain.txt (키는 화면·파일에 남기지 않는다)
결과: 원자료/API_토지이용계획_서울/<시군구코드>/<법정동10자리>.csv.gz, _완료.txt, _코드표.json, _진행.log
"""
import csv, gzip, io, json, sys, time, pathlib, threading, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "https://api.vworld.kr/ned/data/getLandUseAttr"
OUT = pathlib.Path("원자료/API_토지이용계획_서울")
JONGNO = pathlib.Path("원자료/API_토지이용계획_종로구")
WORKERS = 4
CONF = pathlib.Path.home() / ".config"
FATAL = ("INCORRECT_KEY", "INVALID_KEY", "LIMIT_EXCEEDED", "UNREGISTERED_DOMAIN")
codebook, cb_lock = {}, threading.Lock()


class Fatal(Exception):
    pass


class Maintenance(Exception):
    """브이월드 점검 중이면 API가 JSON 대신 공지 페이지(serviceNotice.html)로 넘어간다
    (2026-11-27 18시 ~ 28일 0시 전체 점검 때 실제로 겪음)."""


def creds():
    return ((CONF / "vworld_key.txt").read_text(encoding="ascii").strip(),
            (CONF / "vworld_domain.txt").read_text(encoding="utf-8").strip())


def log(msg):
    line = time.strftime("%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(OUT / "_진행.log", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def parcels_by_dong():
    import pyogrio
    shp = next(pathlib.Path("원자료").glob("VWorld_연속지적도_서울/**/*.shp"))
    df = pyogrio.read_dataframe(shp, encoding="cp949", read_geometry=False, columns=["A1", "A7"])
    df = df[df["A1"].str.len() == 19]
    groups = {d: sorted(g["A1"]) for d, g in df.groupby(df["A1"].str[:10])}
    return dict(sorted(groups.items()))


def fetch(pnu, k, d, tries=6):
    items, page = [], 1
    while True:
        q = urllib.parse.urlencode({"key": k, "domain": d, "pnu": pnu, "format": "json",
                                    "numOfRows": 100, "pageNo": page})
        for i in range(tries):
            try:
                with urllib.request.urlopen(f"{URL}?{q}", timeout=30) as r:
                    if "serviceNotice" in r.geturl():
                        raise Maintenance()
                    j = json.loads(r.read().decode("utf-8", "replace"))
                lu = j.get("landUses", {})
                code = lu.get("resultCode")
                if code in FATAL:
                    raise Fatal(f"{code}: {lu.get('resultMsg')}")
                break
            except (Fatal, Maintenance):
                raise
            except Exception as e:
                if i == tries - 1:
                    raise RuntimeError(f"{pnu} 요청 실패: {type(e).__name__}") from None
                time.sleep(min(3 * 2 ** i, 60))
        f = lu.get("field") or []
        f = f if isinstance(f, list) else [f]
        items += f
        total = int(lu.get("totalCount") or len(items))
        if len(items) >= total or not f:
            return items
        page += 1


def rows_of(pnu, items):
    out = []
    for it in items:
        c = it.get("prposAreaDstrcCode")
        if not c:
            continue
        with cb_lock:
            codebook.setdefault(c, it.get("prposAreaDstrcCodeNm"))
        out.append((pnu, c, it.get("cnflcAt") or ""))
    return out or [(pnu, "", "")]


def write_dong(dong, rows, tries=8):
    """Windows에서 백신·색인이 파일을 잠깐 잡으면 열기가 실패한다(OSError 22, 2026-11-26 실제로 겪음).
    메모리에서 압축한 뒤 쓰고, 실패하면 잠시 쉬었다 다시 쓴다."""
    path = OUT / dong[:5] / f"{dong}.csv.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["pnu", "code", "cnflc"])
    w.writerows(rows)
    data = gzip.compress(buf.getvalue().encode("utf-8"))
    for i in range(tries):
        tmp = path.with_name(f"{dong}.{i}.part")
        try:
            tmp.write_bytes(data)
            tmp.replace(path)
            return
        except OSError as e:
            if i == tries - 1:
                raise
            log(f"{dong} 파일 쓰기 실패({e.errno}) → 다시 ({i + 1}/{tries})")
            time.sleep(2 * (i + 1))


def save_codebook():
    p = OUT / "_코드표.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    old.update(codebook)
    p.write_text(json.dumps(dict(sorted(old.items())), ensure_ascii=False, indent=0), encoding="utf-8")


def convert_jongno(groups, done):
    """종로구는 이미 받은 원본(jsonl)을 압축 형식으로 바꾼다."""
    n = 0
    for f in sorted(JONGNO.glob("*.jsonl")):
        dong = "11110" + f.stem
        if dong in done:
            continue
        rows = []
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            rows += rows_of(r["pnu"], r["items"])
        write_dong(dong, rows)
        mark_done(dong)
        done.add(dong)
        n += 1
    if n:
        save_codebook()
        log(f"종로구 {n}개 동은 기존 자료를 변환함")


def mark_done(dong):
    with open(OUT / "_완료.txt", "a", encoding="utf-8") as fh:
        fh.write(dong + "\n")


def keep_awake():
    """도는 동안 PC가 절전으로 들어가지 않게 한다(2026-11-27 새벽 절전으로 멈춘 일이 있음).
    이 프로그램이 끝나면 저절로 풀린다. 노트북 덮개를 닫는 것은 막지 못한다."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # CONTINUOUS | SYSTEM_REQUIRED


def wait_until_up(k, d, every=600, max_hours=24):
    """점검이 끝날 때까지 10분마다 확인한다."""
    log("브이월드 점검 중 → 풀릴 때까지 10분마다 확인")
    for _ in range(int(max_hours * 3600 / every)):
        time.sleep(every)
        try:
            fetch("1111010100100010000", k, d, tries=1)
            log("브이월드 다시 열림 → 이어서 받음")
            return True
        except (Maintenance, RuntimeError):
            pass
    return False


def run(limit_dongs=None):
    keep_awake()
    OUT.mkdir(parents=True, exist_ok=True)
    k, d = creds()
    groups = parcels_by_dong()
    done_p = OUT / "_완료.txt"
    done = set(done_p.read_text(encoding="utf-8").split()) if done_p.exists() else set()
    if limit_dongs is None:
        convert_jongno(groups, done)
    todo = [x for x in groups if x not in done]
    if limit_dongs:
        todo = todo[:limit_dongs]
    n_all = sum(len(groups[x]) for x in todo)
    log(f"시작: 법정동 {len(todo)}곳 · 필지 {n_all:,}개 남음 (전체 {len(groups)}곳 · {sum(map(len, groups.values())):,}개)")
    t0, n_done = time.time(), 0
    for i, dong in enumerate(todo, 1):
        pnus = groups[dong]
        attempt = 0
        while True:  # 서비스가 잠시 멈추면 기다렸다 다시
            try:
                with ThreadPoolExecutor(WORKERS) as ex:
                    res = list(ex.map(lambda p: (p, fetch(p, k, d)), pnus))
                break
            except Fatal as e:
                log(f"중단(인증 문제): {e}")
                save_codebook()
                return
            except Maintenance:
                if not wait_until_up(k, d):
                    log("점검이 24시간 넘게 이어져 멈춤. 다시 돌리면 여기서 이어진다")
                    save_codebook()
                    return
            except RuntimeError as e:
                attempt += 1
                if attempt > 6:
                    log(f"{dong}에서 계속 실패해 멈춤. 다시 돌리면 여기서 이어진다")
                    save_codebook()
                    return
                wait = 120 * attempt
                log(f"{dong} 실패({e}) → {wait}초 뒤 다시 ({attempt}/6)")
                time.sleep(wait)
        rows = [row for p, items in res for row in rows_of(p, items)]
        write_dong(dong, rows)
        mark_done(dong)
        n_done += len(pnus)
        el = time.time() - t0
        rate = n_done / el
        if i % 10 == 0 or i == len(todo):
            save_codebook()
        log(f"{dong} {len(pnus):,}필지 | {i}/{len(todo)}동 · {n_done:,}/{n_all:,}필지 · {rate:.1f}필지/초 · 남은 시간 약 {(n_all - n_done) / rate / 3600:.1f}시간")
    save_codebook()
    log("완료")


def summary():
    import pandas as pd
    names = json.loads((OUT / "_코드표.json").read_text(encoding="utf-8"))
    gu_names = {"11110": "종로구", "11140": "중구", "11170": "용산구", "11200": "성동구", "11215": "광진구",
                "11230": "동대문구", "11260": "중랑구", "11290": "성북구", "11305": "강북구", "11320": "도봉구",
                "11350": "노원구", "11380": "은평구", "11410": "서대문구", "11440": "마포구", "11470": "양천구",
                "11500": "강서구", "11530": "구로구", "11545": "금천구", "11560": "영등포구", "11590": "동작구",
                "11620": "관악구", "11650": "서초구", "11680": "강남구", "11710": "송파구", "11740": "강동구"}
    frames = [pd.read_csv(f, dtype=str) for f in sorted(OUT.glob("*/*.csv.gz"))]
    df = pd.concat(frames, ignore_index=True)
    n_parcel = df["pnu"].nunique()
    df = df.dropna(subset=["code"])
    df["gu"] = df["pnu"].str[:5].map(gu_names)
    g = df.groupby("code").agg(필지수=("pnu", "nunique"), 자치구수=("gu", "nunique")).reset_index()
    g["이름"] = g["code"].map(names)
    g["필지비율%"] = (g["필지수"] / n_parcel * 100).round(3)
    by_gu = df.groupby(["code", "gu"])["pnu"].nunique().unstack(fill_value=0)
    g = g.merge(by_gu, left_on="code", right_index=True).sort_values("필지수", ascending=False)
    out = pathlib.Path("가공자료/서울_토지이용계획_지역지구집계.csv")
    g.rename(columns={"code": "코드"}).to_csv(out, index=False, encoding="utf-8-sig")
    print(f"서울 필지 {n_parcel:,}개, 지역·지구 {len(g)}종 -> {out}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    if cmd == "test":
        run(limit_dongs=1)
    elif cmd == "run":
        run()
    elif cmd == "summary":
        summary()
