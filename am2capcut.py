#!/usr/bin/env python3
"""
am2capcut.py — Konversi Alight Motion XML -> CapCut draft
"""

import xml.etree.ElementTree as ET
import json
import os
import sys
from pathlib import Path

# ---------- Mapping efek AM -> CapCut ----------
EFFECT_MAP = {
    "com.alightcreative.effects.offset":          "KFTypePosition",
    "com.alightcreative.effects.wipe2":           "TRANSITION_WIPE",
    "com.alightcreative.effects.tile":            "EFFECT_MIRROR",
    "com.alightcreative.effects.swing2":          "EFFECT_SHAKE",
    "com.alightcreative.effects.oscillate":       "EFFECT_JITTER",
    "com.alightcreative.effects.oscillate3":      "EFFECT_JITTER",
    "com.alightcreative.effects.randomdisplace":  "EFFECT_GLITCH",
    "com.alightcreative.effects.wavewarp2":       "EFFECT_WAVE",
    "com.alightcreative.effects.motionblur3":     "EFFECT_MOTION_BLUR",
    "com.alightcreative.effects.motionblur4":     "EFFECT_MOTION_BLUR",
    "com.alightcreative.effects.exposure":        "EFFECT_FLASH",
    "com.alightcreative.effects.transform":       "KFTypeScale",
    "com.alightcreative.effects.lumakey3":        "EFFECT_CHROMA_KEY",
    "com.alightcreative.effects.shake":           "EFFECT_SHAKE",
}

CURVE_MAP = {
    "cubicBezier 0.0 0.0 0.17424448 1.0": "Bezier",
    "cubicBezier 0.0 1.0 1.0 1.0":        "Bezier",
    "cubicBezier 1.0 0.0 1.0 1.0":        "Bezier",
    "cubicBezier 0.0 0.0 0.0 1.0":        "Bezier",
    "cubicBezier 0.42 0.0 0.58 1.0":      "Bezier",
    "cubicBezier 0.0 0.0 0.11 1.0":       "Bezier",
    "cubicBezier 0.0 0.93 0.19 1.01":     "Bezier",
    "cubicBezier 0.0 0.77 0.14 0.97":     "Bezier",
    "cubicBezier 0.0 0.5878682 0.18269408 1.0": "Bezier",
    "cubicBezier 0.0 0.0 0.58 1.0":       "Bezier",
    "cubicBezier 0.89 0.0 1.0 1.0":       "Bezier",
}


def map_curve(curve_str):
    if not curve_str:
        return "Bezier"
    return CURVE_MAP.get(curve_str.strip(), "Bezier")


def safe_float(s, default=0.0):
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def parse_keyframe(kf, time_base=1000):
    t = safe_float(kf.get("t")) * time_base
    v = kf.get("v", "0")
    try:
        vals = [float(x) for x in v.split(",")]
    except Exception:
        vals = [safe_float(v)]
    out = {
        "time_offset": int(round(t)),
        "values": vals,
    }
    if kf.get("e"):
        out["curve"] = map_curve(kf.get("e"))
    return out


def get_kf_list(elem):
    return [parse_keyframe(kf) for kf in elem.findall("kf")]


class AMConverter:
    def __init__(self, xml_path):
        self.tree = ET.parse(xml_path)
        self.root = self.tree.getroot()
        self.scene = self.root
        self.width = int(self.scene.get("width", 1080))
        self.height = int(self.scene.get("height", 1920))
        self.fps = int(self.scene.get("fps", 60))
        self.duration = int(self.scene.get("totalTime", 0))
        self.medias = {}
        self.shapes = []
        self.audios = []
        self.bookmarks = []
        self._scan()

    def _scan(self):
        for m in self.scene.findall("media"):
            uri = m.get("uri", "")
            self.medias[uri] = {
                "uri": uri,
                "type": m.get("type", ""),
                "filename": m.get("filename", os.path.basename(uri)),
                "duration": int(m.get("duration", 0)),
                "width": int(m.get("width", 0) or 0),
                "height": int(m.get("height", 0) or 0),
            }
        for a in self.scene.findall("audio"):
            self.audios.append(a)
        for s in self.scene.findall("shape"):
            self.shapes.append(s)
        for b in self.scene.findall("bookmark"):
            self.bookmarks.append(int(b.get("t", 0)))

    def _build_video_segment(self, shape, idx, material_map):
        seg_id = f"seg-{shape.get('id', f'x{idx}')}"
        start = int(shape.get("startTime", 0)) * 1000
        end = int(shape.get("endTime", 0)) * 1000
        dur = max(1, end - start)

        material_id = material_map.get(shape.get("fillImage", ""), f"img-{idx}")
        extra_refs = []
        keyframes = []

        tr = shape.find("transform")
        if tr is not None:
            loc = tr.find("location")
            if loc is not None and loc.findall("kf"):
                vals = get_kf_list(loc)
                keyframes.append({
                    "property_type": "KFTypePositionX",
                    "keyframe_list": [
                        {"time_offset": k["time_offset"],
                         "values": [k["values"][0]]}
                        for k in vals
                    ]
                })
                keyframes.append({
                    "property_type": "KFTypePositionY",
                    "keyframe_list": [
                        {"time_offset": k["time_offset"],
                         "values": [k["values"][1] if len(k["values"]) > 1 else 0]}
                        for k in vals
                    ]
                })
            sc = tr.find("scale")
            if sc is not None and sc.findall("kf"):
                vals = get_kf_list(sc)
                keyframes.append({
                    "property_type": "KFTypeScaleX",
                    "keyframe_list": [
                        {"time_offset": k["time_offset"],
                         "values": [k["values"][0]]}
                        for k in vals
                    ]
                })
                keyframes.append({
                    "property_type": "KFTypeScaleY",
                    "keyframe_list": [
                        {"time_offset": k["time_offset"],
                         "values": [k["values"][1] if len(k["values"]) > 1 else k["values"][0]]}
                        for k in vals
                    ]
                })
            rot = tr.find("rotation")
            if rot is not None and rot.findall("kf"):
                vals = get_kf_list(rot)
                keyframes.append({
                    "property_type": "KFTypeRotation",
                    "keyframe_list": [
                        {"time_offset": k["time_offset"],
                         "values": [k["values"][0]]}
                        for k in vals
                    ]
                })
            op = tr.find("opacity")
            if op is not None and op.findall("kf"):
                vals = get_kf_list(op)
                keyframes.append({
                    "property_type": "KFTypeAlpha",
                    "keyframe_list": [
                        {"time_offset": k["time_offset"],
                         "values": [k["values"][0]]}
                        for k in vals
                    ]
                })

        for eff in shape.findall("effect"):
            eff_id = eff.get("id", "")
            mapped = EFFECT_MAP.get(eff_id)
            if mapped:
                extra_refs.append(f"fx-{mapped.lower().replace('_', '-')}")

        return {
            "id": seg_id,
            "material_id": material_id,
            "target_timerange": {"start": start, "duration": dur},
            "source_timerange": {"start": 0, "duration": dur},
            "clip": {
                "alpha": 1.0,
                "flip": {"horizontal": False, "vertical": False},
                "rotation": 0.0,
                "scale": {"x": 1.0, "y": 1.0},
                "transform": {"x": 0.0, "y": 0.0},
            },
            "common_keyframes": keyframes,
            "extra_material_refs": list(set(extra_refs)),
            "render_index": idx,
            "visible": True,
        }

    def convert(self, out_dir):
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "materials").mkdir(exist_ok=True)

        images, material_map = [], {}
        for i, shape in enumerate(self.shapes):
            uri = shape.get("fillImage", "")
            if uri and uri not in material_map:
                media = self.medias.get(uri, {})
                img_id = f"img-{len(images)}"
                material_map[uri] = img_id
                images.append({
                    "id": img_id,
                    "type": "image",
                    "path": f"materials/{media.get('filename', f'image_{len(images)}.png')}",
                    "name": media.get("filename", f"image_{len(images)}.png"),
                    "source_uri": uri,
                })

        audios, audio_segs = [], []
        for i, a in enumerate(self.audios):
            src = a.get("src", "")
            media = self.medias.get(src, {})
            aid = f"audio-{i}"
            audios.append({
                "id": aid,
                "type": "audio",
                "path": f"materials/{media.get('filename', f'audio_{i}.mp3')}",
                "name": media.get("filename", f"audio_{i}.mp3"),
                "duration": int(media.get("duration", 0)),
                "category_name": "local",
            })
            audio_segs.append({
                "id": f"seg-audio-{i}",
                "material_id": aid,
                "target_timerange": {
                    "start": int(a.get("startTime", 0)) * 1000,
                    "duration": int(a.get("endTime", self.duration)) * 1000,
                },
                "source_timerange": {
                    "start": int(a.get("inTime", 0)) * 1000,
                    "duration": (int(a.get("outTime", self.duration))
                                 - int(a.get("inTime", 0))) * 1000,
                },
                "volume": 1.0,
                "speed": 1.0,
                "visible": True,
            })

        all_effects = {}
        for mapped in set(EFFECT_MAP.values()):
            eid = f"fx-{mapped.lower().replace('_', '-')}"
            all_effects[eid] = {
                "id": eid,
                "type": "video_effect",
                "name": mapped.replace("EFFECT_", "").replace("TRANSITION_", "").title(),
                "category": "basic",
                "path": "内置",
            }

        video_segs = [
            self._build_video_segment(s, i, material_map)
            for i, s in enumerate(self.shapes)
        ]

        tracks = []
        if audio_segs:
            tracks.append({"type": "audio", "segments": audio_segs})
        tracks.append({"type": "video", "segments": video_segs})

        draft = {
            "id": "am-convert-" + os.path.basename(str(out)),
            "name": self.scene.get("title", "Converted Draft"),
            "canvas_config": {
                "width": self.width,
                "height": self.height,
                "ratio": f"{self.width}:{self.height}",
            },
            "fps": self.fps,
            "duration": self.duration,
            "version": 360000,
            "new_version": "110.0.0",
            "materials": {
                "videos": [],
                "audios": audios,
                "stickers": [],
                "texts": [],
                "effects": list(all_effects.values()),
                "transitions": [],
                "images": images,
            },
            "tracks": tracks,
            "beats": [b * 1000 for b in self.bookmarks],
            "config": {
                "adjust_max_index": 1,
                "attachment_info": [],
                "combination_max_index": 1,
                "export_range": None,
                "extract_audio_last_index": 1,
                "lyrics_recognition_id": "",
                "lyrics_sync": True,
                "lyrics_taskinfo": [],
                "maintrack_adsorb": True,
                "material_save_mode": 0,
                "multi_language_current": "none",
                "multi_language_list": [],
                "multi_language_main": "none",
                "multi_language_mode": "none",
                "original_sound_last_index": 1,
                "record_audio_last_index": 1,
                "sticker_max_index": 1,
                "subtitle_keywords_config": None,
                "subtitle_recognition_id": "",
                "subtitle_sync": True,
                "subtitle_taskinfo": [],
                "system_font_list": [],
                "video_mute": False,
                "zoom_info_params": None,
            },
        }
        (out / "draft_content.json").write_text(
            json.dumps(draft, indent=2, ensure_ascii=False)
        )

        meta = {
            "draft_id": draft["id"],
            "draft_name": draft["name"],
            "draft_fold_path": str(out),
            "draft_root_path": "/storage/emulated/0/Android/data/com.lemon.lvoverseas/files/draft",
            "tm_draft_create": 0,
            "tm_draft_modified": 0,
            "tm_draft_removed": 0,
            "draft_duration": self.duration,
            "draft_cover": "draft_cover.jpg",
            "draft_timeline_materials_size_": 0,
            "draft_is_invisible": False,
            "draft_is_ai_shorts": False,
            "draft_is_article_video_draft": False,
            "draft_new_version": "110.0.0",
            "draft_materials": [{"type": i, "value": []} for i in range(10)],
        }
        (out / "draft_meta_info.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False)
        )

        report = {
            "shapes": len(self.shapes),
            "audios": len(audios),
            "images": len(images),
            "beats": len(self.bookmarks),
            "duration_ms": self.duration,
            "mapped_effects": sorted(set(EFFECT_MAP.values())),
            "missing_materials": [
                {"uri": m["uri"], "type": m["type"]}
                for m in self.medias.values()
                if m["uri"].startswith("content://")
            ],
        }
        (out / "conversion_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False)
        )

        return out, draft, report


def main():
    if len(sys.argv) < 3:
        print("Usage: python am2capcut.py input.xml output_folder/")
        sys.exit(1)

    xml_path, out_dir = sys.argv[1], sys.argv[2]
    if not Path(xml_path).exists():
        print(f"XML not found: {xml_path}")
        sys.exit(1)

    print(f"Parsing {xml_path}...")
    conv = AMConverter(xml_path)
    out, draft, report = conv.convert(out_dir)

    print(f"\nDone. Output: {out}")
    print(f"   Shapes      : {report['shapes']}")
    print(f"   Audios      : {report['audios']}")
    print(f"   Images      : {report['images']}")
    print(f"   Beats       : {report['beats']}")
    print(f"   Duration    : {report['duration_ms']/1000:.1f}s")

    if report["missing_materials"]:
        print(f"\n{len(report['missing_materials'])} material(s) need manual replacement:")
        for m in report["missing_materials"][:10]:
            print(f"   - {m['uri']}  ({m['type']})")


if __name__ == "__main__":
    main()
