"""서울 전역 토지이용계획 지역·지구(333종)를 분류하고 종로구와 비교한다.

주제 폴더에서 실행 (pandas가 있는 파이썬):
  python _스크립트/seoul_regulation_types.py

입력: 가공자료/서울_토지이용계획_지역지구집계.csv (collect_landuse_seoul.py summary 결과)
      원자료/API_토지이용계획_서울/*/*.csv.gz (자치구별 종류 수를 셀 때)
출력: 가공자료/서울_규제종류_분류.csv      코드마다 분류·필지수·자치구수·종로구 유무
      가공자료/서울_자치구별_규제종류수.csv  자치구마다 종류 수(전체 / 도시계획시설 뺀 것),
                                           필지 하나에 겹친 규제 수(평균, 8개 이상 비율)

분류는 코드 앞자리(토지이용규제정보서비스 체계)를 따르고, 몇몇은 코드별로 정했다.
build_data_map.py의 종로구 분류와 이름을 맞췄다. 종로구에 없던 산업·특구, 개발사업, 공항·교통은 새로 둠.
"""
import pathlib
import pandas as pd

SRC = pathlib.Path("가공자료/서울_토지이용계획_지역지구집계.csv")
RAW = pathlib.Path("원자료/API_토지이용계획_서울")
FACILITY = "도시계획시설"

BY_CODE = {
    "UQA002": "개발 · 건축 제한", "UQQ900": "개발 · 건축 제한",
    "UQQ600": "서울 전역 동일", "UBA100": "서울 전역 동일", "UMZ100": "서울 전역 동일",
    "UNE200": "서울 전역 동일", "UNE201": "서울 전역 동일",  # 대공방어협조구역: 둘이 합쳐 서울 거의 전부(위탁고도만 다름)
    "UOH100": "용도지구", "ZA0104": "용도지구", "ZA0105": "용도지구",
    "UDV100": "용도구역", "UQQ810": "용도구역", "UQQ400": "용도구역", "UQQ999": "용도구역", "UQQ000": "용도구역",
    "ZA0011": "자연 · 생태 · 산지", "ZA0006": "국가유산 · 역사", "ZQ0001": "경관",
    "UPB200": "하천 · 재해", "UPB210": "하천 · 재해", "UPB999": "하천 · 재해",
    "UBX200": "정비 · 재생", "UBX400": "정비 · 재생", "UJD200": "자연 · 생태 · 산지",
    "ULB120": "산업 · 특구", "UM1100": "자연 · 생태 · 산지", "UM2100": "자연 · 생태 · 산지",
}
BY_PREFIX = [  # 앞에서부터 먼저 맞는 것
    (("UQA",), "용도지역"),
    (("UQF", "UQG", "UQH", "UQI", "UQK", "UQM", "UQN", "UQP"), "용도지구"),
    (("UQQ3",), "지구단위계획"),
    (("UDX", "UDZ", "UQZ"), "개발 · 건축 제한"),
    (("ZA",), "서울시 · 자치구 조례"),
    (("UOC", "UOE"), "국가유산 · 역사"),
    (("UOA",), "교육환경"),
    (("UMA", "UMB", "UMC", "UMS", "UMK", "UMI", "UMJ", "UFM", "UFE", "UFK", "UFQ"), "자연 · 생태 · 산지"),
    (("UJB", "UJC"), "하천 · 재해"),
    (("UNE",), "군사"),
    (("UIG", "UIN", "UIA", "UIK", "UIJ"), "공항 · 교통"),
    (("UDT", "UDA", "UDK", "UDJ", "UDR", "UDS", "UDQ", "UQR", "UBP"), "정비 · 재생"),
    (("UDL", "UDW", "UDP", "UDY", "UDE"), "개발사업 지구"),
    (("UH", "UBK"), "산업 · 특구"),
    (("UQS", "UQT", "UQU", "UQV", "UQW", "UQX", "UQY"), FACILITY),
]
ORDER = ["용도지역", "용도지구", "용도구역", "지구단위계획", "개발 · 건축 제한", "서울시 · 자치구 조례",
         "국가유산 · 역사", "경관", "자연 · 생태 · 산지", "하천 · 재해", "교육환경", "군사",
         "공항 · 교통", "서울 전역 동일", "정비 · 재생", "개발사업 지구", "산업 · 특구", FACILITY, "분류 안 됨"]


def classify(code):
    if code in BY_CODE:
        return BY_CODE[code]
    for prefixes, cat in BY_PREFIX:
        if code.startswith(prefixes):
            return cat
    return "분류 안 됨"


def main():
    s = pd.read_csv(SRC, dtype={"코드": str})
    s["분류"] = s["코드"].map(classify)
    s["종로구에 있음"] = s["종로구"] > 0
    out = s[["코드", "이름", "분류", "필지수", "필지비율%", "자치구수", "종로구", "종로구에 있음"]]
    out = out.rename(columns={"종로구": "종로구 필지수"})
    out["분류"] = pd.Categorical(out["분류"], ORDER, ordered=True)
    out = out.sort_values(["분류", "필지수"], ascending=[True, False])
    out.to_csv("가공자료/서울_규제종류_분류.csv", index=False, encoding="utf-8-sig")

    # 자치구별 종류 수
    gu_cols = [c for c in s.columns if c.endswith("구") and c not in ("이름",)]
    fac = set(s.loc[s["분류"] == FACILITY, "코드"])
    rows = []
    for gu in gu_cols:
        present = set(s.loc[s[gu] > 0, "코드"])
        rows.append({"자치구": gu, "종류": len(present), "도시계획시설 뺀 종류": len(present - fac)})
    g = pd.DataFrame(rows)

    # 필지 하나에 겹친 규제 수. 서울 전역 동일(토지거래허가·과밀억제·가축사육제한·대공방어협조), 도시지역,
    # 도시계획시설은 뺀다. 같은 필지의 같은 코드는 한 번만 센다.
    same = set(s.loc[s["분류"] == "서울 전역 동일", "코드"]) | {"UQA01X", "UQA001"}
    raw = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(RAW.glob("*/*.csv.gz"))], ignore_index=True)
    n_all = raw.groupby(raw["pnu"].str[:5])["pnu"].nunique()
    raw = raw[raw["code"].notna() & ~raw["code"].isin(fac | same)]
    per = raw.groupby("pnu")["code"].nunique()
    gu_of = per.index.str[:5]
    names = {"11110": "종로구", "11140": "중구", "11170": "용산구", "11200": "성동구", "11215": "광진구",
             "11230": "동대문구", "11260": "중랑구", "11290": "성북구", "11305": "강북구", "11320": "도봉구",
             "11350": "노원구", "11380": "은평구", "11410": "서대문구", "11440": "마포구", "11470": "양천구",
             "11500": "강서구", "11530": "구로구", "11545": "금천구", "11560": "영등포구", "11590": "동작구",
             "11620": "관악구", "11650": "서초구", "11680": "강남구", "11710": "송파구", "11740": "강동구"}
    # 하나도 안 걸린 필지(0개)도 평균에 넣는다
    tot = per.groupby(gu_of).sum()
    many = (per >= 8).groupby(gu_of).sum()
    o = pd.DataFrame({"필지수": n_all, "필지당 평균 규제 수": (tot / n_all).round(2),
                      "8개 이상 겹친 필지%": (many / n_all * 100).round(1)}).fillna(0)
    o.index = o.index.map(names)
    g = g.merge(o, left_on="자치구", right_index=True).sort_values("필지당 평균 규제 수", ascending=False)
    g.to_csv("가공자료/서울_자치구별_규제종류수.csv", index=False, encoding="utf-8-sig")

    t = out.groupby("분류", observed=True).agg(서울=("코드", "size"), 종로구=("종로구에 있음", "sum"))
    print(t.to_string())
    print(f"합계 서울 {len(out)}종 · 종로구 {int(out['종로구에 있음'].sum())}종 · "
          f"도시계획시설 뺀 서울 {int((out['분류'] != FACILITY).sum())}종")
    print(g.to_string(index=False))


if __name__ == "__main__":
    main()
