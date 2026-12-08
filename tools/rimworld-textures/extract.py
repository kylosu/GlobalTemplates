"""Extracts vanilla RimWorld textures from the game's Assets.zip to PNG, for reference art and Workshop images.

  python extract.py Things/Item/Equipment/WeaponRanged/HeavySMG --out art/
  python extract.py Things/Building/Furniture/Shelf_south Terrain/Surfaces/WoodFloor --out art/

Each argument is a def's graphicData texPath (with any _south/_north suffix). The output is <out>/<last path part>.png.

RimWorld 1.7 keeps textures in Assets.zip as zstd-compressed `<path>.png.dds.split` or `.psd.dds.split` entries: BC
DDS files with endpoint and index bytes stored apart. Pillow decodes the rejoined DDS but not the split form, so each
entry goes through ddsjoin, which calls the game's own Waylith DdsFile.TryJoin on the game's own .NET runtime.

Needs Python 3.9+, Pillow, zstandard (`pip install pillow zstandard`) and the .NET SDK for the first build. The built
joiner and the staged runtime live in %LOCALAPPDATA%/RimWorldTextures. Ludeon's art is for reference and for images of
the game; do not ship extracted textures inside a mod.
"""
import argparse
import io
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image
import zstandard

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RimWorldTextures"
JOINER = CACHE / "ddsjoin" / "RimWorld.dll"
RUNTIME = CACHE / "runtime"
DEFAULT_GAME = Path(os.environ.get("RIMWORLD_GAME", r"E:\Steam\steamapps\common\RimWorld"))
ZSTD = 93  # zip compression method id for zstandard


def build_joiner() -> None:
    if not JOINER.is_file():
        subprocess.run(["dotnet", "build", str(HERE / "ddsjoin"), "-c", "Release", "-v", "q"], check=True)


def stage_runtime(game: Path) -> None:
    """Links the game's self-contained runtime beside the joiner, replacing RimWorld.dll with it, so RimWorld.exe runs
    the joiner instead of the game. Restaged when the game's Waylith.dll changes, such as after a game update."""
    stamp = RUNTIME / "waylith.stamp"
    waylith = game / "Waylith.dll"
    current = f"{waylith.stat().st_size}:{waylith.stat().st_mtime_ns}"
    if stamp.is_file() and stamp.read_text() == current and (RUNTIME / "RimWorld.dll").is_file():
        return
    shutil.rmtree(RUNTIME, ignore_errors=True)
    RUNTIME.mkdir(parents=True)
    for f in list(game.glob("*.dll")) + [game / "RimWorld.exe", game / "RimWorld.runtimeconfig.json"]:
        if f.name in ("RimWorld.dll", "RimWorld.deps.json"):
            continue
        try:
            os.link(f, RUNTIME / f.name)
        except OSError:
            shutil.copy2(f, RUNTIME / f.name)
    shutil.copy2(JOINER, RUNTIME / "RimWorld.dll")
    stamp.write_text(current)


def join(game: Path, split: bytes) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in.split", Path(tmp) / "out.dds"
        src.write_bytes(split)
        subprocess.run([str(RUNTIME / "RimWorld.exe"), str(game / "Waylith.dll"), str(src), str(dst)], check=True)
        return dst.read_bytes()


def read_entry(archive: zipfile.ZipFile, stream, info: zipfile.ZipInfo) -> bytes:
    """zipfile cannot open zstd entries, so read the raw member and decompress it here."""
    if info.compress_type != ZSTD:
        return archive.read(info)
    stream.seek(info.header_offset)
    name_size, extra_size = struct.unpack_from("<HH", stream.read(30), 26)
    stream.seek(name_size + extra_size, 1)
    return zstandard.ZstdDecompressor().decompress(stream.read(info.compress_size), max_output_size=info.file_size)


def extract(archive: zipfile.ZipFile, stream, game: Path, tex_path: str) -> Image.Image:
    names = set(archive.namelist())
    for ext in (".png", ".psd"):
        for suffix in (".dds.split", ".dds"):
            name = f"Resources/Textures/{tex_path}{ext}{suffix}"
            if name in names:
                raw = read_entry(archive, stream, archive.getinfo(name))
                if suffix == ".dds.split":
                    raw = join(game, raw)
                return Image.open(io.BytesIO(raw)).convert("RGBA")
    raise SystemExit(f"no texture for {tex_path} in {game / 'Assets.zip'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("tex_paths", nargs="+", help="graphicData texPath, such as Things/Item/Equipment/WeaponRanged/HeavySMG")
    parser.add_argument("--out", type=Path, required=True, help="folder for the PNGs")
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME, help="RimWorld install folder (or set RIMWORLD_GAME)")
    args = parser.parse_args()

    archive_path = args.game / "Assets.zip"
    if not archive_path.is_file():
        sys.exit(f"Assets.zip not found in {args.game}; pass --game")
    build_joiner()
    stage_runtime(args.game)
    args.out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive, archive_path.open("rb") as stream:
        for tex_path in args.tex_paths:
            image = extract(archive, stream, args.game, tex_path.strip("/"))
            target = args.out / (tex_path.rstrip("/").split("/")[-1] + ".png")
            image.save(target)
            print(f"{target} {image.size[0]}x{image.size[1]}")


if __name__ == "__main__":
    main()
