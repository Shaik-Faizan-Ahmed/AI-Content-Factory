from pathlib import Path


class StorageService:

    # Anchor assets to the backend directory so worker/API launch folders do
    # not change where files are written or how their paths are interpreted.
    BASE_PATH = Path(__file__).resolve().parent.parent / "storage" / "projects"

    @classmethod
    def get_project_path(
        cls,
        project_id: str
    ):

        project_path = (
            cls.BASE_PATH
            /
            project_id
        )

        project_path.mkdir(
            parents=True,
            exist_ok=True
        )

        return project_path

    @classmethod
    def get_images_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "images"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path

    @classmethod
    def get_audio_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "audio"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path

    @classmethod
    def get_subtitle_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "subtitles"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path

    @classmethod
    def get_video_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "video"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path
    
    @classmethod
    def get_thumbnail_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "thumbnails"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path
    
    @classmethod
    def get_podcast_path(
        cls,
        project_id: str
    ):
        path = (
            cls.get_project_path(project_id)
            / "podcast"
        )
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def get_blog_images_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "blog_images"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path

    @classmethod
    def get_seo_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "seo"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path
    
    @classmethod
    def get_publish_path(
        cls,
        project_id: str
    ):

        path = (
            cls.get_project_path(
                project_id
            )
            /
            "publish"
        )

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        return path
