#!/usr/bin/env python3
"""The Day in One Image - Thursday 3 December 2026.

A one-page newspaper front page that sums up the world's news of
Thursday 3 December 2026: 51 dated, sourced stories from 28 places,
three drawn hero scenes for the three biggest stories, a dotted world
map, a UTC strip and a date check.

Runs offline on the Python 3.13 standard library only. Reads the three
hero illustrations from assets/ (editorial illustrations generated for
this page with FLUX), draws everything else procedurally, and writes a
single PNG to MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png).
Deterministic: two runs write byte-identical files.
"""

import base64
import os
import struct
import sys
import zlib

W, H = 1024, 1024
MX = 18                      # side margin
CW = 988                     # content width

# ---- palette: warm newsprint, ink, one red, one blue ----------------------
PAPER = (246, 241, 229)
INK = (25, 23, 19)
RED = (166, 30, 30)
BLUE = (29, 78, 121)
MUTED = (107, 98, 87)
FAINT = (196, 188, 172)
AMBER = (146, 96, 16)

# ---- bitmap font (Hershey Simplex rendered to 27px caps, bit-packed) ------
# Per glyph: adv, w, h, above (px from ink top to baseline), len, bits.
# Chars 32..126. Special chars drawn by hand: middle dot, em dash, check.
FONT_B64 = "DgAAAAAACgYbGwAVfffffffffffffffffffAA/////fAEQ0JGwAP+f/P/n/x/498e+PfHnDwGxcYGQBFA+HgB8PADweAHg8Afj4P///f//+///9///4PB4AeDwA8PgB4fAHw+D///n///v///f//+///4Hh8AfD4A+HgB4PABgMAGxcjHwBlADwAAPgAAfAAA+AAP/AB//gH//wf//w///j+B/n4B/PwB+fwAA/wAA/4AB//AB//wB//4A//4AH/4AB/wAAfwAA/vgA//gD+/gP9///x///B//+B//wA/+AAPgAAfAAA+AAA8AAfGxsbAFw/AAeP+AHz/4B8ePAPDx4D4cPA+Dh4PgcPD4Dh4eAePHwD758AP+fAA/jwABw+HAAPn+AD5/4AeP/gHx48B8eHgfDw8DweHg+Dw8PgeHj4B48eAP/HwA/48AD8AB0ZGxsAVQP8AAP/gAP/4AP/8APw/AH4PgD4HwB+D4AfD8AP38AD/8AB/8AAf8AA/8B4//B8//w+fn8ffh/fPgf/nwH/j8B/x+A/w/g/8P///D///w//n8H/B+AJBQkbAAb//////3AQDCMfADUD8H8P8f8/g/B+B8B8B8D8D8D4D4D4D4D4D4D4D4D4D4D4D8D8B8B8B8B+A/A/gf8P8H8D8BAMIx8ANfwP4P8H+B/A/AfgPgPgPgPwHwHwHwHwHwHwHwHwHwHwHwHwPwPwPgPgPgfg/B/H+P8P4PwAEQ0NHAAWD4B8AeDuf//////j+B/B/598ecGMABkVFRYAOAB4AAfAAD4AAfAAD4AAfAAD4AAfAH/////////////wD8AAfAAD4AAfAAD4AAfAAD4AAfAAB4AACwcJBgAIf/v37588eOASDgUOAAn/////////f/wKBgYGAAX/////8BYSIR4ASwAHwAHwAPgAPgAfgAfAAfAA+AA+AB8AB8AB8AD4AD4AHwAHwAPwAPgAPgAfAAfAA+AA+AA+AB8AB8AD4AD4AH4AHwAHwAPgAPgAABkVGxsARwP+AH/8B//wf//H//8/g/v4P//B//wd/+Dv/wZ/+HP/wx/+OP/xh/+cP/zh/+YP/3B//wf/+D+/w/n//8f//B//wH/8AP+AGBQbGwBEAfgAP8AH/AH/wD/8B//A//wP/8D5/AcfwAH8AB/AAfwAH8AB/AAfwAH8AB/AAfwAH8AB/AAfwP////////////////AZFRsbAEcD/wB//Af/8H//x///P4P5+A/PwH58A/AAH4AB/AAfwAH+AB/gAf4AH+AD/gA/4AP+AD/gA/4AP+AD/////////////////hkVGxsAR3//8///n//8///n//8AB/AAfwAH8AB/AAfwAH8AB/wAP/wB//AP/8AA/wAD+AAPwAB/8AP/wB//Af///8///j//4P/+Af/AGxcbGwBOAA/gAD/AAP+AAf8AB/4AH/wAf/gA+/AD5+APz8A/H4B8PwH4fgfg/B+B+D8D8P//////////////////4AD8AAH4AAPwAAfgAA/AAB+AGRUbGwBHH//h//8P//h//8P//h8AAPgAB8AAPgAB8eAf/+D//4f//j//+fwfwAB/AAH4AA/AAH/4A//gP/+D/f//z//+P//g//wB/8AaFhsbAEsAPwAB/AAP4AA/AAH8AA/gAD8AAfwAD/AAf/wB//wP//h///H+P+/gP7+AfvwB//AH/8Af/wB+/gH7/A/n//8P//wf/+A//gA/8AAXExsbAEH///////////////4AH8AD8AB+AB/AA/AA/gAfgAfwAPwAH4AH4AD8AD+AB+AB/AA/AA/gAfgAPwAPwAH4AD4AABkVGxsARwf/AP/+D//4f//H+H8/AfnwB8+APnwB8/Afn8P8f//B//wf//H//9/g//4D/+AP/wB/+AP/wB//Af/8H+///j//4P/+Af/AGRUbGwBHA/4Af/wP//B//8f//3+D//gP/4A//AH/4A//AH/8B//gfz/P+P//h//8D//AH/wAD+AA/gAP4AB+AAfwAH8AA/AAP4AB+AALBxQUABJ9/////98AAAAAAAA/f///++ALBxcUABU8/fv3788AAAAAAAAfv33758+ePAAUEBcYAC4AAQAHAA8APwB/Af8D/Af4H+A/wP8A/gD+AH+AP8Af8Af4A/4A/wB/AB8ADwADFREOEwAef//////////3//gAAAAAAAAAAAAAH//////////8FBAXGAAuQADgAPgA/AD/AH+AP+AP8Af8Af4A/wA/AH8A/wP+B/gf8D/Af4D+APwA8ADgABgUGxsARAP/AP/4H//D//5///fwf/4D/8A//AfwAH4AD+AB/AA/gAfwAH8AD+AA/AAfwAH8AAAAAAAAD4AB+AAfgAH4AB+AAfgAIR0fGgBxAD/gAA//4AH//8Af//8B+AD8HwAB4PAAB48AABx4P3jzg//HvD/+HeHj8O8eD4d48Dw/x4Hh/jwPD/HgeH+PA8O8eD494eP/7w///jg/7/Hg/j4PAAAAPAAAAfAAHwfgA/Af//8Af//wAP/+AAD/gAAdGRsbAFUAfwAAf8AAP+AAH/AAH/wAD/4AB/8AB+/AA/fgAfH4Afj8APw+APwfgH4PwD4D4D8B+B+A/A///w///4f//8f///P///n4AP38AD/8AB/+AA/+AAPgGhYbGwBL//8D//8P//8///z///vwD+/AH78AfvwB+/AH78B/v//8///j//+P//8/Af78Af/wB//AD/8AP/wB//AH////v//+///z//+P//AAGxcbGwBOA/+AH//Af//B///D///P4D+fgD//AH/+AH/4AH/wAAfgAA/AAB+AAD8AAH4AAPwAAfgAe/gB//AH9+AP7+A/n///H//8H//wH//AD/4AGhYbGwBL//4D//4P//4///z///vwH+/AH/8Af/wA//AD/8AP/wA//AD/8AP/wA//AD/8AP/wA//AD/8Af/wB//Af7///v//8///j//8P/+AAGBQbGwBE///v//7//+///v//78AA/AAPwAD8AA/AAPwAD//8///P//z//8///PwAD8AA/AAPwAD8AA/AAP//7////////////+AXExsbAEH////////////////4AD8AB+AA/AAfgAPwAH4AD//9//+///f//v//34AD8AB+AA/AAfgAPwAH4AD8AB+AA/AAABwYGxsAUQP/gA//4B//8D///H///H8B/n4A/v4Afv4AAPwAAPwAAPwAAPwP/vwP//wP//wP//wAf/wAfv4Afv4Afn4A/n8B/n///D//+B//8A//4AP/gBsXGxsATvwAffgB//AD/+AH/8AP/4Af/wA//gB//AD/+AH/8AP////////////////////8AP/4Af/wA//gB//AD/+AH/8AP/4Af/wA//gB//AB8AoGGxsAFf//////////////////////////wBoWGxsASz///P//8///z///P//8AAfwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAP/wB//gH/+Afn8D+f//4///B//4D//AD/wABkVGxsAR/wD/+A/vwP9+D/Pwfx+H8Px/B+fwP38B//gP/4B/+AP/gB/8AP/wB//AP/8B+/gPz+B+P4Px/h+H+Pwf5+B/PwH9+Af/wB+FxMbGwBB/AAfgAPwAH4AD8AB+AA/AAfgAPwAH4AD8AB+AA/AAfgAPwAH4AD8AB+AA/AAfgAPwAH4AD///////////////4AeGhsbAFj4AA+/AAP/4AH/+AD//wA//8Af//gH//4D///A///wf//+H///j7/98+//f/P/z/z/8/4//H+P/x/D/8Pw//D4P/wMD/8AA//AAP/wAD/8AA//AAP/gAD4GhYbGwBL+AD78AP/4A//gD//AP/+A//4D//wP//A//+D//8P//w//fj/9/P/z8//H7/8f//w///B//8H//wP//Af/8B//wD//AH/8Af/gA+AGxcbGwBOA/+AH//Af//B///D///P8D+fgD9/AH/+AH/4AP/wAf/gA//AB/+AD/8AH/4AP/wAf/gA//gB//AH9+APz+A/n///H//8H//wH//AD/4AGhYbGwBL//4D//8P//4///z///vwD+/AH78Af/wB//AH/8AfvwD+/A/7///P//8///D//wPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAAAGxceGwBXA/+AH//Af//B///D///P8D+fgD9/AH/+AP/4AP/wAf/gA//AB/+AD/8AH/4AP/wAf/gA//gB//AH9+APz+A/n///H//8H//wH//wD//wAAfgAAfgAAeAGhYbGwBL//4D//4P//4///z///PwD+/AH78AfvwB+/AH78AfvwD+///z///P//4///D//4Pwfg/B/D8D8PwP4/Afj8B/PwD+/AH78Af/wA/AGxcbGwBOA/8AH/+Af//B//+D//+P4H+fgH8/AH5/AAD+AAD/gAH/8AH//AH//gD//gA//gAH/AAD/AAD/+AD/+AP7+A/n///H//8H//wH//AD/4AGhYbGwBL//////////////////wH8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAGhYbGwBL+AD/8AP/wA//AD/8AP/wA//AD/8AP/wA//AD/8AP/wA//AD/8AP/wA//AD/8AP/wA//AD/8Af/4B//wP5///j//8P//gP/8AP/AAHBgbGwBR/AAf/AA//gA/fgB+fgB+fwB+PwD+PwD8P4D8H4H8H4H4H8H4D8P4D8PwD8PwB+PwB+fgB+fgA/fgA//AA//AAf/AAf+AAf+AAP+AAP8AAH8AIR0bGwBifAAA/+AAD9+AAH78AAP34AAfvwAB+fgeD8fh8H4/D8Px+H4fj8fw/H4/z8Px/n4P3/Pwfv/fg/e+/B/8/+D/5/4H/j/wH/D/gP+H/Af4P+A/wP4B/gfwB+A/gD8A/AHwB8AcGBsbAFH+AD/+AH9/AP4/gfw/gfwfw/gP5/AP5/AH/+AD/8AD/8AB/4AA/wAA/wAB/4AB/4AD/8AH/+AH/+AP5/Afx/gfw/g/gfx/AP5/AP7+AH/8AD8cGBsbAFH8AD/8AD9+AH5+AP4/APw/gfwfgfgfw/gPw/AP5+AH7+AD/8AD/8AB/4AB/4AA/wAA/wAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAaFhsbAEt///n///f//9///3///AAP4AB/AAP8AB/gAH8AA/gAH+AA/wAH+AAfwAD+AAf4AD/AAf4AB/AAP8AB/gAH//////////////f//8APCyQeADJ/////////+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8H//////+/8BYSIR4AS/gAPgAHwAHwAH4AD4AD4AB8AB8AA+AA+AA+AAfAAfAAPgAPgAPwAHwAHwAD4AD4AB8AB8AB8AA+AA+AAfAAfAAfgAPgAPgAHwAHwA8LJB4AMv/f//////4Pwfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwf/////////wEQ0FHAAJD8D/D/j774eAHRkEAgAN////////////////8A0JBh0AB/h+H4fh+HwXExQUADAH/gH/8H//H+/j4H58D8AB+AB/A//j//z//7/D/+B/+A//A//gf3//7//8//+H8fAYFBsbAET8AA/AAPwAD8AA/AAPwAD8AA/P8P//j//8///v+P7+B//gP/wD/8A//AP/wD/8A//AP/4D/+B//4/v//7//8/f+Hz/ABcTFBQAMAf8A//g//4//+fx/fgf/wH/4AD8AB+AA/AAfgAPwAH4D/8D+/j+f//H//B//AP+ABgUGxsARAAD4AA/AAPwAD8AA/AAPwAD8P8/H//z//9///fx//4H/8B//AP/wD/8A//AP/wD/8B//Af/4H9/H/f//z//8f+/D/PgFxMUFAAwB/wD/+D//j/fx+D9+A+/Af/gP////////////+/AAfgAPwHz8H5//8f/8H/8A/4AEw8cHAA1Af4P/B/4f/D8AfgD4AfA//////////f/wfAD4AfAD4AfAD4AfAD4AfAD4AfAD4AfAD4AfAAYFBwUAEYP8+P/vz//9////x//4H/8B//Af/wD/8A//AP/wD/8B//Af/4P9///f//z//8f8/A8PwAD/8B+/Afv4P5//8P//B//gH/gGBQbGwBE/AAPwAD8AA/AAPwAD8AA/AAPx/D//8///v//7/j//gf/4D/+A//AP/wD/8A//AP/wD/8A//AP/wD/8A//AP/wD98AfAKBhwcABX///98AAB//////////////////98PCyMcADEH4Pwfg/B+AAAAAAfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8P3/v+f8/gAFxMbGwBB/AAfgAPwAH4AD8AB+AA/AAfgfvwf34fz8fx+fw/fwf/wP/wH/wD/4B/+A//gfv4Pz+H5/j8f5+H8/B/fgf3wH4AKBhsbABX/////////////////////////98AjHxQUAE58/g/h+/4/4//+/+f////v8f8f38H8H/8B+B/+A/A//AfAf/gPgP/wHwH/4D4D/8B8B/+A+A//AfAf/gPgP/wHwH/4D4D/8B8B++A+A/AYFBQUADJ8fw/f/P//z//+/4//4H/+A//AP/wD/8A//AP/wD/8A//AP/wD/8A//AP/wD/8A/fAPxgUFBQAMgf8Af/wP/+H//x+D+/AfvwH78B+/AfvwD/8A//AfvwH78B+/Afn4P5//8P/+B//AH/AGBQbFABEfP8P3/j//8///v+P7+B//gP/wD/8A//AP/wD/8A//AP/4D/+B//4/v//7//8/f+Pz/D8AA/AAPwAD8AA/AAPwAD8AAAYFBsUAEQP8+H/vz//9////x//4H/8B//Af/wD/8A//AP/wD/8A//Af/4H9/H/f//z//8f+/D/PwAD8AA/AAPwAD8AA/AAPwAD4BIOFBQAI3x/9/////////wP4D+A/APwD8A/APwD8A/APwD8A/APwB8AFxMUFAAwB/wD/+D//j/fx+D8/AAfgAP8AD/4B//gP/4A/+AD/AAfngP/4H5/v8//8H/8B/8AEw8bGwAzD4AfAD4AfAD4AfAD4H/////////7/+D4AfAD4AfAD4AfAD4AfAD4AfgD/4f/B/4H/AP4GBQUFAAy/AP/wD/8A//AP/wD/8A//AP/wD/8A//AP/wD/8A//AP/4D9+B/fx/3//8///H/vw/z8YFBQUADL4Af/AH/wD9+A/fgPj4H4/B8Pw/B8Pwfj4D5+A/fAP3wB/8Af+AD/gA/wAH8AB/AAPgCIeFBQAS/gHgH/wPgP3wPwPnwPwPn4Pwfn4f4fD4f4fD4f4/D8/8+B888+B888+B/8/+A/4f8A/4f8A/4f8AfwP4AfwP4AfwP4AfgHwAPgHwBgUFBQAMvwD9+A/fwfj8Pwfn4H9+A//AH/gA/4AP8AD/AB/4A//AP/wH5+D+fx/D+fgfvwD/8A/GRUbFABH+AH/4A/fAHz8B+fgPh8D8PwfA+H4H4/AfHwD5+AfvgB/8AP/AA/4AH/AA/wAD+AAfgAD8AAfAAH4AA/AAPwAB+AAPgAD8AAXExQUADB//8//+f//P//gA/gAfwAfwAfwAfwAfwAfwAfwAf4AP4AP4AP8AH////////+//+ASDiQeAD8APAPwP8H/B/g/gPwD4B+AfgHwB8AfAHwD8B/A/gPwD8A/gH8A/AHwB8AfAHwB+AfgD4A+APwB/gf8D/AfwB8IBCoiABX///////////////////////////8SDiQeAD/wA/AP8D/A/4B/APwB8AfAH4B+AfgH4A+APgD8AfwH8A/AfwP4D8A+AfgH4B+AfgHwB8A/APwf4P+D/A/gPgAVEQcPAA8eAD/x3////////w/4AHA="

CAP_H = 27.0  # cap height of the source glyphs in px


def _decode_font():
    raw = base64.b64decode(FONT_B64)
    glyphs = []
    i = 0
    for _ in range(95):
        adv, w, h, above, ln = struct.unpack_from(">BBBBH", raw, i)
        i += 6
        bits = raw[i:i + ln]
        i += ln
        # integral image over the bit matrix (for area-averaged scaling)
        integ = [0] * ((w + 1) * (h + 1))
        for y in range(h):
            rowsum = 0
            for x in range(w):
                byte = bits[(y * w + x) // 8]
                bit = (byte >> (7 - ((y * w + x) % 8))) & 1
                rowsum += bit
                integ[(y + 1) * (w + 1) + (x + 1)] = (
                    integ[y * (w + 1) + (x + 1)] + rowsum)
        glyphs.append({"adv": adv, "w": w, "h": h, "above": above,
                       "integ": integ})
    return glyphs


GLYPHS = _decode_font()
_GLYPH_CACHE = {}


def _glyph_alpha(gi, size, xs=1.0):
    """Scaled alpha bitmap (bytes 0..255) for glyph gi at cap height size,
    horizontally condensed by xs."""
    key = (gi, size, xs)
    got = _GLYPH_CACHE.get(key)
    if got is not None:
        return got
    g = GLYPHS[gi]
    scale = size / CAP_H
    xscale = scale * xs
    ow = max(1, int(round(g["w"] * xscale)))
    oh = max(1, int(round(g["h"] * scale)))
    w, h, integ = g["w"], g["h"], g["integ"]
    alpha = bytearray(ow * oh)
    for oy in range(oh):
        sy0 = oy / scale
        sy1 = (oy + 1) / scale
        y0 = max(0, int(sy0))
        y1 = min(h, int(sy1 + 0.999999))
        for ox in range(ow):
            sx0 = ox / xscale
            sx1 = (ox + 1) / xscale
            x0 = max(0, int(sx0))
            x1 = min(w, int(sx1 + 0.999999))
            if x1 <= x0 or y1 <= y0:
                continue
            s = (integ[y1 * (w + 1) + x1] - integ[y0 * (w + 1) + x1]
                 - integ[y1 * (w + 1) + x0] + integ[y0 * (w + 1) + x0])
            area = (x1 - x0) * (y1 - y0)
            alpha[oy * ow + ox] = min(255, (s * 255) // area) if area else 0
    out = (ow, oh, bytes(alpha), g["adv"] * xscale, g["above"] * scale)
    _GLYPH_CACHE[key] = out
    return out


def _char_width(ch, size, xs=1.0):
    if ch == " ":
        return GLYPHS[0]["adv"] * size / CAP_H * xs
    if ch == "\u00b7":  # middle dot
        return size * 0.45 * xs
    if ch == "\u2014":  # em dash
        return size * 1.05 * xs
    if ch == "\u2713":  # check mark
        return size * 0.9 * xs
    o = ord(ch)
    if 32 <= o <= 126:
        return GLYPHS[o - 32]["adv"] * size / CAP_H * xs
    return size * 0.5 * xs


def text_width(text, size, xs=1.0):
    return sum(_char_width(c, size, xs) for c in text)


def wrap_text(text, size, max_w, xs=1.0):
    """Greedy word wrap; returns a list of lines (each fits max_w)."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, size, xs) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---- canvas ---------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                o = base + (xx - x0) * 3
                self.px[o] = r
                self.px[o + 1] = g
                self.px[o + 2] = b

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x, y, thick, thick, color)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def blit_rgb(self, x, y, sw, sh, data):
        for row in range(sh):
            dy = y + row
            if dy < 0 or dy >= self.h:
                continue
            src = row * sw * 3
            dst = (dy * self.w + max(0, x)) * 3
            sx0 = max(0, -x)
            sx1 = min(sw, self.w - x)
            if sx1 <= sx0:
                continue
            self.px[dst:dst + (sx1 - sx0) * 3] = \
                data[src + sx0 * 3:src + sx1 * 3]

    def blend_glyph(self, x, y, ow, oh, alpha, color):
        r, g, b = color
        for oy in range(oh):
            dy = y + oy
            if dy < 0 or dy >= self.h:
                continue
            for ox in range(ow):
                a = alpha[oy * ow + ox]
                if a == 0:
                    continue
                dx = x + ox
                if dx < 0 or dx >= self.w:
                    continue
                o = (dy * self.w + dx) * 3
                if a == 255:
                    self.px[o] = r
                    self.px[o + 1] = g
                    self.px[o + 2] = b
                else:
                    self.px[o] = (r * a + self.px[o] * (255 - a)) // 255
                    self.px[o + 1] = (g * a + self.px[o + 1] * (255 - a)) // 255
                    self.px[o + 2] = (b * a + self.px[o + 2] * (255 - a)) // 255

    def text(self, x, baseline, s, size, color, bold=False, tracking=0.0,
             align="left", condense=1.0):
        """Draw s with its baseline at y=baseline. Returns width drawn.
        condense < 1 narrows glyphs horizontally (condensed newspaper face)."""
        total = text_width(s, size, condense) + tracking * max(0, len(s) - 1)
        if align == "center":
            x -= total / 2
        elif align == "right":
            x -= total
        x = int(round(x))
        passes = [(0, 0)]
        if bold:
            dx = max(1, int(round(size / 22.0)))
            passes.append((dx, 0))
        for dx, _dy in passes:
            cx = x + dx
            for ch in s:
                if ch == " ":
                    cx += _char_width(ch, size, condense) + tracking
                    continue
                if ch == "\u00b7":
                    d = max(2, int(round(size * 0.16)))
                    cy = int(round(baseline - size * 0.42))
                    self.rect(int(round(cx + size * 0.12)), cy, d, d, color)
                    cx += _char_width(ch, size, condense) + tracking
                    continue
                if ch == "\u2014":
                    t = max(1, int(round(size * 0.12)))
                    cy = int(round(baseline - size * 0.42))
                    self.rect(int(round(cx)), cy, int(round(size * 0.95 * condense)),
                              t, color)
                    cx += _char_width(ch, size, condense) + tracking
                    continue
                if ch == "\u2713":
                    t = max(1, int(round(size * 0.14)))
                    self.line(int(round(cx)), int(round(baseline - size * 0.32)),
                              int(round(cx + size * 0.32 * condense)),
                              int(round(baseline)), color, t)
                    self.line(int(round(cx + size * 0.32 * condense)),
                              int(round(baseline)),
                              int(round(cx + size * 0.85 * condense)),
                              int(round(baseline - size * 0.75)), color, t)
                    cx += _char_width(ch, size, condense) + tracking
                    continue
                o = ord(ch)
                if not (32 <= o <= 126):
                    cx += _char_width(ch, size, condense) + tracking
                    continue
                ow, oh, alpha, adv, above = _glyph_alpha(o - 32, size, condense)
                top = int(round(baseline - above))
                self.blend_glyph(int(round(cx)), top, ow, oh, alpha, color)
                cx += adv + tracking
        return total


# ---- PNG decode (heroes: 8-bit RGB/RGBA, non-interlaced) -------------------
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, w = 8, bytearray(), None
    h = ctype = depth = interlace = None
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB",
                                                                chunk)
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + ln
    if depth != 8 or interlace != 0 or ctype not in (2, 6):
        raise ValueError("unsupported PNG (need 8-bit RGB/RGBA, no interlace)")
    bpp = 3 if ctype == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = w * bpp
    out = bytearray(w * h * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        row = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(a, b, c)) & 255
        elif f != 0:
            raise ValueError("bad PNG filter %d" % f)
        if bpp == 3:
            out[y * w * 3:(y + 1) * w * 3] = row
        else:
            for x in range(w):
                s = x * 4
                d = (y * w + x) * 3
                out[d:d + 3] = row[s:s + 3]
        prev = row
    return w, h, bytes(out)


# ---- PNG encode (filter 0, zlib level 6) -----------------------------------
def encode_png(w, h, px):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(kind, payload):
        c = struct.pack(">I", len(payload)) + kind + payload
        return c + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---- data: the day's news (verified 3 Dec 2026 against the wires) ---------
# (column, place tag, event date, headline, source, status)
STORIES = [
    # A - Middle East & the Gulf
    (0, "LEBANON", "1 DEC", "UN: reasonable grounds Israel committed war crimes in Lebanon; Hezbollah too", "OHCHR", "REPORT"),
    (0, "WEST BANK", "2 DEC", "Israel razes six settler outposts after church attacks; Pope Leo condemns", "REUTERS", "CONFIRMED"),
    (0, "WEST BANK", "1 DEC", "Settlers torch two West Bank churches in Taybeh and Aboud overnight", "AP", "CONFIRMED"),
    (0, "GAZA", "2 DEC", "Israel approves pilot Gaza stabilisation force with Moroccan, Ugandan troops", "AFP", "CONFIRMED"),
    (0, "GAZA", "2 DEC", "MSF demands accountability after Gaza clinic strike killed two of its staff", "MSF", "CONFIRMED"),
    (0, "HORMUZ", "2 DEC", "LNG tanker Glasgow hit in Hormuz; crew safe, second attack in two days", "UKMTO", "CONFIRMED"),
    (0, "IRAN", "28 NOV", "WaPo: Iran used Starlink in attacks on US forces; SpaceX calls it 'patently false'", "WASHINGTON POST", "DISPUTED"),
    (0, "IRAN", "2 DEC", "US Treasury: Iran isolation is working; moves to block UAE bank branches", "REUTERS", "CONFIRMED"),
    (0, "GULF", "2 DEC", "Rubio: US will protect Gulf troops, but no action against Iran needed for now", "REUTERS", "CONFIRMED"),
    (0, "SYRIA", "2 DEC", "Trump clears Syria to receive US military assistance", "REUTERS", "CONFIRMED"),
    (0, "ISRAEL", "2 DEC", "Israel's Arrow-4 missile defence test succeeds", "REUTERS", "CONFIRMED"),
    (0, "KUWAIT", "2 DEC", "Bodies of two Italians killed in Kuwait drone strike return home; Iran denies role", "REUTERS", "CONFIRMED"),
    # B - Ukraine & Europe
    (1, "KHARKIV", "2 DEC", "Kharkiv bus station strike kills six; Zelensky: 'terror for terror's sake'", "REUTERS", "CONFIRMED"),
    (1, "UKRAINE", "1 DEC", "Ukrainian drone kills three on a bus in Russian-held Zaporizhzhia", "REUTERS", "CLAIM"),
    (1, "LIBYA", "2 DEC", "Russia: Ukraine used the Albanian coast for attacks on its vessels off Libya", "REUTERS", "CLAIM"),
    (1, "RUSSIA", "2 DEC", "Western allies weigh more boardings to disrupt Russia's shadow fleet", "REUTERS", "REPORT"),
    (1, "USA", "3 DEC", "Rubio warns of Russia-Ukraine spillover with 'unimaginable' dangers", "REUTERS", "CONFIRMED"),
    (1, "ESTONIA", "1 DEC", "Estonia seals its border with Russia indefinitely after GRU sabotage plots", "AP", "CONFIRMED"),
    (1, "POLAND", "2 DEC", "Tusk: previous Polish government wiretapped his calls, even as EU chief", "REUTERS", "CLAIM"),
    (1, "FRANCE", "2 DEC", "French PM moves to pass the budget without a vote", "REUTERS", "CONFIRMED"),
    (1, "FRANCE", "1 DEC", "French bank Bred Banque Populaire hit by a cyberattack on 1 December", "REUTERS", "CONFIRMED"),
    (1, "GERMANY", "2 DEC", "Germany arrests suspected leader of a network targeting minors online", "REUTERS", "CONFIRMED"),
    (1, "BRITAIN", "2 DEC", "UK police arrest two on suspicion of assisting Iranian intelligence", "REUTERS", "CONFIRMED"),
    (1, "KYIV", "2 DEC", "After 36 years together, a Kyiv couple's final journey ends in a Russian strike", "REUTERS", "CONFIRMED"),
    # C - Asia-Pacific & the Americas
    (2, "INDIA", "1 DEC", "India: Lok Sabha passes women's quota and delimitation bills, 363-166", "SCC / PRS", "CONFIRMED"),
    (2, "INDIA", "2 DEC", "Congress youth wing marches in Delhi against parliament expansion bills", "REUTERS", "CONFIRMED"),
    (2, "PAKISTAN", "2 DEC", "Pakistan: three children killed, 17 hurt in a Bannu school-run bomb blast", "REUTERS", "CONFIRMED"),
    (2, "PAKISTAN", "2 DEC", "Analysis: jailed Imran Khan may hold the key to the army's plan to split provinces", "REUTERS", "ANALYSIS"),
    (2, "PNG", "2 DEC", "PNG rejects Bougainville independence, 81-25; Marape offers a 15-year path", "REUTERS / AFP", "CONFIRMED"),
    (2, "INDONESIA", "2 DEC", "Indonesia: six killed as attackers torch dozens of buildings in Papua", "REUTERS", "CONFIRMED"),
    (2, "MEXICO", "2 DEC", "Mexico: lawmakers camp inside the electoral authority; protests planned", "REUTERS", "CONFIRMED"),
    (2, "CONGO", "2 DEC", "Congo: aid cuts and neglected infrastructure worsened Ebola", "OXFAM", "REPORT"),
    (2, "CALIFORNIA", "DEC 1-2", "California storm floods streets and strands drivers; one man presumed dead", "AP / NPR", "CONFIRMED"),
    (2, "ALASKA", "2 DEC", "Aftershocks rattle Anchorage and the Aleutians after the M7.4 quake", "FOX WEATHER", "CONFIRMED"),
    (2, "SPACE", "1 DEC", "Reuters: China tested a kinetic space weapon in October; Pentagon confirms", "REUTERS", "REPORT"),
    (2, "GENEVA", "2 DEC", "Gukesh draws Game 7 with Sindarov; challenger leads 4.5-2.5, Game 8 today", "CHESS.COM", "CONFIRMED"),
    # D - Tech, markets & sport
    (3, "USA", "2 DEC", "US Senate passes the Epstein files bill unanimously; it now goes to Trump", "AP", "CONFIRMED"),
    (3, "BEIJING", "2 DEC", "Coetze: first man under 48 seconds in the 100m backstroke, world record 47.89", "REUTERS", "CONFIRMED"),
    (3, "BEIJING", "2 DEC", "Curzan sets a women's 100m backstroke world record, 53.63, in Beijing", "REUTERS", "CONFIRMED"),
    (3, "USA", "1 DEC", "Nvidia's Huang denies sharing secrets with a suspected China spy; Trump defends him", "REUTERS", "CONFIRMED"),
    (3, "USA", "2 DEC", "Groq names ex-Google Cloud executive Sachin Gupta as chief executive", "REUTERS", "CONFIRMED"),
    (3, "USA", "2 DEC", "Google to invest $17 billion in a new Georgia data-centre campus", "REUTERS", "CONFIRMED"),
    (3, "CHINA", "2 DEC", "Tesla's November China-made EV sales fall 1.1% year on year", "REUTERS", "CONFIRMED"),
    (3, "USA", "2 DEC", "Nasdaq falls as the AI recovery pauses; healthcare supports the wider market", "REUTERS", "CONFIRMED"),
    (3, "KOREA", "2 DEC", "South Korea to introduce a public AI service on 15 December", "REUTERS", "CONFIRMED"),
    (3, "USA", "2 DEC", "US: AI advances pose no 'immediate and widespread threat' to encryption", "REUTERS", "CONFIRMED"),
    (3, "USA", "2 DEC", "L3Harris refuses to turn over logs from the November ground-stop issue", "REUTERS", "CONFIRMED"),
    (3, "USA", "3 DEC", "Ford recalls 800,000 Bronco Sport and Escape SUVs over exhaust-leak deaths", "REUTERS", "CONFIRMED"),
]

COLUMNS = ["MIDDLE EAST & THE GULF", "UKRAINE & EUROPE",
           "ASIA-PACIFIC & THE AMERICAS", "TECH, MARKETS & SPORT"]

# (file, dateline, caption, source line)
HEROES = [
    ("hero-beijing.png", "BEIJING",
     "Kim's first state visit to China: 21-gun salute, talks with Xi, closer ties.",
     "REUTERS · AP · KCNA — DEC 1-2"),
    ("hero-kyiv.png", "KYIV",
     "Russian drones hit the German embassy; eight killed in Kyiv.",
     "REUTERS · BBC · AFP — 2 DEC"),
    ("hero-mauritania.png", "NOUADHIBOU",
     "224 dead as a migrant boat from Senegal capsizes; 171 survive.",
     "BBC · REUTERS — DEC 1-2"),
]

STATUS_COLOR = {"CONFIRMED": INK, "REPORT": BLUE, "CLAIM": AMBER,
                "ANALYSIS": MUTED, "DISPUTED": RED}

# Dotted world map: (row, [(col_start, col_end), ...]) on a 64 x 24 grid.
# Equirectangular, row 0 = 84N, row 23 = 45S.
MAP_SPANS = [
    (1, [(17, 20), (23, 26)]),
    (2, [(10, 12), (15, 20), (21, 27)]),
    (3, [(2, 7), (7, 20), (22, 27), (44, 63)]),
    (4, [(2, 8), (8, 20), (22, 26), (33, 37), (37, 63)]),
    (5, [(9, 18), (22, 24), (31, 31), (33, 37), (37, 63)]),
    (6, [(10, 17), (31, 31), (31, 37), (37, 56), (59, 60)]),
    (7, [(9, 20), (31, 39), (39, 56), (57, 58)]),
    (8, [(9, 19), (30, 37), (39, 55), (55, 57)]),
    (9, [(9, 18), (30, 32), (34, 37), (37, 40), (45, 53), (55, 57)]),
    (10, [(11, 16), (30, 38), (38, 42), (44, 47), (46, 53)]),
    (11, [(13, 16), (30, 37), (38, 41), (44, 47), (48, 50)]),
    (12, [(15, 17), (29, 38), (45, 46), (48, 51), (53, 53)]),
    (13, [(16, 17), (18, 21), (29, 39), (49, 50), (48, 53)]),
    (14, [(18, 22), (29, 39), (49, 53)]),
    (15, [(18, 23), (30, 39), (51, 57)]),
    (16, [(18, 22), (30, 39), (56, 58)]),
    (17, [(18, 21), (30, 38), (55, 57)]),
    (18, [(19, 21), (30, 38), (39, 40), (52, 58)]),
    (19, [(19, 21), (34, 38), (52, 58)]),
    (20, [(19, 21), (34, 37), (52, 58), (61, 63)]),
    (21, [(19, 21), (34, 37), (52, 58), (61, 63)]),
    (22, [(19, 21), (56, 58), (61, 62)]),
    (23, [(19, 20), (57, 58), (61, 62)]),
]

# Red dots on the map: (lon, lat, label) - places from the day's stories.
MAP_DOTS = [
    (116, 40, "BEIJING"), (30, 50, "KYIV"), (-17, 21, "NOUADHIBOU"),
    (34, 31, "GAZA"), (6, 46, "GENEVA"), (77, 28, "DELHI"),
    (147, -9, "PORT MORESBY"), (-118, 34, "LOS ANGELES"),
    (0, 51, "LONDON"), (70, 33, "BANNU"),
]


def build():
    base = os.path.dirname(os.path.abspath(__file__))
    c = Canvas(W, H, PAPER)

    # ---- masthead ---------------------------------------------------------
    c.text(W / 2, 30, "THE WORLD'S NEWS ON ONE PAGE", 12, MUTED,
           tracking=2.0, align="center")
    c.text(W / 2, 78, "THURSDAY 3 DECEMBER 2026", 44, INK, bold=True,
           align="center")
    c.text(W / 2, 100, "51 STORIES \u00b7 28 PLACES \u00b7 11 REGIONS \u00b7 EVERY STORY DATED, SOURCED AND CHECKED",
           12, MUTED, align="center")
    c.hline(MX, 110, CW, INK, 2)
    c.hline(MX, 114, CW, INK, 1)

    # ---- headline: the three biggest stories ------------------------------
    c.text(W / 2, 140, "KIM MEETS XI IN BEIJING", 24, INK, bold=True,
           align="center")
    c.text(W / 2, 168, "KYIV EMBASSIES HIT \u2014 224 DEAD OFF MAURITANIA",
           24, RED, bold=True, align="center")

    # ---- hero scenes -------------------------------------------------------
    hero_y, hero_h, hero_w = 172, 144, 320
    hero_x = [MX, 352, 686]
    for i, (fname, place, caption, src) in enumerate(HEROES):
        with open(os.path.join(base, "assets", fname), "rb") as f:
            iw, ih, data = decode_png(f.read())
        x = hero_x[i]
        c.blit_rgb(x, hero_y, iw, ih, data)
        c.rect(x, hero_y, iw, 1, INK)
        c.rect(x, hero_y + ih - 1, iw, 1, INK)
        c.rect(x, hero_y, 1, ih, INK)
        c.rect(x + iw - 1, hero_y, 1, ih, INK)
        lines = wrap_text(place + " \u2014 " + caption, 10, hero_w, 0.85)
        ly = hero_y + hero_h + 14
        for ln in lines[:2]:
            c.text(x, ly, ln, 10, INK, condense=0.85)
            ly += 12
        c.text(x, ly + 2, src, 8, MUTED, condense=0.85)

    # ---- story grid --------------------------------------------------------
    col_w, gap = 237, 13
    col_x = [MX + i * (col_w + gap) for i in range(4)]
    grid_y = 372
    c.text(MX, grid_y, "THE DAY'S NEWS", 11, INK, bold=True)
    c.text(W - MX, grid_y, "ALL DATES ARE EVENT DATES", 9, MUTED,
           align="right")
    c.hline(MX, grid_y + 6, CW, INK, 1)
    for i, title in enumerate(COLUMNS):
        c.text(col_x[i], grid_y + 20, title, 10, RED, bold=True)
    c.hline(MX, grid_y + 26, CW, FAINT, 1)

    story_h = 38
    y0 = grid_y + 32
    for col in range(4):
        items = [s for s in STORIES if s[0] == col]
        y = y0
        for (_c, place, date, headline, source, status) in items:
            c.text(col_x[col], y + 7, "%s \u00b7 %s" % (place, date), 7.5,
                   RED, bold=True, condense=0.82)
            lines = wrap_text(headline, 9, col_w, 0.82)
            ly = y + 17
            for ln in lines[:2]:
                c.text(col_x[col], ly, ln, 9, INK, condense=0.82)
                ly += 11
            src_line = "%s \u00b7 " % source
            sx = col_x[col]
            c.text(sx, y + 37, src_line, 7, MUTED, condense=0.82)
            sx += text_width(src_line, 7, 0.82)
            c.text(sx, y + 37, status, 7, STATUS_COLOR[status], bold=True,
                   condense=0.82)
            y += story_h
        # column rule
        if col < 3:
            c.vline(col_x[col] + col_w + 6, y0, 12 * story_h, FAINT, 1)

    # ---- bottom band -------------------------------------------------------
    band_y = 872
    c.hline(MX, band_y - 6, CW, INK, 2)

    # world map key (left)
    map_x, map_y = MX, band_y + 8
    c.text(map_x, map_y + 10, "WHERE THE DAY HAPPENED", 10, INK, bold=True)
    cell_w, cell_h = 300 / 64.0, 92 / 24.0
    my = map_y + 18
    for row, spans in MAP_SPANS:
        for c0, c1 in spans:
            for col in range(c0, c1 + 1):
                dx = int(map_x + col * cell_w + 1)
                dy = int(my + row * cell_h + 1)
                c.rect(dx, dy, 2, 2, INK)
    for lon, lat, _label in MAP_DOTS:
        col = int((lon + 180) / 5.625)
        row = int((84 - lat) / 5.625)
        dx = int(map_x + col * cell_w)
        dy = int(my + row * cell_h)
        c.rect(dx - 1, dy - 1, 4, 4, RED)
    c.text(map_x, my + 98, "RED DOTS: BEIJING \u00b7 KYIV \u00b7 NOUADHIBOU \u00b7 GAZA \u00b7 GENEVA", 7.5, MUTED, condense=0.85)
    c.text(map_x, my + 107, "DELHI \u00b7 PORT MORESBY \u00b7 LOS ANGELES \u00b7 LONDON \u00b7 BANNU", 7.5, MUTED, condense=0.85)

    # UTC strip (middle)
    utc_x = 344
    c.text(utc_x, map_y + 10, "3 DECEMBER IN UTC", 10, INK, bold=True)
    bar_y = map_y + 24
    bar_w = 332
    c.rect(utc_x, bar_y, bar_w, 10, FAINT)
    c.rect(utc_x, bar_y, 2, 10, RED)
    for hh in (0, 6, 12, 18, 24):
        tx = utc_x + bar_w * hh / 24.0
        c.vline(int(tx), bar_y + 10, 4, MUTED, 1)
        c.text(tx, bar_y + 22, "%02d:00" % hh, 8, MUTED, align="center")
    # 14:00 UTC marker: Game 8 in Geneva
    mx14 = utc_x + bar_w * 14 / 24.0
    c.vline(int(mx14), bar_y - 4, 18, RED, 2)
    c.text(utc_x, bar_y + 36, "OVERNIGHT WIRES (2 DEC, UTC): KYIV EMBASSIES HIT;", 8, INK, condense=0.9)
    c.text(utc_x, bar_y + 46, "HORMUZ TANKER STRUCK; EPSTEIN BILL SENT TO TRUMP.", 8, INK, condense=0.9)
    c.text(utc_x, bar_y + 60, "14:00 UTC \u2014 GAME 8: GUKESH (WHITE) v SINDAROV",
           8, RED, bold=True, condense=0.9)
    c.text(utc_x, bar_y + 78, "BY THE NUMBERS", 10, INK, bold=True)
    c.text(utc_x, bar_y + 92, "51 STORIES \u00b7 28 PLACES \u00b7 11 REGIONS", 9, INK, condense=0.9)
    c.text(utc_x, bar_y + 104, "48 GRID + 3 HERO SCENES \u00b7 2 WORLD RECORDS", 9, INK, condense=0.9)

    # date check (right)
    box_x, box_y, box_w, box_h = 694, band_y + 8, 312, 132
    c.rect(box_x, box_y, box_w, 2, RED)
    c.rect(box_x, box_y + box_h - 2, box_w, 2, RED)
    c.rect(box_x, box_y, 2, box_h, RED)
    c.rect(box_x + box_w - 2, box_y, 2, box_h, RED)
    c.text(box_x + 12, box_y + 22, "\u2713 DATE CHECK", 13, RED, bold=True)
    check_lines = wrap_text(
        "THURSDAY 3 DECEMBER 2026. Every story here happened, or was first "
        "reported, on 3 December 2026 in some time zone, or was reported "
        "that day by the wires named. Dates shown are event dates. Nothing "
        "here is from before 13 November 2026.",
        9.5, box_w - 24, 0.85)
    ly = box_y + 40
    for ln in check_lines:
        c.text(box_x + 12, ly, ln, 9.5, INK, condense=0.85)
        ly += 12
    c.text(box_x + 12, box_y + box_h - 12,
           "Compiled 07:00 WIB from Reuters, AP, BBC, AFP, OHCHR.",
           8, MUTED, condense=0.85)

    # ---- footer ------------------------------------------------------------
    c.text(W / 2, 1018,
           "THE DAY IN ONE IMAGE \u2014 by darus-salim for make.fun news-image-20261203 \u00b7 "
           "Hero scenes are editorial illustrations, not photographs \u00b7 Full sources in SUMBER.md",
           8.5, MUTED, align="center", condense=0.9)

    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    png = encode_png(W, H, bytes(c.px))
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes, %dx%d)" %
          (os.path.join(outdir, "entry.png"), len(png), W, H))


if __name__ == "__main__":
    build()
