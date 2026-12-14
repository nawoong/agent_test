"""임베드 블록 테스트용 가짜 찾기 도구 — 바깥 사이트로 요청을 보내지 않고 고정된 임베드를 돌려준다."""
from wagtail.embeds.finders.base import EmbedFinder

VIDEO_URL = "https://video.example.test/watch/bakery-1"
FRAME_SRC = "https://video.example.test/embed/bakery-1"


class FakeFinder(EmbedFinder):
    def accept(self, url):
        return url == VIDEO_URL

    def find_embed(self, url, max_width=None):
        return {
            "title": "Bakery video",
            "author_name": "The Bakery",
            "provider_name": "Example video",
            "type": "video",
            "thumbnail_url": "",
            "width": 480,
            "height": 270,
            "html": f'<iframe src="{FRAME_SRC}" width="480" height="270"></iframe>',
        }
