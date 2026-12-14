"""테스트 DB · 시각 · 요청 도우미.

- 테스트 DB에는 원본 서버와 같은 예제 데이터를 넣는다: `load_initial_data`(그림 파일 복사 · 픽스처 · 색인)를 그대로 부른다.
- 그림 파일은 임시 폴더로 복사하므로 실제 `bakerydemo/media`와 `bakerydemodb`는 건드리지 않는다.
- 시각에 따라 바뀌는 값(매장의 영업 중 여부)은 `clock()`으로 고정한다.
"""
import contextlib
import io
import json
import shutil
import tempfile
from datetime import datetime as real_datetime
from datetime import timezone
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from wagtail.images.models import Image

try:  # Wagtail 3 이상
    from wagtail.models import Collection, Page, Site  # noqa: F401
except ImportError:  # 원본(Wagtail 2.16)
    from wagtail.core.models import Collection, Page, Site  # noqa: F401

from tests.observe import observe

EXPECTED_DIR = Path(__file__).resolve().parent / "expected"

# 고정해서 쓰는 시각(요일 포함). 2019-02-11은 월요일이다.
MON, TUE, WED, THU, FRI, SAT, SUN = (real_datetime(2019, 2, 11 + i) for i in range(7))

# 예제 데이터의 쪽 번호(pk)
HOME, BREADS, LOCATIONS, BLOG, GALLERY, CONTACT, ABOUT = 60, 3, 63, 61, 70, 69, 76


@contextlib.contextmanager
def clock(day, hour=0, minute=0, second=0, microsecond=0):
    """매장의 `datetime.now()`를 그 요일 · 시각으로 고정한다(시간대 없는 시각 그대로)."""
    fixed = day.replace(hour=hour, minute=minute, second=second, microsecond=microsecond)

    class Frozen(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed

    with mock.patch("bakerydemo.locations.models.datetime", Frozen):
        yield


def original_bug(reason):
    """원본(2022)의 버그를 지금 동작 그대로 지키는 테스트에 붙이는 표시. 고치지 않는다."""

    def mark(fn):
        fn.original_bug = reason
        fn.__doc__ = f"[원본 버그: {reason}] {fn.__doc__ or ''}".strip()
        return fn

    return mark


def add_child(parent_pk, model, title, slug, **fields):
    """예제 데이터에 쪽 하나를 더한다(그 테스트 안에서만 있다)."""
    parent = Page.objects.get(pk=parent_pk).specific
    page = model(title=title, slug=slug, **fields)
    parent.add_child(instance=page)
    return page


def stamp(year, month, day, hour=12):
    return real_datetime(year, month, day, hour, 0, tzinfo=timezone.utc)


def any_image():
    """가장 큰 예제 그림(규격 변환이 잘리지 않게)."""
    return Image.objects.order_by("-width", "pk").first()


def new_post(title, slug, intro, date, *, tags=(), authors=(), live=True, parent=BLOG):
    """블로그 글 하나를 더한다. 그림과 저자(People pk)를 붙일 수 있다."""
    from bakerydemo.base.models import People
    from bakerydemo.blog.models import BlogPage, BlogPeopleRelationship

    post = add_child(parent, BlogPage, title, slug, introduction=intro, date_published=date,
                     image=any_image(), live=live)
    if tags:
        post.tags.add(*tags)
        post.save()
    for pk in authors:
        BlogPeopleRelationship.objects.create(page=post, people=People.objects.get(pk=pk))
    return post


def new_bread(title, slug, *, origin=None, bread_type=None, published=None, live=True, intro="",
              ingredients=(), search_description=""):
    """빵 하나를 더한다. 원산지 · 종류(pk)와 재료(pk 목록)를 붙일 수 있다."""
    from bakerydemo.breads.models import BreadIngredient, BreadPage

    bread = add_child(BREADS, BreadPage, title, slug, introduction=intro, origin_id=origin,
                      bread_type_id=bread_type, first_published_at=published, live=live,
                      image=any_image(), search_description=search_description)
    if ingredients:
        bread.ingredients.add(*BreadIngredient.objects.filter(pk__in=ingredients).order_by("-pk"))
        bread.save()
    return bread


def new_location(title, slug, hours, *, live=True):
    """매장 하나를 더한다. hours = [(요일 코드, 여는 시각, 닫는 시각, 쉬는 날?), …]."""
    from bakerydemo.locations.models import LocationOperatingHours, LocationPage

    place = add_child(LOCATIONS, LocationPage, title, slug, address="Test street 1,\r\nTest city",
                      lat_long="64.1, -21.9", image=any_image(), live=live)
    for sort_order, (day, opening, closing, closed) in enumerate(hours):
        LocationOperatingHours.objects.create(location=place, day=day, opening_time=opening,
                                              closing_time=closing, closed=closed, sort_order=sort_order)
    return place


COUNT_TABLES = (
    "wagtailimages_image", "wagtailcore_collection", "taggit_tag", "base_people", "breads_country", "breads_breadtype",
    "breads_breadingredient", "base_footertext", "base_formfield", "locations_locationoperatinghours",
    "wagtailforms_formsubmission", "wagtailcore_site", "blog_blogpagetag", "blog_blogpeoplerelationship",
)


def data_counts(execute):
    """DB에 든 예제 데이터의 개수. `execute(sql)`이 행 목록을 돌려주면 어떤 DB에도 쓸 수 있다(실제 서버 DB를 읽기 전용으로 셀 때도)."""
    counts = {table: execute(f"select count(*) from {table}")[0][0] for table in COUNT_TABLES}
    counts["pages_by_type"] = {
        row[0]: row[1] for row in execute(
            "select c.app_label || '.' || c.model, count(*) from wagtailcore_page p "
            "join django_content_type c on c.id = p.content_type_id group by 1 order by 1")
    }
    counts["pages_live"] = execute("select count(*) from wagtailcore_page where live = 1")[0][0]
    return counts


class FeatureTestCase(TestCase):
    """예제 데이터를 한 번 넣고 테스트마다 되돌린다. 그림 파일은 임시 폴더에 둔다."""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp(prefix="bakery-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        with contextlib.redirect_stdout(io.StringIO()):
            call_command("load_initial_data")

    # -- 요청 ---------------------------------------------------------
    def fetch(self, path, status=200, **extra):
        """GET으로 열고 (응답, 유저가 보는 것)을 돌려준다."""
        response = self.client.get(path, **extra)
        self.assertEqual(response.status_code, status, f"{path} 응답 코드")
        content = response.content.decode("utf-8")
        return response, observe(content) if "<html" in content.lower() else None

    # -- 기대값 -------------------------------------------------------
    def expect(self, key, observed):
        """원본이 실제로 낸 출력(`tests/expected/<key>.json`)과 같은지 본다."""
        path = EXPECTED_DIR / f"{key}.json"
        self.assertTrue(path.exists(), f"{key}: 기대값 파일이 없다({path.name}) — 원본으로 만들어야 한다")
        want = json.loads(path.read_text(encoding="utf-8"))
        got = json.loads(json.dumps(observed, ensure_ascii=False))
        self.assertEqual(want, got, f"{key}: 원본이 낸 출력과 다르다")
