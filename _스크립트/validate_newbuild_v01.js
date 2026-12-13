// 앱 정확도 검증 v01 (2026-12-11): 최근 신축 건물(2021~2025 사용승인 · 주건축물)이 앱이 그 필지에 보여 주는 상한을 지켰는가
//   앱 자료(../../2026-12-09/부지진단_앱/데이터/<구코드>.js) = 앱이 화면에 쓰는 값 그대로 · 건물 = 건축물대장 표제부(원자료)
//   비교: 용적률(vlRat ↔ 상한 용적률) · 건폐율(bcRat ↔ 상한 건폐율) · 층수(grndFlrCnt ↔ 층수 제한 · 높이 제한 ÷ 3.0 m(앱과 같음, 2026-12-12)) · 판정(강 3 '건축 금지급' 필지에 새 건물이 섰는가)
//   주제 폴더에서 실행: node _스크립트/validate_newbuild_v01.js → 가공자료/검증_신축건물_v1.csv
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const DATA = "../../2026-12-09/부지진단_앱/데이터", OUT = "가공자료/검증_신축건물_v2.csv", FH = 3.0, TQ = 50;
const NAMES = {"11110":"종로구","11140":"중구","11170":"용산구","11200":"성동구","11215":"광진구","11230":"동대문구","11260":"중랑구","11290":"성북구","11305":"강북구","11320":"도봉구","11350":"노원구","11380":"은평구","11410":"서대문구","11440":"마포구","11470":"양천구","11500":"강서구","11530":"구로구","11545":"금천구","11560":"영등포구","11590":"동작구","11620":"관악구","11650":"서초구","11680":"강남구","11710":"송파구","11740":"강동구"};
const GEN = "지구단위계획/지구단위계획구역", HIST = "지구단위계획/역사·한옥 지구";
const DSRC = ["", "지구단위 획지", "용도지역", "용도지역(서울도심)"];
const rows = [["구", "pnu", "지번", "사용승인일", "건물", "주용도", "대지면적", "용적률_실제", "용적률_상한", "상한근거", "건폐율_실제", "건폐율_상한", "층수_실제", "층수_제한", "높이_실제", "높이제한_m", "층수제한_층", "높이근거", "판정C", "강3항목"]];
const q = v => { const s = String(v ?? ""); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
for (const code of Object.keys(NAMES)) {
  global.window = {};
  eval(fs.readFileSync(path.join(DATA, code + ".js"), "utf8"));
  const A = JSON.parse(zlib.gunzipSync(Buffer.from(window.GU_DATA[code].attr, "base64")).toString());
  delete window.GU_DATA;
  const M = A.meta, NG = M.ng || M.N, P = A.P, D = P.dens;
  // 앱과 같은 판정 C(기본 강도 · θ 5%)
  const C = new Uint8Array(M.N).fill(1), top = new Array(M.N).fill("");
  const R = k => { const r = A.R[k]; if (!r) return null; const [d, v] = r; const idx = []; let c = 0; for (const x of d) { c += x; idx.push(c); } return { idx, v }; };
  const hist = new Uint8Array(M.N), H = R(HIST);
  if (H) H.idx.forEach((i, n) => { if (H.v[n] >= TQ) hist[i] = 1; });
  for (const it of A.items) {
    if (it.axis !== "C" || it.fixed || !it.s) continue;
    const r = R(it.r); if (!r) continue;
    r.idx.forEach((i, n) => { if (r.v[n] < TQ || (it.key === GEN && hist[i])) return; if (it.s > C[i]) C[i] = it.s; if (it.s === 3) top[i] = top[i] ? top[i] : it.name; });
  }
  // pnu → 필지 번호(이 구 필지만)
  const pix = new Map();
  for (let i = 0; i < NG; i++) {
    const d = A.dongs[P.dong[i]], jb = P.jibun[i].replace(/^산\s*/, "").split("-");
    pix.set((d.gu || code) + d.code + (P.san[i] ? "2" : "1") + String(jb[0] || 0).padStart(4, "0") + String(jb[1] || 0).padStart(4, "0"), i);
  }
  const dir = code === "11110" ? "원자료/API_건축물대장_표제부_종로구" : `원자료/API_건축물대장_표제부_서울/${code}`;
  let n = 0;
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".jsonl"))) {
    for (const line of fs.readFileSync(path.join(dir, f), "utf8").split("\n")) {
      if (!line.trim()) continue;
      let r; try { r = JSON.parse(line); } catch (e) { continue; }
      for (const it of (r.items || [r])) {
        if (!it || typeof it !== "object") continue;
        const ad = String(it.useAprDay || "").trim();
        if (!/^20(2[1-5])\d{4}$/.test(ad) || it.mainAtchGbCdNm !== "주건축물") continue;
        const pnu = (it.sigunguCd || code) + it.bjdongCd + (String(it.platGbCd) === "1" ? "2" : "1") + String(parseInt(it.bun) || 0).padStart(4, "0") + String(parseInt(it.ji) || 0).padStart(4, "0");
        const i = pix.get(pnu); if (i == null) continue;
        const hf = D.hf ? D.hf[i] : -1, hm = D.hm ? D.hm[i] : -1;
        const fl = Math.min(hf > 0 ? hf : 1e9, hm > 0 ? Math.floor(hm / FH + 1e-6) : 1e9);
        rows.push([NAMES[code], pnu, A.dongs[P.dong[i]].name + " " + P.jibun[i], ad, (it.bldNm || "").trim(), it.mainPurpsCdNm || "", it.platArea || "",
          it.vlRat || "", D.cf[i] >= 0 ? D.cf[i] : "", DSRC[D.sf[i]] || "", it.bcRat || "", D.cb[i] >= 0 ? D.cb[i] : "",
          it.grndFlrCnt || "", fl < 1e9 ? fl : "", it.heit || "", hm > 0 ? hm : "", hf > 0 ? hf : "", D.hs && D.hs[i] >= 0 ? A.hsrc[D.hs[i]] : "", C[i], top[i]]);
        n++;
      }
    }
  }
  console.log(NAMES[code], "신축 주건축물", n);
}
fs.writeFileSync(OUT, "﻿" + rows.map(r => r.map(q).join(",")).join("\n"));
console.log("→", OUT, rows.length - 1, "동");
