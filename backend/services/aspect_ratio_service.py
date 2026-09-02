DIMENSIONS = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1":  (1080, 1080),
    "4:5":  (1080, 1350),
}

DEFAULT = (1920, 1080)


class AspectRatioService:

    @staticmethod
    def dimensions(aspect_ratio: str) -> tuple:
        return DIMENSIONS.get(aspect_ratio, DEFAULT)
