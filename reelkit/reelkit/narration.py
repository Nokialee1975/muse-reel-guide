"""reelkit.narration -- ナレーション先行でシーン尺を決める

あるの提案（2026-12-19）: 先にナレーションを生成して文ごとの発話
タイミングを測り、その長さに合わせてシーン尺・テロップ・転換を決める。
声と文字がずれず、動画を後からスロー／早回ししなくて済む。

流れ:
  1. 台本を文に分ける（。！？で分割、区切りは文末に残す）
  2. 文ごとに Muse TTS（/opt/hatch/bin/tts speak --language ja）で生成
  3. ffprobe で各文の発話秒数を測る
  4. シーン尺 = 発話秒数 + 前後パッド（既定 前0.2 / 後0.35）
  5. production レシピの segments に duration とテロップを割り当て、
     ナレーション音声を連結して開始オフセット付きで重ねる

使い方（計画だけ）:
    python3 -m reelkit.narration plan --text '文1。文2。' --out plan.json
使い方（レシピへ反映）:
    python3 -m reelkit.narration apply recipe.json --text '文1。文2。' \
        --out recipe_narrated.json --audio narration.mp3
レシピ側は segments の数だけ文がある前提。文が足りない／多い場合は
エラーにして、勝手に切り捨てない。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

TTS_BIN = "/opt/hatch/bin/tts"
PAD_BEFORE = 0.2
PAD_AFTER = 0.35
MIN_SCENE = 1.2


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？!?])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def probe_duration(path: str | Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def synthesize(sentences: list[str], workdir: Path,
               language: str = "ja", speed: int = 100,
               voice: str | None = None) -> list[Path]:
    files = []
    for i, sentence in enumerate(sentences):
        out = workdir / f"narr_{i:02d}.mp3"
        cmd = [TTS_BIN, "speak", "--language", language,
               "--speed", str(speed), "--output", str(out), "--text-stdin"]
        if voice:
            cmd += ["--voice", voice]
        subprocess.run(cmd, input=sentence, text=True, check=True,
                       capture_output=True)
        files.append(out)
    return files


def plan_from_durations(sentences: list[str], durations: list[float],
                        pad_before: float = PAD_BEFORE,
                        pad_after: float = PAD_AFTER,
                        transition_overlaps: list[float] | None = None,
                        ) -> dict[str, Any]:
    """シーン尺を決める。

    transition_overlaps は各シーンで始まる転換（xfade等）の重なり秒数。
    xfadeは重なった分だけ映像タイムラインを縮めるがナレーションは
    縮まらないため、重なり分をシーン尺に足さないと文末が次の文に
    重なって切れて聞こえる（2026-12-22 フックリールv5の反省）。
    """
    if len(sentences) != len(durations):
        raise ValueError("文の数と発話秒数の数が合いません")
    overlaps = transition_overlaps or [0.0] * len(sentences)
    if len(overlaps) != len(sentences):
        raise ValueError("転換の重なり秒数の数が文の数と合いません")
    scenes, cursor = [], 0.0
    for sentence, dur, overlap in zip(sentences, durations, overlaps):
        scene_dur = max(MIN_SCENE, pad_before + dur + pad_after + overlap)
        scenes.append({
            "text": sentence,
            "speech_start": round(cursor + pad_before, 3),
            "speech_duration": round(dur, 3),
            "scene_start": round(cursor, 3),
            "scene_duration": round(scene_dur, 3),
            "transition_overlap": round(overlap, 3),
        })
        cursor += scene_dur
    plan = {"total_duration": round(cursor, 3),
            "pad_before": pad_before, "pad_after": pad_after,
            "scenes": scenes}
    check_no_speech_overlap(plan)
    return plan


def check_no_speech_overlap(plan: dict) -> None:
    """全ての文の発話区間が重なっていないことを確認する。

    完成後に実測した開始・終了でも同じ確認をすること。
    """
    scenes = plan["scenes"]
    for prev, nxt in zip(scenes, scenes[1:]):
        prev_end = prev["speech_start"] + prev["speech_duration"]
        if prev_end > nxt["speech_start"]:
            raise ValueError(
                f"ナレーションが重なっています: 「{prev['text']}」の文末"
                f"{prev_end:.2f}秒 > 次の文の開始{nxt['speech_start']:.2f}秒。"
                "転換の重なり分をシーン尺に足してください")


def make_plan(text: str, workdir: Path, **kw: Any) -> tuple[dict, list[Path]]:
    sentences = split_sentences(text)
    if not sentences:
        raise ValueError("台本が空です")
    files = synthesize(sentences, workdir,
                       language=kw.get("language", "ja"),
                       speed=kw.get("speed", 100), voice=kw.get("voice"))
    durations = [probe_duration(f) for f in files]
    return plan_from_durations(sentences, durations), files


def concat_audio(files: list[Path], plan: dict, out: Path) -> None:
    """各文の音声を scene_start+pad_before の位置に置いて1本に混ぜる。"""
    inputs, filters = [], []
    for i, (f, scene) in enumerate(zip(files, plan["scenes"])):
        inputs += ["-i", str(f)]
        delay_ms = int(scene["speech_start"] * 1000)
        filters.append(f"[{i}:a]adelay={delay_ms}|{delay_ms}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(files)))
    filters.append(f"{mix}amix=inputs={len(files)}:normalize=0,"
                   f"apad,atrim=0:{plan['total_duration']}[out]")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs,
         "-filter_complex", ";".join(filters), "-map", "[out]", str(out)],
        check=True, capture_output=True, text=True)


def apply_to_recipe(recipe: dict, plan: dict,
                    audio_path: str | None = None) -> dict:
    segments = recipe.get("segments") or []
    scenes = plan["scenes"]
    if len(segments) != len(scenes):
        raise ValueError(
            f"segments {len(segments)} 件と文 {len(scenes)} 件が合いません。"
            "1シーン1文でそろえてください")
    for segment, scene in zip(segments, scenes):
        segment["duration"] = scene["scene_duration"]
        overlays = segment.setdefault("overlays", [])
        telop = next((o for o in overlays if o.get("type") == "box_caption"),
                     None)
        if telop is None:
            telop = {"type": "box_caption"}
            overlays.append(telop)
        telop["text"] = scene["text"]
        telop["start"] = plan["pad_before"]
        telop["duration"] = round(
            scene["scene_duration"] - plan["pad_before"] - 0.1, 3)
    recipe["narration"] = {
        "total_duration": plan["total_duration"],
        "audio": audio_path,
        "scenes": scenes,
    }
    return recipe


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "apply"):
        p = sub.add_parser(name)
        if name == "apply":
            p.add_argument("recipe")
            p.add_argument("--audio", default="narration.mp3")
        p.add_argument("--text", required=True)
        p.add_argument("--out", required=True)
        p.add_argument("--language", default="ja")
        p.add_argument("--speed", type=int, default=100)
        p.add_argument("--voice")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        plan, files = make_plan(args.text, Path(tmp), language=args.language,
                                speed=args.speed, voice=args.voice)
        if args.cmd == "plan":
            Path(args.out).write_text(
                json.dumps(plan, ensure_ascii=False, indent=2))
        else:
            concat_audio(files, plan, Path(args.audio))
            recipe = json.loads(Path(args.recipe).read_text())
            apply_to_recipe(recipe, plan, audio_path=args.audio)
            Path(args.out).write_text(
                json.dumps(recipe, ensure_ascii=False, indent=2))
    print(json.dumps(plan, ensure_ascii=False))


if __name__ == "__main__":
    main()
