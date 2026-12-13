"""서울 전역 확장(2026-12-09~10): 구 코드 하나로 원자료 · 가공자료 경로를 정한다.

환경변수 GU(시군구 코드 5자리)로 구를 고른다. 없으면 종로구(11110).
  PowerShell:  $env:GU="11140"; python _스크립트/compute_xxx.py
  bash:        GU=11140 python _스크립트/compute_xxx.py

경로 규칙
  - 종로구는 지금까지의 경로를 그대로 쓴다: 원자료/API_<자료>_종로구/, 가공자료/종로구_<이름>
  - 다른 구: 원자료/API_<자료>_서울/<구코드>/, 가공자료/구별/<구이름>/<구이름>_<이름>
법정동 목록은 서울 토지이용계획 수집 결과(원자료/API_토지이용계획_서울/<구코드>/<법정동10자리>.csv.gz)에서 뽑는다.
"""
import os, pathlib

NAMES = {"11110": "종로구", "11140": "중구", "11170": "용산구", "11200": "성동구", "11215": "광진구", "11230": "동대문구",
         "11260": "중랑구", "11290": "성북구", "11305": "강북구", "11320": "도봉구", "11350": "노원구", "11380": "은평구",
         "11410": "서대문구", "11440": "마포구", "11470": "양천구", "11500": "강서구", "11530": "구로구", "11545": "금천구",
         "11560": "영등포구", "11590": "동작구", "11620": "관악구", "11650": "서초구", "11680": "강남구", "11710": "송파구",
         "11740": "강동구"}
GU = os.environ.get("GU", "11110")
assert GU in NAMES, f"모르는 구 코드: {GU}"
NAME = NAMES[GU]
JONGNO = GU == "11110"
RAW, GD = pathlib.Path("원자료"), pathlib.Path("가공자료")


def raw(kind):
    """kind = 'API_건축물대장_표제부' 등 → 이 구의 원자료 폴더"""
    return RAW / f"{kind}_종로구" if JONGNO else RAW / f"{kind}_서울" / GU


def gd(name, make=True):
    """name = '필지지표_v2.gpkg' 등 → 이 구의 가공자료 파일 경로"""
    if JONGNO:
        return GD / f"종로구_{name}"
    d = GD / "구별" / NAME
    if make:
        d.mkdir(parents=True, exist_ok=True)
    return d / f"{NAME}_{name}"


def dongs10():
    """이 구의 법정동 10자리 코드(정렬)"""
    return sorted(p.name[:10] for p in (RAW / "API_토지이용계획_서울" / GU).glob("*.csv.gz"))


def item_table():
    """항목 이름 · 강도 · 규정 값 표: 종로구 = 손으로 정리한 v2, 다른 구 = v2 + 서울 다른 구에만 있는 항목(make_seoul_tables.py)"""
    return GD / ("세분화_항목표_v2.csv" if JONGNO else "세분화_항목표_서울_v1.csv")


def lu_table():
    """토지이용계획 코드 → 이름 · 묶음 · 설명: 종로구 = v1, 다른 구 = v1 + 서울 다른 구에만 있는 코드(make_seoul_tables.py)"""
    return GD / ("토지이용계획_항목설명_v1.csv" if JONGNO else "토지이용계획_항목설명_서울_v1.csv")
