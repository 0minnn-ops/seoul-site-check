"""건축HUB API(공공데이터포털)로 종로구 건축인허가 기본개요와 건축물대장 표제부를 받는다.

주제 폴더에서 실행:
  python _스크립트/collect_archhub.py test     # 법정동 1곳, 1쪽만 시험
  python _스크립트/collect_archhub.py pms      # 건축인허가 기본개요 (getApBasisOulnInfo)
  python _스크립트/collect_archhub.py title    # 건축물대장 표제부 (getBrTitleInfo)
  python _스크립트/collect_archhub.py atch     # 건축물대장 부속지번 (getBrAtchJibunInfo, 2026-12-09 추가)
                                               #  건물이 여러 필지에 걸치면 표제부는 대표 지번만 적음 → 나머지 필지(atchBun · atchJi)를 여기서 받음

인증키: 환경변수 DATA_GO_KR_KEY, 없으면 ~/.config/datagokr_key.txt (Decoding 키).
키는 화면·파일에 남기지 않는다. 오류 메시지에도 요청 주소를 찍지 않는다.
법정동 목록: 가공자료/종로구_법정동코드.csv (연속지적도 PNU에서 뽑음).
결과: 원자료/API_<이름>_종로구/<법정동코드>.jsonl (한 줄에 레코드 하나), 진행 기록 _완료.txt
이미 끝난 법정동은 건너뛰므로 끊겨도 다시 돌리면 이어서 받는다.
"""
import csv, json, os, sys, time, pathlib, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구)

SIGUNGU = sg.GU
BASE = "https://apis.data.go.kr/1613000"
OPS = {
    "pms": ("ArchPmsHubService/getApBasisOulnInfo", sg.raw("API_건축인허가_기본개요")),
    "title": ("BldRgstHubService/getBrTitleInfo", sg.raw("API_건축물대장_표제부")),
    "atch": ("BldRgstHubService/getBrAtchJibunInfo", sg.raw("API_건축물대장_부속지번")),
}
ROWS = 50  # 100이면 빈 응답이 잦다


def key():
    k = os.environ.get("DATA_GO_KR_KEY")
    if not k:
        p = pathlib.Path.home() / ".config" / "datagokr_key.txt"
        k = p.read_text(encoding="ascii").strip() if p.exists() else ""
    if not k:
        raise SystemExit("인증키가 없습니다: DATA_GO_KR_KEY 또는 ~/.config/datagokr_key.txt")
    return urllib.parse.unquote(k)  # Encoding 키를 넣었어도 동작하게


def call(op, bjdong, page, k, tries=10):
    q = urllib.parse.urlencode({"serviceKey": k, "sigunguCd": SIGUNGU, "bjdongCd": bjdong,
                                "numOfRows": ROWS, "pageNo": page, "_type": "json"})
    for i in range(tries):
        try:
            req = urllib.request.Request(f"{BASE}/{op}?{q}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read().decode("utf-8-sig", "replace").strip()
            if not raw:  # 게이트웨이가 가끔 빈 200을 준다. 잠시 뒤 다시
                if i == tries - 1:
                    raise RuntimeError(f"빈 응답 {tries}회 ({bjdong} {page}쪽)")
                time.sleep(min(5 * (i + 1), 30))
                continue
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                # 키 오류 등은 XML로 온다. 키는 지우고 앞부분만 한 줄로 남긴다
                msg = " ".join(raw.replace(k, "<KEY>").split())[:300]
                raise RuntimeError(f"JSON 아님: {msg}")
        except RuntimeError:
            raise
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace").replace(k, "<KEY>")[:300]
            if e.code < 500 or i == tries - 1:
                raise RuntimeError(f"HTTP {e.code}: {body}") from None
            time.sleep(2 * (i + 1))
        except Exception as e:
            if i == tries - 1:
                raise RuntimeError(f"요청 실패: {type(e).__name__}") from None
            time.sleep(2 * (i + 1))


def items_of(resp):
    body = resp.get("response", {})
    head = body.get("header", {})
    if head.get("resultCode") not in ("00", "000"):
        raise RuntimeError(f"API 오류 {head.get('resultCode')}: {head.get('resultMsg')}")
    b = body.get("body", {})
    total = int(b.get("totalCount") or 0)
    it = (b.get("items") or {})
    it = it.get("item", []) if isinstance(it, dict) else []
    if isinstance(it, dict):
        it = [it]
    return total, it


def dongs():
    if not sg.JONGNO:
        return [(c[5:], "") for c in sg.dongs10()]
    with open("가공자료/종로구_법정동코드.csv", encoding="utf-8-sig") as fh:
        return [(r["법정동코드"], r["법정동"]) for r in csv.DictReader(fh)]


def run(which):
    op, folder = OPS[which]
    out = folder
    out.mkdir(parents=True, exist_ok=True)
    done_path = out / "_완료.txt"
    done = set(done_path.read_text(encoding="utf-8").split()) if done_path.exists() else set()
    k = key()
    grand = 0
    for code, name in dongs():
        if code in done:
            continue
        page, got, recs = 1, 0, []
        while True:
            total, it = items_of(call(op, code, page, k))
            recs += it
            got += len(it)
            if got >= total or not it:
                break
            page += 1
            time.sleep(0.15)
        with open(out / f"{code}.jsonl", "w", encoding="utf-8") as fh:
            for r in recs:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        with open(done_path, "a", encoding="utf-8") as fh:
            fh.write(code + "\n")
        grand += len(recs)
        print(f"{code} {name}: {len(recs)}건 (총 {total})", flush=True)
        time.sleep(0.2)
    print(f"-> {out} 새로 받은 {grand}건")


def test():
    k = key()
    for which, (op, _) in OPS.items():
        total, it = items_of(call(op, "10100", 1, k))  # 청운동
        print(f"{which}: 청운동 총 {total}건, 1쪽 {len(it)}건, 속성 {len(it[0]) if it else 0}개")
        if it:
            print("   예:", {c: it[0].get(c) for c in list(it[0])[:12]})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    test() if cmd == "test" else run(cmd)
