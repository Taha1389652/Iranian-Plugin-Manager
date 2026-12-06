# ba_meta require api 9

# Plugin Editor — API 9
# Original by Vishal / Vishuuu / Vishal338
# Restyled (BetterParty-style skin, Persian UI, Channels) — BsRush

from __future__ import annotations

import colorsys
import logging
import math
import os
import random
import time
from typing import Any, Dict, List, Optional, Tuple, assert_never, override

import babase
import bauiv1 as bui
from bauiv1lib import popup  # noqa: F401  (kept for compatibility)
from bauiv1lib.settings.plugins import PluginWindow, Category
import bauiv1lib.settings.plugins as plugs

# ═══════════════════════════════════════════════════════════════
# SETTINGS
# ═══════════════════════════════════════════════════════════════

_CFG_THEME = 'BetterParty_Theme'
_CFG_FX = 'BetterParty_FX'
_CFG_SPEED = 'BetterParty_Speed'
_FX_T0 = time.time()

TXT = (0.94, 0.96, 1.0)
DIM = (0.72, 0.82, 0.95)
GOLD = (1.0, 0.86, 0.35)
GREEN = (0.5, 1.0, 0.6)
RED = (1.0, 0.5, 0.45)

BSRUSH_URL = 'https://t.me/bsrush_mod'

MyCall = getattr(bui, 'CallPartial', bui.Call)

FX_NAMES = ['خاموش', 'کم', 'زیاد']


def _later(delay, call):
    try:
        bui.apptimer(delay, call)
    except Exception:
        call()


def _open_link(url: str) -> None:
    try:
        bui.open_url(url)
    except Exception:
        logging.exception('open_url failed')
        try:
            if bui.clipboard_is_supported():
                bui.clipboard_set_text(url)
                bui.screenmessage(url, color=(0.5, 1, 0.7))
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════
# SKIN  (rounded cards, themes, FX — BetterParty style)
# ═══════════════════════════════════════════════════════════════

THEMES: Dict[str, Dict[str, Any]] = {
    'Aurora': dict(a=(0.16, 0.38, 0.92), b=(0.16, 0.75, 0.35), mode='wave', tex=('circleSoft', 'star'), dir=1),
    'Neon Pink': dict(a=(1.0, 0.12, 0.62), b=(0.55, 0.15, 1.0), mode='wave', tex=('heart', 'star', 'circleSoft'), dir=1),
    'Lava': dict(a=(1.0, 0.28, 0.05), b=(0.75, 0.05, 0.12), mode='wave', tex=('star', 'circleSoft'), dir=1),
    'Ocean': dict(a=(0.05, 0.40, 0.95), b=(0.02, 0.78, 0.80), mode='wave', tex=('circleOutline', 'circleSoft'), dir=1),
    'Toxic': dict(a=(0.25, 0.95, 0.12), b=(0.75, 0.90, 0.10), mode='wave', tex=('circleSoft', 'star'), dir=1),
    'Galaxy': dict(a=(0.40, 0.10, 0.85), b=(0.08, 0.15, 0.55), mode='wave', tex=('star', 'star', 'circleSoft'), dir=1),
    'Candy': dict(a=(1.0, 0.55, 0.80), b=(0.50, 0.80, 1.0), mode='wave', tex=('heart', 'circleSoft'), dir=1),
    'Gold Rush': dict(a=(1.0, 0.78, 0.12), b=(0.95, 0.45, 0.05), mode='wave', tex=('star', 'circleSoft'), dir=1),
    'Frost': dict(a=(0.55, 0.85, 1.0), b=(0.85, 0.93, 1.0), mode='wave', tex=('circleSoft', 'star'), dir=-1),
    'Sunset': dict(a=(1.0, 0.35, 0.25), b=(0.65, 0.20, 0.90), mode='wave', tex=('circleSoft', 'star'), dir=1),
    'Matrix': dict(a=(0.05, 0.80, 0.25), b=(0.0, 0.45, 0.15), mode='wave', tex=('circleSoft',), dir=-1),
    'Midnight': dict(a=(0.08, 0.10, 0.30), b=(0.22, 0.12, 0.48), mode='wave', tex=('star', 'circleSoft'), dir=1),
    'Rainbow': dict(a=(1.0, 0.2, 0.2), b=(0.2, 0.2, 1.0), mode='rainbow', tex=('star', 'heart', 'circleSoft'), dir=1),
}
THEME_ORDER = list(THEMES.keys())


def _get_theme(name: str) -> Dict[str, Any]:
    th = THEMES.get(name)
    if th is not None:
        return th
    a, b = THEMES['Aurora']['a'], THEMES['Aurora']['b']
    try:
        saved = babase.app.config.get('PartyWindow_Wave_Colors')
        if (isinstance(saved, (list, tuple)) and len(saved) == 2
                and all(isinstance(c, (list, tuple)) and len(c) == 3 for c in saved)):
            a = tuple(float(x) for x in saved[0])
            b = tuple(float(x) for x in saved[1])
    except Exception:
        pass
    return dict(a=a, b=b, mode='wave', tex=('star', 'circleSoft'), dir=1)


def _theme_rgb(theme, elapsed: float, speed: float = 1.0):
    period = 4.0 / max(0.25, speed)
    if theme.get('mode') == 'rainbow':
        h = (elapsed / (period * 2.5)) % 1.0
        s, v = 0.80, 0.95
    else:
        phase = (elapsed % period) / period
        t = (1 - math.cos(phase * 2 * math.pi)) / 2
        h_a, s_a, v_a = colorsys.rgb_to_hsv(*theme['a'])
        h_b, s_b, v_b = colorsys.rgb_to_hsv(*theme['b'])
        dh = h_b - h_a
        if dh > 0.5:
            dh -= 1.0
        elif dh < -0.5:
            dh += 1.0
        h = (h_a + dh * t) % 1.0
        s = s_a + (s_b - s_a) * t
        v = v_a + (v_b - v_a) * t
    v = min(1.0, v * (0.94 + 0.06 * math.sin(elapsed * 2.3)))
    return colorsys.hsv_to_rgb(h, s, v)


def _accent(rgb, sat: float = 0.55, val: float = 0.88):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return colorsys.hsv_to_rgb(h, min(1.0, 0.25 + s * sat), val)


def _light(rgb, k: float = 0.5):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return colorsys.hsv_to_rgb(h, s * k, 1.0)


def _hsv(h: float, s: float, v: float):
    return colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))


def _palette(rgb) -> Dict[str, Any]:
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    s = min(1.0, 0.15 + s * 0.8)
    return dict(
        body=_hsv(h, s * 0.9, 0.13), card=_hsv(h, s * 0.8, 0.21),
        head=_hsv(h, s * 0.8, 0.29), field=_hsv(h, s * 0.8, 0.10),
        edge=_hsv(h, s * 0.65, 0.72), edge_dim=_hsv(h, s * 0.65, 0.46),
        accent=_accent(rgb), light=_light(rgb, 0.45), text=_light(rgb, 0.16))


def _kind_colors(pal):
    return {'body': (pal['body'], pal['edge']), 'card': (pal['card'], pal['edge_dim']),
            'head': (pal['head'], pal['edge']), 'field': (pal['field'], pal['edge_dim'])}


def _join_color(rgb):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return _hsv(h, 0.35 + s * 0.7, 1.0)


def _danger_color(rgb):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return _hsv(h, 0.3 + s * 0.5, 0.58)


class _RRect:
    def __init__(self, parent, x, y, w, h, r, color=(1, 1, 1)) -> None:
        r = max(1.0, min(r, w / 2.0, h / 2.0))
        white = bui.gettexture('white')
        disc = bui.gettexture('circle')
        self.parts: List[Any] = []

        def add(px, py, pw, ph, tex):
            self.parts.append(bui.imagewidget(
                parent=parent, position=(px, py), size=(pw, ph),
                texture=tex, color=color, opacity=1.0))

        add(x + r, y, w - 2 * r, h, white)
        add(x, y + r, r, h - 2 * r, white)
        add(x + w - r, y + r, r, h - 2 * r, white)
        tile = 2 * r / 0.97
        for cx, cy in ((x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)):
            add(cx - tile / 2, cy - tile / 2, tile, tile, disc)

    def recolor(self, rgb) -> None:
        for p in self.parts:
            bui.imagewidget(edit=p, color=rgb)


class _Card:
    def __init__(self, parent, x, y, w, h, r, bw: float = 1.6) -> None:
        self.edge = _RRect(parent, x, y, w, h, r)
        self.fill = _RRect(parent, x + bw, y + bw, w - 2 * bw, h - 2 * bw, max(1.0, r - bw))

    def recolor(self, edge, fill) -> None:
        self.edge.recolor(edge)
        self.fill.recolor(fill)


def _rounded_rim(w, h, radius, inset, spacing=18.0):
    rr = max(2.0, radius - inset)
    x0, x1, y0, y1 = inset, w - inset, inset, h - inset
    lh = (x1 - x0) - 2 * rr
    lv = (y1 - y0) - 2 * rr
    arc = math.pi * rr / 2
    total = 2 * lh + 2 * lv + 4 * arc
    n = max(24, int(round(total / spacing)))
    pts = []
    for k in range(n):
        d = total * k / n
        if d < lh:
            p = (x0 + rr + d, y0)
        else:
            d -= lh
            if d < arc:
                a = -math.pi / 2 + d / rr
                p = (x1 - rr + rr * math.cos(a), y0 + rr + rr * math.sin(a))
            else:
                d -= arc
                if d < lv:
                    p = (x1, y0 + rr + d)
                else:
                    d -= lv
                    if d < arc:
                        a = d / rr
                        p = (x1 - rr + rr * math.cos(a), y1 - rr + rr * math.sin(a))
                    else:
                        d -= arc
                        if d < lh:
                            p = (x1 - rr - d, y1)
                        else:
                            d -= lh
                            if d < arc:
                                a = math.pi / 2 + d / rr
                                p = (x0 + rr + rr * math.cos(a), y1 - rr + rr * math.sin(a))
                            else:
                                d -= arc
                                if d < lv:
                                    p = (x0, y1 - rr - d)
                                else:
                                    d -= lv
                                    a = math.pi + d / rr
                                    p = (x0 + rr + rr * math.cos(a), y0 + rr + rr * math.sin(a))
        pts.append((p[0] / w, p[1] / h))
    return pts


class _FXLayer:
    N_PART = 14
    N_ORB = 5
    N_TWINKLE = 16
    N_RING = 3
    N_BURST = 14
    TAIL = 0.20

    def __init__(self, root, width, height, level, theme, halos=None, rim=None) -> None:
        self._w = float(width)
        self._h = float(height)
        self._level = level
        self._theme = theme
        self._n = 0
        self._rnd = random.Random()
        self._last_pulse = -9.0
        w, h = self._w, self._h
        rnd = random.Random(7)
        soft = bui.gettexture('circleSoft')
        star = bui.gettexture('star')

        def img(tex, size=(10, 10)):
            return bui.imagewidget(parent=root, position=(0, 0), size=size, texture=tex,
                                   color=(1, 1, 1), opacity=0.0)

        self._orbs: List[Dict[str, Any]] = []
        for i in range(self.N_ORB):
            self._orbs.append(dict(
                x=rnd.uniform(0.15, 0.85) * w, y=rnd.uniform(0.2, 0.8) * h,
                r=rnd.uniform(50, 100), fx=rnd.uniform(0.12, 0.3),
                fy=rnd.uniform(0.1, 0.25), ph=rnd.uniform(0, 6.28), w=img(soft)))
        self._twk: List[Dict[str, Any]] = []
        for i in range(self.N_TWINKLE):
            self._twk.append(dict(
                x=rnd.uniform(0.06, 0.94) * w, y=rnd.uniform(0.08, 0.92) * h,
                s=rnd.uniform(5, 10), f=rnd.uniform(0.6, 1.8),
                ph=rnd.uniform(0, 6.28), op=-1.0, w=img(star)))

        self._glow = bui.imagewidget(
            parent=root, position=(w * 0.12, h - 80), size=(w * 0.76, 90),
            texture=soft, color=(1, 1, 1), opacity=0.0)
        self._shine = bui.imagewidget(
            parent=root, position=(-80, 6), size=(46, h - 12),
            texture=bui.gettexture('softRectVertical'), color=(1, 1, 1), opacity=0.0)
        self._tshine = bui.imagewidget(
            parent=root, position=(-80, h - 62), size=(30, 46),
            texture=bui.gettexture('softRectVertical'), color=(1, 1, 1), opacity=0.0)
        self._tshine_on = False

        self._halos: List[Dict[str, Any]] = []
        for cx, cy, sz in (halos or []):
            self._halos.append(dict(x=cx, y=cy, s=sz, w=img(soft, (sz, sz))))

        self._dots: List[Dict[str, Any]] = []
        for i, (u, v) in enumerate(rim or []):
            x, y = u * w, v * h
            bloom = None
            if i % 2 == 0:
                bloom = bui.imagewidget(
                    parent=root, position=(x - 9, y - 9), size=(18, 18),
                    texture=soft, color=(1, 1, 1), opacity=0.0)
            self._dots.append(dict(x=x, y=y, op=-1.0, bloom=bloom, w=None))
        for d in self._dots:
            d['w'] = bui.imagewidget(
                parent=root, position=(d['x'] - 3, d['y'] - 3), size=(6, 6),
                texture=soft, color=(1, 1, 1), opacity=0.0)

        self._parts: List[Dict[str, Any]] = []
        for i in range(self.N_PART):
            self._parts.append(dict(
                x=rnd.uniform(0.07, 0.93) * w, speed=rnd.uniform(0.035, 0.10), off=rnd.random(),
                amp=rnd.uniform(4, 18), freq=rnd.uniform(0.6, 1.8), ph=rnd.uniform(0, 6.28),
                size=rnd.uniform(9, 22), maxop=rnd.uniform(0.35, 0.8), tex_i=i, w=img(soft, (12, 12))))

        self._shoot_w = [img(star, (14, 14)), img(soft, (10, 10)), img(soft, (8, 8)), img(soft, (6, 6))]
        self._shoot: Optional[Dict[str, float]] = None
        self._next_shoot = 3.0

        self._rings = [dict(t0=None, x=0.0, y=0.0,
                            w=bui.imagewidget(parent=root, position=(0, 0), size=(20, 20),
                                              texture=bui.gettexture('circleOutline'),
                                              color=(1, 1, 1), opacity=0.0))
                       for _ in range(self.N_RING)]
        self._bursts = [dict(t0=None, x=0.0, y=0.0, vx=0.0, vy=0.0, col=(1, 1, 1),
                             w=img(star if i % 2 else soft, (12, 12)))
                        for i in range(self.N_BURST)]
        self.set_theme(theme)
        self.set_level(level)

    def set_theme(self, theme) -> None:
        self._theme = theme
        texs = theme.get('tex') or ('circleSoft',)
        for p in self._parts:
            try:
                bui.imagewidget(edit=p['w'], texture=bui.gettexture(texs[p['tex_i'] % len(texs)]))
            except Exception:
                pass

    def _hi_widgets(self):
        wl = [o['w'] for o in self._orbs] + [t['w'] for t in self._twk]
        wl += [hh['w'] for hh in self._halos] + list(self._shoot_w)
        wl += [d['bloom'] for d in self._dots if d['bloom'] is not None]
        wl.append(self._tshine)
        return wl

    def _active_count(self) -> int:
        return 0 if self._level <= 0 else (6 if self._level == 1 else self.N_PART)

    def set_level(self, level: int) -> None:
        self._level = level
        hide = []
        if level <= 0:
            hide += self._hi_widgets() + [self._glow, self._shine]
            hide += [p['w'] for p in self._parts] + [d['w'] for d in self._dots]
            hide += [r['w'] for r in self._rings] + [b['w'] for b in self._bursts]
            self._shoot = None
            for r in self._rings:
                r['t0'] = None
            for b in self._bursts:
                b['t0'] = None
        else:
            if level < 2:
                hide += self._hi_widgets()
                self._shoot = None
                self._tshine_on = False
                for b in self._bursts:
                    b['t0'] = None
                hide += [b['w'] for b in self._bursts]
            hide += [p['w'] for p in self._parts[self._active_count():]]
        for d in self._dots:
            d['op'] = -1.0
        for t in self._twk:
            t['op'] = -1.0
        for wd in hide:
            try:
                bui.imagewidget(edit=wd, opacity=0.0)
            except Exception:
                pass

    def pulse(self, x=None, y=None) -> None:
        if self._level <= 0:
            return
        now = time.time() - _FX_T0
        if now - self._last_pulse < 0.35:
            return
        self._last_pulse = now
        ring = min(self._rings, key=lambda r: -1.0 if r['t0'] is None else r['t0'])
        ring.update(t0=now, x=self._w / 2 if x is None else x, y=self._h / 2 if y is None else y)

    def burst(self, x=None, y=None) -> None:
        if self._level < 2:
            return
        now = time.time() - _FX_T0
        cx = self._w / 2 if x is None else x
        cy = self._h * 0.6 if y is None else y
        rnd = self._rnd
        for b in self._bursts:
            a = rnd.uniform(0, 6.283)
            sp = rnd.uniform(70, 200)
            b.update(t0=now, x=cx, y=cy, vx=math.cos(a) * sp, vy=math.sin(a) * sp,
                     col=colorsys.hsv_to_rgb(rnd.random(), 0.55, 1.0))

    def tick(self, elapsed: float, rgb, speed: float) -> None:
        if self._level <= 0:
            return
        self._n += 1
        n = self._n
        w, h = self._w, self._h
        hi = self._level >= 2
        light = _light(rgb, 0.45)
        pulse = (1 + math.sin(elapsed * 1.6 * speed)) / 2

        bui.imagewidget(edit=self._glow, color=light, opacity=0.12 + 0.22 * pulse)
        sx = ((elapsed * 0.13 * speed) % 1.6 - 0.3) * w
        bui.imagewidget(edit=self._shine, position=(sx, 6), opacity=0.07)

        if n % (2 if hi else 3) == 0:
            cnt = len(self._dots)
            base = 0.30 + 0.10 * pulse
            h1 = (elapsed * 0.10 * speed) % 1.0
            h2 = (h1 + 0.5) % 1.0
            recolor = (n % 12 == 0)
            for i, d in enumerate(self._dots):
                t = i / cnt
                k = 0.0
                for head in (h1, h2):
                    dist = (head - t) % 1.0
                    if dist < self.TAIL:
                        k = max(k, (1.0 - dist / self.TAIL) ** 1.6)
                op = base + (0.98 - base) * k
                if k > 0.0 or abs(op - d['op']) > 0.02 or recolor:
                    sz = 6.0 + 5.0 * k
                    col = tuple(c + (1.0 - c) * 0.75 * k for c in light)
                    bui.imagewidget(edit=d['w'], position=(d['x'] - sz / 2, d['y'] - sz / 2),
                                    size=(sz, sz), color=col, opacity=op)
                    if hi and d['bloom'] is not None:
                        bs_ = 16.0 + 16.0 * k
                        bui.imagewidget(edit=d['bloom'],
                                        position=(d['x'] - bs_ / 2, d['y'] - bs_ / 2),
                                        size=(bs_, bs_), color=light, opacity=0.05 + 0.30 * k)
                    d['op'] = op

        direction = self._theme.get('dir', 1)
        span = h - 2 * 17 - 20
        for p in self._parts[:self._active_count()]:
            prog = (p['off'] + elapsed * p['speed'] * speed) % 1.0
            if direction < 0:
                prog = 1.0 - prog
            sz = p['size'] * (0.75 + 0.25 * math.sin(elapsed * 2 + p['ph']))
            x = p['x'] + math.sin(elapsed * p['freq'] + p['ph']) * p['amp']
            y = 17 + 10 + prog * span
            op = math.sin(math.pi * min(1.0, max(0.0, prog))) * p['maxop']
            bui.imagewidget(edit=p['w'], position=(x - sz / 2, y - sz / 2),
                            size=(sz, sz), opacity=op, color=light)

        for r in self._rings:
            if r['t0'] is None:
                continue
            age = elapsed - r['t0']
            if age >= 1.2:
                r['t0'] = None
                bui.imagewidget(edit=r['w'], opacity=0.0)
                continue
            f = age / 1.2
            sz = 30 + f * max(w, h) * 0.95
            bui.imagewidget(edit=r['w'], position=(r['x'] - sz / 2, r['y'] - sz / 2),
                            size=(sz, sz), color=light, opacity=0.65 * (1 - f) ** 1.5)

        if not hi:
            return

        if n % 2 == 0:
            for i, o in enumerate(self._orbs):
                x = o['x'] + math.sin(elapsed * o['fx'] + o['ph']) * 45
                y = o['y'] + math.cos(elapsed * o['fy'] + o['ph']) * 30
                sz = o['r'] * (1 + 0.08 * math.sin(elapsed * 0.9 + o['ph']))
                hh, ss, _vv = colorsys.rgb_to_hsv(*light)
                col = colorsys.hsv_to_rgb((hh + 0.07 * i) % 1.0, min(1.0, ss + 0.3), 1.0)
                bui.imagewidget(edit=o['w'], position=(x - sz / 2, y - sz / 2), size=(sz, sz),
                                color=col,
                                opacity=0.05 + 0.05 * (1 + math.sin(elapsed * 0.6 + o['ph'])) / 2)
            for t in self._twk:
                k = max(0.0, math.sin(elapsed * t['f'] + t['ph'])) ** 3
                op = 0.05 + 0.75 * k
                if abs(op - t['op']) > 0.04:
                    sz = t['s'] * (0.7 + 0.5 * k)
                    bui.imagewidget(edit=t['w'], position=(t['x'] - sz / 2, t['y'] - sz / 2),
                                    size=(sz, sz), color=light, opacity=op)
                    t['op'] = op

        for i, hl in enumerate(self._halos):
            ph = math.sin(elapsed * 2.2 * speed + i * 1.3)
            sz = hl['s'] * (1 + 0.10 * ph)
            bui.imagewidget(edit=hl['w'], position=(hl['x'] - sz / 2, hl['y'] - sz / 2),
                            size=(sz, sz), color=light, opacity=0.10 + 0.14 * (1 + ph) / 2)

        cyc = ((elapsed * speed) % 7.0) / 7.0
        if cyc < 0.22:
            f = cyc / 0.22
            bui.imagewidget(edit=self._tshine, position=(w * 0.2 + f * w * 0.6, h - 62),
                            color=(1, 1, 1), opacity=0.30 * math.sin(math.pi * f))
            self._tshine_on = True
        elif self._tshine_on:
            bui.imagewidget(edit=self._tshine, opacity=0.0)
            self._tshine_on = False

        sh = self._shoot
        if sh is None:
            if elapsed >= self._next_shoot:
                rn = self._rnd
                self._shoot = dict(t0=elapsed, x=rn.uniform(0.08, 0.5) * w, y=rn.uniform(0.7, 0.95) * h,
                                   vx=rn.uniform(260, 340), vy=-rn.uniform(120, 190))
        else:
            age = elapsed - sh['t0']
            if age > 1.0:
                for wd in self._shoot_w:
                    bui.imagewidget(edit=wd, opacity=0.0)
                self._shoot = None
                self._next_shoot = elapsed + self._rnd.uniform(5.0, 10.0)
            else:
                for j, wd in enumerate(self._shoot_w):
                    a = age - 0.05 * j
                    if a < 0:
                        continue
                    x = sh['x'] + sh['vx'] * a
                    y = sh['y'] + sh['vy'] * a
                    sz = (14, 10, 8, 6)[j]
                    bui.imagewidget(edit=wd, position=(x - sz / 2, y - sz / 2), color=light,
                                    opacity=(1 - age) * (0.95, 0.55, 0.35, 0.2)[j])

        for b in self._bursts:
            if b['t0'] is None:
                continue
            age = elapsed - b['t0']
            if age >= 1.1:
                b['t0'] = None
                bui.imagewidget(edit=b['w'], opacity=0.0)
                continue
            x = b['x'] + b['vx'] * age
            y = b['y'] + b['vy'] * age - 70.0 * age * age
            sz = 16 * (1 - 0.4 * age / 1.1)
            bui.imagewidget(edit=b['w'], position=(x - sz / 2, y - sz / 2), size=(sz, sz),
                            color=b['col'], opacity=0.9 * (1 - age / 1.1) ** 1.2)


class _Skin:
    def __init__(self, root, w, h, theme, level, cards, halos=None, radius=18.0) -> None:
        self._items: List[Tuple[_Card, str]] = []
        self._items.append((_Card(root, 0, 0, w, h, radius, bw=2.0), 'body'))
        for x, y, cw, ch, r, kind in cards:
            self._items.append((_Card(root, x, y, cw, ch, r), kind))
        self.fx = _FXLayer(root, w, h, level, theme, halos, rim=_rounded_rim(w, h, radius, 5.0))
        self.pal: Dict[str, Any] = _palette(theme['a'])
        self.recolor(theme['a'])

    def recolor(self, rgb) -> None:
        pal = _palette(rgb)
        self.pal = pal
        kinds = _kind_colors(pal)
        for card, kind in self._items:
            fill, edge = kinds[kind]
            card.recolor(edge, fill)


def _scale() -> float:
    ui = bui.app.ui_v1.uiscale
    return 1.7 if ui is bui.UIScale.SMALL else 1.3 if ui is bui.UIScale.MEDIUM else 1.0


# ═══════════════════════════════════════════════════════════════
# HOST: skin + animation + widget helpers (shared by all windows)
# ═══════════════════════════════════════════════════════════════

class _Host:
    def __init__(self, parent, W, H, cards, halos=None) -> None:
        cfg = babase.app.config
        self.parent = parent
        self.W, self.H = W, H
        self.theme_name = cfg.get(_CFG_THEME, 'Aurora')
        self.theme = _get_theme(self.theme_name)
        self.speed = float(cfg.get(_CFG_SPEED, 1.0))
        lvl = cfg.get(_CFG_FX, 2)
        self.level = lvl if lvl in (0, 1, 2) else 2
        self.title: Any = None
        self.title_fixed = False
        self._btns: List[List[Any]] = []
        self._dcards: List[Tuple[_Card, str]] = []
        self._blend_from: Any = None
        self._blend_t0 = 0.0
        self._n = 0
        self.color = _theme_rgb(self.theme, time.time() - _FX_T0, self.speed)
        self.skin = _Skin(parent, W, H, self.theme, self.level, cards, halos)
        self.fx = self.skin.fx
        self.pal = self.skin.pal
        self._paint(self.color)
        self._timer: Any = bui.AppTimer(0.05, bui.WeakCall(self._tick), repeat=True)

    def stop(self) -> None:
        self._timer = None

    # ─── painting ───
    def _paint(self, rgb) -> None:
        self.skin.recolor(rgb)
        self.pal = self.skin.pal
        kinds = _kind_colors(self.pal)
        keep = []
        for card, kind in self._dcards:
            try:
                fill, edge = kinds[kind]
                card.recolor(edge, fill)
                keep.append((card, kind))
            except Exception:
                pass
        self._dcards = keep

    def _kcol(self, kind, rgb):
        pal = self.pal
        if kind == 'join':
            return _join_color(rgb), (1, 1, 1)
        if kind == 'danger':
            return _danger_color(rgb), pal['text']
        return pal['accent'], pal['text']

    def _accents(self, rgb) -> None:
        keep = []
        for e in self._btns:
            try:
                c, t = self._kcol(e[1], rgb)
                bui.buttonwidget(edit=e[0], color=c, textcolor=t)
                keep.append(e)
            except Exception:
                pass
        self._btns = keep

    def on_tick(self, el: float) -> None:
        t = self.title
        if t is not None and not self.title_fixed:
            try:
                bui.textwidget(edit=t, color=_light(self.color, 0.3),
                               scale=0.95 + 0.03 * math.sin(el * 2.2))
            except Exception:
                pass

    def _tick(self) -> None:
        try:
            if not self.parent.exists():
                self._timer = None
                return
            el = time.time() - _FX_T0
            color = _theme_rgb(self.theme, el, self.speed)
            bf = self._blend_from
            if bf is not None:
                k = (time.time() - self._blend_t0) / 1.2
                if k >= 1.0:
                    self._blend_from = None
                else:
                    k = k * k * (3 - 2 * k)
                    color = tuple(bf[i] + (color[i] - bf[i]) * k for i in range(3))
            self.color = color
            self._n += 1
            self.fx.tick(el, color, self.speed)
            if self._n % 4 == 0:
                self._paint(color)
            if self._n % 3 == 0:
                self._accents(color)
                self.on_tick(el)
        except Exception:
            pass

    # ─── widget helpers ───
    def btn(self, parent, pos, size, label, call, kind='accent', ts=0.8, key=None, **kw):
        c, t = self._kcol(kind, self.color)
        b = bui.buttonwidget(parent=parent, position=pos, size=size, label=label,
                             button_type='square', autoselect=True, color=c, textcolor=t,
                             text_scale=ts, on_activate_call=call, **kw)
        self._btns.append([b, kind, key])
        return b

    def setkind(self, key, kind) -> None:
        for e in self._btns:
            if e[2] == key:
                e[1] = kind

    def lbl(self, parent, pos, text, scale=0.7, color=TXT, h='left', maxwidth=None, v='center'):
        kw = dict(parent=parent, position=pos, size=(0, 0),
                  text=str(text) if text is not None else '',
                  scale=scale, color=color, h_align=h, v_align=v)
        if maxwidth:
            kw['maxwidth'] = maxwidth
        return bui.textwidget(**kw)

    def field(self, parent, pos, size, text='', max_chars=60, desc=''):
        x, y = pos
        w, h = size
        card = _Card(parent, x, y, w, h, 8)
        self._dcards.append((card, 'field'))
        fill, edge = _kind_colors(self.pal)['field']
        card.recolor(edge, fill)
        return bui.textwidget(parent=parent, position=(x + 8, y), size=(w - 16, h), editable=True,
                              text=str(text if text is not None else ''), autoselect=True,
                              h_align='left', v_align='center', maxwidth=w - 24, max_chars=max_chars,
                              description=desc, shadow=0.3, flatness=1.0, color=(1, 1, 1))

    def bar(self, parent, x, y, w, h, me=False):
        return bui.imagewidget(parent=parent, position=(x, y), size=(w, h),
                               texture=bui.gettexture('white'),
                               color=(1, 1, 1) if me else (0, 0, 0), opacity=0.14 if me else 0.30)

    # ─── style / fx cycling (shared with BetterParty config) ───
    @staticmethod
    def _commit() -> None:
        cfg = babase.app.config
        try:
            cfg.apply_and_commit()
        except Exception:
            try:
                cfg.commit()
            except Exception:
                pass

    def cycle_style(self) -> None:
        cur = self.theme_name
        i = (THEME_ORDER.index(cur) + 1) % len(THEME_ORDER) if cur in THEME_ORDER else 0
        name = THEME_ORDER[i]
        self._blend_from = self.color
        self._blend_t0 = time.time()
        self.theme_name = name
        self.theme = _get_theme(name)
        babase.app.config[_CFG_THEME] = name
        self._commit()
        self.fx.set_theme(self.theme)
        self.fx.pulse()
        self.fx.burst()
        bui.getsound('ding').play()
        bui.screenmessage(f'ظاهر: {name}', color=_accent(self.color))

    def cycle_fx(self) -> None:
        self.level = (self.level + 1) % 3
        babase.app.config[_CFG_FX] = self.level
        self._commit()
        self.fx.set_level(self.level)
        self.fx.pulse()
        bui.getsound('ding').play()
        bui.screenmessage(f'افکت: {FX_NAMES[self.level]}', color=_accent(self.color))


# ═══════════════════════════════════════════════════════════════
# DIALOGS (overlay)
# ═══════════════════════════════════════════════════════════════

class _Dialog(_Host):
    def __init__(self, W, H, title, extra=(), tcolor=None, halos=None) -> None:
        ui = bui.app.ui_v1.uiscale
        self.root = bui.containerwidget(
            size=(W, H), transition='in_scale',
            parent=bui.get_special_widget('overlay_stack'),
            scale=_scale(), background=False,
            stack_offset=(0, -10) if ui is bui.UIScale.SMALL else (0, 0),
            on_outside_click_call=self.close_sound)
        cards = [(12, H - 58, W - 24, 46, 12, 'head')] + list(extra)
        super().__init__(self.root, W, H, cards, halos)
        self.title_fixed = tcolor is not None
        self.title = bui.textwidget(
            parent=self.root, position=(W / 2 + 14, H - 35), size=(0, 0), scale=0.95,
            text=str(title), maxwidth=W - 130, h_align='center', v_align='center',
            color=tcolor or TXT)
        self.close_btn = self.btn(self.root, (18, H - 52), (38, 38),
                                  bui.charstr(bui.SpecialChar.CLOSE), self.close_sound, ts=0.9)
        bui.containerwidget(edit=self.root, cancel_button=self.close_btn)

    def close(self) -> None:
        try:
            if self.root and not self.root.transitioning_out:
                bui.containerwidget(edit=self.root, transition='out_scale')
        except Exception:
            pass
        self._timer = None

    def close_sound(self) -> None:
        try:
            bui.getsound('swish').play()
        except Exception:
            pass
        self.close()


class ConfirmDialog(_Dialog):
    def __init__(self, title, text, on_yes, danger=True) -> None:
        W, H = 400, 200
        super().__init__(W, H, title, extra=[(12, 70, W - 24, H - 140, 12, 'card')],
                         tcolor=RED if danger else GOLD)
        self._on_yes = on_yes
        self.lbl(self.root, (W / 2, H / 2 - 5), text, 0.65, TXT, 'center', maxwidth=W - 50)
        self.btn(self.root, (24, 16), (170, 40), 'بله', self._yes,
                 kind='danger' if danger else 'join')
        self.btn(self.root, (W - 194, 16), (170, 40), 'خیر', self.close_sound)

    def _yes(self) -> None:
        self.close()
        _later(0.2, MyCall(self._on_yes))


class ActionMenuDialog(_Dialog):
    """Replacement for the old View/Edit/Settings popup menu."""

    def __init__(self, title, options, on_pick) -> None:
        W = 360
        n = len(options)
        H = 82 + n * 46
        super().__init__(W, H, title, extra=[(12, 10, W - 24, H - 76, 12, 'card')])
        self._on_pick = on_pick
        y = H - 68
        for val, label, kind in options:
            y -= 44
            self.btn(self.root, (24, y), (W - 48, 38), label, MyCall(self._pick, val),
                     kind=kind, ts=0.9)
            y -= 2

    def _pick(self, val) -> None:
        self.close()
        _later(0.2, MyCall(self._on_pick, val))


class EditorSettingsDialog(_Dialog):
    """Settings of the editor itself: style, effects and Channels."""

    def __init__(self) -> None:
        W, H = 380, 300
        ya = H - 166
        super().__init__(
            W, H, 'تنظیمات پلاگین ادیتور',
            extra=[(12, ya, W - 24, 100, 12, 'card'),
                   (12, 12, W - 24, ya - 20, 12, 'card')],
            halos=[(W - 70, H - 35, 80)])
        r = self.root
        bw = (104, 32)
        bx = W - 24 - bw[0]

        y1 = ya + 54
        self._style_lbl = self.lbl(r, (28, y1 + 17), '', 0.7, TXT, maxwidth=W - 190)
        self.btn(r, (bx, y1 + 1), bw, 'تغییر', self._do_style)

        y2 = ya + 10
        self._fx_lbl = self.lbl(r, (28, y2 + 17), '', 0.7, TXT, maxwidth=W - 190)
        self.btn(r, (bx, y2 + 1), bw, 'تغییر', self._do_fx)

        # Channels section (BsRush only)
        self.lbl(r, (W / 2, 12 + (ya - 20) - 22), 'Channels', 0.85, GOLD, 'center')
        cb = 300
        self.btn(r, ((W - cb) / 2, 26), (cb, 46), u'\u26a1BsRush',
                 MyCall(_open_link, BSRUSH_URL), kind='join', ts=1.0)
        self._refresh()

    def _refresh(self) -> None:
        try:
            bui.textwidget(edit=self._style_lbl, text=f'ظاهر: {self.theme_name}')
            bui.textwidget(edit=self._fx_lbl, text=f'افکت: {FX_NAMES[self.level]}')
        except Exception:
            pass

    def _do_style(self) -> None:
        self.cycle_style()
        self._refresh()

    def _do_fx(self) -> None:
        self.cycle_fx()
        self._refresh()


# ═══════════════════════════════════════════════════════════════
# EDITOR WINDOW
# ═══════════════════════════════════════════════════════════════

class EditModWindow(bui.MainWindow):
    """پنجره مشاهده / ویرایش پلاگین‌ها."""

    def __init__(
        self,
        transition: str | None = 'in_right',
        origin_widget: bui.Widget | None = None,
        plugin: str | None = None,
        view_type: str | None = None,
    ):
        # pylint: disable=too-many-statements
        # pylint: disable=too-many-locals
        # pylint: disable=too-many-branches
        app = bui.app
        assert app.classic is not None
        uiscale = app.ui_v1.uiscale
        small = uiscale is bui.UIScale.SMALL

        self._width = 870.0 if small else 670.0
        self._x_inset = 100 if small else 0
        self._height = (
            390.0
            if small
            else 450.0 if uiscale is bui.UIScale.MEDIUM else 520.0
        )
        top_extra = 10 if small else 0

        # API 9: main windows handle their own transitions.
        super().__init__(
            root_widget=bui.containerwidget(
                size=(self._width, self._height + top_extra),
                toolbar_visibility='menu_minimal',
                scale=(
                    2.06
                    if small
                    else 1.4 if uiscale is bui.UIScale.MEDIUM else 1.0
                ),
                stack_offset=(0, -25) if small else (0, 0),
                background=False,
            ),
            transition=transition,
            origin_widget=origin_widget,
        )

        Plugin_Name = 'plugin_editor'
        self._plugin = plugin if plugin is not None else ''
        self._view_type = view_type if view_type is not None else 'view'
        self._lines: list[str] = []
        self._original_lines: list[str] = []
        self._widgets: list[bui.Widget] = []
        self._plug_lines: list[str] = []
        self._selected_line_widget: bui.Widget | None = None
        self._line_num: bui.Widget | None = None
        self._timer: bui.AppTimer | None = None
        self._saving = False
        self._shown = False
        self._plug_path = str(app.env.python_directory_user or '')
        self._plug_file = os.path.join(self._plug_path, self._plugin + '.py')
        self._plug_exists = os.path.exists(self._plug_file)
        self._same_plug = self._plug_exists and (
            os.path.abspath(__file__) == os.path.abspath(self._plug_file)
        )

        # ─── skin layout ───
        P = 10
        pw = self._width - 2 * self._x_inset
        ph = self._height
        hy = ph - P - 54
        ty = hy - 6 - 38
        ch = ty - 6 - P
        self._panel = bui.containerwidget(
            parent=self._root_widget, position=(self._x_inset, 0),
            size=(pw, ph), background=False)
        panel = self._panel
        cards = [(P, hy, pw - 2 * P, 54, 14, 'head'),
                 (P, ty, pw - 2 * P, 38, 12, 'head'),
                 (P, P, pw - 2 * P, ch, 12, 'card')]
        self._h = _Host(panel, pw, ph, cards, halos=[(pw - 90, hy + 27, 100)])
        h = self._h

        self._back_button = h.btn(
            panel, (P + 6, hy + 7), (40, 40), bui.charstr(bui.SpecialChar.BACK),
            self._back_button_clicked, ts=0.9)
        bui.containerwidget(edit=self._root_widget, cancel_button=self._back_button)

        h.title = h.lbl(panel, (pw / 2, hy + 37), self._plugin + '.py', 0.95, GOLD,
                        'center', 300)
        h.lbl(panel, (pw / 2, hy + 15),
              'ویرایش کد' if self._view_type == 'edit' else 'مشاهده کد',
              0.45, (0.85, 0.93, 1.0), 'center', 300)

        def center_msg(text, dy=0.0, color=(0.7, 0.8, 0.7)):
            h.lbl(panel, (pw / 2, P + ch / 2 + dy), text, 0.8, color, 'center', pw - 60)

        if self._same_plug:
            mode = 'ویرایش کنی' if self._view_type == 'edit' else 'ببینی'
            center_msg(f'نمی‌تونی خود ادیتور رو {mode} دیوونه!', 18)
            if Plugin_Name != self._plugin:
                center_msg('می‌خوای اسم فایل رو عوض کنی؟ هاهاها!', -14)
            return

        if not self._plug_exists:
            center_msg('این یا پلاگین ورک‌اسپیس هست یا پیداش نمی‌کنم.')
            return

        try:
            with open(self._plug_file, 'r', encoding='utf-8') as plug_code:
                self._plug_lines = plug_code.readlines()
        except Exception:
            logging.exception('Error reading plugin file %s.', self._plug_file)
            center_msg('نتونستم این فایل رو بخونم.', 0, (0.8, 0.5, 0.5))
            return

        self._shown = True

        # ─── toolbar ───
        h.lbl(panel, (P + 52, ty + 19), 'خط:', 0.65, DIM, 'right')
        self._line_num = h.field(panel, (P + 58, ty + 5), (90, 28), '1',
                                 max_chars=6, desc='line')

        if self._view_type == 'edit':
            save_x = pw - P - 8 - 90
            minus_x = save_x - 6 - 34
            plus_x = minus_x - 6 - 34
            self._add_line_button = h.btn(
                panel, (plus_x, ty + 5), (34, 28), '+', self._add_line,
                kind='join', ts=1.0)
            self._remove_line_button = h.btn(
                panel, (minus_x, ty + 5), (34, 28), '-', self._remove_line,
                kind='danger', ts=1.0)
            self._save_button = h.btn(
                panel, (save_x, ty + 5), (90, 28), 'ذخیره',
                lambda: ConfirmDialog(
                    'ذخیره', 'تغییرات روی فایل ذخیره شود؟',
                    self._save_button_clicked, danger=False),
                kind='join', ts=0.8)

        # ─── code area ───
        self._scroll_width = pw - 2 * P - 16
        self._scroll_height = ch - 16
        self._scrollwidget = bui.scrollwidget(
            parent=panel,
            position=(P + 8, P + 8),
            simple_culling_v=20.0,
            highlight=False,
            size=(self._scroll_width, self._scroll_height),
            selection_loops_to_parent=True,
            claims_left_right=True,
            color=(0.4, 0.6, 0.3),
            border_opacity=0.0,
        )
        bui.widget(edit=self._scrollwidget, right_widget=self._scrollwidget)

        self._longest_len = 0
        for line in self._plug_lines:
            line = line[:-1] if line.endswith('\n') else line
            self._lines.append(line)
            if self._longest_len < len(line):
                self._longest_len = len(line)
        if not self._lines:
            self._lines.append('')
        self._original_lines = self._lines.copy()

        plug_line_height = 18
        self._subcontainer = bui.containerwidget(
            parent=self._scrollwidget,
            size=(self._scroll_width, (len(self._lines) + 1) * plug_line_height),
            background=False,
        )

        down_target = (
            self._subcontainer
            if self._selected_line_widget is None
            else self._selected_line_widget
        )
        bui.widget(
            edit=self._back_button,
            right_widget=self._line_num,
            down_widget=down_target,
        )
        bui.widget(
            edit=self._line_num,
            up_widget=self._line_num,
            down_widget=down_target,
        )
        if self._view_type == 'edit':
            bui.widget(
                edit=self._save_button,
                right_widget=self._save_button,
                up_widget=self._save_button,
            )
            bui.widget(
                edit=self._add_line_button,
                up_widget=self._add_line_button,
                down_widget=down_target,
            )
            bui.widget(
                edit=self._remove_line_button,
                up_widget=self._remove_line_button,
                down_widget=down_target,
            )

        self._show_lines()
        # Weak-call so this timer never keeps our window alive.
        self._timer = bui.AppTimer(
            0.1, bui.WeakCall(self._update_line_num), repeat=True
        )

    @override
    def get_main_window_state(self) -> bui.MainWindowState:
        # Support recreating our window for back/refresh purposes.
        cls = type(self)
        plugin = self._plugin
        view_type = self._view_type
        return bui.BasicMainWindowState(
            create_call=lambda transition, origin_widget: cls(
                transition=transition,
                origin_widget=origin_widget,
                plugin=plugin,
                view_type=view_type,
            )
        )

    @override
    def on_main_window_close(self) -> None:
        self._timer = None
        try:
            self._h.stop()
        except Exception:
            pass

    def _show_lines(self) -> None:
        sw = self._scroll_width
        sub_height = (len(self._lines) + 1) * 18
        bui.containerwidget(edit=self._subcontainer, size=(sw, sub_height))

        self._widgets = []
        y_num = 18 * (len(self._lines) - 1) + 10
        for num, line in enumerate(self._lines):
            bui.textwidget(
                parent=self._subcontainer,
                position=(44, y_num + 9),
                size=(0, 0),
                scale=0.5,
                text=str(num + 1),
                color=DIM,
                h_align='right',
                v_align='center',
            )
            abc = bui.textwidget(
                parent=self._subcontainer,
                position=(52, y_num),
                size=(sw - 70, 18),
                color=(0.95, 0.97, 1.0),
                scale=0.6,
                text=line,
                selectable=True,
                maxwidth=sw - 74,
                h_align='left',
                v_align='center',
                always_highlight=True,
            )
            bui.widget(
                edit=abc,
                left_widget=self._back_button,
                right_widget=(
                    self._add_line_button if self._view_type == 'edit' else abc
                ),
            )
            bui.textwidget(
                edit=abc,
                on_select_call=MyCall(self._on_line, abc),
                on_activate_call=MyCall(self._on_line, abc),
            )
            y_num -= 18
            self._widgets.append(abc)

    def _on_line(self, obj) -> None:
        if self._view_type == 'edit':
            self._un_editable_all()
            try:
                bui.textwidget(edit=obj, editable=True)
            except Exception:
                pass
            self._save_code()
        self._selected_line_widget = obj
        if self._line_num is not None:
            try:
                bui.textwidget(
                    edit=self._line_num,
                    text=str(self._widgets.index(obj) + 1),
                )
            except Exception:
                pass

    def _un_editable_all(self) -> None:
        for line in self._widgets:
            try:
                bui.textwidget(edit=line, editable=False)
            except Exception:
                pass

    def _remove_line(self) -> None:
        if self._selected_line_widget is None:
            bui.screenmessage('هیچ خطی انتخاب نشده.')
            return
        self._save_code()
        try:
            index = self._widgets.index(self._selected_line_widget)
        except ValueError:
            return
        self._lines.pop(index)
        if len(self._lines) == 0:
            self._lines.append('')
        self._clear_scroll_widget()
        self._show_lines()
        new = self._widgets[index - 1 if index > 0 else 0]
        bui.containerwidget(edit=self._subcontainer, selected_child=new)
        self._selected_line_widget = new

    def _add_line(self) -> None:
        if self._selected_line_widget is None:
            bui.screenmessage('هیچ خطی انتخاب نشده.')
            return
        self._save_code()
        try:
            index = self._widgets.index(self._selected_line_widget)
        except ValueError:
            return
        spaces = ''
        for ch in self._lines[index]:
            if ch != ' ':
                break
            spaces += ch
        if self._lines[index][-1:] == ':':
            spaces += '    '
        self._lines.insert(index + 1, spaces)
        self._clear_scroll_widget()
        self._show_lines()
        bui.containerwidget(
            edit=self._subcontainer, selected_child=self._widgets[index + 1]
        )
        self._selected_line_widget = self._widgets[index + 1]

    def _save_code(self) -> None:
        for num, widget in enumerate(self._widgets):
            if num >= len(self._lines):
                break
            try:
                self._lines[num] = bui.textwidget(query=widget)
            except Exception:
                pass

    def _save_button_clicked(self) -> None:
        if self._saving:
            return
        self._saving = True
        self._save_code()
        try:
            with open(self._plug_file, 'w', encoding='utf-8') as file:
                file.writelines([line + '\n' for line in self._lines])
        except Exception:
            logging.exception('Error saving plugin file %s.', self._plug_file)
            bui.screenmessage(
                f'خطا در ذخیره {self._plugin}.py', color=(1.0, 0.0, 0.0)
            )
            bui.getsound('error').play()
            self._saving = False
            return
        bui.screenmessage(self._plugin + '.py ذخیره شد', color=(0.5, 1.0, 0.6))
        self._saving = False
        self._do_back()

    def _update_line_num(self) -> None:
        # Nothing to do if we have no line-number box or are going away.
        if self._line_num is None or not self._root_widget:
            return
        try:
            index = int(bui.textwidget(query=self._line_num))
            if index < 1:
                return
            if self._widgets[index - 1] != self._selected_line_widget:
                bui.containerwidget(
                    edit=self._subcontainer,
                    selected_child=self._widgets[index - 1],
                    visible_child=self._widgets[index - 1],
                )
                self._selected_line_widget = self._widgets[index - 1]
        except Exception:
            pass

    def _clear_scroll_widget(self) -> None:
        existing_widgets = self._subcontainer.get_children()
        if existing_widgets:
            for i in existing_widgets:
                i.delete()

    def _back_button_clicked(self) -> None:
        if self._view_type == 'edit' and not self._same_plug and self._shown:
            ConfirmDialog(
                'خروج',
                'تغییرات ذخیره‌نشده از بین می‌رود. خارج می‌شوی؟',
                self._do_back,
            )
        else:
            self._do_back()

    def _do_back(self) -> None:
        # no-op if our underlying widget is dead or on its way out.
        if not self._root_widget or self._root_widget.transitioning_out:
            return
        self.main_window_back()


# ═══════════════════════════════════════════════════════════════
# PLUGIN LIST WINDOW (stock list + our menu)
# ═══════════════════════════════════════════════════════════════

class Plugin_Window(PluginWindow):
    """Plugin list window with an added View/Edit/Settings menu."""

    def __init__(
        self,
        transition: str | None = 'in_right',
        origin_widget: bui.Widget | None = None,
    ):
        super().__init__(transition, origin_widget)

    @override
    def _show_plugins(self) -> None:
        # pylint: disable=too-many-locals
        # pylint: disable=too-many-branches
        # pylint: disable=too-many-statements
        plugspecs = bui.app.plugins.plugin_specs
        plugstates: dict[str, dict] = bui.app.config.setdefault('Plugins', {})
        assert isinstance(plugstates, dict)

        plug_line_height = 50
        sub_width = self._scroll_width
        num_enabled = 0
        num_disabled = 0

        plugspecs_sorted = sorted(plugspecs.items())

        bui.textwidget(
            edit=self._no_plugins_installed_text,
            text='',
        )

        for _classpath, plugspec in plugspecs_sorted:
            if plugspec.enabled:
                num_enabled += 1
            else:
                num_disabled += 1

        if self._category is Category.ALL:
            sub_height = len(plugspecs) * plug_line_height
        elif self._category is Category.ENABLED:
            sub_height = num_enabled * plug_line_height
        elif self._category is Category.DISABLED:
            sub_height = num_disabled * plug_line_height
        else:
            assert_never(self._category)
        bui.containerwidget(
            edit=self._subcontainer, size=(self._scroll_width, sub_height)
        )

        num_shown = 0
        for classpath, plugspec in plugspecs_sorted:
            plugin = plugspec.plugin
            enabled = plugspec.enabled

            if self._category is Category.ALL:
                show = True
            elif self._category is Category.ENABLED:
                show = enabled
            elif self._category is Category.DISABLED:
                show = not enabled
            else:
                assert_never(self._category)

            if not show:
                continue

            item_y = sub_height - (num_shown + 1) * plug_line_height
            check = bui.checkboxwidget(
                parent=self._subcontainer,
                text=bui.Lstr(value=classpath),
                autoselect=True,
                value=enabled,
                maxwidth=self._scroll_width - 200,
                position=(10, item_y),
                size=(self._scroll_width - 40, 50),
                on_value_change_call=bui.Call(
                    self._check_value_changed, plugspec
                ),
                textcolor=(
                    (0.8, 0.3, 0.3)
                    if (plugspec.attempted_load and plugspec.plugin is None)
                    else (
                        (0.6, 0.6, 0.6)
                        if plugspec.plugin is None
                        else (0, 1, 0)
                    )
                ),
            )
            # Every plugin gets a button (it opens our menu), not only
            # ones with a settings ui.
            # noinspection PyUnresolvedReferences
            button = bui.buttonwidget(
                parent=self._subcontainer,
                label=bui.Lstr(resource='mainMenu.settingsText'),
                autoselect=True,
                size=(100, 40),
                position=(sub_width - 130, item_y + 6),
            )
            has_settings = plugin is not None and plugin.has_settings_ui()
            # noinspection PyUnresolvedReferences
            bui.buttonwidget(
                edit=button,
                on_activate_call=bui.Call(
                    self._show_menu,
                    button,
                    plugin.show_settings_ui if has_settings else None,
                    has_settings,
                    classpath,
                ),
            )

            # Allow getting back to back button.
            if num_shown == 0:
                bui.widget(
                    edit=check,
                    up_widget=self._back_button,
                    left_widget=self._back_button,
                    right_widget=button,
                )
                bui.widget(edit=button, up_widget=self._back_button)

            # Make sure we scroll all the way to the end when using
            # keyboard/button nav.
            bui.widget(edit=check, show_buffer_top=40, show_buffer_bottom=40)
            num_shown += 1

        bui.textwidget(
            edit=self._num_plugins_text,
            text=str(num_shown),
        )

        if num_shown == 0:
            bui.textwidget(
                edit=self._no_plugins_installed_text,
                text=bui.Lstr(resource='noPluginsInstalledText'),
            )

    def _show_menu(self, button, settings_call, has_settings, classpath) -> None:
        options = [
            ('view', 'مشاهده کد', 'accent'),
            ('edit', 'ویرایش کد', 'join'),
        ]
        if has_settings:
            options.append(('settings', 'تنظیمات', 'accent'))

        def picked(mode: str) -> None:
            self._handle_menu_choice(button, settings_call, classpath, mode)

        ActionMenuDialog(classpath.split('.')[0], options, picked)

    def _handle_menu_choice(
        self, button, settings_call, classpath: str, mode: str
    ) -> None:
        if mode in ('view', 'edit'):
            # no-op if we don't have control (dead widget, transitioning out).
            if not self.main_window_has_control():
                return
            # API 9: replace ourselves with the editor window; going
            # 'back' from it brings the plugin list back automatically.
            self.main_window_replace(
                EditModWindow(
                    transition='in_right',
                    plugin=classpath.split('.')[0],
                    view_type=mode,
                )
            )
        elif mode == 'settings' and settings_call is not None:
            try:
                settings_call(button)
            except Exception:
                logging.exception('Error opening plugin settings.')


# ba_meta export babase.Plugin
class ByVishuuu(babase.Plugin):
    """A plugin to edit plugins."""

    def __init__(self) -> None:
        plugs.PluginWindow = Plugin_Window

    @override
    def has_settings_ui(self) -> bool:
        return True

    @override
    def show_settings_ui(self, source_widget: bui.Widget | None) -> None:
        EditorSettingsDialog()
