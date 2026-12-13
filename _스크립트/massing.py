"""필지별 '지을 수 있는 덩어리'(층별 바닥) 계산 — 앱 ② 용도지역 · 3D 규모에서 씀. (2026-12-06)

규칙(단순화한 모형, 법적 판단 아님)
  1. 건축 가능 범위 = 필지 경계에서 EDGE(0.5 m) 안쪽
     (서울시 건축조례 '대지 안의 공지' 최소값을 모든 경계에 똑같이 적용 · 용도 · 규모별로 더 큰 값은 반영 안 함)
     − 지구단위계획 건축한계선 · 건축지정선 · 벽면한계선 · 벽면지정선 바깥 띠(선으로 자른 조각 중 가장 큰 쪽만 남김)
  2. 바닥(2026-12-07 사용자 결정: 대지 경계 0.5 m는 늘 적용, 앱 체크는 높이 · 일조 · 지구단위 건축선만 켜고 끔)
     기본 바닥 Foff = 필지를 중심 기준으로 '대지 × 상한 건폐율'만큼 줄인 모양이 경계 0.5 m 안(B0)에 들어가면 그대로, 아니면 B0를 그 면적까지 줄인 모양
     (B0가 더 작으면 B0 그대로 → why 128, 건폐율을 다 못 씀 · 켜고 끄기와 상관없음)
     규정 바닥 = Foff가 건축선까지 뺀 범위(B) 안에 들어가면 그대로, 아니면 B를 그 면적까지 줄인 모양 → why 1
  3. 정북 일조(건축법 제61조 · 시행령 제86조, 전용 · 일반주거지역만): 높이 10 m 이하 층은 정북 인접 대지경계에서 1.5 m 이상,
     10 m 넘는 층은 그 층 높이의 1/2 이상 띄움. 2026-12-07 고침(사용자 지적):
     - ⑥ 사이에 도로 · 하천 · 구거 · 공원 · 철도 · 유지 · 제방(지목)이 있으면 그 반대편 대지경계선을 기준 → 그 땅을 필지에 이어 붙인 'Pext'로 잼
     - ② 3호 정북 인접 대지가 전용 · 일반주거지역이 아니면 적용 안 함 → 그런 대지는 북쪽으로 길게 늘려(sweep) Pext에 붙여 제한이 없게
     - ② 1호 지구단위계획구역 · 경관지구 · 중점경관관리구역 안에서 너비 20 m 이상 도로에 접하면 적용 안 함 → exempt(빌드에서 넘김)
     층 바닥 = 아래층 바닥 ∩ (북쪽으로 t만큼 가도 Pext 안인 점들), t = 지난 거리부터 d까지 STEP(2 m) 간격으로 모두 확인
     (⑥ 2호 너비 2 m 이하 · 분할제한 이하 빈 대지, 특별가로구역 · 허가권자 지정 구역, 건축협정, 공동주택 중심선 규정은 반영 안 함)
  4. 층높이 FH(3.0 m)로 쌓다가 연면적이 '대지 × 상한 용적률'에 닿거나(마지막 층은 남은 만큼만) 높이 · 층수 제한에 닿거나
     일조로 바닥이 MINPLATE(4 ㎡)보다 작아지면 멈춤
결과(필지마다): tiers = [(z0, z1, 바닥 Polygon)] 같은 바닥이 이어지는 층은 합침, floors, height, foot(1층 바닥), gfa, why(비트)
  why: 1 = 공지 · 건축선 때문에 바닥이 건폐율보다 작음, 2 = 높이 · 층수 제한에서 멈춤, 4 = 정북 일조로 위층이 줄어듦,
       8 = 용적률(연면적 상한)까지 채움, 16 = 일조 · 공지로 더 올릴 바닥이 없음,
       32 = 주거지역이지만 ② 1호(구역 + 20 m 도로)로 일조 적용 안 함, 64 = 정북 인접 대지가 비주거 · 도로 등이라 일조 영향 없음,
       128 = 경계 0.5 m 때문에 바닥이 건폐율 상한보다 작음(늘 적용)
  켜고 끄기: 규정을 끈 모형 = compute(..., sun=False, 높이 · 층수 제한 없음, 건축선 없음) — why 1 · 2 · 4 · 16이 없으면 켠 모형과 같음
"""
import numpy as np
import shapely
from shapely import affinity
from shapely.strtree import STRtree

FH, EDGE, CUT, MINPLATE, MAXF, STEP, SWEEP = 3.0, 0.5, 0.2, 4.0, 80, 2.0, 300.0
OPEN_JIMOK = {"도", "천", "구", "공", "철", "유", "제"}  # ⑥ 1호 · 3호: 도로 · 하천 · 구거 · 공원 · 철도 · 유지 · 제방
RES_ZONES = {"제1종전용주거지역", "제2종전용주거지역", "제1종일반주거지역", "제2종일반주거지역",
             "제2종일반주거지역(7층이하)", "제3종일반주거지역"}


def largest(g):
    if g is None or g.is_empty:
        return None
    if g.geom_type == "Polygon":
        return g
    ps = [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon" and not x.is_empty]
    return max(ps, key=lambda x: x.area) if ps else None


def scale_to(g, area):
    if g.area <= area:
        return g
    f = (area / g.area) ** .5
    return affinity.scale(g, f, f, origin=g.centroid)


def one(P, area, cb, cf, hm, hf, zone, cuts, Pext=None, exempt=False, sun=True):
    """필지 하나. P = 필지 Polygon(EPSG:5186, y 북쪽 +), area = 대지면적, cb · cf = 상한 %, hm = 높이 제한 m(없으면 ≤0),
    hf = 층수 제한(없으면 ≤0), zone = 용도지역 이름, cuts = 이 필지를 지나는 건축선들(LineString),
    Pext = 정북 일조를 잴 때 쓰는 '필지 + 건너뛰는 땅'(없으면 필지), exempt = ② 1호 예외"""
    if cb <= 0 or cf <= 0 or P is None or P.is_empty:
        return None
    P = largest(P.buffer(0)) if not P.is_valid else P
    B0 = largest(P.buffer(-EDGE, join_style="mitre"))
    if B0 is None:
        return None
    B, cut = B0, False
    for ln in cuts:
        B2 = largest(B.difference(ln.buffer(CUT, cap_style="flat")))
        if B2 is not None and B2.area >= MINPLATE:
            cut = cut or B2.area < B.area - .05  # 건축선이 실제로 범위를 깎았는지
            B = B2
    why = 0
    cap_foot = area * cb / 100
    Ft = scale_to(P, cap_foot)  # 필지를 중심 기준으로 줄인 바닥
    Foff = Ft if Ft.within(B0.buffer(.01)) else scale_to(B0, cap_foot)  # 경계 0.5 m만 적용한 기본 바닥(켜고 끄기 공통)
    if not cut or Foff.within(B.buffer(.01)):  # 건축선이 범위를 안 깎았으면 기본 바닥 그대로
        F0 = Foff
    else:  # 지구단위 건축선이 바닥 모양(또는 크기)을 바꿈
        F0 = scale_to(B, cap_foot)
        why |= 1
    if F0.area < cap_foot * .98 and not why & 1:
        why |= 128
    res = zone in RES_ZONES and sun
    if res and exempt:
        why |= 32; res = False
    Q = Pext if Pext is not None else P
    lastd = 0.0
    cap_g = area * cf / 100
    used, k, tiers, cache, prev = 0.0, 0, [], {}, None
    while k < MAXF:
        z0, z1 = k * FH, (k + 1) * FH
        if hm > 0 and z1 > hm + 1e-6:
            why |= 2; break
        if hf > 0 and k + 1 > hf:
            why |= 2; break
        if res:  # 위층 바닥은 늘 아래층 바닥 안에서만 깎음(조각 고르기로 커지는 일 없게)
            d = 1.5 if z1 <= 10 + 1e-6 else z1 / 2
            if d not in cache:
                g = prev if prev is not None else F0
                ts = list(np.arange(lastd + STEP, d, STEP)) + [d]
                for t in ts:  # 북쪽으로 t만큼 가도 Pext 안 = 그 사이에 다른 (주거) 대지가 없음
                    g = largest(g.intersection(affinity.translate(Q, 0, -t))) if g is not None else None
                cache[d] = g
                lastd = d
            plate = cache[d]
            if plate is not None and plate.area < F0.area - .5:
                why |= 4
        else:
            plate = F0
        if plate is None or plate.area < MINPLATE:
            why |= 16; break
        rem = cap_g - used
        if rem < 1:
            why |= 8; break
        prev = plate
        if plate.area > rem:
            plate = scale_to(plate, rem)
        if tiers and (tiers[-1][2] is plate or abs(tiers[-1][2].area - plate.area) < .5):  # 같은 바닥이면 층 묶음을 늘림
            tiers[-1][1] = z1
        else:
            tiers.append([z0, z1, plate])
        used += plate.area
        k += 1
        if used >= cap_g - 1:
            why |= 8; break
    if not tiers:
        return None
    if sun and zone in RES_ZONES and not (why & (4 | 32)):
        why |= 64
    return {"tiers": tiers, "floors": k, "height": k * FH, "foot": tiers[0][2].area, "gfa": used, "why": why}


def pext(i, P, geoms, ptree, jimok, zone):
    """정북 일조용 Pext = 필지 + 북쪽 60 m 안의 도로 · 하천 등(⑥) + 비주거 대지를 북쪽으로 늘린 것(② 3호)"""
    x0, y0, x1, y1 = P.bounds
    box = shapely.box(x0 - 1, y0, x1 + 1, y1 + 60)
    parts = [P]
    for j in ptree.query(box, predicate="intersects"):
        if j == i:
            continue
        G = geoms[j]
        if jimok[j] in OPEN_JIMOK:
            parts.append(G)
        elif zone[j] not in RES_ZONES:
            parts.append(shapely.convex_hull(shapely.union(G, affinity.translate(G, 0, SWEEP))))
    try:
        return shapely.union_all([g.buffer(0.05) for g in parts]) if len(parts) > 1 else P
    except shapely.errors.GEOSException:
        return P


def compute(geoms, area, cb, cf, hm, hf, zone, lines, land, jimok=None, exempt=None, sun=True):
    """여러 필지. lines = 건축선 LineString 목록(전체), land = 계산할 필지 표시(bool), jimok = 지목(⑥ 판단),
    exempt = ② 1호 예외(bool). 결과 = 필지 순서의 list(없으면 None)"""
    tree = STRtree(lines) if len(lines) else None
    ptree = STRtree(geoms) if jimok is not None else None
    out = [None] * len(geoms)
    for i, P in enumerate(geoms):
        if not land[i]:
            continue
        cuts = []
        if tree is not None:
            for j in tree.query(P, predicate="intersects"):
                cuts.append(lines[j])
        try:
            ex = bool(exempt[i]) if exempt is not None else False
            Pe = pext(i, P, geoms, ptree, jimok, zone) if (sun and ptree is not None and zone[i] in RES_ZONES and not ex) else None
            out[i] = one(P, float(area[i]), float(cb[i]), float(cf[i]), float(hm[i]), float(hf[i]), zone[i], cuts, Pe, ex, sun)
        except shapely.errors.GEOSException:
            out[i] = None
    return out
