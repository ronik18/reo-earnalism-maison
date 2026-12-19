"""Two bounded cloud strata on the existing fixed Earth camera.

All horizontal density comes from the pinned coverage image. Vertical distribution is
illustrative. Finite slab lengths, Beer transmission and sunward occlusion make the
layers genuinely spatial. The cloud source term is an effective diffuse approximation,
with no claim of retrieving cloud microphysics or reproducing a weather simulation.
"""
from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class Layer:
    low_km: float
    high_km: float
    fraction: float
    albedo: float = 0.88

    def __post_init__(self):
        vals = (self.low_km, self.high_km, self.fraction, self.albedo)
        if (not all(math.isfinite(v) for v in vals) or not 0 <= self.low_km < self.high_km
                or not 0 < self.fraction <= 1 or not 0 <= self.albedo <= 1):
            raise ValueError("Invalid cloud layer")


def validate_layers(layers):
    if not layers or any(a.high_km > b.low_km for a, b in zip(layers, layers[1:])):
        raise ValueError("Cloud strata must be ordered and disjoint")
    if not math.isclose(sum(v.fraction for v in layers), 1.0, abs_tol=1e-8):
        raise ValueError("Layer fractions must conserve optical depth")


def roots(origin, direction, radius):
    b = np.sum(origin * direction, axis=-1)
    dd = np.sum(direction * direction, axis=-1)
    disc = b*b - dd*(np.sum(origin * origin, axis=-1) - radius*radius)
    root = np.sqrt(np.maximum(disc, 0))
    return (-b-root)/dd, (-b+root)/dd, disc >= 0


def front_segment(origin, direction, low, high):
    near, far, outer = roots(origin, direction, high)
    inner, _, inside = roots(origin, direction, low)
    start = np.maximum(0, near)
    finish = np.where(inside & (inner >= start), inner, far)
    length = np.where(outer, np.maximum(0, finish-start), 0)
    return start+0.5*length, length


def uv(points):
    radii = np.linalg.norm(points, axis=-1)
    lon = np.arctan2(points[...,1], points[...,0]) / (2*math.pi) + 0.5
    lat = np.arcsin(np.clip(points[...,2] / np.maximum(radii, 1e-12), -1, 1))
    return lon.astype(np.float32), (0.5 - lat/math.pi).astype(np.float32)


def sample_equirectangular(density, lon, lat, phase_turns):
    height,width=density.shape
    x=((lon-phase_turns) % 1)*width-0.5
    # Clamp latitude before calculating neighbours so both physical poles stay closed.
    y=np.clip(lat*height-0.5,0,height-1)
    xi=np.floor(x).astype(np.int32)
    yi=np.floor(y).astype(np.int32)
    dx=x-xi
    dy=y-yi
    xa,xb=xi%width,(xi+1)%width
    yb=np.minimum(yi+1,height-1)
    return ((density[yi,xa]*(1-dx)+density[yi,xb]*dx)*(1-dy)
            +(density[yb,xa]*(1-dx)+density[yb,xb]*dx)*dy).astype(np.float32)


def opacity(tau):
    return -np.expm1(-np.maximum(tau, 0))


def over(background, at_depth_radiance, alpha):
    """Blend two radiances, each already transported to the camera."""
    return background + alpha[...,None]*(at_depth_radiance-background)


def sun_lookup(positions, light, radius):
    _, distance, hit=roots(positions, light, radius)
    q=positions+np.maximum(0,distance)[...,None]*light
    coordinates=uv(q)
    cosine=np.sum(q*light, axis=-1)/radius
    lit=(np.sum(positions*light,axis=-1)>0)&hit&(distance>0)
    return (*coordinates, np.where(lit,1/np.maximum(cosine,0.18),0).astype(np.float32))


def coverage_shoulder(gray, low, knee, strength):
    """Keep low-density detail and spread the highest source values over the shoulder.

    The linear and high-density ranges meet continuously. The curve maps only
    existing coverage values and preserves the configured maximum extinction.
    """
    if not 0 <= low < knee < 1 or not 0 < strength <= 5:
        raise ValueError("Invalid cloud-coverage control")
    x = np.clip((np.asarray(gray, np.float32) - low) / (1 - low), 0, 1)
    k = (knee - low) / (1 - low)
    t = np.clip((x - k) / (1 - k), 0, 1)
    # Keep the bright source values ordered up to the configured maximum.
    return (k * (1 - t) + t + (1 - k) * .35 * t * (1 - t) +
            np.minimum(x - k, 0)) * strength
