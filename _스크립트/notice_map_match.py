"""고시 도면 자동 변환 - 도면 처리 쪽 (PyMuPDF·OpenCV가 있는 파이썬).

  python _스크립트/notice_map_match.py <사례> <고시PDF> <쪽번호(1부터)> <고시면적㎡> [지도틀순서(1부터)]

순서
 1. 도면을 그림으로 얻는다. 쪽에 큰 이미지가 있으면 그것을 쓰고(스캔·이미지 도면),
    없으면 벡터 도면으로 보고 지도 틀(큰 사각형)만 잘라 고해상도로 그린다. 한 쪽에 지도가
    여러 장이면 위에서부터 [지도틀순서]번째를 쓴다.
 2. 빨간 구역계를 색으로 뽑는다. 점선은 K픽셀 부풀리면 고리로 닫히고, 고리 안쪽 '구멍'이 구역이다.
    구멍을 선 중심선까지 되돌린다.
 3. 축척 초기값 = √(고시 면적 ÷ 구역 픽셀 수). 축척 막대는 읽지 않는다.
 4. 도면의 필지선과 연속지적도 필지선(notice_map_gis.py prep)을 같은 해상도로 그려 템플릿 매칭으로
    위치를 찾는다. 축척은 ±6%에서 함께 찾고, 도면은 북쪽이 위라고 본다.
 5. 픽셀 다각형을 EPSG:5186 좌표로 바꿔 가공자료/고시도면_시험/<사례>/자동결과.json 에 쓴다.
"""
import sys, json, pathlib
import numpy as np
import cv2
import fitz

BASE = pathlib.Path("가공자료/고시도면_시험")
RES = 0.5      # m/px. 매칭 해상도 기본값(도면이 이보다 거칠면 도면 해상도에 맞춘다)
VEC_DPI = 600  # 벡터 도면을 그릴 해상도


def save_png(path, img):
    ok, buf = cv2.imencode(".png", img)  # cv2.imwrite는 한글 경로에 저장하지 못한다
    pathlib.Path(path).write_bytes(buf.tobytes())


def to_bgr(pix):
    if pix.n > 3 or pix.alpha:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)


def page_image(pdf, page_no, panel):
    d = fitz.open(pdf)
    p = d[page_no - 1]
    imgs = sorted(p.get_images(full=True), key=lambda im: im[2] * im[3])
    # 이미지 도면: 큰 이미지가 있거나, 쪽에 벡터 도형이 거의 없고 이미지만 있을 때(관보 종묘 도면 1024x726)
    if imgs and (imgs[-1][2] * imgs[-1][3] > 1e6 or (imgs[-1][2] * imgs[-1][3] > 2e5 and len(p.get_drawings()) < 50)):
        bgr = to_bgr(fitz.Pixmap(d, imgs[-1][0]))
        top, bottom = map_area(bgr)
        return bgr[top:bottom], "image"
    # 벡터 도면: 지도 틀 = 쪽 너비의 40~85%, 높이 20% 이상인 사각형. 같은 높이에 여럿이면
    # (범례까지 감싼 바깥 틀과 지도 틀) 가장 좁은 것을 지도 틀로 본다
    W, H = p.rect.width, p.rect.height
    cands = [dr["rect"] for dr in p.get_drawings()
             if 0.4 * W < dr["rect"].width < 0.85 * W and dr["rect"].height > 0.2 * H]
    groups = []
    for r in sorted(cands, key=lambda r: r.y0):
        if groups and abs(r.y0 - groups[-1][0].y0) < 12:
            groups[-1].append(r)
        else:
            groups.append([r])
    frames = [min(g, key=lambda r: r.width) for g in groups]
    clip = frames[(panel or 1) - 1]
    clip = fitz.Rect(clip.x0 + 1, clip.y0 + 1, clip.x1 - 1, clip.y1 - 1)
    bgr = to_bgr(p.get_pixmap(dpi=VEC_DPI, clip=clip))
    # 빨간 구역계는 아주 가는 점선 조각(빨간 채움 도형) 수천 개라, 그림으로 그리면 흐려져 끊긴다.
    # PDF 도형에서 빨간 채움·선을 직접 읽어 마스크를 만든다.
    k = VEC_DPI / 72
    red = np.zeros(bgr.shape[:2], np.uint8)
    for dr in p.get_drawings():
        col = dr.get("fill") or dr.get("color")
        if not col or not (col[0] > 0.7 and col[1] < 0.4 and col[2] < 0.4) or not dr["rect"].intersects(clip):
            continue
        pts = []
        for it in dr["items"]:
            if it[0] == "re":
                r = it[1]
                pts += [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
            elif it[0] == "l":
                pts += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
            elif it[0] == "c":
                pts += [(it[1].x, it[1].y), (it[4].x, it[4].y)]
        if pts:
            a = np.array([[(x - clip.x0) * k, (y - clip.y0) * k] for x, y in pts]).round().astype(np.int32)
            cv2.fillPoly(red, [a], 1)
            cv2.polylines(red, [a], True, 1, 2)
    return bgr, ("vector", red)


def map_area(bgr):
    """이미지 도면에서 범례 위쪽 지도 부분의 세로 범위."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    long_rows = np.nonzero((gray < 120).sum(1) > 0.8 * w)[0]
    inner = [y for y in long_rows if 0.3 * h < y < h - 10]
    return 8, (min(inner) - 8 if inner else h - 8)


def red_zone(bgr, red=None):
    if red is None:
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        red = (((hsv[..., 0] < 10) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 90) & (hsv[..., 2] > 90)).astype(np.uint8)
        # 끊긴 점선을 잇는 크기: 이미지 긴 변의 1% (3000px 도면이면 31px). 저해상도 도면에서 구역이 줄어드는 것을 막는다
        K = max(9, int(round(0.01 * max(bgr.shape[:2]))) | 1)
    else:
        K = 31  # 벡터 도면은 PDF 도형에서 직접 읽은 마스크라 고정값
    ring = cv2.dilate(red, np.ones((K, K), np.uint8))
    cs, hier = cv2.findContours(ring, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    holes = [c for c, h in zip(cs, hier[0]) if h[3] >= 0]
    hole = max(holes, key=cv2.contourArea)
    filled = np.zeros_like(red)
    cv2.drawContours(filled, [hole], -1, 1, -1)
    dist = cv2.distanceTransform(red, cv2.DIST_L2, 3)
    width = float(np.percentile(dist[red > 0], 95) * 2)
    grow = int(round(K / 2 + width / 2))
    filled = cv2.dilate(filled, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    cs, _ = cv2.findContours(filled, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return red, filled, max(cs, key=cv2.contourArea), width


def line_mask(bgr, red, kind):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    if kind == "image":
        # 이미지 도면은 선 색이 도면마다 다르다(익선: 검정, 관보 종묘: 연회색). 흰 바탕이 아닌 픽셀의
        # 75% 밝기를 기준으로 하되 110~200 사이로 묶는다
        nonwhite = gray[gray < 235]
        th = float(np.clip(np.percentile(nonwhite, 75), 110, 200)) if nonwhite.size else 110
    else:
        th = 200  # 벡터 도면의 필지선은 회색
    m = (gray < th).astype(np.uint8)
    m[cv2.dilate(red, np.ones((9, 9), np.uint8)) > 0] = 0
    m[:12, :] = m[-12:, :] = 0
    m[:, :12] = m[:, -12:] = 0
    return m


def ref_raster(ref, RES):
    x0, y0, x1, y1 = ref["box"]
    W, H = int((x1 - x0) / RES) + 1, int((y1 - y0) / RES) + 1
    canvas = np.zeros((H, W), np.uint8)
    for ring in ref["rings"]:
        a = np.asarray(ring)
        px = np.stack([(a[:, 0] - x0) / RES, (y1 - a[:, 1]) / RES], 1).round().astype(np.int32)
        cv2.polylines(canvas, [px], False, 255, 1)
    return canvas, (x0, y1)


def main(case, pdf, page_no, target_area, panel=None):
    out = BASE / case
    ref = json.load(open(out / "기준필지선.json", encoding="utf-8"))
    bgr, kind = page_image(pdf, page_no, panel)
    vec_red = None
    if isinstance(kind, tuple):
        kind, vec_red = kind
    red, filled, contour, width = red_zone(bgr, vec_red)
    s0 = (target_area / filled.sum()) ** 0.5
    lines = line_mask(bgr, red, kind)
    # 범례·제목 칸이 매칭을 흐리지 않도록 구역 둘레만 남긴다(구역 크기의 50%만큼 여유)
    x, y, w, h = cv2.boundingRect(contour)
    pad = int(0.5 * max(w, h))
    cx0, cy0 = max(x - pad, 0), max(y - pad, 0)
    cx1, cy1 = min(x + w + pad, lines.shape[1]), min(y + h + pad, lines.shape[0])
    lines = lines[cy0:cy1, cx0:cx1]
    filled = filled[cy0:cy1, cx0:cx1]
    contour = contour - np.array([[[cx0, cy0]]])
    RES = max(globals()["RES"], round(s0, 2))  # 저해상도 도면을 억지로 키우면 선 굵기가 어긋난다
    canvas, (X0, Y1) = ref_raster(ref, RES)
    ref_img = cv2.GaussianBlur(cv2.dilate(canvas, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.5)
    best = None
    for m in np.arange(0.94, 1.0601, 0.01):
        s = s0 * m
        size = (int(lines.shape[1] * s / RES), int(lines.shape[0] * s / RES))
        t = cv2.resize(lines.astype(np.float32), size, interpolation=cv2.INTER_AREA)
        t = cv2.GaussianBlur((t > 0.15).astype(np.float32) * 255, (0, 0), 1.5)
        if t.shape[0] >= ref_img.shape[0] or t.shape[1] >= ref_img.shape[1]:
            continue
        r = cv2.matchTemplate(ref_img, t, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(r)
        if best is None or score > best[0]:
            best = (score, s, loc, t)
    if best is None:
        raise SystemExit("기준 범위가 도면보다 작다. prep의 여유(m)를 늘릴 것")
    score, s, (lx, ly), t = best
    ox, oy = X0 + lx * RES, Y1 - ly * RES
    approx = cv2.approxPolyDP(contour, 2, True)[:, 0, :].astype(float)
    poly = [[ox + u * s, oy - v * s] for u, v in approx]
    poly.append(poly[0])
    json.dump({"pdf": str(pdf), "page": page_no, "panel": panel, "kind": kind, "target_area": target_area,
               "scale_m_per_px": s, "scale_initial": s0, "match_score": float(score), "origin": [ox, oy],
               "line_width_px": width, "polygon": poly},
              open(out / "자동결과.json", "w", encoding="utf-8"), ensure_ascii=False)
    h, w = t.shape
    view = np.full((h, w, 3), 255, np.uint8)
    view[canvas[ly:ly + h, lx:lx + w] > 0] = (255, 140, 0)
    zone = cv2.resize(filled, (w, h), interpolation=cv2.INTER_NEAREST)
    cs, _ = cv2.findContours(zone, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(view, cs, -1, (0, 0, 230), 2)
    save_png(out / "정합확인.png", view)
    print(f"[{case}] {kind} 도면, 축척 {s:.4f} m/px (초기 {s0:.4f}), 매칭점수 {score:.3f}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]), float(a[3]), int(a[4]) if len(a) > 4 else None)
