"""종로구 진단용 원자료를 서울 열린데이터광장에서 내려받는다 (2026-11-25).

주제 폴더(기말프로젝트_개발여건진단)에서 실행:
  python _스크립트/collect_regulations.py
자료마다 원자료/<OA번호>_<이름>/ 폴더에 최신 파일 1개를 받고,
원자료/수집목록.csv에 출처·파일·기준일을 적는다. 이미 받은 파일은 건너뛴다.
"""
import csv, sys, time, pathlib, datetime

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_od

ROOT = pathlib.Path("원자료")

# (OA번호, 폴더 이름, 구분)
DATASETS = [
    # 용도지역·지구·구역
    ("OA-21136", "용도지역", "제약"),
    ("OA-21127", "경관지구", "제약"),
    ("OA-21128", "고도지구", "제약"),
    ("OA-21140", "방화지구", "제약"),
    ("OA-21143", "보호지구", "제약"),
    ("OA-21165", "특정용도제한지구", "제약"),
    ("OA-21124", "개발진흥지구", "제약"),
    ("OA-21162", "취락지구", "제약"),
    ("OA-21133", "기타용도지구", "제약"),
    ("OA-21123", "개발제한구역", "제약"),
    ("OA-21135", "도시자연공원구역", "제약"),
    ("OA-21132", "기타용도구역", "제약"),
    # 지구단위계획·기타 도시관리계획
    ("OA-21161", "지구단위계획구역", "제약"),
    ("OA-21164", "특별계획구역", "제약"),
    ("OA-21125", "개발행위허가제한지역", "제약"),
    ("OA-20957", "의제처리구역", "제약"),
    ("OA-22900", "가로구역별최고높이", "제약"),
    # 국가유산·자연·재해
    ("OA-21137", "문화재지정구역", "제약"),
    ("OA-21138", "문화재지정구역_선형", "제약"),
    ("OA-21142", "보전산지", "제약"),
    ("OA-21126", "개별비오톱", "제약"),
    ("OA-21145", "비오톱유형평가도", "제약"),
    ("OA-15636", "침수흔적도", "제약"),
    ("OA-22241", "등고선", "지형"),
    # 도시계획시설
    ("OA-21134", "도시계획시설_도로", "시설"),
    ("OA-21129", "도시계획시설_공간시설", "시설"),
    ("OA-21130", "도시계획시설_교통시설_도로외", "시설"),
    ("OA-20961", "도시계획시설_공공문화체육시설", "시설"),
    ("OA-20962", "도시계획시설_방재시설", "시설"),
    ("OA-20960", "도시계획시설_유통공급시설", "시설"),
    ("OA-21141", "도시계획시설_보건위생시설", "시설"),
    ("OA-20964", "도시계획시설_환경기초시설", "시설"),
    # 지원사업(기회)
    ("OA-22712", "도시계획사업_서울플랜플러스", "기회"),
    ("OA-15506", "도시재생활성화지역", "기회"),
    ("OA-22856", "정비사업_추진현황", "기회"),
    ("OA-2744", "재정비촉진지구_통계", "기회"),
]


def main():
    ROOT.mkdir(exist_ok=True)
    log = ROOT / "수집목록.csv"
    done = set()
    if log.exists():
        with open(log, encoding="utf-8-sig") as fh:
            done = {r["OA"] for r in csv.DictReader(fh) if r["결과"] == "ok"}
    new = not log.exists()
    with open(log, "a", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["OA", "구분", "자료명", "파일", "용량MB", "포털수정일", "저장위치", "받은날", "결과"])
        for oa, folder, kind in DATASETS:
            if oa in done:
                print(f"{oa}: 이미 받음")
                continue
            try:
                d, f, target = seoul_od.get(oa, ROOT / f"{oa}_{folder}")
                w.writerow([oa, kind, d["name"], f["file"], f["mb"], f["date"],
                            target.as_posix(), datetime.date.today().isoformat(), "ok"])
            except BaseException as e:  # SystemExit 포함: 기록하고 계속
                print(f"{oa}: 실패 {e}")
                w.writerow([oa, kind, folder, "", "", "", "", datetime.date.today().isoformat(), f"실패: {e}"])
            fh.flush()
            time.sleep(4)  # 포털 부담을 줄이려고 쉬어 간다


if __name__ == "__main__":
    main()
