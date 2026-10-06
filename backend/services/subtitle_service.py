class SubtitleService:

    @staticmethod
    def seconds_to_srt_time(
        seconds: float
    ) -> str:

        hours = int(
            seconds // 3600
        )

        minutes = int(
            (seconds % 3600) // 60
        )

        secs = int(
            seconds % 60
        )

        millis = int(
            (seconds - int(seconds))
            * 1000
        )

        return (
            f"{hours:02}:{minutes:02}:"
            f"{secs:02},{millis:03}"
        )

    @staticmethod
    def seconds_to_ass_time(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centis = int((seconds - int(seconds)) * 100)
        return f"{hours}:{minutes:02}:{secs:02}.{centis:02}"

    @staticmethod
    def build_ass_content(scene_plan: list) -> str:
        """
        Centered, bold Reels/Shorts-style captions. Reuses the exact same
        per-scene start/end timing the plain .srt output uses (one caption
        block per scene -- no word-level timing data exists in the pipeline
        yet), just rendered with ASS style tags so ffmpeg's `subtitles`
        filter burns it in centered mid-screen and bold instead of small
        text at the bottom. Alignment=5 is ASS's numpad-style middle-center
        anchor (1-3 bottom, 4-6 middle, 7-9 top row; 4/5/6 = left/center/right).
        """
        header = (
            "[Script Info]\n"
            "ScriptType: v4.00+\n"
            "PlayResX: 1080\n"
            "PlayResY: 1920\n"
            "\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: Caption,Arial Black,90,&H00FFFFFF,&H000000FF,&H00000000,"
            "&H64000000,1,0,0,0,100,100,0,0,1,4,2,5,80,80,0,1\n"
            "\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )

        lines = [header]
        current_time = 0

        for scene in scene_plan:
            duration = scene["duration"]
            narration = scene["narration"].replace("\n", "\\N")
            start = SubtitleService.seconds_to_ass_time(current_time)
            end = SubtitleService.seconds_to_ass_time(current_time + duration)
            lines.append(f"Dialogue: 0,{start},{end},Caption,,0,0,0,,{narration}")
            current_time += duration

        return "\n".join(lines)