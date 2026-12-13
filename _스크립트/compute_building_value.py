"""필지별 건물 추정가(원) — 국세청 「건물 기준시가 계산방법」(고시 제2025-39호, 2026-01-01 시행)으로 계산. (2026-12-09, 앱 '토지 + 건물 추정'용)

주제 폴더에서 실행 (geopandas/pyogrio가 있는 파이썬, 먼저 collect_landprice.py run · make):
  python _스크립트/compute_building_value.py      → 가공자료/종로구_필지건물추정가_v1.csv

건물 하나(건축물대장 표제부 한 줄 = 동 하나)의 추정가
  = 연면적 × ㎡당 금액
  ㎡당 금액 = 신축가격기준액 860,000원 × 구조지수 × 용도지수 × 위치지수 × 경과연수별 잔가율 (1,000원 미만 버림)
  - 개별건물 특성 조정률(상속 · 증여만)은 넣지 않음 = 양도소득세 기준시가와 같은 식
  - 위치지수 = 그 필지의 ㎡당 개별공시지가 구간(고시 제9조)
  - 잔가율 = max(10%, 1 − 연상각률 × (2026 − 신축연도)) · 신축연도 = 사용승인일 → 없으면 허가일 · 착공일
    → 셋 다 없으면 최종잔존가치율 10%(오래된 건물로 봄, '연도없음'으로 셈)
  - 구조 · 용도 이름은 건축물대장 표기를 고시 표에 맞춰 옮김(아래 STRUCT · use_index). 고시에 없는 용도(교정 · 군사 · 공공용)는 100
필지 = 표제부의 대지 지번(대표 지번). 건물이 여러 필지에 걸쳐 있어도 대표 지번 한 곳에 모두 들어감.
이 값은 세금용 기준시가 방식의 추정이고, 보상 감정평가(재조달원가 기준)는 보통 이보다 높다.
"""
import json, math, pathlib, re
import pandas as pd
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import seoul_gu as sg  # 2026-12-10 서울 전역: 환경변수 GU로 구를 고름(없으면 종로구, 경로도 그대로)

YEAR, BASE = 2026, 860_000
RATE = {1: 0.018, 2: 0.0225, 3: 0.03, 4: 0.045}     # 제10조 그룹별 연상각률 · 최종잔존가치율 10%
# 제9조 위치지수: (상한 미만 원/㎡, 지수)
LOC = [(2e4, 78), (3e4, 83), (5e4, 85), (7e4, 86), (1e5, 87), (1.3e5, 88), (1.5e5, 89), (1.8e5, 90), (2e5, 91), (3e5, 92),
       (3.5e5, 93), (5e5, 94), (6.5e5, 97), (8e5, 100), (1e6, 102), (1.2e6, 104), (1.6e6, 106), (2e6, 108), (2.5e6, 114),
       (3e6, 116), (3.5e6, 118), (4e6, 120), (4.5e6, 122), (5e6, 124), (5.5e6, 126), (6e6, 128), (7e6, 130), (8e6, 132),
       (9e6, 134), (1e7, 137), (1.5e7, 140), (2e7, 143), (2.5e7, 146), (3e7, 149), (3.5e7, 152), (4e7, 155), (4.5e7, 158),
       (5e7, 161), (5.5e7, 164), (6e7, 167), (6.5e7, 170), (7e7, 173), (7.5e7, 176), (8e7, 179), (math.inf, 182)]


def loc_index(v):
    if v is None or not (v > 0):                 # 없음 · NaN
        return 100, False
    return next(ix for ub, ix in LOC if v < ub), True


def struct(nm, etc):
    """제7조 구조지수 · 제10조 ③ 그룹. (지수, 그룹, 기본값 썼나)"""
    nm, etc = (nm or "").strip(), (etc or "").strip()
    if "통나무" in nm:
        return 135, 1, False
    if "철골철근" in nm or "철골콘크리트" in nm:
        return 110, 1, False
    if nm in ("철근콘크리트구조", "프리케스트콘크리트구조", "석구조", "기타콘크리트구조"):
        return 100, 1, False
    if nm == "일반목구조":                       # 대장의 '목조' · 한식목구조 → 고시 '목조'(100, Ⅱ그룹)
        return 100, 2, False
    if nm == "스틸하우스조":
        return 100, 2, False
    if nm in ("일반철골구조", "기타강구조"):
        return 95, 2, False
    if nm == "벽돌구조":                         # 연와조 95 · 시멘트벽돌조 90 (둘 다 Ⅱ그룹)
        if re.search(r"세멘|시멘", etc) and not re.search(r"연와|적벽돌|붉은", etc):
            return 90, 2, False
        return 95, 2, False
    if nm in ("블록구조", "시멘트블럭조"):        # 보강블록조 95(Ⅱ) · 시멘트블록조 90(Ⅲ)
        return (95, 2, False) if "보강" in etc else (90, 3, False)
    if nm == "기타조적구조":
        return 90, 2, False
    if nm == "경량철골구조":
        return 79, 3, False
    if nm == "조립식판넬조":
        return 80, 3, False
    if nm == "강파이프구조":
        return 59, 4, False
    return 100, 1, True                          # 기타구조 · 빈칸


def use_index(nm, etc, area):
    """제8조 용도지수. (지수, 기본값 썼나)"""
    nm, etc = (nm or "").replace(" ", ""), (etc or "")
    if nm == "공동주택":
        return (110 if "아파트" in etc else 100), False
    if nm == "단독주택":
        return 100, False
    if "근린생활" in nm:
        return 95, False
    if nm == "업무시설":
        return (135 if "오피스텔" in etc else 115), False
    if nm == "숙박시설":
        if re.search(r"호텔", etc):
            return 130, False
        if re.search(r"게스트|민박|한옥체험|홈스테이", etc):
            return 120, False
        if "여인숙" in etc:
            return 100, False
        if "다중생활" in etc:
            return 105, False
        return 112, False                        # 여관 · 모텔
    if nm in ("판매시설", "판매및영업시설"):
        if "백화점" in etc:
            return 135, False
        if re.search(r"시장|도매|공판|경매", etc):
            return 85, False
        return (125 if area >= 3000 else 95), False
    if nm == "문화및집회시설":
        return (110 if re.search(r"박물관|미술관|전시|기념관|과학관|문화관|체험관", etc) else 115), False
    if nm == "종교시설":
        return 100, False
    if nm == "운동시설":
        return 105, False
    if nm == "의료시설":
        return (125 if "종합병원" in etc else 110), False
    if nm in ("교육연구시설", "교육연구및복지시설"):
        return (107 if re.search(r"학원|교습", etc) else 102), False
    if nm == "노유자시설":
        return (85 if re.search(r"경로당|양로|고아원|노인주거", etc) else 109), False
    if nm == "수련시설":
        return 110, False
    if nm in ("방송통신시설", "관광휴게시설"):
        return 110, False
    if nm == "운수시설":
        return 120, False
    if nm == "위락시설":
        if "무도장" in etc:
            return 140, False
        if "무도학원" in etc:
            return 90, False
        if "단란" in etc:
            return 115, False
        return 130, False                        # 유흥주점 등
    if nm == "공장":
        return (115 if "지식산업" in etc else 78), False
    if nm == "창고시설":
        return (105 if re.search(r"냉동|냉장", etc) else 75), False
    if nm == "위험물저장및처리시설":
        return 90, False
    if nm == "자동차관련시설":
        if "주차" in etc:
            return 60, False
        if re.search(r"세차|폐차|검사|정비공장|차고", etc):
            return 67, False
        return 75, False
    if nm == "동물및식물관련시설":
        return 55, False
    if nm == "발전시설":
        return 90, False
    if nm == "묘지관련시설":
        return 130, False
    if nm == "장례시설":
        return 115, False
    return 100, True                             # 교정 · 군사 · 공공용 · 빈칸


def build_year(it):
    for k in ("useAprDay", "pmsDay", "stcnsDay"):
        s = str(it.get(k) or "").strip()
        if len(s) >= 4 and s[:4].isdigit() and 1800 < int(s[:4]) <= YEAR:
            return int(s[:4]), k
    return None, None


def main():
    import pyogrio
    p = pyogrio.read_dataframe(sg.gd("필지지표_v2.gpkg"), columns=["pnu"], read_geometry=False)
    p["pnu"] = p["pnu"].astype(str)
    lp = pd.read_csv(sg.gd("필지공시지가_v1.csv"), dtype={"pnu": str}, encoding="utf-8-sig").set_index("pnu")["공시지가"]
    rows = {}
    for f in sorted(pathlib.Path(sg.raw("API_건축물대장_표제부")).glob("*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            for it in (r.get("items") or [r]):
                rows[it.get("mgmBldrgstPk") or f"{f.stem}:{len(rows)}"] = it
    out, n_skip = [], 0
    for it in rows.values():
        try:
            pnu = sg.GU + it["bjdongCd"] + ("2" if str(it.get("platGbCd")) == "1" else "1") + \
                str(int(it["bun"])).zfill(4) + str(int(it["ji"])).zfill(4)
        except (KeyError, TypeError, ValueError):
            n_skip += 1
            continue
        area = float(it.get("totArea") or 0)
        si, grp, s_def = struct(it.get("strctCdNm"), it.get("etcStrct"))
        ui, u_def = use_index(it.get("mainPurpsCdNm"), it.get("etcPurps"), area)
        li, l_ok = loc_index(lp.get(pnu))
        yr, ysrc = build_year(it)
        res = 0.1 if yr is None else max(0.1, 1 - RATE[grp] * (YEAR - yr))
        unit = math.floor(BASE * si / 100 * ui / 100 * li / 100 * res / 1000) * 1000
        out.append({"pnu": pnu, "연면적": area, "㎡당": unit, "추정가": unit * area, "연도없음": yr is None,
                    "연도출처": ysrc or "", "기본구조": s_def, "기본용도": u_def, "위치지수없음": not l_ok})
    b = pd.DataFrame(out, columns=["pnu", "연면적", "㎡당", "추정가", "연도없음", "연도출처", "기본구조", "기본용도", "위치지수없음"])
    if b.empty:  # 건축물대장을 아직 못 받은 구(2026-12-10 강남 · 송파 · 강동: 일일 요청 한도) → 빈 표
        pd.DataFrame(columns=["pnu", "건물수", "연면적합계", "건물추정가", "연도없음", "기본값"]).to_csv(sg.gd("필지건물추정가_v1.csv"), index=False, encoding="utf-8-sig")
        print(f"표제부 0동 → 빈 표 {sg.gd('필지건물추정가_v1.csv')}")
        return
    g = b.groupby("pnu").agg(건물수=("pnu", "size"), 연면적합계=("연면적", "sum"), 건물추정가=("추정가", "sum"),
                             연도없음=("연도없음", "sum"), 기본값=("기본구조", "sum")).reset_index()
    g["건물추정가"] = g["건물추정가"].round().astype("int64")
    g["연면적합계"] = g["연면적합계"].round(1)
    g = g[g["pnu"].isin(set(p["pnu"]))]
    dst = sg.gd("필지건물추정가_v1.csv")
    g.to_csv(dst, index=False, encoding="utf-8-sig")
    inn = b[b["pnu"].isin(set(p["pnu"]))]
    print(f"표제부 {len(rows):,}동(지번 없음 {n_skip}) · 종로구 필지에 이어진 건물 {len(inn):,}동 · 필지 {len(g):,}개 → {dst}")
    print(f"  신축연도: 사용승인일 {(inn['연도출처'] == 'useAprDay').sum():,} · 허가일 {(inn['연도출처'] == 'pmsDay').sum():,} · "
          f"착공일 {(inn['연도출처'] == 'stcnsDay').sum():,} · 없음(잔가율 10%) {inn['연도없음'].sum():,}")
    print(f"  구조 기본값 {inn['기본구조'].sum():,} · 용도 기본값 {inn['기본용도'].sum():,} · 위치지수 없음(100) {inn['위치지수없음'].sum():,}")
    print(f"  ㎡당 금액(연면적) 분위: {inn['㎡당'].quantile([.1, .25, .5, .75, .9]).round(-3).astype(int).tolist()}")
    print(f"  건물 추정가 합계 {g['건물추정가'].sum() / 1e12:.2f}조 원")


if __name__ == "__main__":
    main()
