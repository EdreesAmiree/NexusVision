"""Small procedural triangle meshes shared by the 20 real-time 3D scenes."""
from __future__ import annotations

from dataclasses import dataclass
import math
from functools import lru_cache

import numpy as np


@dataclass(frozen=True)
class MeshData:
    # Interleaved xyz position and xyz normal per triangle vertex.
    vertices: np.ndarray


def _mesh(triangles: list[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> MeshData:
    values: list[list[float]] = []
    for a, b, c in triangles:
        normal = np.cross(b[:3] - a[:3], c[:3] - a[:3])
        norm = np.linalg.norm(normal)
        normal = normal / norm if norm > 1e-8 else np.array([0., 1., 0.])
        for point in (a, b, c):
            values.append([float(point[0]), float(point[1]), float(point[2]),
                           float(normal[0]), float(normal[1]), float(normal[2])])
    return MeshData(np.asarray(values, dtype=np.float32).reshape(-1, 6))


@lru_cache(maxsize=32)
def mesh_for(name: str, quality: int = 2) -> MeshData:
    quality = max(1, min(3, int(quality)))
    q = quality
    if name == "box":
        faces = [
            ((.5,-.5,-.5),(.5,.5,-.5),(.5,.5,.5),(.5,-.5,.5),(1,0,0)),
            ((-.5,-.5,.5),(-.5,.5,.5),(-.5,.5,-.5),(-.5,-.5,-.5),(-1,0,0)),
            ((-.5,.5,-.5),(-.5,.5,.5),(.5,.5,.5),(.5,.5,-.5),(0,1,0)),
            ((-.5,-.5,.5),(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5),(0,-1,0)),
            ((.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5),(-.5,-.5,.5),(0,0,1)),
            ((-.5,-.5,-.5),(-.5,.5,-.5),(.5,.5,-.5),(.5,-.5,-.5),(0,0,-1)),
        ]
        triangles = []
        for a,b,c,d,_ in faces:
            triangles.extend([(np.array(a),np.array(b),np.array(c)),(np.array(a),np.array(c),np.array(d))])
        return _mesh(triangles)
    if name == "sphere":
        lat, lon = 8 * q, 12 * q
        triangles = []
        for i in range(lat):
            p0, p1 = -math.pi/2 + math.pi*i/lat, -math.pi/2 + math.pi*(i+1)/lat
            for j in range(lon):
                t0, t1 = 2*math.pi*j/lon, 2*math.pi*(j+1)/lon
                a = np.array([math.cos(p0)*math.cos(t0), math.sin(p0), math.cos(p0)*math.sin(t0)])
                b = np.array([math.cos(p1)*math.cos(t0), math.sin(p1), math.cos(p1)*math.sin(t0)])
                c = np.array([math.cos(p1)*math.cos(t1), math.sin(p1), math.cos(p1)*math.sin(t1)])
                d = np.array([math.cos(p0)*math.cos(t1), math.sin(p0), math.cos(p0)*math.sin(t1)])
                triangles.extend([(a,b,c),(a,c,d)])
        return _mesh(triangles)
    if name == "cylinder":
        segments = 12 * q
        triangles = []
        for i in range(segments):
            a0, a1 = 2*math.pi*i/segments, 2*math.pi*(i+1)/segments
            p0 = np.array([.5*math.cos(a0), -.5, .5*math.sin(a0)])
            p1 = np.array([.5*math.cos(a1), -.5, .5*math.sin(a1)])
            p2 = np.array([.5*math.cos(a1), .5, .5*math.sin(a1)])
            p3 = np.array([.5*math.cos(a0), .5, .5*math.sin(a0)])
            triangles.extend([(p0,p1,p2),(p0,p2,p3),
                              (np.array([0.,-.5,0.]),p1,p0),
                              (np.array([0.,.5,0.]),p3,p2)])
        return _mesh(triangles)
    if name == "torus":
        major, minor = 0.72, 0.12
        rings, sides = 16*q, 8*q
        triangles = []
        for i in range(rings):
            a0, a1 = 2*math.pi*i/rings, 2*math.pi*(i+1)/rings
            for j in range(sides):
                b0, b1 = 2*math.pi*j/sides, 2*math.pi*(j+1)/sides
                def p(a: float, b: float) -> np.ndarray:
                    r = major + minor*math.cos(b)
                    return np.array([r*math.cos(a), minor*math.sin(b), r*math.sin(a)])
                p00,p10,p11,p01 = p(a0,b0),p(a1,b0),p(a1,b1),p(a0,b1)
                triangles.extend([(p00,p10,p11),(p00,p11,p01)])
        return _mesh(triangles)
    if name == "octahedron":
        top=np.array([0.,.5,0.]); bottom=np.array([0.,-.5,0.])
        ring=[np.array([.5*math.cos(i*math.pi/2),0.,.5*math.sin(i*math.pi/2)]) for i in range(4)]
        triangles=[]
        for i in range(4):
            n=(i+1)%4
            triangles.extend([(top,ring[i],ring[n]),(bottom,ring[n],ring[i])])
        return _mesh(triangles)
    raise KeyError(f"unknown procedural mesh: {name}")
