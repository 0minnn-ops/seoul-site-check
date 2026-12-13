"""2026-12-09 서울 전역 1단계: 자료를 앱 HTML 밖 데이터/<구코드>.js · 데이터/목록.js로 나눔(앱은 구를 골라 그 파일만 불러옴)
부지진단 앱(현재 출력 = 02_작업/2026-12-09/부지진단_앱/부지진단_앱_v10.html, 2026-12-09부터 · 그 전엔 앱_화면/부지진단_앱_v10.html, 2026-12-07부터 ·틀 app_template_v06.html에 사용자가 고친 v10 코드를 옮김)
2026-12-09 추가: ⑦ 용적률 여유 지도(#menu=gap) — 틀만 바꿈, 새 자료 없음. 상한 용적률(dens.cf) − 현재 용적률(dens.nf, 건축물대장) %p · × 필지 면적(㎡) · '높이 · 일조 · 건축선 반영'은 MS(덩어리) 연면적으로 상한을 대신함
  같은 날: 서울플랜+ 사업 구역 63곳 중 완료 단계(사업완료 · 준공 · 준공(일부) · 입주) 14곳을 뺌 — 지도 · 카드 · 진단 기회(r_O1~O3 · O 항목 · 정비 사업구역(사업 중))를 남은 49곳으로 다시 계산
  같은 날: ⑧ 건물 연혁을 건물 단위로 — 먼저 collect_buildings.py run · make(가공자료/종로구_건물윤곽_v1.gpkg, GIS건물통합정보) → A.BL(건물 윤곽 도형 · 사용승인일 · 필지)
  같은 날: ⑧ 건물 연혁 지도(#menu=age) — A.H(표제부 동별 허가 · 착공 · 사용승인, 건축인허가 기본개요) · P.ay(대표 건물 사용승인 연도) · P.ly(최근 사용승인 · 인허가 연도)
  같은 날: 밀도 입력을 v2로(먼저 collect_archhub.py atch → compute_density_v02.py) — 현재 용적률을 건물 대지(대표 지번 + 부속지번) 단위로, dens.rp(부속 → 대표) · dens.sc(대지 필지 수)
이전 설명 — 부지진단 앱 v06: v05 + 홈 화면 · 지도 메뉴 5개 · 용도지역 3D 규모 (2026-12-06, 피그마 'v2 · 서비스안' D1 홈 구성을 앱에 옮김)
  - 처음 열면 홈: 서비스 이름 '내 땅 정보 찾기' · 필지 검색 카드(예시 필지 · 지도에서 고르기) · 아래 정사각형 메뉴 타일 5개
  - 메뉴: ① 규제 · 지원 ② 용도지역 · 3D 규모 ③ 지구단위계획 ④ 높이 · 문화유산 ⑤ 정비 · 개발사업 (+ 지도 위 '개발 여건 진단')
  - 주소 뒤 #menu=reg|zone|dup|height|dev|diag 로 바로 열기, sel · preset · color가 있으면 홈을 건너뜀
  - 필지별 높이 제한(2026-12-06 추가): 고도지구 · 경관지구 · 7층이하(항목표 높이), 현상변경 허용기준 평지붕 높이, 지구단위계획 획지 높이 글
    → 가장 낮은 값 = 3D 층수 상한 · 층별 덩어리(massing.py: 대지 안의 공지 · 건축한계선 · 정북 일조 · 용적률) · 필지별 규정 전부(dens.hr, 낮은 순) = ④ 높이 · 문화유산 지도의 높이 카드(층수 = min(상한 용적률 ÷ 상한 건폐율, 층수 제한, 높이 제한 ÷ 3.0 m)) · 근거 이름도 담음

이전 설명(v05): 부지진단 앱 v05: v04 + 지구단위계획 지도 상세 (2026-12-06, 피그마 'D6 지구단위계획 지도' 시안을 앱에 옮김)
먼저: python _스크립트/compute_districtplan_detail.py (가공자료/종로구_지구단위시설_v1.gpkg · 종로구_필지_지구단위상세_v1.csv · 종로구_지구단위지침_v1.json)
  - '지구단위계획' 보기: 왼쪽 = 계획 선 · 구역 켜고 끄기(건축선 · 보행 · 차량 · 공동개발 · 획지 조정 · 공지, 범례 겸용 · 종로구 걸린 필지 수)
  - 지도 = 실제 선 · 구역 도형(건축한계선 · 지정선 · 벽면한계선 · 공공보행통로 · 차량출입불허구간 …) + 공동개발 묶음 필지 색
  - 오른쪽 획지 카드 = 획지 결정 + 이 필지에 걸린 선 · 구역(거리 · 길이) + 공동개발 묶음(함께 묶인 필지 · 합계 면적) + 건축 지침(배치 · 색채 · 형태 · 인센티브)

이전 설명(v04): 부지진단 앱 v04(샘플): v03 + 밀도 보기(건폐율 · 용적률 상한 · 현재 · 여유) · 지구단위계획 획지 보기 (2026-12-02)
먼저: python _스크립트/compute_density.py (가공자료/종로구_필지밀도_v1.csv · 종로구_지구단위획지_v1.gpkg · 종로구_지구단위용도_v1.json)

이전 설명(v03): '내 땅에 걸린 규제'를 빠짐없이 보여 준다. (2026-12-01, v02 = build_app_live_v02.py)
사용자 요청: 개발 가능 여부보다 '내 땅에 어떤 규제가 들어와 있는가'가 궁금하다. 등급이 나뉜 규제는 모든 등급을 보인다.
  - 오른쪽 패널 맨 위 = 이 필지에 걸린 규제 전부(묶음별, 등급 · 구역 이름, 겹침 % 또는 포함 · 저촉, 줄을 누르면 설명 · 근거)
  - 개발 여건 판정(2×2 · C · O)은 그 아래 '요약'으로 내림. 계산식 · 기본 강도는 v02와 같음(새 항목은 강도 '–')
  - 항목: 세분화 v2(비오톱 유형평가 1~5등급, 침수심 단계, 토지이용계획에 걸린 지역 · 지구 전부)

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/compute_subitems_v02.py  # 먼저(항목별 r · 세부 정보, 약 6분)
  python _스크립트/build_app_live_v03.py

입력
  가공자료/종로구_필지지표_v2.gpkg          필지 도형 · 지표 v2(C · O 대조용, 기회 단계 r_O1~O3, 정비 사업구역 r)
  가공자료/종로구_필지세부_v2.csv           항목별 r · 필지별 세부 정보(compute_subitems_v02.py)
  가공자료/종로구_세부항목_v2.gpkg          항목 도형
  가공자료/세분화_항목표_v2.csv             항목 이름 · 기본 강도 · 건폐율 · 용적률 · 높이 · 근거 · 출처(손으로 정리)
  가공자료/토지이용계획_항목설명_v1.csv     토지이용계획 코드 → 이름 · 묶음 · 설명(v03에서 추가)
  가공자료/지구단위계획_결정사항_시범_v1.csv  고시문 결정조서를 옮긴 표(종로 익선 · 부암동 · 이화동 일대, 마포 홍대앞, 강남 압구정로변)
  v1과 같은 것: 종로구_지원사업_구역.gpkg, 종로구_경계_지적도기준.gpkg, VWorld UO301(궁궐 이름표), 건축물대장 표제부
틀:   _스크립트/app_template_v03.html
출력: 앱_화면/부지진단_앱_v06.html  (v05까지의 앱 · 발표 파일은 그대로 둔다)

계산은 v1과 같은 식을 항목 단위로 한다: C = max(1, 강도 s | 항목 r ≥ θ), O = max(단계 | r ≥ θ), 유형 = (C ≥ 2)·2 + (O ≥ 1).
기본 강도는 강도표 v2를 그대로 옮겼고, 세분화로 새로 생긴 항목(비오톱 2 · 3등급, 시도지정 · 보호구역 등)은 0(계산에서 뺌, 정보로 표시)이다.
"""
import base64, csv, gzip, json, os, pathlib, re, sys
import numpy as np
import pandas as pd
import geopandas as gpd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import compute_indicators as ci
import jongno_inventory as ji

OUT, GD = pathlib.Path("../../2026-12-09/부지진단_앱"), pathlib.Path("가공자료")
# 2026-12-09 서울 전역 1단계: 자료는 OUT/데이터/<구코드>.js 로 따로 쓰고, OUT/데이터/목록.js(빌드한 구 목록)를 고침. 앱 HTML에는 자료를 넣지 않음
GU, GU_NAME = sg.GU, sg.NAME  # 2026-12-10: 환경변수 GU로 구를 고름(없으면 종로구)
PNU0 = "1111014800101400005" if sg.JONGNO else None
# 2026-12-11 이웃 구 경계 띠: BAND=1이면 이웃 구의 경계 500 m 안 필지를 붙인 입력(band_inputs.py)으로 빌드 · 항목표는 서울판
BAND = os.environ.get("BAND") == "1"
NB, NG = [], None
def band_setup():
    global NB, NG
    import band_inputs as bi
    bdir, NB, NG = bi.prepare(GU)
    sg.gd = lambda name, make=True: bdir / f"{GU_NAME}_{name}"
    sg.item_table = lambda: GD / "세분화_항목표_서울_v1.csv"
    sg.lu_table = lambda: GD / "토지이용계획_항목설명_서울_v1.csv"
def raw_dirs(kind):
    """이 구(+ 띠 이웃 구)의 원자료 폴더"""
    if not BAND:
        return [sg.raw(kind)]
    import band_inputs as bi
    return [bi.rawp(c, kind) for c in [GU] + NB]
def pnu_head(it):
    return str(it.get("sigunguCd") or sg.GU)  # 처음 고를 필지(다른 구는 구 가운데에 가까운 대지)
RES = 0.125          # 좌표 한 칸 = 0.125 m (uint16에 종로구 7.4 km가 들어감) · 8 km가 넘는 구는 main에서 0.125 m 배수로 늘림
THETA = 0.05
ROAD = ("도", "천", "구")
GEN, HIST, JB = "지구단위계획/지구단위계획구역", "지구단위계획/역사·한옥 지구", "정비 사업구역(사업 중)"

# 묶음(그룹): key, 이름, 축, 설명(근거), 자료
GROUPS = [
    ("용도지역", "용도지역", "C", "국토계획법 · 서울시 도시계획조례: 용도지역마다 건폐율 · 용적률 상한(모든 필지에 걸려 C의 바닥값 1)", "열린데이터 OA-21136"),
    ("개발제한구역", "개발제한구역", "C", "개발제한구역법: 건축 원칙적 금지", "열린데이터 OA-21123"),
    ("도시자연공원구역", "도시자연공원구역", "C", "공원녹지법: 건축 원칙적 금지", "열린데이터 OA-21135"),
    ("비오톱", "비오톱(유형평가 · 개별평가)", "C", "서울시 도시생태현황도: 유형평가 1~5등급(모든 땅) · 개별평가 1~3등급(유형평가 1~3등급 땅). 조례는 유형 1등급이면서 개별 1등급인 부분을 보전", "열린데이터 OA-21126(2025년 기준)"),
    ("문화유산 지정구역", "문화유산 지정구역", "C", "문화유산법: 지정구역 · 보호구역 안의 현상변경은 허가 대상. 지표 v2는 국가지정 구역만 강 3으로 셈", "VWorld 국가유산보호 UO301"),
    ("역사문화환경 보존지역", "역사문화환경 보존지역", "C", "문화유산법 · 서울시 조례: 국가지정 100 m · 시도지정 50 m 안 현상변경 검토(지정구역을 버퍼로 넓혀 산출)", "VWorld UO301 지정구역 + 버퍼"),
    ("현상변경 허용기준 구역", "현상변경 허용기준 구역", "C", "문화유산법 제13조: 역사문화환경 보존지역 안을 유산마다 1~7구역으로 나눠 구역별 허용 높이 · 행위를 고시(구역 번호가 작을수록 엄격)", "국가유산청 국가유산공간정보서비스(현상변경허용기준 공간정보, 종로구 64건)"),
    ("고도지구", "고도지구", "C", "국토계획법: 건축물 높이의 최고한도. 고시 도면(구역)마다 높이가 다름", "열린데이터 OA-21128"),
    ("지구단위계획", "지구단위계획", "C", "국토계획법: 지구단위계획 결정사항(용도 · 건폐율 · 용적률 · 높이) 준수. 역사 · 한옥 지구(건축자산 진흥구역 7곳)는 중 2, 그 밖은 약 1", "열린데이터 OA-21161 · OA-21164 · 서울시보 고시"),
    ("경관지구", "경관지구", "C", "국토계획법 · 서울시 도시계획조례: 경관지구 종류마다 높이 · 건폐율 · 형태 기준", "열린데이터 OA-21127"),
    ("중점경관관리구역", "중점경관관리구역", "C", "서울시 경관조례: 경관 심의", "VWorld ZQ001"),
    ("역사도심", "서울도심(조례)", "C", "서울시 도시계획조례 제48조 단서: 서울도심 안 상업지역은 용적률을 낮춰 적용(정보로 표시 · 용도지역 용적률에 반영)", "VWorld 서울시조례 ZA001(ZA0014 서울도심)"),
    ("방화지구", "방화지구", "C", "건축법: 주요구조부 내화구조", "열린데이터 OA-21140"),
    ("침수흔적", "침수흔적(침수 깊이별)", "C", "자연재해대책법: 침수 대비 설계(2025년 피해 지점 · 침수심 단계별)", "열린데이터 OA-15636"),
    ("건축허가 · 착공제한지역", "건축허가 · 착공제한지역", "C", "국토계획법 제63조: 건축 허가 · 착공 제한", "VWorld 토지이용계획(포함 · 저촉)"),
    ("군사기지 보호구역", "군사기지 보호구역", "C", "군사기지법: 통제보호구역은 건축 원칙적 금지, 제한보호구역은 군 협의", "VWorld 토지이용계획(포함 · 저촉)"),
    ("교육환경보호구역", "교육환경보호구역", "C", "교육환경법: 보호구역 안에서 유해 용도 · 시설 금지(절대 · 상대)", "VWorld 토지이용계획(포함 · 저촉)"),
    ("가로구역별 최고높이 제한지역", "가로구역별 최고높이", "C", "건축법 제60조: 가로구역마다 높이 상한(가로구역별 높이 값은 아직 받지 않음 · 정보로 표시)", "VWorld 토지이용계획(포함 · 저촉)"),
    (JB, JB, "C", ci.D_LAYER[2], "서울플랜+ OA-22712(정비 사업구역)"),
] + [(g, g, "C", w, "VWorld 토지이용계획(포함 · 저촉)") for g, w in [
    ("개발 · 건축 제한", "개발행위 · 건축을 제한하거나 도시관리계획을 바꾸는 중인 땅"),
    ("산지", "산지관리법: 보전산지(공익용 · 임업용)와 준보전산지"),
    ("자연공원 용도지구", "자연공원법: 국립공원(북한산) 안 용도지구별 행위 제한"),
    ("생태 · 경관보전지역", "자연환경보전법: 핵심 · 완충 보전구역과 시 · 도 생태 · 경관보전지역"),
    ("하천 · 재해", "하천법 · 소하천정비법 · 자연재해대책법: 하천구역 · 홍수관리 · 재해 위험"),
    ("그 밖의 용도지구", "국토계획법 · 지역문화진흥법: 문화지구 · 취락지구 · 개발진흥지구"),
    ("서울시 · 종로구 조례", f"서울시 · {GU_NAME} 조례로 정한 사고지 · 건축선 · 원형보존지"),
    ("공항 · 철도 주변", "공항시설 · 비행안전구역 · 철도 보호지구 등 교통시설 주변 행위 제한"),
    ("산업 · 특구", "산업단지 · 특구 · 진흥지구 등 산업 관련 지역 · 지구"),
    ("개발사업 지구", "택지개발 · 도시개발 · 공공주택지구 등 개발사업 구역"),
    ("정비 · 재생", "정비구역 · 재정비촉진지구 · 소규모주택정비 등 사업 구역(규제 쪽 표시)"),
    ("도시계획시설 · 도로", "국토계획법 제64조: 도시계획시설 도로(광로 · 대로 · 중로 · 소로 류별)에 저촉된 부분은 건축 제한"),
    ("도시계획시설 · 교통", "국토계획법 제64조: 주차장 · 철도 등 교통시설 부지"),
    ("도시계획시설 · 공원 · 녹지 · 광장", "국토계획법 제64조 · 공원녹지법: 공원 · 녹지 · 광장 · 공공공지 부지"),
    ("도시계획시설 · 공공 · 문화 · 체육", "국토계획법 제64조: 학교 · 공공청사 · 문화 · 복지시설 부지"),
    ("도시계획시설 · 기반시설", "국토계획법 제64조: 시장 · 수도 · 전기 · 하천 · 하수도 등 부지"),
    ("자연 · 환경", "환경 관련 설치 제한 지역"),
    ("서울 전역 공통", f"서울(또는 {GU_NAME}) 거의 모든 필지에 똑같이 걸린 지역 · 지구"),
]] + [(f"O{s}", nm, "O", w, "서울플랜+ OA-22712") for s, (nm, w, _) in sorted(ci.O_GROUPS.items(), reverse=True)]
# 다른 구에서는 조례 묶음 이름을 그 구로(키는 그대로)
GROUPS = [(k, f"서울시 · {GU_NAME} 조례" if k == "서울시 · 종로구 조례" else n, *r) for k, n, *r in GROUPS]
SHORT = {"지구단위계획구역 · 역사·한옥 지구": "지구단위 · 역사·한옥", "건축허가 · 착공제한지역": "건축허가 · 착공제한", "역사문화환경 보존지역": "역사문화환경 보존",
         "가로구역별 최고높이 제한지역": "가로구역별 최고높이", "정비 · 소규모 정비 사업구역": "정비 · 소규모 정비 사업", "계획 · 후보 · 특례 구역": "계획 · 후보 · 특례",
         "지원 · 관리 구역": "지원 · 관리", JB: "정비 사업구역(사업 중)"}
# 항목 → 필지 세부 정보 칸(앱의 '걸린 제약' 줄에 이름 · 등급을 붙임)
DET = {"비오톱/": ("d_비오톱", None), "도시자연공원구역": ("d_도시자연공원구역", None), "침수흔적/": ("d_침수흔적", None),
       "허용기준/": ("d_허용기준", None),
       "LU/UOE200": ("d_전통사찰", None), "LU/UOH100": ("d_문화지구", None), "LU/UQM120": ("d_집단취락지구", None),
       GEN: ("d_지구단위계획구역", None), HIST: ("d_지구단위계획구역", None), "지구단위계획/특별계획구역": ("d_특별계획구역", None),
       "역사문화환경/국가지정 100m": ("d_역사문화환경", "국가:"), "역사문화환경/시도지정 50m": ("d_역사문화환경", "시도:"),
       "문화유산/국가지정문화유산구역": ("d_문화유산", "UOC510:"), "문화유산/시도지정문화유산구역": ("d_문화유산", "UOC520:"),
       "문화유산/문화유산보호구역": ("d_문화유산", "UOC100:"), "문화유산/등록문화유산구역": ("d_문화유산", "UOC400:"), "문화유산/그 밖의 문화유산": ("d_문화유산", "UOC200:")}
GROUP_OF = {"허용기준": "현상변경 허용기준 구역", "비오톱": "비오톱", "문화유산": "문화유산 지정구역", "역사문화환경": "역사문화환경 보존지역"}


def spec_clean(d):
    return {k: v for k, v in d.items() if v}


def sparse(v):
    """정수 배열 → [앞 번호와의 차이, 값] (0이 아닌 것만)"""
    idx = np.nonzero(v)[0]
    return [np.diff(np.concatenate([[0], idx])).tolist(), np.asarray(v)[idx].tolist()]


def main():
    if BAND:
        band_setup()
    p = gpd.read_file(sg.gd("필지지표_v2.gpkg"))
    N = len(p)
    sub = pd.read_csv(sg.gd("필지세부_v2.csv"), encoding="utf-8-sig", dtype={"pnu": str}, keep_default_na=False)
    assert (sub["pnu"].to_numpy() == p["pnu"].to_numpy()).all(), "필지 순서가 지표 v2와 다름"
    geo_items = gpd.read_file(sg.gd("세부항목_v2.gpkg")).set_index("key")
    tab = pd.read_csv(sg.item_table(), encoding="utf-8-sig", keep_default_na=False, dtype=str)
    keys_csv = [c[2:] for c in sub.columns if c.startswith("r_")]
    miss = [k for k in tab["key"] if k not in keys_csv and k != JB]
    if sg.JONGNO and not BAND:
        assert not miss, f"항목표에 있으나 계산 결과에 없는 항목: {miss}"
    else:  # 서울판 표에는 다른 구 항목도 있음 → 이 구에서 계산된 것만
        tab = tab[~tab["key"].isin(miss)].reset_index(drop=True)
    nokey = [k for k in keys_csv if k not in set(tab["key"]) and not k.startswith("LU/")]
    if nokey:
        print(f"  주의: 계산했으나 항목표에 없어 앱에 안 나오는 항목 {len(nokey)}: {nokey[:10]}")
    print(f"필지 {N:,} · 항목표 {len(tab)}행 · 계산된 항목 {len(keys_csv)}")

    # 서울플랜+ 사업 구역에서 완료 단계를 뺌(2026-12-09 사용자 요청: 끝난 사업은 지도 · 카드 · 진단에서 모두 제외)
    #  완료 = 앱 '완료' 묶음과 같은 사업완료 · 준공 · 준공(일부) · 입주
    #  → 기회 단계 r_O1~O3, 항목 O{s}/{소분류}의 r와 도형, 정비 사업구역(사업 중) r를 남은 구역으로 다시 계산
    #    (지표 v2 · 세부 v2 파일은 그대로 두고 여기서 덮어 씀 · 남은 구역이 없는 소분류 항목은 뺌)
    DONE = {"사업완료", "준공", "준공(일부)", "입주"}
    z_all = gpd.read_file(sg.gd("지원사업_구역.gpkg")).to_crs(5186).reset_index(drop=True)
    zlive = z_all[~z_all["추진단계"].isin(DONE)].reset_index(drop=True)
    ug = {}
    for s, (_, _, cs) in ci.O_GROUPS.items():
        zs = zlive[zlive["코드"].isin(cs)]
        if len(zs):
            ug[f"O{s}"] = zs.geometry.union_all()
        for k in z_all.loc[z_all["코드"].isin(cs), "소분류"].unique():
            zk = zs[zs["소분류"] == k]
            ug[f"O{s}/{k}"] = zk.geometry.union_all() if len(zk) else None
    ugk = [k for k, g in ug.items() if g is not None]
    pg = gpd.GeoDataFrame({"i": np.arange(N), "a": np.maximum(p.geometry.area.to_numpy(), 1e-6)}, geometry=p.geometry.values, crs=5186)
    if ugk:
        ovo = gpd.overlay(pg, gpd.GeoDataFrame({"k": ugk}, geometry=[ug[k] for k in ugk], crs=5186), how="intersection", keep_geom_type=True)
        ovo["r"] = ovo.area / ovo["a"]
        rr = ovo.groupby(["k", "i"])["r"].sum().clip(upper=1)
    else:
        rr = pd.Series(dtype=float)
    rlive = {k: np.zeros(N) for k in ug}
    for (k, i), v in rr.items():
        rlive[k][i] = v
    for s in (1, 2, 3):
        p[f"r_O{s}"] = rlive.get(f"O{s}", np.zeros(N))
    p[f"r_{JB}"] = p["r_O3"]  # 정비 사업구역(사업 중) = O3 구역(build_app_live v1과 같음)
    O_DROP = set()
    for k, g in ug.items():
        if "/" not in k:
            continue
        if g is None:
            O_DROP.add(k)
            continue
        sub[f"r_{k}"] = rlive[k]
        geo_items.loc[k, "geometry"] = g
    print(f"사업 구역: {len(z_all)}곳 중 완료 단계 {len(z_all) - len(zlive)}곳 뺌 → {len(zlive)}곳 · 남은 구역이 없어 뺀 기회 항목: {', '.join(sorted(O_DROP)) or '없음'}")

    bnd = gpd.read_file(sg.gd("경계_지적도기준.gpkg")).to_crs(5186).geometry.union_all()
    ext = bnd  # 띠: 도형을 자르는 범위 = 구 + 띠 필지
    if BAND:
        bg = gpd.read_file(sg.gd("띠_범위.gpkg"))
        if len(bg):
            ext = bnd.union(bg.to_crs(5186).geometry.union_all())
    clipper = ext.buffer(60)
    global PNU0
    EX = []
    if PNU0 is None:  # 다른 구: 구 가운데에 가장 가까운 '대' 필지를 처음 고를 필지로 · 검색 예시 = 가운데에서 가까운 동 3곳의 '대' 필지
        cand = p.iloc[:NG or len(p)]
        cand = cand[cand["지목"] == "대"].copy()
        cand["dd"] = cand.geometry.representative_point().distance(bnd.centroid).to_numpy()
        cand = cand.sort_values("dd")
        PNU0 = str(cand["pnu"].iloc[0])
        EX = [str(x) for x in cand.assign(dc=cand["pnu"].str[5:10]).drop_duplicates("dc")["pnu"].head(3)]
    minx, miny, maxx, maxy = p.total_bounds
    PAD = 150
    ox, top = np.floor(minx) - PAD, np.ceil(maxy) + PAD
    Wm, Hm = float(np.ceil(maxx) + PAD - ox), float(top - (np.floor(miny) - PAD))
    global RES
    RES = max(0.125, float(np.ceil(max(Wm, Hm) / 65000 / 0.125)) * 0.125)  # 종로구 0.125 m 그대로
    assert Wm / RES < 65535 and Hm / RES < 65535

    feats = []

    def addf(g, tol):
        if g is None or g.is_empty:
            return -1
        g = g.intersection(clipper).simplify(tol)
        if g.is_empty:
            return -1
        feats.append(g)
        return len(feats) - 1

    # ── 항목: 항목표 순서대로. 도형 항목은 계산에 쓴 도형, 토지이용계획 항목은 걸린 필지를 합친 도형
    R, items = {}, []
    landuse = set()
    for _, t in tab.iterrows():
        k = t["key"]
        if k in O_DROP:  # 완료 단계만 있던 사업 종류(예: 청년안심주택 · 모두 입주)
            continue
        if k == JB:
            r = p[f"r_{JB}"].to_numpy()
            g = geo_items.loc[[x for x in geo_items.index if x.startswith("O3/")], "geometry"].union_all()
            kind = "도형"
        else:
            r = sub[f"r_{k}"].astype(float).to_numpy()
            if k in geo_items.index:
                g, kind = geo_items.loc[k, "geometry"], "도형"
            else:
                hit = p[r >= 0.5]
                g, kind = (hit.geometry.union_all() if len(hit) else None), "토지이용계획"
                landuse.add(k)
        R[k] = sparse(np.round(r * 1000).astype(int))
        grp = "O" + k[1] if k.startswith("O") and k[1].isdigit() else GROUP_OF.get(k.split("/")[0], k.split("/")[0])
        d = next((v for pre, v in DET.items() if k == pre or (pre.endswith("/") and k.startswith(pre))), (None, None))
        f = addf(g, 0.4)
        spec = {c: t[c] for c in ("건폐율", "용적률", "용적률_역사도심", "높이", "근거", "용적률근거", "높이근거", "설명", "출처", "자료없음") if c in t and t[c]}
        it = {"key": k, "group": grp, "name": t["이름"], "axis": "O" if grp.startswith("O") and grp[1:].isdigit() else "C",
              "s": 0 if t["기본강도"] in ("", "고정") else int(t["기본강도"]), "fixed": t["기본강도"] == "고정",
              "f": f, "r": k, "kind": kind, "sum": t.get("요약", ""), "spec": spec}
        if it["axis"] == "O":
            it["lv"] = int(grp[1])
        if d[0]:
            it["det"] = d[0]
            if d[1]:
                it["pre"] = d[1]
        items.append(it)
    # v03: 토지이용계획 코드 항목(설명표 순서). 지도 도형 = 포함 · 저촉 필지를 합친 것
    lut = pd.read_csv(sg.lu_table(), encoding="utf-8-sig", keep_default_na=False, dtype=str)
    lut = lut[lut["코드"].map(lambda c: f"LU/{c}" in keys_csv)]  # 이 구에서 계산된 코드만(종로구는 전부)
    for _, t in lut.iterrows():
        k = f"LU/{t['코드']}"
        r = sub[f"r_{k}"].astype(float).to_numpy()
        hit = p[r >= 0.5]
        f = addf(hit.geometry.union_all() if len(hit) else None, 0.4)
        R[k] = sparse(np.round(r * 1000).astype(int))
        d = next((v for pre, v in DET.items() if k == pre), (None, None))
        sp = {"설명": t["설명"], "출처": "https://www.eum.go.kr (토지이음 · 토지이용계획)"}
        if t.get("자료없음"):
            sp["자료없음"] = t["자료없음"]
        it = {"key": k, "group": t["묶음"], "name": t["이름"], "axis": "C", "s": 0, "fixed": False,
              "f": f, "r": k, "kind": "토지이용계획", "sum": t.get("요약", ""), "spec": spec_clean(sp), "code": t["코드"]}
        if d[0]:
            it["det"] = d[0]
        items.append(it)
        landuse.add(k)
    # 기회 단계 r(지표 v2와 같은 합친 도형)
    for s in (1, 2, 3):
        R[f"O{s}"] = sparse(np.round(p[f"r_O{s}"].to_numpy() * 1000).astype(int))

    groups = []
    for gk, nm, ax, why, src in GROUPS:
        ids = [n for n, it in enumerate(items) if it["group"] == gk]
        if not ids:
            continue
        g = {"key": gk, "name": nm, "axis": ax, "why": why, "src": src, "items": ids, "short": SHORT.get(nm, "")}
        if ax == "O":
            g["lv"] = int(gk[1])
        if gk == "용도지역":
            g["fixed"] = True
        groups.append(g)
    for it in items:
        it["src"] = next(g["src"] for g in groups if g["key"] == it["group"])
        if it["key"].startswith("LU/"):
            it["src"] = "VWorld 토지이용계획(포함 · 저촉)"
    lost = [it["key"] for it in items if not any(it["group"] == g["key"] for g in groups)]
    assert not lost, f"묶음이 없는 항목: {lost}"

    # 서울플랜+ 사업 구역(낱낱이, 이름 포함) · 궁궐 이름표 · 경계: v1과 같음
    z = zlive.copy()  # 완료 단계를 뺀 구역(위)
    lvl ={c: s for s, (_, _, codes) in ci.O_GROUPS.items() for c in codes}
    z["level"] = z["코드"].map(lvl).fillna(0).astype(int)
    zone0 = len(feats)
    for g in z.geometry:
        feats.append(g.intersection(clipper).simplify(0.3))
    uo = ji.read_layer(ci.shp("VWorld_UO301"))
    her = uo[uo["MNUM"].str.contains("UOC5", na=False)].dissolve(by="ALIAS").reset_index()
    her["geometry"] = her.geometry.intersection(ext)
    her = her[her.area > 20000]
    her0, her_info = len(feats), []
    for _, r in her.iterrows():
        feats.append(r.geometry.simplify(0.4))
        pt = r.geometry.representative_point()
        her_info.append({"name": str(r["ALIAS"]).replace("서울 ", ""), "x": round(pt.x - ox, 1), "y": round(top - pt.y, 1)})
    # v04: 지구단위계획 획지(토지이음 UQ162 · compute_density.py)
    lots = gpd.read_file(sg.gd("지구단위획지_v1.gpkg")).to_crs(5186)
    lot0 = len(feats)
    for g in lots.geometry:
        feats.append(g.intersection(clipper).simplify(0.3) if g is not None else g)
    # 지구단위계획구역 낱낱(토지이음 UQ161 · 번호 없는 구역 포함) — 지구단위계획 지도의 구역 경계 · 이름표
    import compute_districtplan_detail as cdd
    dz = cdd.zones(ext)
    dz = dz[~dz["이름"].isin(["nan", "None", ""])].dissolve(by="이름").reset_index()
    dz0 = len(feats)
    for g in dz.geometry:
        feats.append(g.intersection(clipper).simplify(0.4))
    # ⑧ 건물 연혁 · 건물 단위(2026-12-09): GIS건물통합정보 건물 윤곽(collect_buildings.py run · make)
    bldg = gpd.read_file(sg.gd("건물윤곽_v1.gpkg")).to_crs(5186)
    bldg = bldg[bldg.geometry.notna() & bldg.intersects(clipper)].reset_index(drop=True)
    bld0 = len(feats)
    for g in bldg.geometry:
        feats.append(g.simplify(0.1))
    bnd_i = len(feats)
    feats.append(bnd.simplify(0.4))

    # ── 좌표 묶기: 필지 N개 → 항목 · 구역 · 이름표 · 경계 (도형 번호는 필지 뒤에 이어짐)
    fr, rv, xy = [0], [0], []

    def pack(g):
        nr = 0
        if g is not None and not g.is_empty:
            polys = g.geoms if hasattr(g, "geoms") else [g]
            for poly in polys:
                if poly.geom_type != "Polygon" or poly.is_empty:
                    continue
                for ring in [poly.exterior, *poly.interiors]:
                    c = np.asarray(ring.coords)[:-1, :2]
                    q = np.column_stack([np.round((c[:, 0] - ox) / RES), np.round((top - c[:, 1]) / RES)]).astype(np.int64)
                    keep = np.ones(len(q), bool)
                    keep[1:] = np.any(q[1:] != q[:-1], axis=1)
                    q = q[keep]
                    if len(q) < 3:
                        continue
                    assert q.min() >= 0 and q.max() <= 65535, f"좌표가 저장 범위를 벗어남: {q.min()}~{q.max()}"
                    xy.append(q.astype(np.uint16).ravel())
                    rv.append(rv[-1] + len(q))
                    nr += 1
        fr.append(fr[-1] + nr)
    for g in p.geometry.simplify(0.15):
        pack(g)
    for g in feats:
        pack(g)
    geo = (np.asarray(fr, np.uint32).tobytes() + np.asarray(rv, np.uint32).tobytes()
           + np.concatenate(xy).astype("<u2").tobytes())
    nF, nR, nV = len(fr) - 1, len(rv) - 1, int(rv[-1])
    for it in items:
        it["f"] = it["f"] + N if it["f"] >= 0 else -1
    print(f"도형 {nF:,} · 고리 {nR:,} · 꼭짓점 {nV:,}")

    # ── 필지 속성(v1과 같음)
    p["code"] = p["pnu"].str[:10]  # 2026-12-11 띠: 구 + 동 10자리(다른 구 동 코드가 겹침)
    dong_codes = sorted(p["code"].unique(), key=lambda c: (c[:5] != GU, c))
    dname = {c: p.loc[p["code"] == c, "동"].iloc[0].split()[-1] for c in dong_codes}
    from collections import Counter
    dcnt = Counter(dname.values())
    dname = {c: (f"{n}({sg.NAMES[c[:5]]})" if dcnt[n] > 1 and c[:5] != GU else n) for c, n in dname.items()}
    land = ~p["지목"].isin(ROAD)
    dongs = []
    lab = p[land].dissolve(by="code")
    for c in dong_codes:
        x = y = None
        if c in lab.index and (p["code"].eq(c) & land).sum() >= 30:
            pt = lab.loc[c, "geometry"].representative_point()
            x, y = round(pt.x - ox, 1), round(top - pt.y, 1)
        dongs.append({"code": c[5:], "name": dname[c], "x": x, "y": y, **({"gu": c[:5]} if c[:5] != GU else {})})
    dix = {c: i for i, c in enumerate(dong_codes)}
    jimoks = sorted(p["지목"].fillna("?").unique())
    jix = {j: i for i, j in enumerate(jimoks)}
    bld = {}
    for f in [f for d in raw_dirs("API_건축물대장_표제부") for f in pathlib.Path(d).glob("*.jsonl")]:
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            for it in (r.get("items") or [r]):
                try:
                    pnu = pnu_head(it) + it["bjdongCd"] + ("2" if str(it.get("platGbCd")) == "1" else "1") + \
                        str(int(it["bun"])).zfill(4) + str(int(it["ji"])).zfill(4)
                except (KeyError, TypeError, ValueError):
                    continue
                key = (it.get("mainAtchGbCdNm") != "부속건축물", float(it.get("totArea") or 0))
                if pnu not in bld or key > bld[pnu][0]:
                    bld[pnu] = (key, it)
    blist, bix, pb = [], {}, []
    for pnu in p["pnu"]:
        if pnu in bld:
            it = bld[pnu][1]
            t = json.dumps([it.get("mainPurpsCdNm") or "", str(it.get("useAprDay") or "")[:4], int(it.get("grndFlrCnt") or 0),
                            it.get("strctCdNm") or "", (it.get("bldNm") or "").strip()], ensure_ascii=False)
            if t not in bix:
                bix[t] = len(blist)
                blist.append(json.loads(t))
            pb.append(bix[t])
        else:
            pb.append(-1)
    tmp = gpd.GeoDataFrame({"i": np.arange(N), "a": np.maximum(p.geometry.area.to_numpy(), 1e-6)}, geometry=p.geometry, crs=5186)
    zz = gpd.GeoDataFrame({"z": np.arange(len(z))}, geometry=z.geometry, crs=5186)
    ov = gpd.overlay(tmp, zz, how="intersection", keep_geom_type=True)
    ov["r"] = np.round((ov.area / ov["a"]).fillna(0) * 1000).astype(int).clip(0, 1000)
    ov = ov[ov["r"] >= 1].sort_values(["i", "z"])
    pz = ov[["i", "z", "r"]].to_numpy().ravel().tolist()

    # ── v03: 허용기준 구역에 고시 높이 붙이기('경복궁 2구역' → '경복궁 2구역 (평지붕 8 m / 경사지붕 11 m)')
    #    가공자료/허용기준_구역별높이_v2.csv = 국가유산공간정보서비스 허용기준 조회 결과(collect_heritage_criteria.py, 종로구 64건 전부)
    hz = pd.read_csv(GD / "허용기준_구역별높이_v2.csv", encoding="utf-8-sig", keep_default_na=False, dtype=str)
    if not sg.JONGNO or BAND:  # 다른 구(· 띠): 서울 전체 조회 결과(collect_heritage_criteria.py 서울)
        hzs = GD / "허용기준_구역별높이_서울_v1.csv"
        hz = pd.read_csv(hzs, encoding="utf-8-sig", keep_default_na=False, dtype=str) if hzs.exists() else hz.iloc[0:0]
    def hlabel(r):
        note = re.sub(r"[;|]", ",", r["기준"]).rstrip(".")
        note = note if r["평지붕"] or len(note) <= 42 else note[:40] + "…"
        xs = [f"평지붕 {r['평지붕']}" if r["평지붕"] else "", f"경사지붕 {r['경사지붕']}" if r["경사지붕"] else "", note]
        return " / ".join(x for x in xs if x)
    HZ = {f"{r['국가유산명']} {r['구역']}": hlabel(r) for _, r in hz.iterrows()}
    nh = [0]
    def addh(cell):
        if not cell:
            return cell
        out = []
        for x in cell.split(";"):
            nm, r = x.rsplit("|", 1)
            if nm in HZ:
                nm += f" ({HZ[nm]})"; nh[0] += 1
            out.append(f"{nm}|{r}")
        return ";".join(out)
    sub["d_허용기준"] = sub["d_허용기준"].map(addh)
    print(f"허용기준 높이: 유산 {hz['국가유산명'].nunique()}곳 · 구역 {len(hz)} · 필지 세부 항목 {nh[0]:,}개에 붙임")

    # ── 필지 세부 정보(이름 · 등급), 빈 칸은 뺌
    D = {}
    for c in [c for c in sub.columns if c.startswith("d_")]:
        v = sub[c].to_numpy()
        idx = np.nonzero(v != "")[0]
        D[c] = [np.diff(np.concatenate([[0], idx])).tolist(), v[idx].tolist()]

    # ── v03: 필지 지반고(해발 m, compute_elevation.py) · 대공방어협조구역 위탁고도와 비교용
    ev = pd.read_csv(sg.gd("필지지반고_v1.csv"), encoding="utf-8-sig", dtype={"pnu": str})
    assert (ev["pnu"].to_numpy() == p["pnu"].to_numpy()).all(), "지반고 필지 순서가 지표 v2와 다름"
    elev = np.round(ev["지반고_m"].to_numpy()).astype(int).tolist()

    # ── 지구단위계획: 결정사항 시범 표 · 구역별 최근 고시일(OA-21161 고시 번호에서)
    dt = pd.read_csv(GD / "지구단위계획_결정사항_시범_v1.csv", encoding="utf-8-sig", keep_default_na=False, dtype=str)
    dup = {k: g.drop(columns="구역").to_dict("records") for k, g in dt.groupby("구역", sort=False)}
    d61 = ji.read_layer(ci.shp("OA-21161"))
    d61 = d61[d61.intersects(ext)]
    dup_info = {}
    for _, r in d61.iterrows():
        sn = str(r["NTFC_SN"] or "")
        if len(sn) >= 16:
            org = {"11000": "서울시", "11110": "종로구", GU: GU_NAME}.get(sn[:5], sn[:5])
            dup_info[str(r["DGM_NM"]).strip()] = {"고시": f"{org} {sn[8:12]}-{sn[12:14]}-{sn[14:16]}"}
    # 2026-12-12: 시범표는 서울 여러 구(종로 3 · 마포 홍대앞 · 강남 압구정로변) → 이 구(띠 포함) 지도에 있는 구역만 남김
    dup = {k: v for k, v in dup.items() if k in dup_info}

    # ── 확인: 앱과 같은 방식(항목 단위)으로 기본 강도에서 다시 계산해 v2 C · O와 비교
    tq = THETA * 1000
    rq = {it["key"]: np.zeros(N) for it in items}
    for it in items:
        d, v = R[it["key"]]
        rq[it["key"]][np.cumsum(np.asarray(d, dtype=int))] = v
    hist = rq.get(HIST, np.zeros(N)) >= tq
    C = np.ones(N, int)
    for it in items:
        if it["axis"] != "C" or it["fixed"] or not it["s"]:
            continue
        hit = rq[it["key"]] >= tq
        if it["key"] == GEN:
            hit &= ~hist
        C = np.where(hit & (it["s"] > C), it["s"], C)
    O = np.zeros(N, int)
    for s in (1, 2, 3):
        O = np.where(np.round(p[f"r_O{s}"].to_numpy() * 1000) >= tq, s, O)
    mc, mo = int((C != p["C"].to_numpy()).sum()), int((O != p["O"].to_numpy()).sum())
    T = (C >= 2) * 2 + (O >= 1)
    dist = np.bincount(T[land.to_numpy()], minlength=4) / land.sum()
    print(f"v2 칸과 다른 필지: C {mc} · O {mo} · 분포 {np.round(dist * 100, 1).tolist()}")
    if mc:
        dd = p.loc[C != p["C"].to_numpy(), ["pnu", "C", "제약근거"]].assign(C_v02=C[C != p["C"].to_numpy()])
        print(dd.head(12).to_string())

    # v04: 필지 밀도(값 없음 = -1, 정수 %) · 획지
    # 2026-12-09: 밀도 v2 = 현재 용적률 · 건폐율을 건물 대지(대표 지번 + 부속지번) 단위로 (compute_density_v02.py) · 상한은 v1과 같음
    dn = pd.read_csv(sg.gd("필지밀도_v2.csv"), encoding="utf-8-sig", dtype={"pnu": str, "대표지번": str}, keep_default_na=False)
    assert (dn["pnu"].to_numpy() == p["pnu"].to_numpy()).all(), "밀도 필지 순서가 지표 v2와 다름"
    iv = lambda c: [int(round(float(v))) if v not in ("", "nan") else -1 for v in dn[c].astype(str)]
    SRC = {"": 0, "지구단위 획지": 1, "용도지역": 2, "용도지역(서울도심)": 3}
    NS = {"대장 없음": 0, "대장": 1, "계산": 2, "계산(연면적)": 3}
    pix = {k: n for n, k in enumerate(p["pnu"])}
    dens = {"cb": iv("상한_건폐율"), "cf": iv("상한_용적률"), "nb": iv("현재_건폐율"), "nf": iv("현재_용적률"),
            "sb": [SRC[x] for x in dn["상한_건폐율_근거"]], "sf": [SRC[x] for x in dn["상한_용적률_근거"]],
            "sn": [NS[x] for x in dn["현재_근거"]], "lot": dn["획지"].astype(int).tolist(),
            # rp = 자기 대장이 없는 부속 필지 → 대표 지번 필지 번호, sc = 대지 필지 수(2 이상만)
            "rp": {str(n): pix[r] for n, r in enumerate(dn["대표지번"]) if r and r in pix},
            "sc": {str(n): int(c) for n, c in enumerate(dn["대지필지수"].astype(int)) if c >= 2}}
    print(f"밀도 v2: 부속 필지 {len(dens['rp']):,} · 여러 필지 대지에 든 필지 {len(dens['sc']):,}")
    du = json.loads((sg.gd("지구단위용도_v1.json")).read_text(encoding="utf-8"))
    gd = json.loads((sg.gd("지구단위지침_v1.json")).read_text(encoding="utf-8"))  # v05: 배치 · 색채 · 형태 지침
    zids = sorted(lots["present_sn"].unique())
    zix = {z: n for n, z in enumerate(zids)}
    num = lambda v: -1 if pd.isna(v) else int(round(float(v)))
    lot_list = []
    # 12-12: 획지 높이 글의 '※YYYY.MM.DD까지적용'(한시 완화)이 끝난 경우 → 그 뒤 적용하는 결정 높이로 바꿈
    #   서울 전체에서 강남 압구정로변 획지만 해당(2023.10.01까지) · 서울시 고시 제2020-400호: 2023-10-02부터 구역 전역 기준 25 m · 최고 35 m
    H_AFTER = {"2023.10.01": "35m이하(기준높이:25m이하) · 2023.10.02부터 구역 전역(서울시고시 제2020-400호)"}
    def h_now(tx):
        m = re.search(r"※\s*(\d{4}\.\d{2}\.\d{2})까지\s*적용", tx or "")
        return H_AFTER.get(m.group(1), tx) if m else (tx or "")
    lots["높이"] = [h_now(t) for t in lots["높이"]]
    for n, r in lots.reset_index(drop=True).iterrows():
        lot_list.append({"z": zix[r["present_sn"]], "f": N + lot0 + n, "ba": num(r["기준"]), "al": num(r["허용"]), "bc": num(r["건폐"]),
                         "bt": r["기준글"] or "", "at": r["허용글"] or "", "ut": r["상한글"] or "", "bct": r["건폐글"] or "", "h": r["높이"] or "",
                         "dev": r["개발규모"] or "", "g": gd["_획지"].get(r["restrict_n"], {}),
                         "u": {k: r[k] for k in ("지정", "허용용도", "불허", "권장") if r[k]}})
    used = {f"{zix[r['present_sn']]}|{k}|{r[k]}" for _, r in lots.iterrows() for k in ("지정", "허용용도", "불허", "권장") if r[k]}
    lot_use = {}
    for key, tx in du["용도"].items():
        ps, k, code = key.split("|", 2)
        if ps in zix and f"{zix[ps]}|{k}|{code}" in used:
            lot_use[f"{zix[ps]}|{k}|{code}"] = tx
    print(f"획지 {len(lot_list):,} · 구역 {len(zids)} · 용도 설명 {len(lot_use)}개")
    # v05: 지구단위계획 세부 결정(compute_districtplan_detail.py) — 선 · 구역 도형(0.1 m 단위 정수), 필지별 걸린 값, 공동개발 묶음, 지침
    DPT = [("건축한계선", "건축선", "line"), ("건축지정선", "건축선", "line"), ("벽면한계선", "건축선", "line"), ("벽면지정선", "건축선", "line"),
           ("공공보행통로", "보행 · 차량", "area"), ("보차혼용통로", "보행 · 차량", "line"), ("보행자우선도로", "보행 · 차량", "area"),
           ("보행자전용도로", "보행 · 차량", "area"), ("일반통행로", "보행 · 차량", "line"), ("공동주차통로", "보행 · 차량", "area"),
           ("차량출입불허구간", "보행 · 차량", "line"), ("차량출입허용구간", "보행 · 차량", "area"), ("차량출입구", "보행 · 차량", "area"),
           ("공동주차출입구", "보행 · 차량", "area"),
           ("공동개발(지정)", "공동개발 · 획지 조정", "group"), ("공동개발(권장)", "공동개발 · 획지 조정", "group"), ("맞벽건축", "공동개발 · 획지 조정", "group"),
           ("획지분할가능선", "공동개발 · 획지 조정", "line"), ("획지교환가능선", "공동개발 · 획지 조정", "line"), ("공개공지(위치지정)", "공지", "area")]
    el = gpd.read_file(sg.gd("지구단위시설_v1.gpkg")).to_crs(5186)
    dpd = pd.read_csv(sg.gd("필지_지구단위상세_v1.csv"), encoding="utf-8-sig", dtype={"pnu": str})
    assert (dpd["pnu"].to_numpy() == p["pnu"].to_numpy()).all(), "지구단위 상세 필지 순서가 지표 v2와 다름"
    DPT = [t for t in DPT if t[0] in set(el["종류"])]
    tix = {t[0]: n for n, t in enumerate(DPT)}
    dp_el = []
    for _, r in el[el["종류"].isin(tix.keys()) & ~el["모양"].isin(["group", "outline"])].iterrows():
        g = r.geometry.simplify(0.2)
        parts = []
        for gg in (g.geoms if hasattr(g, "geoms") else [g]):
            for ring in ([gg.exterior, *gg.interiors] if gg.geom_type == "Polygon" else [gg]):
                c = np.asarray(ring.coords)[:, :2]
                if len(c) >= 2:
                    parts.append(np.column_stack([np.round((c[:, 0] - ox) * 10), np.round((top - c[:, 1]) * 10)]).astype(int).ravel().tolist())
        if parts:
            dp_el.append([tix[r["종류"]], -1 if pd.isna(r["거리_m"]) else float(r["거리_m"]), parts])
    dp_groups, gmap, pv = [], {}, {}
    landm = land.to_numpy()
    cnt = [0] * len(DPT)
    for name, _, kind in DPT:
        t = tix[name]
        col = f"{name}_묶음" if kind == "group" else f"{name}_{'길이' if kind == 'line' else '면적'}"
        if col not in dpd:
            continue
        idx = np.nonzero(dpd[col].notna().to_numpy())[0]
        cnt[t] = int(landm[idx].sum())
        for i in idx:
            i = int(i)
            if kind == "group":
                key = (t, dpd[col].iat[i])
                if key not in gmap:
                    gmap[key] = len(dp_groups); dp_groups.append([])
                dp_groups[gmap[key]].append(i)
                pv.setdefault(i, []).append([t, gmap[key]])
            else:
                mc = f"{name}_m"
                m = dpd[mc].iat[i] if mc in dpd else np.nan
                pv.setdefault(i, []).append([t, round(float(dpd[col].iat[i]), 1), -1 if pd.isna(m) else float(m)])
    dp_guide = {str(zix[sn]): {k: v for k, v in g.items() if k in ("배치", "색채", "형태", "인센티브")} for sn, g in gd.items() if sn in zix}
    dp = {"types": [{"name": n, "group": g, "kind": k, "n": cnt[tix[n]]} for n, g, k in DPT], "el": dp_el,
          "pv": {str(i): v for i, v in pv.items()}, "groups": dp_groups, "guide": dp_guide, "src": "토지이음 지구단위계획구역(2026-11-11)"}
    # 높이 제한: 글에서 m · 층 뽑기 — 'NN m' 가 있으면 높이(m), 'N층 이하'(없으면 첫 'N층')는 층수. 둘 다 있으면 둘 다 상한
    def hparse(tx):
        tx = str(tx or "")
        mm = re.search(r"(\d+(?:\.\d+)?)\s*[mM]", tx)
        ff = re.search(r"(\d+)\s*층\s*이하", tx) or re.search(r"(\d+)\s*층", tx)
        return (float(mm.group(1)) if mm else None, int(ff.group(1)) if ff else None)
    FH = 3.0
    eff = lambda m, f: min(x for x in ((m if m else 1e9), (f * FH if f else 1e9)))
    hc = [[] for _ in range(N)]  # 필지마다 (높이 m, 층, 근거)
    for _, t in tab[tab["높이"] != ""].iterrows():
        m, f = hparse(t["높이"])
        if not (m or f) or f"r_{t['key']}" not in sub:
            continue
        r = sub[f"r_{t['key']}"].astype(float).to_numpy()
        for i in np.nonzero(r >= THETA)[0]:
            hc[i].append((m, f, f"{t['이름'] if t['key'].split('/')[0] in t['이름'] else t['key'].replace('/', ' ')} · {t['높이']}"))
    hzv = {f"{r['국가유산명']} {r['구역']}": hparse(r["평지붕"] or r["경사지붕"])[0] for _, r in hz.iterrows()}
    for i, cell in enumerate(sub["d_허용기준"]):
        for x in (cell.split(";") if cell else []):
            nm, rr = x.rsplit("|", 1)
            base = nm.split(" (")[0]
            if int(rr) >= THETA * 1000 and hzv.get(base):
                hc[i].append((hzv[base], None, f"현상변경 허용기준 {base} · 평지붕 {hzv[base]:g} m"))
    lotarr = np.asarray(dens["lot"])
    for i in np.nonzero(lotarr >= 0)[0]:
        tx = lot_list[lotarr[i]]["h"]
        m, f = hparse(tx)
        if m or f:
            hc[i].append((m, f, f"지구단위계획 획지 · {tx}"))
    hsrc, hsix, hsv, H_m, H_f, H_s, H_r = [], {}, [], [], [], [], {}
    def six(m, f, t):
        if t not in hsix:
            hsix[t] = len(hsrc); hsrc.append(t); hsv.append([m or -1, f or -1])
        return hsix[t]
    for i, lst in enumerate(hc):
        if not lst:
            H_m.append(-1); H_f.append(-1); H_s.append(-1); continue
        b = min(lst, key=lambda x: eff(x[0], x[1]))
        H_m.append(round(min(x[0] for x in lst if x[0]), 1) if any(x[0] for x in lst) else -1)
        H_f.append(min(x[1] for x in lst if x[1]) if any(x[1] for x in lst) else -1)
        H_s.append(six(*b))
        H_r[str(i)] = sorted({six(*x) for x in lst}, key=lambda n: eff(*[v if v > 0 else None for v in hsv[n]]))
    dens["hm"], dens["hf"], dens["hs"], dens["hr"] = H_m, H_f, H_s, H_r
    # 지을 수 있는 덩어리(층별 바닥): 대지 안의 공지 0.5 m · 건축한계선 등 · 건폐율 · 정북 일조(주거) · 용적률 · 높이 제한 → massing.py
    import massing
    cutl = [g for g in el[el["종류"].isin(["건축한계선", "건축지정선", "벽면한계선", "벽면지정선"])].geometry.explode(index_parts=False) if g is not None and not g.is_empty]
    numc = lambda c: pd.to_numeric(dn[c], errors="coerce").fillna(-1).to_numpy()
    # 정북 일조 예외(시행령 제86조 ② 1호): 지구단위계획구역 · 경관지구 · 중점경관관리구역 안 + 너비 20 m 이상 도로(도시계획시설 광로 · 대로 · 중로1류)에 포함 · 저촉 · 접함
    import glob as _g
    lu = pd.concat([pd.read_csv(f, dtype=str) for c in [GU] + NB for f in _g.glob(f"원자료/API_토지이용계획_서울/{c}/*.csv.gz")])
    road20 = set(lu.loc[lu["code"].isin(["UQS111", "UQS112", "UQS113", "UQS114", "UQS115", "UQS116", "UQS117"]), "pnu"])
    zc = [c for c in sub.columns if c.startswith(("r_지구단위계획/", "r_경관지구/", "r_중점경관관리구역"))]
    inzone = (sub[zc].apply(pd.to_numeric, errors="coerce").fillna(0).to_numpy() >= THETA).any(axis=1)
    exempt86 = inzone & p["pnu"].isin(road20).to_numpy()
    print(f"정북 일조 ② 1호 예외: 20 m 이상 도로 필지 {len(road20):,} · 그중 구역 안 {int(exempt86.sum()):,}")
    MSR = massing.compute(list(p.to_crs(5186).geometry), p["면적"].to_numpy(), numc("상한_건폐율"), numc("상한_용적률"),
                          np.asarray(H_m, float), np.asarray(H_f, float), dn["용도지역"].to_numpy(), cutl, land.to_numpy(),
                          jimok=p["지목"].fillna("").to_numpy(), exempt=exempt86)
    def enc(g):  # 바깥 고리 · 0.1 m 정수(ox · top 기준) · 첫 점 뒤는 차이값
        s = g.simplify(0.2 if g.area > 100 else 0.03)
        if s.geom_type != "Polygon":  # 줄이다 갈라진 바닥(서초구에서 나옴) → 가장 큰 조각
            s = max(getattr(s, "geoms", [g]), key=lambda x: x.area) if not s.is_empty else g
            s = s if s.geom_type == "Polygon" else max(g.geoms, key=lambda x: x.area)
        c = np.asarray(s.exterior.coords)[:-1, :2]  # 작은 바닥은 덜 줄임(면적 표시가 어긋나지 않게)
        q = np.column_stack([np.round((c[:, 0] - ox) * 10), np.round((top - c[:, 1]) * 10)]).astype(int)
        d = np.vstack([q[:1], np.diff(q, axis=0)])
        return d.ravel().tolist()
    def pack_ms(R):
        M = {"i": [], "f": [], "a": [], "g": [], "w": [], "t": []}
        for i, x in enumerate(R):
            if not x:
                continue
            M["i"].append(i); M["f"].append(x["floors"]); M["a"].append(round(x["foot"], 1)); M["g"].append(round(x["gfa"])); M["w"].append(x["why"])
            M["t"].append([[round(z0 * 10), round(z1 * 10), enc(g)] for z0, z1, g in x["tiers"]])
        return M
    MS = pack_ms(MSR)
    # 규정(높이 · 일조 · 지구단위 건축선)을 끈 모형: 켠 모형과 모양이 다른 필지(why 1 · 2 · 4 · 16)만 계산해 담음 · 대지 경계 0.5 m는 둘 다 적용
    diffm = np.array([bool(x) and bool(x["why"] & (1 | 2 | 4 | 16)) for x in MSR])
    MSR0 = massing.compute(list(p.to_crs(5186).geometry), p["면적"].to_numpy(), numc("상한_건폐율"), numc("상한_용적률"),
                           np.full(N, -1.0), np.full(N, -1.0), dn["용도지역"].to_numpy(), [], diffm, sun=False)
    MS0 = pack_ms(MSR0)
    print(f"규정 끈 모형: 켠 모형과 다른 필지 {int(diffm.sum()):,} · 담음 {len(MS0['i']):,}")
    print(f"덩어리: 필지 {len(MS['i']):,} · 층 묶음 {sum(len(t) for t in MS['t']):,} · 일조로 줄어든 필지 {sum(1 for w in MS['w'] if w & 4):,} · ② 1호 예외 {sum(1 for w in MS['w'] if w & 32):,} · 주거지만 일조 영향 없음 {sum(1 for w in MS['w'] if w & 64):,} · 공지 · 건축선으로 바닥이 준 필지 {sum(1 for w in MS['w'] if w & 1):,}")
    print(f"높이 제한: 필지 {sum(1 for x in H_s if x >= 0):,} · 근거 글 {len(hsrc)}종")
    # 구역 이름표: 번호(북 → 남) · 획지 수 · 용적률 범위 · 높이 범위 · 건축선 · 공동개발 묶음 수
    hfmt = lambda m, f: f"{m:g} m" if m else f"{f}층"
    # 토지이음에 짧은 이름만 있는 구역 → 고시로 확인한 전체 이름(2026-12-06, 원자료 관리번호의 고시 번호와 대조)
    FULLNAME = {
        "4구역": "세운재정비촉진지구 4구역",  # 서울특별시 고시 제2025-536호(예지동 일대)
        "수송구역": "수송구역 도시정비형 재개발사업 지구단위계획",  # 서울특별시 고시 제2026-318호
        "효제1구역": "효제1구역 도시정비형 재개발사업 지구단위계획",  # 서울특별시 고시 제2026-145호(효제1·2·3구역)
        "효제2구역": "효제2구역 도시정비형 재개발사업 지구단위계획",
        "효제3구역": "효제3구역 도시정비형 재개발사업 지구단위계획",
        "사직도심": "사직도심 지구단위계획구역",  # 서울시 고시 2000-06-27 결정 · 고시 원문명은 확인 못 함
    }
    ld = lots.reset_index(drop=True)
    dupz = []
    for n, (nm, g) in enumerate(zip(dz["이름"], dz.geometry)):
        L = ld[ld["구역"] == nm]
        far = L["허용"].fillna(L["기준"]).dropna()
        hs = sorted([hparse(t) for t in L["높이"] if any(hparse(t))], key=lambda x: eff(*x))
        e_ = el[el["구역"] == nm]
        nl = int((e_["묶음"] == "건축선").sum())
        ng = int(e_["종류"].isin(["공동개발(지정) 테두리", "공동개발(권장) 테두리"]).sum())
        if len(L):
            l1 = f"획지 {len(L):,}" + (f" · 용적률 {far.min():g}~{far.max():g}%" if len(far) and far.min() != far.max() else f" · 용적률 {far.min():g}%" if len(far) else "")
            l2 = " · ".join(x for x in [
                (f"높이 {hfmt(*hs[0])}" + (f"~{hfmt(*hs[-1])}" if hfmt(*hs[-1]) != hfmt(*hs[0]) else "")) if hs else "",
                f"건축선 {nl}" if nl else "", f"공동개발 {ng}묶음" if ng else ""] if x) or "세부 결정은 고시문 확인"
        else:
            l1, l2 = "토지이음에 획지 자료 없음", "세부 결정은 고시문 확인"
        pt = g.representative_point()
        dupz.append({"name": FULLNAME.get(nm, nm), "f": N + dz0 + n, "x": round(pt.x - ox, 1), "y": round(top - pt.y, 1), "l": [l1, l2], "a": round(g.area)})
    for k, d in enumerate(sorted(dupz, key=lambda d: (round(d["y"] / 300), d["x"]))):
        d["no"] = f"{k + 1:02d}"
    print(f"지구단위계획구역 이름표 {len(dupz)}개")
    print(f"지구단위 세부: 종류 {len(DPT)} · 도형 {len(dp_el):,} · 필지 {len(pv):,} · 묶음 {len(dp_groups):,} · 지침 구역 {len(dp_guide)}")
    # ⑥ 공시지가 지도(2026-12-09): 필지별 개별공시지가 원/㎡ (먼저: python _스크립트/collect_landprice.py run · make)
    lpt = pd.read_csv(sg.gd("필지공시지가_v1.csv"), dtype={"pnu": str, "기준연도": str, "공시일": str}, encoding="utf-8-sig").set_index("pnu")
    lp_year = int(lpt["기준연도"].dropna().astype(int).max())
    lp = p["pnu"].map(lpt["공시지가"]).fillna(-1).astype("int64").tolist()
    lp0 = p["pnu"].map(lpt["전년공시지가"]).fillna(-1).astype("int64").tolist()
    lp_old = np.nonzero((p["pnu"].map(lpt["기준연도"]).fillna(str(lp_year)) != str(lp_year)).to_numpy())[0].tolist()
    lp_meta = {"year": lp_year, "date": str(lpt.loc[lpt["기준연도"] == str(lp_year), "공시일"].mode().iloc[0]), "old": len(lp_old)}
    print(f"공시지가: {sum(v > 0 for v in lp):,}/{N:,}필지 · {lp_year}년(공시 {lp_meta['date']}) · 전년 값으로 채움 {len(lp_old):,}")
    # 건물 추정가(원) · 국세청 건물 기준시가 계산방법(고시 제2025-39호) (먼저: python _스크립트/compute_building_value.py)
    bvt = pd.read_csv(sg.gd("필지건물추정가_v1.csv"), dtype={"pnu": str}, encoding="utf-8-sig").set_index("pnu")
    bv = p["pnu"].map(bvt["건물추정가"]).fillna(0).astype("int64").tolist()
    bvx = p["pnu"].map(bvt["연면적합계"]).fillna(0).round().astype("int64").tolist()
    bvn = p["pnu"].map(bvt["건물수"]).fillna(0).astype("int64").tolist()
    bv_nodate = np.nonzero(p["pnu"].map(bvt["연도없음"]).fillna(0).to_numpy() > 0)[0].tolist()
    print(f"건물 추정가: 필지 {sum(x > 0 for x in bv):,} · 합계 {sum(bv) / 1e12:.2f}조 원 · 신축연도 없는 건물이 있는 필지 {len(bv_nodate):,}")
    # ⑧ 건물 연혁 지도(2026-12-09): 표제부 동별 허가 · 착공 · 사용승인일 + 건축인허가 기본개요(신축 · 증축 · 대수선 · 용도변경 …)
    #    날짜 = YYYYMMDD 정수(월 · 일을 모르면 00, 없거나 1800 ~ 2026 밖이면 0)
    #    ay = 대표 건물(주건축물 · 연면적 큰 것) 사용승인 연도, ly = 최근 사용승인 · 인허가 연도(구분 없는 인허가 · 가설건축물은 뺌)
    #    -1 = 대장 · 인허가 없음, 0 = 있지만 날짜 없음 · 부속 필지(dens.rp)는 대표 지번 값
    def ymd(v):
        s = re.sub(r"\D", "", str(v or ""))
        if len(s) not in (4, 6, 8) or not 1800 <= int(s[:4]) <= 2026:
            return 0
        return int((s + "0000")[:8])
    def pnu_of(it):
        return pnu_head(it) + it["bjdongCd"] + ("2" if str(it.get("platGbCd")) == "1" else "1") + str(int(it["bun"])).zfill(4) + str(int(it["ji"])).zfill(4)
    def recs(folders):
        for f in [f for d in folders for f in sorted(pathlib.Path(d).glob("*.jsonl"))]:
            for line in open(f, encoding="utf-8"):
                r = json.loads(line)
                for it in (r.get("items") or [r]):
                    if isinstance(it, dict):
                        yield it
    HU, hux = [], {}
    def ui(s, L=HU, X=hux):
        s = (s or "").strip()
        if s not in X:
            X[s] = len(L); L.append(s)
        return X[s]
    HB = {k: [] for k in ("i", "n", "u", "p", "s", "a", "f", "t", "m")}
    for it in recs(raw_dirs("API_건축물대장_표제부")):
        try:
            i = pix.get(pnu_of(it))
        except (KeyError, TypeError, ValueError):
            continue
        if i is None:
            continue
        nm = " ".join(x for x in ((it.get("bldNm") or "").strip(), (it.get("dongNm") or "").strip()) if x)
        HB["i"].append(i); HB["n"].append(nm); HB["u"].append(ui(it.get("mainPurpsCdNm")))
        HB["p"].append(ymd(it.get("pmsDay"))); HB["s"].append(ymd(it.get("stcnsDay"))); HB["a"].append(ymd(it.get("useAprDay")))
        HB["f"].append(int(float(it.get("grndFlrCnt") or 0))); HB["t"].append(round(float(it.get("totArea") or 0)))
        HB["m"].append(0 if it.get("mainAtchGbCdNm") == "부속건축물" else 1)
    HK, hkx = [], {}
    HP = {k: [] for k in ("i", "k", "u", "p", "s", "a", "t")}
    for it in recs(raw_dirs("API_건축인허가_기본개요")):
        try:
            i = pix.get(pnu_of(it))
        except (KeyError, TypeError, ValueError):
            continue
        if i is None:
            continue
        HP["i"].append(i); HP["k"].append(ui(it.get("archGbCdNm"), HK, hkx)); HP["u"].append(ui(it.get("mainPurpsCdNm")))
        HP["p"].append(ymd(it.get("archPmsDay"))); HP["s"].append(ymd(it.get("realStcnsDay"))); HP["a"].append(ymd(it.get("useAprDay")))
        HP["t"].append(round(float(it.get("totArea") or 0)))
    ay, ly = np.full(N, -1), np.full(N, -1)
    best = {}
    for n, i in enumerate(HB["i"]):
        key = (HB["m"][n], HB["a"][n] > 0, HB["t"][n])  # 주건축물 → 사용승인일 있는 것 → 연면적 큰 것
        if i not in best or key > best[i][0]:
            best[i] = (key, n)
        ly[i] = max(ly[i], HB["a"][n] // 10000, HB["p"][n] // 10000, HB["s"][n] // 10000)
    for i, (_, n) in best.items():
        ay[i] = HB["a"][n] // 10000
    skip = {hkx.get(""), hkx.get("가설건축물축조허가")}
    for n, i in enumerate(HP["i"]):
        if HP["k"][n] in skip:
            continue
        ly[i] = max(ly[i], HP["p"][n] // 10000, HP["s"][n] // 10000, HP["a"][n] // 10000)
    # 사용승인 연도가 없을 때(2026-12-09 추가)
    #  ae = 추정 연도 [연도, 근거]: 0 신축 · 개축 · 재축 인허가 사용승인일 → 1 대장(대표 건물) 착공일 → 2 대장 허가일 → 3 신축 · 개축 · 재축 인허가 착공일
    #  ab = 그 전에 건물이 있었다는 가장 이른 인허가 연도(증축 · 대수선 · 용도변경 · 발코니 · 허가사항변경)
    #  an = 대장 · 인허가가 없는 이유: 1 30㎡ 이하 조각 2 '대'가 아닌 지목 3 개발제한구역 · 도시자연공원 4 문화유산 지정구역 5 알 수 없음(→ 아래 건물 윤곽으로 5 빈 땅 · 6 대장 없는 건물 · 7 대장 못 찾은 건물로 다시 나눔)
    NEWK = {hkx[k] for k in ("신축", "개축", "재축") if k in hkx}
    OLDK = {hkx[k] for k in ("증축", "대수선", "용도변경", "발코니구조변경", "허가/신고사항변경") if k in hkx}
    est, bnd_y = {}, {}
    for n, i in enumerate(HP["i"]):
        k, p_, s_, a_ = HP["k"][n], HP["p"][n] // 10000, HP["s"][n] // 10000, HP["a"][n] // 10000
        if k in NEWK:
            for y, src in ((a_, 0), (s_, 3)):
                if y and (i not in est or (src, -y) < (est[i][1], -est[i][0])):
                    est[i] = (y, src)
        elif k in OLDK:
            y = min(x for x in (p_, s_, a_) if x) if (p_ or s_ or a_) else 0
            if y and (i not in bnd_y or y < bnd_y[i]):
                bnd_y[i] = y
    for i, (_, n) in best.items():
        for y, src in ((HB["s"][n] // 10000, 1), (HB["p"][n] // 10000, 2)):
            if y and (i not in est or src < est[i][1]):
                est[i] = (y, src)
    for s, r in dens["rp"].items():
        i = int(s)
        if ay[i] == -1: ay[i] = ay[r]
        ly[i] = max(ly[i], ly[r])  # 부속 필지: 자기 기록과 대표 지번 기록 중 나은 쪽
        if r in est and (i not in est or (est[r][1], -est[r][0]) < (est[i][1], -est[i][0])): est[i] = est[r]
        if r in bnd_y and (i not in bnd_y or bnd_y[r] < bnd_y[i]): bnd_y[i] = bnd_y[r]
    ae = {str(i): list(v) for i, v in est.items() if ay[i] <= 0}
    ab = {str(i): y for i, y in bnd_y.items() if ay[i] <= 0 and str(i) not in ae}
    rcol = lambda ks: np.max([sub[f"r_{k}"].astype(float).to_numpy() if f"r_{k}" in sub else np.zeros(N) for k in ks], axis=0) >= 0.5
    her_in = rcol(["문화유산/국가지정문화유산구역", "문화유산/시도지정문화유산구역", "문화유산/등록문화유산구역"])
    gb_in = rcol(["개발제한구역", "도시자연공원구역"])
    jm, ar = p["지목"].fillna("").to_numpy(), p["면적"].to_numpy()
    an = {}
    for i in np.nonzero(ay < 0)[0]:
        if str(i) in ae or str(i) in ab:
            continue
        an[str(i)] = 1 if ar[i] <= 30 else 4 if her_in[i] else 3 if gb_in[i] else 2 if jm[i] != "대" else 5
    # 건물 윤곽 속성: d = 사용승인일 YYYYMMDD(0 = 대장은 있으나 날짜 없음, -1 = 대장 속성이 빈 건물) · i = 필지 번호 · fl 지상층 · nm 이름(용도)
    PURP = dict(zip(["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29"],
                    ["단독주택", "공동주택", "제1종근린생활시설", "제2종근린생활시설", "문화및집회시설", "종교시설", "판매시설", "운수시설", "의료시설", "교육연구시설", "노유자시설", "수련시설", "운동시설", "업무시설", "숙박시설", "위락시설", "공장", "창고시설", "위험물저장및처리시설", "자동차관련시설", "동물및식물관련시설", "자원순환관련시설", "교정및군사시설", "방송통신시설", "발전시설", "묘지관련시설", "관광휴게시설", "장례시설", "야영장시설"]))  # 건축물대장 용도 대분류(코드 앞 두 자리)
    BL = {"f0": N + bld0, "n": len(bldg), "d": [], "i": [], "fl": [], "nm": []}
    for _, r in bldg.iterrows():
        has = any(pd.notna(r.get(c)) and r.get(c) not in ("", 0) for c in ("buld_idntfc_no", "buld_prpos_code", "use_confm_de", "totar"))
        ud = r.get("use_confm_de")
        BL["d"].append(ymd(str(ud)[:10] if pd.notna(ud) else "") if has else -1)  # gpkg에서 날짜가 '1988-11-11 00:00:00'으로 읽힘 → 앞 10자리
        BL["i"].append(pix.get(str(r.get("pnu") or ""), -1))
        BL["fl"].append(int(r["ground_floor_co"]) if pd.notna(r.get("ground_floor_co")) else 0)
        nm = " ".join(str(r[c]).strip() for c in ("buld_nm", "dong_nm") if pd.notna(r.get(c)) and str(r[c]).strip())
        pu = PURP.get(str(r.get("buld_prpos_code") or "")[:2], "")
        BL["nm"].append(" · ".join(x for x in (nm, pu) if x))
    bd = np.array(BL["d"])
    print(f"건물 윤곽: {len(bldg):,}동 · 사용승인일 있음 {(bd > 0).sum():,} · 대장 있으나 날짜 없음 {(bd == 0).sum():,} · 대장 속성 없음 {(bd < 0).sum():,} · 필지 연결 {sum(x >= 0 for x in BL['i']):,}")
    # GIS 날짜를 지금 대장(표제부, 2022~2026 생성)과 대조: GIS 윤곽 · 속성이 다시 지은 건물을 아직 반영하지 못한 곳이 있음
    #  s = 0 GIS 사용승인일 그대로 · 1 GIS 연도가 이 필지 대장에 없음(±1년, 헐린 옛 건물로 봄) → 필지 대표 건물 연도로 바꿈(o = 원래 GIS 날짜)
    #      2 GIS 날짜 없음 → 필지 대표 건물 연도로 채움 · nob = 대장에는 건물이 있는데 GIS 윤곽이 없는 필지(앱에서 필지 모양으로 칠함)
    hy = {}
    for n, i in enumerate(HB["i"]):
        y = HB["a"][n] // 10000
        if y:
            hy.setdefault(i, set()).add(y)
    rpm = {int(s): r for s, r in dens["rp"].items()}
    BL["s"], BL["o"] = [], {}
    for m in range(len(BL["d"])):
        d, i, s = BL["d"][m], BL["i"][m], 0
        if d >= 0 and i >= 0:
            ys, y0 = hy.get(i, set()) | hy.get(rpm.get(i, i), set()), (int(ay[i]) if ay[i] > 0 else 0)
            if d > 0 and ys and y0 and not any(abs(d // 10000 - y) <= 1 for y in ys):
                BL["o"][str(m)] = d; BL["d"][m] = y0 * 10000; s = 1
            elif d == 0 and y0:
                BL["d"][m] = y0 * 10000; s = 2
        BL["s"].append(s)
    has_ol = set(x for x in BL["i"] if x >= 0)
    nob = sorted(int(i) for i in best if i not in has_ol and i not in rpm and land.iat[i])  # best = 자기 표제부가 있는 필지
    print(f"  대장과 대조: 옛 건물로 보고 연도를 바꾼 윤곽 {BL['s'].count(1):,} · 날짜를 채운 윤곽 {BL['s'].count(2):,} · 윤곽 없는 필지(필지로 칠함) {len(nob):,}")
    # '알 수 없음'(an 5) 필지를 건물 윤곽으로 다시 나눔(2026-12-09)
    #  이 필지의 윤곽 = PNU가 이 필지인 윤곽 + 이웃 지번 윤곽 중 이 필지에 10㎡ 이상 · 필지 면적 5% 이상 걸친 것(P.ovl = 걸친 이웃 윤곽 번호)
    #  날짜 있는 윤곽이 있으면 → ae 추정 [연도, 4 이 필지 윤곽 · 5 걸친 이웃 윤곽, 그 윤곽의 필지](가장 많이 걸친 윤곽)
    #  아니면 an 7 = 윤곽에 대장 속성은 있으나 이 지번 대장을 못 찾음 · 6 = 대장 속성 없는 윤곽만(무허가 등) · 5 = 윤곽 없음(빈 땅)
    unk = [int(k) for k, v in an.items() if v == 5]
    pu = gpd.GeoDataFrame({"pi": unk}, geometry=p.geometry.iloc[unk].values, crs=p.crs).to_crs(5186)
    pa = dict(zip(unk, pu.geometry.area))
    ovx = gpd.overlay(pu, gpd.GeoDataFrame({"bi": range(len(bldg))}, geometry=bldg.geometry.values, crs=bldg.crs), how="intersection", keep_geom_type=True)
    oa = {}
    for pi_, bi, a in zip(ovx["pi"], ovx["bi"], ovx.geometry.area):
        oa.setdefault(int(pi_), {})[int(bi)] = float(a)
    for m, i in enumerate(BL["i"]):
        if i in pa:
            oa.setdefault(i, {}).setdefault(m, 0.0)
    ovl, ngis = {}, [0, 0]
    for i in unk:
        s = {m: a for m, a in oa.get(i, {}).items() if BL["i"][m] == i or (a >= 10 and a >= 0.05 * pa[i])}
        if not s:
            continue
        oth = sorted(m for m in s if BL["i"][m] != i)
        if oth:
            ovl[str(i)] = oth
        dated = [m for m in s if BL["d"][m] > 0]
        if dated:
            m = max(dated, key=lambda x: s[x])
            src = 4 if BL["i"][m] == i else 5
            ae[str(i)] = [BL["d"][m] // 10000, src, BL["i"][m]]
            ngis[src - 4] += 1
            del an[str(i)]
        else:
            an[str(i)] = 7 if any(BL["d"][m] == 0 for m in s) else 6
    print(f"  '알 수 없음' {len(unk):,}필지 → 윤곽 날짜로 추정 {sum(ngis):,}(이 필지 윤곽 {ngis[0]:,} · 걸친 이웃 윤곽 {ngis[1]:,}) · "
          + " · ".join(f"{nm} {sum(1 for v in an.values() if v == c):,}" for c, nm in [(7, "대장 못 찾은 건물"), (6, "대장 없는 건물"), (5, "빈 땅")]))
    # GIS 날짜로 추정한 필지 중 그 연도보다 늦은 신축 · 개축 · 재축 허가가 있는 필지 → P.arb = {필지: [허가 연도, 구분]}(다시 지었거나 짓는 중일 수 있음, 앱에서 주황 테두리)
    arb = {}
    for n, i in enumerate(HP["i"]):
        e = ae.get(str(i))
        if not e or e[1] < 4 or HP["k"][n] not in NEWK:
            continue
        y = (HP["p"][n] or HP["s"][n] or HP["a"][n]) // 10000
        if y > e[0] and y > arb.get(str(i), [0])[0]:
            arb[str(i)] = [y, HK[HP["k"][n]]]
    print(f"  그중 GIS 날짜보다 늦은 신축 · 개축 · 재축 허가가 있는 필지(다시 지었을 수 있음) {len(arb):,}")
    landa = land.to_numpy()
    # 정비 · 개발사업 지원 내용(2026-12-09): 사업 종류별 제도 지원 · 구역별 사업 내용을 공식 자료에서 손으로 옮긴 표(출처 URL 포함) → 앱 카드 '지원 내용'
    sup_p = sg.gd("지원사업_내용_v2.json")  # v2 = 공식 출처만(먼저 _스크립트/make_support_content_v02.py)
    SUP = json.loads(sup_p.read_text(encoding="utf-8")) if sup_p.exists() else None
    if SUP is None and not sg.JONGNO:  # 2026-12-11: 다른 구 = 사업 종류별 제도 지원(서울 공통)만, 구역별 내용은 종로구만 정리됨
        jp = GD / "종로구_지원사업_내용_v2.json"
        if jp.exists(): SUP = {**json.loads(jp.read_text(encoding="utf-8")), "areas": {}}
    if SUP: print(f"지원 내용: 사업 종류 {len(SUP['types'])} · 구역 {len(SUP['areas'])}")
    cnt = lambda d: sum(1 for k in d if landa[int(k)])
    print(f"건물 연혁: 동 {len(HB['i']):,} · 인허가 {len(HP['i']):,}(구분 {len(HK)}종) · 땅 필지 사용승인 연도 있음 {int(((ay > 0) & landa).sum()):,} · 날짜 없음 {int(((ay == 0) & landa).sum()):,} · 대장 없음 {int(((ay < 0) & landa).sum()):,}")
    print(f"  빈 곳: 추정 연도 {cnt(ae):,} · 이전 기록 {cnt(ab):,} · 이유 " + " · ".join(f"{nm} {sum(1 for k, v in an.items() if v == c and landa[int(k)]):,}" for c, nm in [(1, "조각"), (4, "문화유산"), (3, "개발제한 · 공원"), (2, "지목"), (7, "대장 못 찾은 건물"), (6, "대장 없는 건물"), (5, "빈 땅")]))
    attr = {
        "meta": {"ox": float(ox), "top": float(top), "W": Wm, "H": Hm, "res": RES, "theta": THETA, "N": N, "ng": NG or N, "nb": NB,
                 "nF": nF, "nR": nR, "nV": nV, "zone0": N + zone0, "her0": N + her0, "bnd": N + bnd_i,
                 "built": pd.Timestamp.now().strftime("%Y-%m-%d"), "mismatch": [mc, mo], "lp": lp_meta,
                 "gu": GU, "guName": GU_NAME, "pnu0": PNU0, **({"ex": EX} if EX else {}),
                 # 구 경계(EPSG:5186, 5 m 단순화, 가장 큰 조각 바깥선) → 지도 화면 자료 밖 바탕
                 "gb": [[round(x), round(y)] for x, y in max(getattr(bnd, "geoms", [bnd]), key=lambda g: g.area).simplify(5).exterior.coords]},
        "groups": groups, "items": items, "dongs": dongs, "jimoks": jimoks, "her": her_info,
        "zones": [{"name": r["이름"], "kind": r["소분류"], "code": r["코드"], "step": r["추진단계"], "level": int(r["level"]),
                   # ⑤ 정비 · 개발사업 지도 이름표용: 대표점(지도 좌표) · 종로구 안 면적
                   "x": round(r.geometry.representative_point().x - ox, 1), "y": round(top - r.geometry.representative_point().y, 1),
                   "a": round(float(r.geometry.intersection(bnd).area)), "f": N + zone0 + n}
                  for n, (_, r) in enumerate(z.iterrows())],
        "pz": pz, "R": R, "D": D, "dup": dup, "dupInfo": dup_info, "blds": blist,
        "lots": lot_list, "lotZones": [du["구역"][z] for z in zids], "lotUse": lot_use, "dp": dp, "hsrc": hsrc, "hsrcv": hsv, "dupZones": dupz, "MS": MS, "MS0": MS0,
        "H": {"b": HB, "p": HP, "u": HU, "k": HK}, "BL": BL,
        "SUP": SUP,  # 정비 · 개발사업 지원 내용(손으로 정리, 2026-12-09)
        "P": {"dong": [dix[c] for c in p["code"]], "jibun": p["지번"].fillna("").tolist(),
              "jimok": [jix[j] for j in p["지목"].fillna("?")], "area": np.round(p["면적"]).astype(int).tolist(),
              "bld": pb, "san": [1 if x[10] == "2" else 0 for x in p["pnu"]],
              "y": np.nonzero(p["y_신축2125"].to_numpy())[0].tolist(), "elev": elev, "dens": dens,
              "lp": lp, "lp0": lp0, "lpOld": lp_old, "bv": bv, "bvx": bvx, "bvn": bvn, "bvNoDate": bv_nodate,
              "ay": ay.tolist(), "ly": ly.tolist(), "ae": ae, "ab": ab, "an": an, "nob": nob, "ovl": ovl, "arb": arb},
    }
    b64 = lambda b: base64.b64encode(gzip.compress(b, 9)).decode()
    # 2026-12-11 사용자 요청: 화면 글에 내부 버전(지표 v2 등)을 보이지 않음
    ajs = re.sub(r"지표 v\d+에서", "진단에서", re.sub(r"지표 v\d+는", "진단은", json.dumps(attr, ensure_ascii=False, separators=(",", ":"))))
    g64, a64 = b64(geo), b64(ajs.encode())
    html = (pathlib.Path(__file__).parent / "app_template_v06.html").read_text(encoding="utf-8")
    DD = OUT / "데이터"
    DD.mkdir(parents=True, exist_ok=True)
    gu_js = f'(window.GU_DATA=window.GU_DATA||{{}})["{GU}"]={{geo:"{g64}",attr:"{a64}"}};\n'
    (DD / f"{GU}.js").write_text(gu_js, encoding="utf-8")
    # 목록: 이미 빌드한 다른 구는 그대로 두고 이 구만 넣거나 바꿈(구 코드 순)
    lp_ = DD / "목록.js"
    # 구마다 목록_<코드>.json을 쓰고 목록.js는 그 파일들을 모아 다시 씀(여러 구를 동시에 빌드해도 빠지지 않게)
    ent = {"code": GU, "name": GU_NAME, "N": N, "built": attr["meta"]["built"], "v": pd.Timestamp.now().strftime("%Y%m%d%H%M"), "dongs": sorted({d["name"] for d in dongs}),
           "box": [attr["meta"][k] for k in ("ox", "top", "W", "H")], "gb": attr["meta"].get("gb")}  # 2026-12-11 서울 전체: 다른 구 그림 자리 · 경계
    (DD / f"목록_{GU}.json").write_text(json.dumps(ent, ensure_ascii=False), encoding="utf-8")
    gl = sorted((json.loads(f.read_text(encoding="utf-8")) for f in DD.glob("목록_*.json")), key=lambda g: g["code"])
    lp_.write_text("window.GU_LIST=" + json.dumps(gl, ensure_ascii=False) + ";\n", encoding="utf-8")
    (OUT / "부지진단_앱_v10.html").write_text(html, encoding="utf-8")
    print(f"묶음 {len(groups)} · 항목 {len(items)} · 도형 {len(g64)/1e6:.2f}MB · 속성 {len(a64)/1e6:.2f}MB → {DD / (GU + '.js')} {len(gu_js)/1e6:.2f}MB · 앱 {len(html)/1e6:.2f}MB · 목록 {len(gl)}개 구")


if __name__ == "__main__":
    main()
