"""Prepare repeatable README and catalogue images from a project's workshop photo."""
import argparse
from pathlib import Path

from PIL import Image, ImageOps


SOURCE = Path("source_file/image_main/working.jpg")
OUTPUT = Path("presentation/images/image_main")


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    readme_size = kwargs.get("readme_size", (960, 600))
    catalogue_size = kwargs.get("catalogue_size", (560, 420))
    thumbnail_size = kwargs.get("thumbnail_size", (280, 210))
    centering = kwargs.get("centering", (0.5, 0.5))
    source = root / SOURCE
    if not source.is_file():
        return None

    output = root / OUTPUT
    output.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as original:
        photo = ImageOps.exif_transpose(original).convert("RGB")
        save_options = dict(quality=88, optimize=True, progressive=True)
        if photo.info.get("icc_profile"):
            save_options["icc_profile"] = photo.info["icc_profile"]

        readme = photo.copy()
        readme.thumbnail(readme_size, Image.Resampling.LANCZOS)
        readme.save(output / "readme.jpg", **save_options)
        for name, size in (("catalogue.jpg", catalogue_size), ("thumbnail.jpg", thumbnail_size)):
            crop = ImageOps.fit(photo, size, Image.Resampling.LANCZOS, centering=centering)
            crop.save(output / name, **save_options)

    return OUTPUT / "readme.jpg"


def main_image_markdown(**kwargs):
    alt = kwargs.get("alt", "Workshop photo of the project")
    readme = main(**kwargs)
    if readme is None:
        return None
    return f"[![{alt}]({readme.as_posix()})]({SOURCE.as_posix()})"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("."))
    args = parser.parse_args()
    image = main(root=args.root)
    if image is not None:
        print(args.root / image)
    else:
        print(f"No workshop photo at {args.root / SOURCE}")
