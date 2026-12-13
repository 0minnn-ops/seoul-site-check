"""서울 전역 확장(2026-12-10): 구 하나(또는 여러 개)를 원자료 → 가공자료 → 앱 자료(데이터/<구코드>.js)까지 차례로 만든다.

주제 폴더에서 실행:
  python _스크립트/run_gu_pipeline.py 11140              # 중구
  python _스크립트/run_gu_pipeline.py 11140,11170 --wait  # 수집(collect_seoul_all.py)이 끝나기를 기다렸다가
  python _스크립트/run_gu_pipeline.py 11140 --from build  # 중간 단계부터
단계(앞 단계 결과를 뒤 단계가 씀):
  bnd 경계 → zones 서울플랜+ 구역 → ind 지표(C · O · 필지) → sub 세부 항목 → elev 지반고 → dens 밀도 상한 · 획지
  → dens2 밀도(대지 단위) → dup 지구단위 세부 → price 공시지가 표 → bv 건물 추정가 → bldg 건물 윤곽(VWorld WFS 받기 · 합치기) → build 앱 자료
기록: 가공자료/구별/_진행.log (구 · 단계 · 걸린 시간 · 실패하면 마지막 오류 줄)
"""
import os, subprocess, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from seoul_gu import NAMES

S = pathlib.Path(__file__).parent
STEPS = [
    ("bnd", ["-c", "import sys; sys.path.insert(0, '_스크립트'); import jongno_inventory as ji; ji.boundary()"]),
    ("zones", [str(S / "support_inventory.py")]),
    ("ind", [str(S / "compute_indicators.py")]),
    ("sub", [str(S / "compute_subitems_v02.py")]),
    ("elev", [str(S / "compute_elevation.py")]),
    ("dens", [str(S / "compute_density.py")]),
    ("dens2", [str(S / "compute_density_v02.py")]),
    ("dup", [str(S / "compute_districtplan_detail.py")]),
    ("price", [str(S / "collect_landprice.py"), "make"]),
    ("bv", [str(S / "compute_building_value.py")]),
    ("bldg", [str(S / "collect_buildings.py"), "run"]),
    ("bldg2", [str(S / "collect_buildings.py"), "make"]),
    ("build", [str(S / "build_app_live_v06.py")]),
]
LOG = pathlib.Path("가공자료/구별/_진행.log")
RAW = pathlib.Path("원자료")


def collected(gu):
    """건축HUB 3종 · 공시지가 수집이 이 구에서 끝났는지(_완료.txt 줄 수 = 법정동 수)"""
    n = len(list((RAW / "API_토지이용계획_서울" / gu).glob("*.csv.gz")))
    need = {"API_건축물대장_표제부_서울": n, "API_건축물대장_부속지번_서울": n, "API_건축인허가_기본개요_서울": n, "API_개별공시지가_서울": 2 * n}
    for d, k in need.items():
        f = RAW / d / gu / "_완료.txt"
        if not f.exists() or len(f.read_text(encoding="utf-8").split()) < k:
            return False
    return True


def log(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{time.strftime('%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def run(gu, start=None):
    on = start is None
    t0 = time.time()
    for name, args in STEPS:
        on = on or name == start
        if not on:
            continue
        t = time.time()
        r = subprocess.run([sys.executable, *args], env={**os.environ, "GU": gu, "PYTHONIOENCODING": "utf-8"},
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            err = [l for l in r.stderr.strip().splitlines() if l.strip()][-3:]
            log(f"{gu} {NAMES[gu]} {name} 실패 {time.time() - t:.0f}초 | " + " / ".join(err)[:600])
            return False
        last = (r.stdout.strip().splitlines() or [""])[-1][:160]
        log(f"{gu} {NAMES[gu]} {name} {time.time() - t:.0f}초 | {last}")
    log(f"{gu} {NAMES[gu]} 끝 {time.time() - t0:.0f}초")
    return True


if __name__ == "__main__":
    gus = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else [g for g in NAMES if g != "11110"]
    start = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else None
    wait = "--wait" in sys.argv
    fail = []
    for gu in gus:
        while wait and not collected(gu):
            time.sleep(60)
        if not run(gu, start):
            fail.append(gu)
    log(f"묶음 끝 · 실패: {', '.join(NAMES[g] for g in fail) or '없음'}")
    sys.exit(1 if fail else 0)
