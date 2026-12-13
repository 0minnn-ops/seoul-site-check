"""정비 · 개발사업 지원 내용 v2 (2026-12-09)

v1(가공자료/종로구_지원사업_내용_v1.json)에서 공식 출처로 확인되지 않는 항목을 뺀다.
사용자 요청: "근거가 공식이 아닌 경우는 제외, 공식으로 확인할 수 있는 경우만"

공식 = 서울시(주택 · 도시계획 누리집, 서울도시재생포털, 정비사업 정보몽땅, 내 손안에 서울 중 서울시 · 언론담당관 글),
       국토교통부, 국가법령정보센터, 토지이음 고시 · 공람, 서울시의회 · 종로구의회 회의록
뺀 것 = 언론 기사, 내 손안에 서울의 시민기자 · 서울미디어메이트 글(작성자 칸으로 확인), 건축공간연구원 보고서,
        그 출처에만 기댄 항목(v1에 '언론'으로 표시한 항목)
v1을 만들 때 줄이면서 빠진 서울시의회 · 종로구의회 출처는 되살린다.

주제 폴더에서 실행: python _스크립트/make_support_content_v02.py
"""
import json, pathlib, re

GD = pathlib.Path("가공자료")
D = json.loads((GD / "종로구_지원사업_내용_v1.json").read_text(encoding="utf-8"))

NONOFF_HOST = ("go.seoul.co.kr", "metroseoul.co.kr", "news.mtn.co.kr", "ajunews.com", "dailian.co.kr", "etoday.co.kr",
               "news.skbroadband.com", "news.bbsi.co.kr", "aurum.re.kr")
NONOFF_URL = {"https://mediahub.seoul.go.kr/archives/1303531",   # 시민기자(창덕궁 일대 1.9km)
              "https://mediahub.seoul.go.kr/archives/2012688",   # 시민기자(북촌 관광객 방문 제한)
              "https://mediahub.seoul.go.kr/archives/1014176"}   # 서울미디어메이트(행촌권 현장시장실)
NEWS = re.compile(r"(\(|,\s*)언론|언론\s*(,|\))")  # v1의 '(언론)' · '(계획, 언론)' 표시('종교·문화·언론·학교' 같은 말은 안 걸림)
NEWS_SENT = ("언론", "메트로신문", "데일리안", "이투데이", "아주경제", "서울신문", "MTN", "SK브로드밴드", "BBS", "시민기자", "현장시장실 기사")

SMC = {
    "세운": ["https://mas.smc.seoul.kr/record/recordView.do?key=ca3d5bb94f7fba76c52a5ccdbbe56ba7584ea32288c3f0952f235aaa7c7e2e9f24adad0892d8ba9d",
             "https://mas.smc.seoul.kr/record/appendixDownload.do?key=74976ee0d8ba464bd5979b176e780b737e2f4a07b9bc7a5312538a4c527c380c6ed8f9ee633bddd5&download=Y"],
    "정동": ["https://ms.smc.seoul.kr/record/recordView.do?key=54004bab2f00f32981e212f162ddbafbd100d1d412985357543fdc8d282cf96037440a13dbf5d911"],
    "경복궁": ["https://ms.smc.seoul.kr/kr/assembly/appendix.do?sTh=10&session=&committeeCode=&keyword=&pageNum=10",
               "https://ms.smc.seoul.kr/record/appendixDownload.do?key=68b44dee7e3d95f432e3189743d28dd7e04586db685061e060357cfeb8c380ea630355dc3be160e2"],
    "북촌": ["https://ms.smc.seoul.kr/record/recordView.do?key=deacbd8df0decd0ca525f865855f97aab0645a48e06290775cc7de84e9f569cc4378b35daafd0b52",
             "https://ms.smc.seoul.kr/record/appendixDownload.do?key=b133db6199bdb77c878884ed7a5df67b03471705be618394a9728946f8f24b365b86ecf4b7381677&download=Y"],
    "종로구의회": "https://bookcouncil.jongno.go.kr/record/recordView.do?key=8e0b5a7f5b2268733092292403820305d43e1364434b064b1889e050c06a07175346732175de1ac9&keyword=",
}
# 구역별로 손으로 고친 것: 언론에만 기댄 현황 · 기간을 공식 자료 기준 글로 바꾸고, 되살릴 출처를 더함
OV = {
    "세운상가 일대": {"period": "2015~2024(당초 2015~2019, 2024.10 서울시의회 검토보고의 변경안 기준)", "src_add": SMC["세운"]},
    "정동 일대": {"src_add": SMC["정동"]},
    "경복궁 서측 청운효자,사직동": {"status": "마중물사업 추진 중(서울플랜+ 추진단계) · 계획기간(~2025) 뒤 변경 여부는 공식 자료로 확인 못 함",
                                  "src_add": SMC["경복궁"] + [SMC["종로구의회"]]},
    "북촌 가회구역": {"status": "마중물사업 추진 중 · 2023.12.28 활성화계획 확정(서울시 현황표) · 종로구 2023회계연도 집행 3.2억(종로구의회 결산)",
                    "src_add": SMC["북촌"] + [SMC["종로구의회"]]},
    "옥인동": {"status": "설계/공사(서울시 총괄표, 2025-06) · 정비계획 변경으로 높이 3층(12m)→4층(16m)(2025-07-17 고시)"},
    "행촌마을": {"projects": [["행촌공터(성곽마을 앵커시설 2·3호점)", "행촌권 성곽마을 주민협의체가 운영자를 모집해 운영(2018 공고, 행정절차는 서울시)"]]},
}
NOTE_ADD = {
    "창의문인왕,백악마을": "단위사업 · 사업비는 공식 자료로 확인 못 해 넣지 않음.",
    "옥인동": "생활기반시설 사업비 · 시설 내역은 공식 자료로 확인 못 해 넣지 않음.",
    "충신윗마을": "도시가스 · 상하수도 · 생활도로 계획은 공식 자료로 확인 못 해 넣지 않음.",
    "행촌마을": "행촌공터 1~3호점의 시설 내용은 공식 자료로 확인 못 해 넣지 않음.",
}
# 메모를 통째로 바꿀 구역(언론에서 온 문장이 언론이라는 말 없이 섞인 곳)
NOTE_SET = {
    "창덕궁앞(낙원상가)": "정식 명칭은 '창덕궁 앞 도성한복판'. 2018 확정계획의 세부사업 수 · 사업비 총액은 공식 자료로 확인 못 함.",
    "이화마을": "2014 선정(성곽마을 이화충신권), 16,882㎡. 이화제1주택재개발구역 해제 서울특별시고시 제2019-76호(2019-02-21). 이화 단독 정비구역 지정 고시번호 · 일자는 찾지 못함. 낙산성곽길 정비는 서울시 2020-03 발표. 도시가스 · 상하수도 · 생활도로 계획은 공식 자료로 확인 못 해 넣지 않음.",
}

def off(u):
    return u not in NONOFF_URL and not any(h in u for h in NONOFF_HOST)

def clean_note(s):
    ss = [x for x in re.split(r"(?<=[.)])\s+", s or "") if x and not any(k in x for k in NEWS_SENT)]
    return " ".join(ss)

dropped = []
for nm, a in D["areas"].items():
    o = OV.get(nm, {})
    for f in ("budget", "period", "status"):
        if f in o:
            a[f] = o[f]
        elif a.get(f) and NEWS.search(a[f]):
            dropped.append((nm, f, a.pop(f)))
    if "projects" in o:
        dropped += [(nm, "단위사업", p[0]) for p in a.get("projects", [])]
        a["projects"] = o["projects"]
    else:
        keep = [p for p in a.get("projects", []) if not NEWS.search(p[1] or "")]
        dropped += [(nm, "단위사업", p[0]) for p in a.get("projects", []) if p not in keep]
        a["projects"] = keep
    kb = [b for b in a.get("benefit", []) if not NEWS.search(b)]
    dropped += [(nm, "소유자 지원", b) for b in a.get("benefit", []) if b not in kb]
    a["benefit"] = kb
    src = [u for u in a.get("src", []) if off(u)]
    dropped += [(nm, "출처", u) for u in a.get("src", []) if not off(u)]
    a["src"] = src + [u for u in o.get("src_add", []) if u not in src]
    n = NOTE_SET.get(nm) or clean_note(a.get("note"))
    if nm in NOTE_ADD:
        n = (n + " " + NOTE_ADD[nm]).strip()
    a["note"] = n
    for k in [k for k, v in a.items() if v in (None, "", [])]:
        del a[k]
for t in D["types"].values():
    bad = [x for x in t["support"] if not off(x[1])]
    assert not bad, bad  # 사업 종류별 지원은 모두 공식 출처(법령 · 서울시 · 국토부)
D["made"] = "2026-12-09 (v2: 공식 출처만)"
D["how"] = ("사업 종류별 제도 지원(types)과 구역별 사업 내용(areas)을 서울시 · 국토부 · 국가법령정보센터 · 토지이음 고시 · "
            "서울시의회 · 종로구의회 자료에서 옮김 · 언론 기사 · 시민기자 글 · 연구원 보고서에만 기댄 내용은 뺌 · 항목마다 출처 URL")
out = GD / "종로구_지원사업_내용_v2.json"
out.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"→ {out} · 사업 종류 {len(D['types'])} · 구역 {len(D['areas'])} · 뺀 것 {len(dropped)}개")
for d in dropped:
    print("  -", " | ".join(str(x)[:70] for x in d))
