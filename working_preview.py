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
        if "triangles" in part:
            triangles=part["triangles"]@transform.T
            normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
            if part.get("closed"):
                visible=normals[:,2]>0
                triangles,normals=triangles[visible],normals[visible]
            normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
            light=np.abs(normals@np.array([.17,.86,-.5]))
            base=np.array(bytes_to_rgb(part.get("colour",TEAL)))
            colours=np.clip(base*(.48+.6*light[:,None])+16,0,255).astype(int)
            for face,rgb in zip(triangles,colours):
                surfaces.append(([face],tuple(rgb)))
            continue
        shape = profile(part)
        x, y = part["origin"]
        flat = part["role"] == "shelf"
        def world(points, t):
            u, v = np.array(points).T
            if part["role"] == "bracket":
                return np.column_stack((x+u, y+v, np.full_like(u,part.get("rear_mm",0)-t)))
            dw = np.full_like(u, t)
            return np.column_stack((x+(u if flat else dw), y+(dw if flat else u), v))
        base = np.array(bytes_to_rgb(part.get("colour", BLACK if part.get("dark", part["role"] == "divider") else TEAL)))
        if part.get("plywood"):
            base = np.array(bytes_to_rgb("#DBB581"))
        def shade(scale, white):
            return tuple(np.clip(base*scale + white, 0, 255).astype(int))
        # Each face has its own cutout mask, including the walls of the cuts.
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
        surfaces.append((front, shade(1.04, 22) if flat or part["role"]=="bracket" else shade(.68, 5)))
    vertices = np.vstack([p for faces, _ in surfaces for p in faces])[:, :2]
    centre = (vertices.max(axis=0)+vertices.min(axis=0))/2
    scale = 1.74*size/kwargs.get("view_span", max(np.ptp(vertices, axis=0)))
    pixels = np.zeros((2*size, 2*size, 3), dtype=np.uint8)
    depths = np.full(pixels.shape[:2], -np.inf, dtype=np.float32)
    # Cross-lapped parts cannot be depth-sorted as whole panels. Interpolate
    # camera depth per pixel on each planar face instead.
    for faces, colour in surfaces:
        face = faces[0]
        if len(face)==3:
            # A subpixel triangle on a distant clip cannot cover a pixel centre.
            low,high=face[:,:2].min(axis=0),face[:,:2].max(axis=0)
            if np.any(np.ceil((low-centre)*scale-.5)>np.floor((high-centre)*scale-.5)):
                continue
        normal = np.cross(face[1]-face[0], face[2]-face[0])
        if abs(normal[2]) < 1e-9:
            continue
        points = (face[:, :2]-centre)*scale+size
        x0, y0 = points.min(axis=0).astype(int)
        x1, y1 = points.max(axis=0).astype(int)+1
        mask = Image.new("1", (x1-x0, y1-y0))
        draw = ImageDraw.Draw(mask)
        for i, ring in enumerate(faces):
            coords = (ring[:, :2]-centre)*scale+size-[x0,y0]
            draw.polygon(list(map(tuple, coords)), fill=int(i==0))
        dx, dy = normal[:2]/(-normal[2]*scale)
        z = (face[0,2] + dx*(np.arange(x0,x1)+.5-points[0,0])
             + dy*(np.arange(y0,y1)[:,None]+.5-points[0,1]))
        z = np.clip(z, face[:,2].min(), face[:,2].max())
        buffer = depths[y0:y1,x0:x1]
        visible = np.asarray(mask) & (z > buffer)
        pixels[y0:y1,x0:x1][visible] = colour
        buffer[visible] = z[visible]
    canvas = Image.fromarray(pixels)
    alpha = Image.fromarray(np.isfinite(depths).astype(np.uint8)*65)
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
        image = render(panels=panels)
        image.save(build["folder"] / (build["prefix"]+"image.png"))
        image.resize((400, 400), Image.Resampling.LANCZOS).save(build["folder"] / (build["prefix"]+"image_400.png"))
        for part in panels:
            local = dict(part, role="shelf", dark=part["role"] == "divider", origin=[0, 0])
            render(panels=[local], size=500, camera=(12, 64)).save(build["folder"]/(part["id"]+".png"))


if __name__ == "__main__":
    main()

