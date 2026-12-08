# RimWorld textures

Extracts vanilla RimWorld 1.7 textures from the game's `Assets.zip` to PNG, for reference art and Workshop images.

It needs Python 3.9 or newer with Pillow and zstandard (`pip install pillow zstandard`), the .NET SDK for the first run, and a RimWorld install.

## Use

~~~bash
python tools/rimworld-textures/extract.py Things/Item/Equipment/WeaponRanged/HeavySMG --out work/art
~~~

Pass one or more `texPath` values from a def's `graphicData`, with any facing suffix such as `_south`. Each is written to `<out>/<last path part>.png`. The game folder defaults to `E:\Steam\steamapps\common\RimWorld`; pass `--game` or set `RIMWORLD_GAME` for another.

The first run builds `ddsjoin` and links the game's runtime into `%LOCALAPPDATA%\RimWorldTextures`. A game update is picked up on the next run.

## Why it needs the game's runtime

The game stores each texture as a zstd-compressed `<path>.png.dds.split` or `.psd.dds.split` entry. That is a BC-compressed DDS with its endpoint and index bytes stored apart. Pillow can't read the split form, and Python's `zipfile` can't open zstd entries. `ddsjoin` calls the game's own `Waylith.Graphics.Textures.DdsFile.TryJoin` to rebuild the plain DDS. It is built as `RimWorld.dll` and run by the game's `RimWorld.exe`, so it loads on the game's own .NET runtime.

Ludeon's art is for reference and for images of the game. Don't ship extracted textures inside a mod.
