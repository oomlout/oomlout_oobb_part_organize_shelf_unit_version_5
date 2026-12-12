"""Orthographic studio drawing from the actual panel profiles."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from working_panels import profile
from working_dxf import main as build_dxf

TEAL = "#00B1B7"
BLACK = "#121212"


def render(**kwargs):
    panels = kwargs["panels"]
    size = kwargs.get("size", 1200)
    angle, elevation = np.deg2rad(kwargs.get("camera", (31, 20)))
    sa, ca, se, ce = np.sin(angle), np.cos(angle), np.sin(elevation), np.cos(elevation)
    transform = np.array([[ca, 0, sa], [sa*se, -ce, -ca*se], [sa*ce, se, -ca*ce]])
    surfaces = []
    for part in panels:
        shape = profile(part)
        x, y = part["origin"]
        flat = part["role"] == "shelf"
        def world(points, t):
            u, v = np.array(points).T
            dw = np.full_like(u, t)
            return np.column_stack((x+(u if flat else dw), y+(dw if flat else u), v))
        base = np.array(bytes_to_rgb(BLACK if part.get("dark", part["role"] == "divider") else TEAL))
        def shade(scale, white):
            return tuple(np.clip(base*scale + white, 0, 255).astype(int))
        # Draw in assembly order, far to near. Each face has its own cutout mask.
        rings = [shape.exterior, *shape.interiors]
        front = [world(r.coords, part["thickness"]) @ transform.T for r in rings]
        back = [world(r.coords, 0) @ transform.T for r in rings]
        surfaces.append((back, shade(.55, 5)))
        for a, b in zip(back, front):
            for i in range(len(a)-1):
                face = np.array([a[i], a[i+1], b[i+1], b[i]])
                normal = np.cross(face[1]-face[0], face[3]-face[0])
                normal /= np.linalg.norm(normal)
                lit = abs(normal @ (transform @ np.array([.17, .86, -.5])))
                surfaces.append(([face], shade(.48+.6*lit, 5+16*lit)))
        surfaces.append((front, shade(1.04, 22) if flat else shade(.68, 5)))
    vertices = np.vstack([p for faces, _ in surfaces for p in faces])[:, :2]
    centre = (vertices.max(axis=0)+vertices.min(axis=0))/2
    scale = 1.74*size/max(np.ptp(vertices, axis=0))
    canvas = Image.new("RGB", (2*size, 2*size), "#FAF9F6")
    alpha = Image.new("L", canvas.size)
    def screen(face):
        return list(map(tuple, ((face[:, :2]-centre)*scale+size).round().astype(int)))
    pen = ImageDraw.Draw(canvas)
    shadow = ImageDraw.Draw(alpha)
    for faces, colour in surfaces:
        ring = screen(faces[0])
        edge = tuple(int(.72*c) for c in colour)
        shadow.polygon(ring, fill=65)
        if len(faces) == 1:
            pen.polygon(ring, fill=colour, outline=edge)
        else:
            mask = Image.new("L", canvas.size)
            draw = ImageDraw.Draw(mask)
            draw.polygon(ring, fill=255)
            for hole in faces[1:]:
                draw.polygon(screen(hole), fill=0)
            canvas.paste(colour, mask=mask)
            for r in faces:
                pen.line(screen(r), fill=edge, width=2)
    background = Image.new("RGB", canvas.size, "#FAF9F6")
    background.paste("#3D504D", (0, size//45, size*2, size*2+size//45), alpha.filter(ImageFilter.GaussianBlur(size/30)))
    background.paste(canvas, mask=alpha.point(lambda x: 255 if x else 0))
    return background.resize((size, size), Image.Resampling.LANCZOS)


def bytes_to_rgb(colour):
    return list(bytes.fromhex(colour[1:]))


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    builds = kwargs.get("builds")
    if builds is None:
        builds = build_dxf(root=root)
    for build in builds:
        panels = build["panels"]
        ordered = sorted(panels, key=lambda p: (p["code"] == "right", p["origin"][1],
                                                p["role"] == "divider", p["origin"][0]))
        image = render(panels=ordered)
        image.save(build["folder"] / "image.png")
        image.resize((400, 400), Image.Resampling.LANCZOS).save(build["folder"] / "image_400.png")
        for part in panels:
            local = dict(part, role="shelf", dark=part["role"] == "divider", origin=[0, 0])
            render(panels=[local], size=500, camera=(12, 64)).save(root/"parts"/part["id"]/"image.png")


if __name__ == "__main__":
    main()

