"""서울 전역 확장(2026-12-10): 구 단위 수집 스크립트를 종로구 밖 24개 구에 차례로 돌린다(끊기면 다시 돌리면 이어서).

주제 폴더에서 실행:
  python _스크립트/collect_seoul_all.py pms        # 건축인허가 기본개요   (collect_archhub.py pms)
  python _스크립트/collect_seoul_all.py title      # 건축물대장 표제부     (collect_archhub.py title)
  python _스크립트/collect_seoul_all.py atch       # 건축물대장 부속지번   (collect_archhub.py atch)
  python _스크립트/collect_seoul_all.py price      # 개별공시지가          (collect_landprice.py run)
  python _스크립트/collect_seoul_all.py bldg       # GIS건물통합정보       (collect_buildings.py run · 먼저 구별 필지 파일 필요)
구 하나가 실패하면 기록하고 다음 구로 넘어간다. 마지막에 실패한 구를 한 번 더 돌린다.
"""
import os, subprocess, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from seoul_gu import NAMES

JOBS = {"pms": ["collect_archhub.py", "pms"], "title": ["collect_archhub.py", "title"], "atch": ["collect_archhub.py", "atch"],
        "price": ["collect_landprice.py", "run"], "bldg": ["collect_buildings.py", "run"]}
job = sys.argv[1]
order = ["11140"] + [g for g in NAMES if g not in ("11110", "11140")]  # 중구 먼저(2단계 시험 구)
if len(sys.argv) > 2:
    order = sys.argv[2].split(",")


def one(gu):
    t = time.time()
    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent / JOBS[job][0]), JOBS[job][1]],
                       env={**os.environ, "GU": gu, "PYTHONIOENCODING": "utf-8"}, capture_output=True, text=True, encoding="utf-8")
    tail = (r.stdout.strip().splitlines() or [""])[-1][:120]
    err = (r.stderr.strip().splitlines() or [""])[-1][:200]
    ok = r.returncode == 0
    print(f"{time.strftime('%m-%d %H:%M:%S')} {job} {gu} {NAMES[gu]} {'완료' if ok else '실패'} {time.time() - t:.0f}초 | {tail if ok else err}", flush=True)
    return ok, err


fail = []
for gu in order:
    ok, err = one(gu)
    if not ok:
        fail.append(gu)
        if any(x in err for x in ("LIMIT", "한도", "인증")):
            print("한도 · 인증 문제로 멈춤 — 나중에 다시 돌리면 이어서 받음", flush=True)
            sys.exit(2)
for gu in list(fail):
    time.sleep(60)
    if one(gu)[0]:
        fail.remove(gu)
print(f"{job} 끝 · 실패한 구: {', '.join(NAMES[g] for g in fail) or '없음'}", flush=True)
sys.exit(1 if fail else 0)
