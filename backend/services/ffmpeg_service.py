import subprocess
from pathlib import Path


class FFmpegService:

    @staticmethod
    def burn_subtitles(
        input_video,
        subtitle_file,
        output_video
    ):

        subtitle_path = (
            Path(subtitle_file)
            .resolve()
            .as_posix()
        )

        subtitle_path = (
            subtitle_path
            .replace(":", "\\:")
        )

        command = [

            "ffmpeg",

            "-y",

            "-i",
            str(input_video),

            "-vf",
            f"subtitles='{subtitle_path}'",

            str(output_video)
        ]

        print("\nFFMPEG COMMAND:")
        print(command)
        print()

        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            details = (result.stderr or result.stdout or "No FFmpeg diagnostic output.").strip()
            raise RuntimeError(f"FFmpeg subtitle burn failed (exit {result.returncode}): {details[-4000:]}")

    @staticmethod
    def convert_to_mp3(input_wav, output_mp3, bitrate="192k"):
        """
        Piper TTS outputs .wav; podcast platforms (and most podcast apps)
        expect .mp3. Plain format conversion, no re-encoding tricks needed.
        """
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_wav),
            "-codec:a",
            "libmp3lame",
            "-b:a",
            bitrate,
            str(output_mp3),
        ]

        print("\nFFMPEG COMMAND:")
        print(command)
        print()

        subprocess.run(
            command,
            check=True
        )
