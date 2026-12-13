"""원자료/*/ 안의 zip을 같은 폴더에 풀고, shp마다 좌표계·개수·속성을 보여 준다.

주제 폴더에서 실행 (geopandas가 있는 파이썬):
  python _스크립트/unpack_raw.py            # 풀기 + 요약
  python _스크립트/unpack_raw.py OA-21136   # 해당 자료만
열린데이터광장 zip은 파일 이름이 CP949라 cp437로 읽힌 이름을 CP949로 되돌린다.
"""
import sys, zipfile, pathlib

ROOT = pathlib.Path("원자료")


def fix_name(info):
    if info.flag_bits & 0x800:  # UTF-8 표시가 있으면 그대로
        return info.filename
    try:
        return info.filename.encode("cp437").decode("cp949")
    except UnicodeError:
        return info.filename


def unpack(zpath):
    dest = zpath.parent / zpath.stem
    if dest.exists():
        return dest
    base = dest.resolve()
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            name = fix_name(info)
            out = (dest / name).resolve()
            if base not in out.parents and out != base:  # 압축 경로 탈출 방지
                raise ValueError(f"이상한 경로: {name}")
            if info.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(out, "wb") as dst:
                dst.write(src.read())
    return dest


def summarize(shp):
    import pyogrio
    meta = pyogrio.read_info(shp, encoding="cp949")
    print(f"  {shp.relative_to(ROOT).as_posix()}")
    print(f"    CRS={meta['crs']}  개수={meta['features']}  형태={meta['geometry_type']}")
    print(f"    속성={list(meta['fields'])}")


def main(only):
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or (only and not d.name.startswith(tuple(only))):
            continue
        print(d.name)
        for z in d.glob("*.zip"):
            unpack(z)
        for shp in sorted(d.rglob("*.shp")):
            summarize(shp)


if __name__ == "__main__":
    main(sys.argv[1:])
