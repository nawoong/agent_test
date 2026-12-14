"""기능 중심 테스트 — 「옳은 동작」이 아니라 「지금 동작」(2022년 원본이 실제로 낸 출력)을 지킨다.

- `notes/keep.md`의 한 줄이 테스트 하나다. 이름은 `test_k<절>_<줄>_…`, 「정해 둘 것」은 `test_b<번호>_…`.
- 기대값은 `tests/expected/<번호>.json` — 원본(태그 legacy-start + 원본 .venv)이 실제로 낸 출력이다.
  테스트가 쓰지 않는다. 계산한 값도 아니고, 올린 코드의 지금 출력도 아니다.
- 원본의 버그는 고치지 않고 지킨다. `@original_bug(…)`로 표시만 한다.
- 확인은 유저가 보는 글 · 순서 · 링크로 한다(`tests/observe.py`). 태그 이름 · class 같은 HTML의 세부는 보지 않는다.
- 테스트 DB에는 원본 서버와 같은 예제 데이터를 넣는다(`tests/world.py`). 줄 끝에 적힌 값(12개씩 · 10개씩 · 15단어 · 4/3/6개 …)이
  예제 데이터만으로 안 보이면, 그 테스트 안에서만 쪽을 더한다(끝나면 되돌아간다).
- 매장의 영업 중 여부는 시각을 `clock()`으로 고정한다.
"""
import hashlib
import json
import re
from datetime import date, time
from xml.etree import ElementTree

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from taggit.models import Tag
from wagtail.contrib.forms.models import FormSubmission
from wagtail.images.models import Image, Rendition

from bakerydemo.base.models import FooterText, HomePage, People, StandardPage
from bakerydemo.blog.models import BlogIndexPage, BlogPage, BlogPageTag, BlogPeopleRelationship
from bakerydemo.breads.models import BreadIngredient, BreadPage, BreadType, Country
from bakerydemo.locations.models import LocationOperatingHours, LocationPage
from tests import fake_embed
from tests.observe import observe, region
from tests.world import (
    ABOUT, BLOG, BREADS, CONTACT, FRI, HOME, LOCATIONS, MON, SAT, SUN, THU, TUE, WED, Collection, FeatureTestCase,
    Page, Site, add_child, any_image, clock, data_counts, new_bread, new_location, new_post, original_bug, stamp,
)

try:  # Wagtail 5 이상은 검색어 통계가 search_promotions로 옮겨졌다
    from wagtail.contrib.search_promotions.models import Query
except ImportError:
    from wagtail.search.models import Query

LOCATION_SLUGS = ("new-york", "reykjavik", "london", "wellington", "hofn", "akranes")
POST_SLUGS = ("wild-yeast", "bread-circuses", "icelandic-baking", "joy-baking-soda", "sliced-bread", "desserts-benefits")


# -- 도우미 -----------------------------------------------------------
def main(o):
    return region(o, "main")


def shape(o, *names, images=False):
    """영역마다 글(줄)과 링크(와 이미지 크기)."""
    out = {"title": o["title"]}
    for name in names:
        r = region(o, name)
        out[name] = {"lines": r["lines"], "links": r["links"]}
        if images:
            out[name]["images"] = r["images"]
    return out


def words(n):
    return " ".join(f"word{i}" for i in range(1, n + 1))


def post_links(o):
    return [x for x in main(o)["links"] if x["href"].startswith("/blog/") and not x["href"].startswith("/blog/tags")]


def tag_links(o):
    return [x for x in main(o)["links"] if x["href"].startswith("/blog/tags")]


def item_links(o, prefix):
    return [x for x in main(o)["links"] if x["href"].startswith(prefix)]


def status_line(o):
    for line in main(o)["lines"]:
        if line.startswith("This location") or line.startswith("Sorry, this location"):
            return line
    return None


def redirect_of(response):
    return {"status": response.status_code, "location": response["Location"] if 300 <= response.status_code < 400 else ""}


def tag_page_view(o):
    """태그 화면에서 보이는 것 — 제목 · 소개 · 태그 목록이 있는지."""
    m = main(o)
    return {"lines": m["lines"], "tag_links": tag_links(o), "has_blog_title": "Blog" in m["lines"],
            "has_intro": "Welcome to our blog" in m["lines"]}


def search_view(o):
    m = main(o)
    return {"lines": m["lines"], "links": [x["href"] for x in m["links"]]}


def hours_instants():
    return [
        ("MON 12:00", MON, (12,)), ("TUE 10:00", TUE, (10,)), ("WED 02:00", WED, (2,)),
        ("WED 07:59:59", WED, (7, 59, 59)), ("WED 08:00:00", WED, (8,)), ("WED 10:00", WED, (10,)),
        ("WED 18:00:00", WED, (18,)), ("WED 18:00:01", WED, (18, 0, 1)), ("WED 20:00:00", WED, (20,)),
        ("WED 20:00:01", WED, (20, 0, 1)), ("THU 10:00", THU, (10,)), ("FRI 10:00", FRI, (10,)),
        ("SAT 10:00", SAT, (10,)), ("SUN 10:00", SUN, (10,)),
    ]


class FeatureTests(FeatureTestCase):
    # ---------------------------------------------------------------- §1 메뉴
    def test_k1_01_logo_goes_home(self):
        """§1-1 로고(`/`)를 누르면 홈으로 간다."""
        seen = {}
        for path in ("/", "/blog/", "/blog/wild-yeast/", "/about/"):
            _, o = self.fetch(path)
            logo = [x for x in region(o, "banner")["links"] if x["text"] == "The Wagtail Bakery"]
            _, home = self.fetch(logo[0]["href"])
            seen[path] = {"logo": logo, "opens": home["title"]}
        self.expect("K1-01", seen)

    def test_k1_02_menu_shows_live_menu_pages_and_marks_current(self):
        """§1-2 상단 메뉴에는 show_in_menus가 켜진 공개 쪽만 나오고, 현재 쪽은 강조된다."""
        add_child(HOME, StandardPage, "Draft Menu", "draft-menu", live=False, show_in_menus=True)
        add_child(HOME, StandardPage, "Not In Menu", "not-in-menu", live=True, show_in_menus=False)
        add_child(HOME, StandardPage, "Extra Menu", "extra-menu", live=True, show_in_menus=True)
        seen = {}
        for path in ("/", "/blog/", "/breads/anpan/", "/about/", "/extra-menu/", "/not-in-menu/"):
            _, o = self.fetch(path)
            seen[path] = region(o, "menu")["links"]
        self.expect("K1-02", seen)

    def test_k1_03_submenu_is_a_dropdown(self):
        """§1-3 하위 메뉴가 있는 항목은 드롭다운으로 열린다."""
        add_child(ABOUT, StandardPage, "Team", "team", show_in_menus=True)
        add_child(ABOUT, StandardPage, "Hidden Child", "hidden-child", show_in_menus=True, live=False)
        add_child(ABOUT, StandardPage, "Quiet Child", "quiet-child", show_in_menus=False)
        seen = {}
        for path in ("/", "/about/", "/about/team/"):
            _, o = self.fetch(path)
            seen[path] = region(o, "menu")["links"]
        self.expect("K1-03", seen)

    def test_k1_04_menu_button_for_narrow_screens(self):
        """§1-4 좁은 화면에서 ☰ 단추가 메뉴를 열고 닫는다. 한계: 여닫는 동작은 브라우저의 JS라 단추 · 대상 · 스크립트까지만 본다."""
        _, o = self.fetch("/")
        self.expect("K1-04", {
            "buttons": o["buttons"],
            "scripts": o["scripts"],
            "menu_links": [x["text"] for x in region(o, "menu")["links"]],
            "static_found": {n: bool(finders.find(n)) for n in ("js/jquery-1.12.4.min.js", "js/bootstrap.min.js")},
        })

    def test_k1_05_breadcrumb(self):
        """§1-5 브레드크럼(홈 아이콘, 상위 쪽, 마지막은 활성)이 나온다. 깊이가 2 이하이면 나오지 않는다."""
        seen = {}
        for path in ("/", "/blog/", "/blog/wild-yeast/", "/breads/anpan/", "/about/", "/locations/reykjavik/"):
            with clock(WED, 10):
                _, o = self.fetch(path)
            seen[path] = shape(o, "breadcrumb")["breadcrumb"]
        self.expect("K1-05", seen)

    def test_k1_06_footer(self):
        """§1-6 푸터에 아이콘 링크 3개와 FooterText 본문이 나온다."""
        seen = {}
        for path in ("/", "/blog/"):
            _, o = self.fetch(path)
            seen[path] = shape(o, "footer")["footer"]
        self.expect("K1-06", seen)

    def test_k1_07_page_not_found(self):
        """§1-7 404 화면("Page not found")이 나온다."""
        seen = {}
        for path in ("/no-such-page/", "/blog/wild-yeast/no-child/"):
            _, o = self.fetch(path, status=404)
            seen[path] = shape(o, "main")
        self.expect("K1-07", seen)

    # ------------------------------------------------------------- §2 블로그
    def test_k2_01_posts_newest_first(self):
        """§2-1 글 목록은 date_published 내림차순이다."""
        _, o = self.fetch("/blog/")
        dates = [x for x in main(o)["lines"] if re.search(r"\b20\d\d\b", x)]
        self.expect("K2-01", {"posts": post_links(o), "dates": dates})

    def test_k2_02_tag_list_sorted_with_addresses(self):
        """§2-2 태그 목록은 정렬되어 나오고 각 태그는 /<블로그 경로>/tags/<slug>로 연결된다."""
        new_post("Zebra Post", "zebra-post", "A short intro.", date(2019, 4, 1), tags=("Zebra", "apple", "Banana"))
        _, o = self.fetch("/blog/")
        self.expect("K2-02", tag_links(o))

    def test_k2_03_tag_click_keeps_only_that_tags_posts(self):
        """§2-3 태그를 누르면 그 태그의 글만 남고 "Viewing all blog posts by <태그>"가 나온다."""
        seen = {}
        for tag in ("yeast", "fermentation", "grain", "soda", "dessert"):
            _, o = self.fetch(f"/blog/tags/{tag}/")
            seen[tag] = shape(o, "main")["main"]
        seen["link_without_slash"] = redirect_of(self.client.get("/blog/tags/yeast"))
        self.expect("K2-03", seen)

    def test_k2_04_unknown_tag_goes_back_with_a_message(self):
        """§2-4 없는 태그 주소는 안내 메시지와 함께 목록으로 되돌아간다."""
        response = self.client.get("/blog/tags/nothing/", follow=True)
        after = observe(response.content.decode("utf-8"))
        _, empty_tag = self.fetch("/blog/tags/pineapple/")  # 태그는 있으나 글이 없다
        self.expect("K2-04", {
            "chain": response.redirect_chain,
            "alert": region(after, "alert")["lines"],
            "list_after": [x["href"] for x in post_links(after)],
            "tag_without_posts": shape(empty_tag, "main")["main"],
        })

    def test_k2_05_empty_blog_message(self):
        """§2-5 글이 없을 때 빈 상태 문구가 나온다."""
        add_child(HOME, BlogIndexPage, "Empty Blog", "empty-blog", introduction="Nothing here yet.")
        _, o = self.fetch("/empty-blog/")
        self.expect("K2-05", shape(o, "main"))

    def test_k2_06_list_item_content(self):
        """§2-6 목록의 각 글에 이미지, 제목, 소개(15단어로 자름), 날짜와 저자가 나온다."""
        new_post("Intro Ten", "intro-ten", words(10), date(2019, 5, 1), authors=(1,))
        new_post("Intro Fifteen", "intro-fifteen", words(15), date(2019, 5, 2), authors=(2, 3))
        new_post("Intro Sixteen", "intro-sixteen", words(16), date(2019, 5, 3))
        _, o = self.fetch("/blog/")
        self.expect("K2-06", shape(o, "main", images=True)["main"])

    def test_k2_07_post_page(self):
        """§2-7 글 상세에 히어로 이미지, 제목·부제, 소개, 저자 아바타·이름, 날짜, 본문, "Tagged with" 태그 버튼이 나온다."""
        seen = {}
        for slug in POST_SLUGS:
            _, o = self.fetch(f"/blog/{slug}/")
            seen[slug] = shape(o, "main", images=True)
        self.expect("K2-07", seen)

    @original_bug("태그로 거른 목록에는 정렬이 없어 전체 목록(날짜 내림차순)과 순서가 다르다")
    def test_k2_08_tag_view_has_no_ordering(self):
        """§2-8 태그로 거른 글 목록에는 정렬이 없다."""
        _, o = self.fetch("/blog/")
        seen = {"all": [x["href"] for x in post_links(o)]}
        for tag in ("yeast", "fermentation", "grain"):
            _, o = self.fetch(f"/blog/tags/{tag}/")
            seen[tag] = [x["href"] for x in post_links(o)]
        self.expect("K2-08", seen)

    @original_bug("태그 없이 …/tags/로 가면 안내 없이 목록으로 되돌아간다")
    def test_k2_09_tags_without_a_tag_goes_back_silently(self):
        """§2-9 …/tags/(태그 없이)로 가면 메시지 없이 블로그 목록으로 되돌아간다."""
        response = self.client.get("/blog/tags/", follow=True)
        after = observe(response.content.decode("utf-8"))
        self.expect("K2-09", {"chain": response.redirect_chain, "alert": region(after, "alert")["lines"]})

    @original_bug("태그 화면은 page를 넘기지 않아 제목 · 소개 · 태그 목록이 비어 있다")
    def test_k2_10_tag_view_drops_title_intro_and_tag_list(self):
        """§2-10 태그 화면은 제목·소개 머리말과 태그 목록이 모두 비어 있다."""
        _, o = self.fetch("/blog/tags/yeast/")
        self.expect("K2-10", tag_page_view(o))

    # --------------------------------------------------------------- §3 빵
    def test_k3_01_bread_list_paging(self):
        """§3-1 빵 목록은 first_published_at 내림차순, 12개씩 ?page=. 잘못된 값은 1쪽, 범위 밖은 마지막 쪽."""
        new_bread("Zed Newest", "zed-newest", published=stamp(2020, 1, 1))
        new_bread("Alpha Oldest", "alpha-oldest", published=stamp(2018, 1, 1))
        new_bread("Mid Newer", "mid-newer", published=stamp(2020, 1, 2))
        seen = {}
        for query in ("", "?page=1", "?page=2", "?page=abc", "?page=0", "?page=99", "?page=-1", "?page="):
            _, o = self.fetch("/breads/" + query)
            seen[query or "(none)"] = [x["href"] for x in item_links(o, "/breads/")]
        self.expect("K3-01", seen)

    def test_k3_02_list_item_origin_and_type(self):
        """§3-2 목록의 각 빵에 이미지, 제목, 원산지, 종류가 나온다. 값이 없으면 해당 줄은 숨긴다."""
        new_bread("Both Set", "both-set", origin=3, bread_type=4, published=stamp(2020, 3, 4))
        new_bread("Origin Only", "origin-only", origin=3, published=stamp(2020, 3, 3))
        new_bread("Type Only", "type-only", bread_type=4, published=stamp(2020, 3, 2))
        new_bread("Neither", "neither", published=stamp(2020, 3, 1))
        _, o = self.fetch("/breads/")
        self.expect("K3-02", shape(o, "main", images=True)["main"])

    def test_k3_03_bread_page(self):
        """§3-3 상세에 제목, 이미지, 소개, 본문, 원산지, 종류, 재료 목록이 나온다."""
        pks = list(BreadIngredient.objects.order_by("pk").values_list("pk", flat=True)[:3])
        new_bread("Ingredient Loaf", "ingredient-loaf", intro=words(5), ingredients=pks)
        new_bread("Plain Loaf", "plain-loaf", origin=3, bread_type=4)
        seen = {}
        for slug in ("anadama-bread", "anpan", "bagel", "ingredient-loaf", "plain-loaf"):
            _, o = self.fetch(f"/breads/{slug}/")
            seen[slug] = shape(o, "main", images=True)
        self.expect("K3-03", seen)

    # ------------------------------------------------------------- §4 매장
    def test_k4_01_location_list(self):
        """§4-1 매장 목록은 제목순이다. 각 매장에 이미지, 제목, 주소, 지도 링크가 나온다."""
        _, o = self.fetch("/locations/")
        self.expect("K4-01", shape(o, "main", images=True)["main"])

    def test_k4_02_opening_hours_rows(self):
        """§4-2 상세에 요일별 영업시간이 나온다. 요일 코드 그대로, 쉬는 날은 Closed, 그 외는 여는 시각 - 닫는 시각."""
        new_location("Odd Hours", "odd-hours", [
            ("MON", None, None, False), ("TUES", time(8, 0), None, False), ("WED", time(9, 0), time(17, 0), True),
            ("THUR", time(10, 0), time(16, 30), False), ("FRI", None, time(12, 0), False),
            ("SAT", None, None, True), ("SUN", time(0, 0), time(23, 59), False),
        ])
        seen = {}
        for slug in LOCATION_SLUGS + ("odd-hours",):
            with clock(WED, 10):
                _, o = self.fetch(f"/locations/{slug}/")
            seen[slug] = shape(o, "main")["main"]["lines"]
        self.expect("K4-02", seen)

    @original_bug("요일 코드 TUES · THUR가 strftime의 TUE · THU와 달라 화요일 · 목요일에는 늘 닫힘으로 나온다")
    def test_k4_03_open_or_closed_sentence(self):
        """§4-3 영업 상태 문구는 영업 중이면 "This location is currently open", 아니면 "Sorry, … closed"이다."""
        seen = {}
        for label, day, hms in hours_instants():
            seen[label] = {}
            for slug in LOCATION_SLUGS:
                with clock(day, *hms):
                    _, o = self.fetch(f"/locations/{slug}/")
                seen[label][slug] = status_line(o)
        self.expect("K4-03", seen)

    def test_k4_04_address_lines_and_map(self):
        """§4-4 주소는 줄바꿈이 살아 있고, 위도·경도·API 키로 Google 지도가 그려진다."""
        seen = {}
        for slug in ("new-york", "hofn", "reykjavik", "akranes"):
            with clock(WED, 10):
                response, o = self.fetch(f"/locations/{slug}/")
            script = " ".join(o["inline_scripts"])
            src = re.search(r"maps\.googleapis\.com/maps/api/js\?key=([^&\"']*)", response.content.decode("utf-8"))
            seen[slug] = {
                "lines": main(o)["lines"],
                "map": {"key": src.group(1) if src else None, "lat": re.findall(r"lat:\s*([-\d.]+)", script),
                        "lng": re.findall(r"lng:\s*([-\d.]+)", script), "marker": re.findall(r"title:\s*'([^']*)'", script)},
            }
        self.expect("K4-04", seen)

    # ------------------------------------------------------------- §5 검색
    def test_k5_01_header_search_form_sends_get(self):
        """§5-1 헤더 검색창이 /search?q=로 GET 전송한다."""
        _, o = self.fetch("/")
        form = [f for f in o["forms"] if f["role"] == "search"]
        response = self.client.get(form[0]["action"] + "?q=bread", follow=True)
        after = observe(response.content.decode("utf-8"))
        self.expect("K5-01", {"form": form, "chain": response.redirect_chain, "result": search_view(after)})

    def test_k5_02_searches_posts_breads_and_locations(self):
        """§5-2 블로그 글, 빵, 매장이 검색되고, 본문과 주소 등 지정된 필드를 대상으로 한다."""
        seen = {}
        for q in ("yeast", "Iceland", "Skagabraut", "Anpan", "tiramisu", "custard", "Nordic", "Wagtail", "Gummi", "sourdough"):
            _, o = self.fetch("/search/?q=" + q)
            seen[q] = search_view(o)
        self.expect("K5-02", seen)

    def test_k5_03_result_label_link_and_description(self):
        """§5-3 결과에 유형 라벨(Blog post / Location / Bread), 링크, 설명이 나온다."""
        new_bread("Bread With Description", "bread-with-description", search_description="A <i>fine</i> loaf for bread lovers")
        _, o = self.fetch("/search/?q=bread")
        self.expect("K5-03", search_view(o))

    @original_bug("공백만 검색하면(?q=%20) 서버 오류(500)가 난다")
    def test_k5_04_empty_messages(self):
        """§5-4 결과가 없을 때와 검색어가 없을 때 각각 안내 문구가 나온다."""
        seen = {}
        for label, path in (("no_match", "/search/?q=zzzznope"), ("no_query", "/search/"), ("empty_query", "/search/?q=")):
            _, o = self.fetch(path)
            seen[label] = search_view(o)
        self.client.raise_request_exception = False  # 서버 오류도 유저에게는 화면이다
        response = self.client.get("/search/?q=%20")
        seen["blank_query"] = {"status": response.status_code,
                               "lines": [line for r in observe(response.content.decode("utf-8"))["regions"].values()
                                         for line in r["lines"]]}
        self.expect("K5-04", seen)

    def test_k5_05_search_is_recorded_in_statistics(self):
        """§5-5 검색어가 검색 통계(Query)에 기록된다."""
        for q in ("bread", "Bread ", "yeast"):
            self.client.get("/search/", {"q": q})
        self.expect("K5-05", {row.query_string: row.hits for row in Query.objects.all()})

    def test_k5_06_search_without_trailing_slash_is_redirected(self):
        """§5-6 /search는 슬래시 자동 보정으로 /search/로 가고 ?q=가 유지된다."""
        response = self.client.get("/search?q=bread&page=2")
        followed = self.client.get("/search?q=bread", follow=True)
        after = observe(followed.content.decode("utf-8"))
        self.expect("K5-06", {"redirect": redirect_of(response), "chain": followed.redirect_chain,
                              "result": search_view(after)})

    @original_bug("돋보기 아이콘은 href=\"#\" 링크일 뿐이라 눌러도 검색되지 않고 Enter로만 전송된다")
    def test_k5_07_magnifier_is_just_a_hash_link(self):
        """§5-7 돋보기 아이콘은 href="#" 링크일 뿐이고, 입력 후 Enter로만 검색이 전송된다."""
        _, o = self.fetch("/")
        self.expect("K5-07", {"banner_links": region(o, "banner")["links"],
                              "controls": [f["controls"] for f in o["forms"] if f["role"] == "search"],
                              "buttons": o["buttons"]})

    @original_bug("검색은 10개씩 나누지만 쪽 이동 버튼이 없다")
    def test_k5_08_ten_results_per_page(self):
        """§5-8 결과는 한 쪽에 10개이고 ?page=로 넘긴다. 잘못된 값은 1쪽, 범위 밖은 마지막 쪽."""
        for i in range(1, 10):
            new_bread(f"Search Bread {i}", f"search-bread-{i}", published=stamp(2017, 1, i))
        seen = {}
        for query in ("", "&page=1", "&page=2", "&page=abc", "&page=99", "&page=0"):
            _, o = self.fetch("/search/?q=bread" + query)
            seen[query or "(none)"] = search_view(o)
        self.expect("K5-08", seen)

    def test_k5_09_unpublished_pages_are_left_out(self):
        """§5-9 비공개 글은 검색에서 빠진다. 블로그·빵·매장 목록, 메뉴, 홈 추천에서도 같다."""
        draft_bread = new_bread("Draft Bread", "draft-bread", live=False)
        draft_post = new_post("Draft Post Bread", "draft-post", "Draft intro.", date(2019, 6, 1), live=False)
        draft_place = new_location("Draft Place", "draft-place", [], live=False)
        draft_menu = add_child(HOME, StandardPage, "Draft Menu", "draft-menu", live=False, show_in_menus=True)
        # 홈 추천은 앞쪽 몇 개만 보이므로, 비공개 쪽을 맨 앞으로 옮겨 놓는다
        for draft, first in ((draft_bread, 34), (draft_place, 64), (draft_post, 62)):
            draft.move(Page.objects.get(pk=first), pos="left")
        seen = {}
        _, o = self.fetch("/search/?q=bread")
        seen["search"] = search_view(o)
        _, o = self.fetch("/blog/")
        seen["blog_list"] = [x["href"] for x in post_links(o)]
        _, o = self.fetch("/breads/")
        seen["bread_list"] = [x["href"] for x in item_links(o, "/breads/")]
        with clock(WED, 10):
            _, o = self.fetch("/locations/")
        seen["location_list"] = [x["href"] for x in item_links(o, "/locations/")]
        _, o = self.fetch("/")
        seen["menu"] = [x["text"] for x in region(o, "menu")["links"]]
        seen["home_featured"] = [x["href"] for x in main(o)["links"] if x["href"].startswith(("/breads/", "/locations/", "/blog/"))]
        self.assertTrue(draft_menu.pk)
        self.expect("K5-09", seen)

    def test_k5_10_search_after_rebuilding_the_index(self):
        """§5-10 검색 색인은 update_index로 만들고 DB 검색 백엔드를 쓴다."""
        call_command("update_index", verbosity=0)
        seen = {}
        for q in ("bread", "Iceland"):
            _, o = self.fetch("/search/?q=" + q)
            seen[q] = search_view(o)
        self.expect("K5-10", seen)

    # ------------------------------------------------------------- §6 문의
    @staticmethod
    def contact_data(**changes):
        data = {"subject": "Hello", "your_name": "Tester", "your_email": "tester@example.com",
                "purpose": "Question", "body": "Hi there"}
        data.update(changes)
        return data

    def test_k6_01_form_page(self):
        """§6-1 폼 페이지에 본문과 입력 항목(라벨, 필수 *, 도움말)이 나온다."""
        _, o = self.fetch("/contact-us/")
        self.expect("K6-01", {"main": shape(o, "main")["main"], "forms": [f for f in o["forms"] if f["role"] != "search"]})

    @original_bug("제목 칸의 오류만 화면에 보이고 다른 칸의 오류(빈 칸 · 잘못된 이메일 · 없는 선택지)는 보이지 않는다")
    def test_k6_02_thank_you_screen(self):
        """§6-2 보내면 감사 화면(thank_you_text)이 뜬다."""
        seen = {}
        for label, data in (("ok", self.contact_data()), ("no_subject", self.contact_data(subject="")),
                            ("no_body", self.contact_data(body="")), ("bad_email", self.contact_data(your_email="nope")),
                            ("bad_purpose", self.contact_data(purpose="Rant"))):
            response = self.client.post("/contact-us/", data)
            o = observe(response.content.decode("utf-8"))
            seen[label] = {"status": response.status_code, "title": o["title"], "main": main(o)["lines"],
                           "alert": region(o, "alert")["lines"]}
        self.expect("K6-02", seen)

    def test_k6_03_submission_is_saved_and_mail_is_sent(self):
        """§6-3 보낸 내용이 저장되고, 메일이 from_address, to_address, subject로 발송된다."""
        before = FormSubmission.objects.filter(page_id=CONTACT).count()
        self.client.post("/contact-us/", self.contact_data())
        rows = list(FormSubmission.objects.filter(page_id=CONTACT).order_by("pk"))
        data = rows[-1].form_data
        data = json.loads(data) if isinstance(data, str) else data
        self.expect("K6-03", {
            "count_before": before, "count_after": len(rows), "new": data,
            "mail": [{"from": m.from_email, "to": m.to, "subject": m.subject, "body": m.body} for m in mail.outbox],
        })

    def test_k6_04_submissions_list_in_admin(self):
        """§6-4 보낸 문의가 Wagtail 관리자의 폼 제출 목록에 쌓인다. 픽스처에 제출 1건이 있다."""
        admin = get_user_model().objects.create_superuser("tester", "tester@example.com", "secret-pass")
        self.client.force_login(admin)
        url = reverse("wagtailforms:list_submissions", args=[CONTACT])

        def text():
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            o = observe(response.content.decode("utf-8"))
            return " | ".join(line for r in o["regions"].values() for line in r["lines"])

        values = ("Scot Hacker", "shacker@birdhouse.org", "What's up?", "Feedback")
        first = text()
        self.client.post("/contact-us/", self.contact_data())
        second = text()
        self.expect("K6-04", {
            "before": {v: v in first for v in values},
            "after": {v: v in second for v in values + ("Tester", "tester@example.com", "Hello")},
            "newest_first": 0 <= second.find("tester@example.com") < second.find("shacker@birdhouse.org"),
        })

    def test_k6_05_dev_mail_goes_to_the_console(self):
        """§6-5 개발 설정의 메일은 실제 발송이 아니라 콘솔 출력이다. 한계: 운영 설정은 이 환경에서 읽을 수 없다."""
        from bakerydemo.settings import dev
        self.expect("K6-05", {"dev_email_backend": dev.EMAIL_BACKEND})

    # --------------------------------------------------------- §7 그 외 화면
    def test_k7_01_home(self):
        """§7-1 홈에 히어로, 프로모션, 추천 구역 3개(각각 4, 3, 6개까지)가 나온다."""
        new_post("Seventh Post", "seventh-post", words(5), date(2019, 5, 5))
        seen = {}
        _, o = self.fetch("/")
        seen["as_is"] = shape(o, "main", images=True)
        home = HomePage.objects.get(pk=HOME)
        home.hero_cta_link = None
        home.save()
        _, o = self.fetch("/")
        seen["cta_without_link"] = shape(o, "main")["main"]
        home.promo_image, home.promo_title, home.promo_text = None, "", ""
        home.save()
        _, o = self.fetch("/")
        seen["no_promo"] = shape(o, "main")["main"]
        home.featured_section_2 = None
        home.save()
        _, o = self.fetch("/")
        seen["no_section_2"] = shape(o, "main")["main"]
        home.body = json.dumps([])
        home.save()
        _, o = self.fetch("/")
        seen["no_body"] = shape(o, "main")["main"]
        self.expect("K7-01", seen)

    def test_k7_02_standard_and_gallery_pages(self):
        """§7-2 일반 페이지와 갤러리 페이지(컬렉션의 이미지와 캡션)가 나온다."""
        seen = {}
        for path in ("/about/", "/gallery/"):
            _, o = self.fetch(path)
            seen[path] = shape(o, "main", images=True)
        self.expect("K7-02", seen)

    def test_k7_03_body_blocks(self):
        """§7-3 본문 블록 5종: 제목(크기가 비면 아무것도 안 나옴), 문단, 이미지(캡션·출처), 인용, 임베드."""
        pk = any_image().pk
        stream = [
            {"type": "heading_block", "value": {"heading_text": "Heading two", "size": "h2"}},
            {"type": "heading_block", "value": {"heading_text": "Heading three", "size": "h3"}},
            {"type": "heading_block", "value": {"heading_text": "Heading four", "size": "h4"}},
            {"type": "heading_block", "value": {"heading_text": "Heading without size", "size": ""}},
            {"type": "paragraph_block", "value": '<p>Plain <b>bold</b> text with <a href="https://example.test/out">an outside link</a> '
                                                 'and <a linktype="page" id="76">an inside link</a>.</p>'},
            {"type": "image_block", "value": {"image": pk, "caption": "Caption here", "attribution": "Photo by Someone"}},
            {"type": "image_block", "value": {"image": pk, "caption": "", "attribution": ""}},
            {"type": "block_quote", "value": {"text": "Quoted words", "attribute_name": "Mary Berry"}},
            {"type": "block_quote", "value": {"text": "Quote without a name", "attribute_name": ""}},
            {"type": "embed_block", "value": fake_embed.VIDEO_URL},
        ]
        add_child(HOME, StandardPage, "Blocks Page", "blocks-page", introduction="All blocks", body=json.dumps(stream))
        with override_settings(WAGTAILEMBEDS_FINDERS=[{"class": "tests.fake_embed.FakeFinder"}]):
            _, o = self.fetch("/blocks-page/")
        m = main(o)
        self.expect("K7-03", {"lines": m["lines"], "headings": m["headings"], "links": m["links"],
                              "images": m["images"], "iframes": o["iframes"]})

    def test_k7_04_image_sizes(self):
        """§7-4 이미지 크기(rendition)가 기존과 같다: 쪽마다 보이는 이미지 크기와, 쓰인 규격 전부."""
        seen = {}
        for path in ("/", "/blog/", "/blog/wild-yeast/", "/breads/", "/breads/anpan/", "/locations/",
                     "/locations/reykjavik/", "/about/", "/gallery/", "/contact-us/"):
            with clock(WED, 10):
                _, o = self.fetch(path)
            seen[path] = [[i["stem"], i["width"], i["height"]] for r in o["regions"].values() for i in r["images"]]
        specs = {}
        for rendition in Rendition.objects.all():
            specs.setdefault(rendition.filter_spec, set()).add((rendition.width, rendition.height))
        seen["specs"] = {spec: sorted(sizes) for spec, sizes in specs.items()}
        self.expect("K7-04", seen)

    def test_k7_05_sitemap(self):
        """§7-5 sitemap.xml이 응답한다."""
        response = self.client.get("/sitemap.xml")
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        root = ElementTree.fromstring(response.content)
        self.expect("K7-05", {
            "status": response.status_code, "content_type": response["Content-Type"],
            "urls": [{"loc": u.findtext("s:loc", namespaces=ns), "lastmod": u.findtext("s:lastmod", namespaces=ns)}
                     for u in root.findall("s:url", ns)],
        })

    # ------------------------------------------------------ §8 외부 연동 API
    def api(self, path):
        response = self.client.get(path)
        try:
            body = response.json()
        except ValueError:
            body = response.content.decode("utf-8")
        return {"status": response.status_code, "body": body}

    def test_k8_01_three_endpoints(self):
        """§8-1 pages, images, documents 세 엔드포인트가 그대로 열려 있다."""
        seen = {}
        for path in ("/api/v2/pages/", "/api/v2/images/", "/api/v2/documents/"):
            result = self.api(path)
            seen[path] = {"status": result["status"], "keys": sorted(result["body"]),
                          "total": result["body"]["meta"]["total_count"]}
        self.expect("K8-01", seen)

    def test_k8_02_pages_list_names_and_values(self):
        """§8-2 /api/v2/pages/의 항목 이름과 값이 같다."""
        self.expect("K8-02", {"first": self.api("/api/v2/pages/"), "second": self.api("/api/v2/pages/?offset=20")})

    def test_k8_03_detail_filter_and_order(self):
        """§8-3 목록, 상세, 필터, 정렬 호출이 같은 결과를 낸다."""
        paths = (
            "/api/v2/pages/62/", "/api/v2/pages/?type=blog.BlogPage", "/api/v2/pages/?type=breads.BreadPage&order=title",
            "/api/v2/pages/?child_of=61&order=-title", "/api/v2/pages/?slug=about", "/api/v2/pages/?search=yeast",
            "/api/v2/pages/?limit=3&offset=3", "/api/v2/pages/?locale=en", "/api/v2/images/?limit=3",
            "/api/v2/images/%d/" % Image.objects.order_by("pk").first().pk, "/api/v2/documents/",
        )
        self.expect("K8-03", {path: self.api(path) for path in paths})

    def test_k8_04_only_default_fields(self):
        """§8-4 api_fields가 없어서 출력이 전부 Wagtail 기본값이다."""
        paths = ("/api/v2/pages/?fields=title,introduction", "/api/v2/pages/?fields=*", "/api/v2/pages/62/?fields=*",
                 "/api/v2/pages/?type=blog.BlogPage&fields=*", "/api/v2/pages/?type=blog.BlogPage&fields=subtitle")
        self.expect("K8-04", {path: self.api(path) for path in paths})

    # --------------------------------------------------------------- §9 데이터
    def test_k9_01_pages(self):
        """§9-1 쪽이 그대로다(유형별 수, 쪽 트리)."""
        pages = list(Page.objects.order_by("path"))
        self.expect("K9-01", [[p.path, p.title, p.slug, p.live, p.show_in_menus, f"{p.content_type.app_label}.{p.content_type.model}"]
                              for p in pages])

    def test_k9_02_images_and_collections(self):
        """§9-2 이미지와 컬렉션, 이미지 원본 파일이 그대로다."""
        images = []
        for image in Image.objects.order_by("pk"):
            with image.file.open("rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            images.append([image.pk, image.title, image.file.name, image.width, image.height, image.collection.name, digest])
        collections = [[c.path, c.name] for c in Collection.objects.order_by("path")]
        self.expect("K9-02", {"images": images, "collections": collections})

    def test_k9_03_other_records(self):
        """§9-3 태그, 저자, 분류, 푸터 문구, 영업시간, 폼 제출, 사이트 설정이 그대로다."""
        submission = FormSubmission.objects.get()
        data = submission.form_data
        site = Site.objects.get()
        self.expect("K9-03", {
            "tags": [[t.pk, t.name, t.slug] for t in Tag.objects.order_by("pk")],
            "post_tags": [[r.content_object_id, r.tag.name] for r in BlogPageTag.objects.order_by("pk")],
            "post_authors": [[r.page_id, r.people_id] for r in BlogPeopleRelationship.objects.order_by("pk")],
            "people": [[p.pk, p.first_name, p.last_name, p.job_title] for p in People.objects.order_by("pk")],
            "countries": [c.title for c in Country.objects.order_by("pk")],
            "bread_types": [t.title for t in BreadType.objects.order_by("pk")],
            "ingredients": [i.name for i in BreadIngredient.objects.order_by("pk")],
            "footer": [f.body for f in FooterText.objects.all()],
            "hours": [[h.location_id, h.day, str(h.opening_time), str(h.closing_time), h.closed]
                      for h in LocationOperatingHours.objects.order_by("location_id", "sort_order")],
            "submission": [submission.page_id, json.loads(data) if isinstance(data, str) else data],
            "site": [site.hostname, site.port, site.is_default_site, site.site_name, site.root_page.title],
        })

    def test_k9_04_same_counts_as_the_real_server(self):
        """§9-4 실제 서버 DB(bakerydemodb)와 같은 개수다. 기대값은 그 DB를 읽기 전용으로 센 값이다."""
        from django.db import connection

        def execute(sql):
            with connection.cursor() as cursor:
                cursor.execute(sql)
                return cursor.fetchall()

        self.expect("K9-04", data_counts(execute))

    # ------------------------------------------- 정해 둘 것(원본의 어긋남을 그대로)
    @original_bug("is_open()은 시간대 · closed 표시를 보지 않는다(하루 종일 열림 + 쉼 표시여도 영업 중으로 나온다)")
    def test_b1_is_open_ignores_timezone_and_closed_flag(self):
        """정해 둘 것 1: 매장 is_open()은 시간대를 무시하고 closed 값도 보지 않는다."""
        new_location("Flag Place", "flag-place",
                     [(d, time(0, 0), time(23, 59, 59, 999999), True) for d in ("MON", "TUES", "WED", "THUR", "FRI", "SAT", "SUN")])
        seen = {}
        for zone in ("UTC", "Pacific/Auckland"):
            seen[zone] = {}
            with override_settings(TIME_ZONE=zone):
                for label, day, hms in (("MON 12:00", MON, (12,)), ("TUE 10:00", TUE, (10,)), ("WED 10:00", WED, (10,)),
                                        ("THU 10:00", THU, (10,)), ("SUN 03:00", SUN, (3,))):
                    seen[zone][label] = {}
                    for slug in ("flag-place", "new-york"):
                        with clock(day, *hms):
                            _, o = self.fetch(f"/locations/{slug}/")
                        seen[zone][label][slug] = status_line(o)
        self.expect("B1", seen)

    @original_bug("태그 화면은 page를 넘기지 않아 제목 · 소개 · 태그 목록이 비어 있다")
    def test_b2_tag_view_has_no_page_context(self):
        """정해 둘 것 2: 태그로 걸러진 화면에서는 page가 템플릿에 전달되지 않는다."""
        _, o = self.fetch("/blog/tags/yeast/")
        self.expect("B2", tag_page_view(o))

    @original_bug("빵 목록의 쪽 번호 링크가 ?page=&page=N이고, 쪽이 하나뿐이어도 항목이 2개 이상이면 쪽 이동이 보인다")
    def test_b3_bread_pager_links(self):
        """정해 둘 것 3: 빵 목록의 쪽 번호 링크와 표시 조건에 버그가 있다."""
        def pager(o):
            m = main(o)
            return {"links": [x for x in m["links"] if x["href"].startswith("?")],
                    "lines": [x for x in m["lines"] if x in ("previous", "next") or x.isdigit()]}

        seen = {}
        _, o = self.fetch("/breads/")
        seen["eleven_breads"] = pager(o)
        for i in range(1, 4):
            new_bread(f"Pager Bread {i}", f"pager-bread-{i}", published=stamp(2020, 5, i))
        for page in (1, 2):
            _, o = self.fetch(f"/breads/?page={page}")
            seen[f"fourteen_breads_page_{page}"] = pager(o)
        self.expect("B3", seen)

    @original_bug("검색은 10개씩 나누는데 템플릿에는 쪽 이동 버튼이 없다")
    def test_b4_search_has_no_pager(self):
        """정해 둘 것 4: 검색 결과에 쪽 이동 링크가 없다."""
        for i in range(1, 10):
            new_bread(f"Search Bread {i}", f"search-bread-{i}", published=stamp(2017, 1, i))
        _, o = self.fetch("/search/?q=bread")
        m = main(o)
        self.expect("B4", {"result_count": len([x for x in m["links"] if not x["href"].startswith("?")]),
                           "page_links": [x for x in m["links"] if "page" in x["href"] or x["text"] in ("next", "previous")],
                           "page_words": [x for x in m["lines"] if x in ("next", "previous")]})

    @original_bug("검색 결과는 관련도순이 아니라 쪽 트리(경로) 순서로 나온다")
    def test_b5_search_results_follow_the_page_tree_not_relevance(self):
        """정해 둘 것 5: 검색 결과는 관련도순이 아니라 페이지 기본 순서(경로)로 나온다."""
        seen = {}
        for q in ("bread", "Iceland", "yeast"):
            _, o = self.fetch("/search/?q=" + q)
            hrefs = [x["href"] for x in main(o)["links"]]
            paths = [Page.objects.get(url_path="/home" + href).path for href in hrefs]
            seen[q] = {"hrefs": hrefs, "is_path_order": paths == sorted(paths)}
        self.expect("B5", seen)
