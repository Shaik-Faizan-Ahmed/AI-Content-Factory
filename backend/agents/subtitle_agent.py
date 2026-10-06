from models.project_state import (
    ProjectState
)

from services.storage_service import (
    StorageService
)

from services.subtitle_service import (
    SubtitleService
)

from services.project_status_service import (
    ProjectStatusService
)

class SubtitleAgent:

    def run(
        self,
        state: ProjectState
    ) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="generating_subtitles",
            current_step="subtitle_generation",
            progress=75
        )

        if not state.subtitles:
            print("Subtitles disabled — skipping subtitle generation.")
            state.subtitle_path = ""
            return state

        subtitle_dir = (
            StorageService
            .get_subtitle_path(
                state.project_id
            )
        )

        # Shorts/Reels-style tracks (caption_style == "centered") burn in
        # bold, centered captions instead of plain bottom-of-frame ones.
        # Reuses the exact same per-scene timing below -- just emitted as
        # an .ass file instead of .srt, since ffmpeg's `subtitles` filter
        # auto-applies ASS style tags (position, size, weight) when given
        # one. ProjectState never sets caption_style, so getattr's default
        # keeps the existing Video pipeline byte-for-byte unchanged.
        if getattr(state, "caption_style", "default") == "centered":
            ass_path = subtitle_dir / "captions.ass"
            ass_content = SubtitleService.build_ass_content(state.scene_plan)
            with open(ass_path, "w", encoding="utf-8") as f:
                f.write(ass_content)
            state.subtitle_path = str(ass_path)
            print(f"Centered ASS captions saved: {ass_path}")
            return state

        subtitle_path = (
            subtitle_dir
            /
            "subtitles.srt"
        )

        current_time = 0

        srt_lines = []

        for index, scene in enumerate(
            state.scene_plan,
            start=1
        ):

            duration = (
                scene["duration"]
            )

            narration = (
                scene["narration"]
            )

            start_time = (
                SubtitleService
                .seconds_to_srt_time(
                    current_time
                )
            )

            end_time = (
                SubtitleService
                .seconds_to_srt_time(
                    current_time
                    + duration
                )
            )

            srt_lines.append(
                str(index)
            )

            srt_lines.append(
                f"{start_time} --> "
                f"{end_time}"
            )

            srt_lines.append(
                narration
            )

            srt_lines.append(
                ""
            )

            current_time += (
                duration
            )

        with open(
            subtitle_path,
            "w",
            encoding="utf-8"
        ) as f:

            f.write(
                "\n".join(
                    srt_lines
                )
            )

        state.subtitle_path = (
            str(subtitle_path)
        )

        print(
            f"Subtitle saved: "
            f"{subtitle_path}"
        )

        return state