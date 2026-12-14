# 문제 기록 (초안) — Wagtail 8.1 · Django 6 · Python 3.12

초안이다. 올릴 문제는 직접 고른다. 각 문제 첫 줄의 `[ ]`에 표시한다.

- 근거: `notes/request.md`(요청), `notes/keep.md`(지킬 기능), `notes/gap.md`(차이 분석). 경로는 `bakerydemo/bakerydemo/` 기준이고, `requirements/`·`Dockerfile`·`runtime.txt`·`.travis.yml`·`docker-compose.yml`은 저장소 루트 기준이다.
- 이 기록은 `gap.md`의 줄 번호 일부를 바로잡고(`production.py`의 ES 백엔드는 `:51,54`, `navigation_tags.py`의 `self`는 `:48,68,81-87`), `gap.md`에 없던 확인 결과를 더했다. 문제마다 `gap.md` 몇 번 줄에서 왔는지 적었다.
- 「확인」은 소스·DB·문서에서 직접 본 것, 「추측」은 직접 확인하지 못한 것이다.
- 확인 방법의 명령은 새 3.12 환경(저장소 루트)에서 쳐 보라는 뜻이다. DB를 바꾸는 확인(`migrate` 등)은 반드시 `bakerydemodb`의 복사본에서 한다(P-14).
- 올리기 전에 찍어 둘 기준 자료(API JSON, 화면 HTML, 행 수)는 P-14에 있다. 이를 쓰는 확인 방법은 "P-14의 기준"이라고 적었다.

## 얽힘 한눈에

| 묶음 | 문제 | 왜 함께 푸나 |
|---|---|---|
| A. 기동 | P-01, P-02, P-03, P-04, P-05, P-06, P-07, P-08 | 하나라도 남으면 `manage.py check`가 통과하지 못한다. 코드 이식(P-03~P-07)은 새 판이 깔린 뒤(P-01, P-02)에야 검증할 수 있고, 새 판은 이식 전에는 기동되지 않는다. |
| B. 데이터 이동 | P-05, P-13, P-14, P-15, P-16 | 마이그레이션 파일(P-05)을 고치면 본문 변환 마이그레이션(P-13)과 올리는 경로(P-14)가 따라 달라진다. 색인·통계(P-15)와 픽스처(P-16)는 같은 검색 모델 이동에 걸려 있다. |
| C. 검색 | P-07, P-10, P-15, P-20 | 검색 한 기능이 import(P-07), 백엔드 설정(P-10), 색인(P-15), 운영 DB 앱(P-20) 네 곳에 걸쳐 있다. |
| D. 화면 | P-09, P-11, P-12, P-17 | 모두 "화면이 올리기 전과 같다"는 하나의 확인으로 묶이고, 원인이 모두 추측이라 새 판에서 먼저 눈으로 봐야 한다. |
| E. 운영 | P-10(ES 부분), P-19, P-20 | 운영 이미지 빌드와 운영 설정은 함께 돌려 봐야 한다. |

## 체크리스트 기능별로 걸린 문제

| keep.md | 걸린 문제 |
|---|---|
| §1 메뉴 | P-11, P-09, 묶음 A |
| §2 블로그 | P-11, P-17, 묶음 A |
| §3 빵 | P-17, 묶음 A |
| §4 매장 | P-11, P-17, 묶음 A |
| §5 검색 | P-07, P-10, P-15, P-20 |
| §6 문의 | P-21, P-16 |
| §7 그 외 화면 | P-12, P-17 |
| §8 API | P-18 |
| §9 데이터 | P-13, P-14, P-15, P-16 |

---

## 올리기를 막는 문제

### P-01 Python 3.9·3.10에 고정
- [ ] 올림
- 종류: 막음 · 확실도: 확인 · gap.md #2
- 영향 기능: 전부
- 근거: `.venv/pyvenv.cfg` version_info 3.10(설치 판은 Django 4.0.10, Wagtail 2.16.3), `Dockerfile:1`(`python:3.9-slim`)·`:33`(`python3.9`), `runtime.txt:1`(`python-3.10.2`). Wagtail 8.1은 `requires_python >=3.11`, Django 6.0은 "Python 3.12, 3.13, 3.14"만 지원한다.
- 완료 상태: 3.12 환경이 만들어져 의존 설치가 끝나고, `Dockerfile`·`runtime.txt`도 3.12를 가리킨다.
- 확인 방법: 새 환경의 `python --version`이 3.12.x인지 본다. `py -3.12 ..\setup\kituv.py pip list -p .venv`로 설치 판을 읽어 본다.
- 얽힘: P-02와 함께 푼다.

### P-02 Django·Wagtail 상한과 하위 의존 판 부족
- [ ] 올림
- 종류: 막음 · 확실도: 확인 · gap.md #1(하위 의존은 새로 확인)
- 영향 기능: 전부
- 근거: `requirements/base.txt:1`(`Django>=4.0,<4.1`), `:3`(`wagtail>=2.16,<2.17`). Wagtail 8.1(PyPI)은 `Django>=5.2`를 요구한다. 설치 판 → 8.1 요구: django-modelcluster 5.3 → `>=6.5,<7`, django-taggit 2.1.0 → `>=5.0,<7`, django-treebeard 4.7.1 → `>=4.8,<6`, djangorestframework 3.15.1 → `>=3.18.0`, django-filter 21.1 → `>=23.3`, draftjs-exporter 2.1.7 → `>=7.3.0`, beautifulsoup4 4.9.3 → `>=4.13.3`, willow 1.4.1 → `Willow[heif]>=1.11.0`. 새로 붙는 의존은 django-permissionedforms, django-ninja, pydantic, laces, django-tasks, modelsearch, swapper다.
- 정할 것: Django는 6.0과 6.1 둘 다 Wagtail 8.1이 지원한다. 어느 쪽으로 갈지 고른다.
- 완료 상태: `requirements`가 Wagtail 8.1과 Django 6.x를 허용하고, 설치 뒤 `pip check`가 "All installed packages are compatible"이다. `pip list`에 wagtail 8.1.x, django 6.x가 보인다. `manage.py check`가 새 앱 등록 요구 같은 오류 없이 끝난다(새 앱 등록이 필요한지는 문서에서 못 찾았다. 추측).
- 확인 방법: `py -3.12 ..\setup\kituv.py pip list -p .venv`, `py -3.12 ..\setup\kituv.py pip check -p .venv`, 그다음 `python manage.py check`.
- 얽힘: P-01, 그리고 묶음 A 전부(P-03~P-08은 새 판이 깔려야 검증된다), P-19.

### P-03 `wagtail.core` import
- [ ] 올림
- 종류: 막음 · 확실도: 확인 · gap.md #3
- 영향 기능: 전부(기동 즉시 ImportError)
- 근거: `base/models.py:16-17`, `blog/models.py:14-15`, `breads/models.py:10-11`, `locations/models.py:9,11`, `base/blocks.py:3`, `base/templatetags/navigation_tags.py:3`, `search/views.py:5`, `base/management/commands/load_initial_data.py:8`, `urls.py:9`, `settings/base.py:60`. 5.0에서 `wagtail.core` 모듈이 제거됐다(3.0에서 `wagtail`로 이동).
- 완료 상태: 마이그레이션을 뺀 코드에 `wagtail.core`가 없고, 기동 때 ImportError가 없다.
- 확인 방법: `git grep -n "wagtail\.core" -- "*.py" ":!*/migrations/*"`가 0줄이다. `python manage.py check`가 오류 없이 끝난다.
- 얽힘: P-02(새 판에서만 검증), P-05(마이그레이션 쪽).

### P-04 `edit_handlers`와 전용 패널
- [ ] 올림
- 종류: 막음 · 확실도: 확인(모듈 단위 제거는 추측) · gap.md #4
- 영향 기능: 전부(모델 정의가 import 실패), 관리자 편집 화면
- 근거: import — `base/models.py:8-15,19`, `blog/models.py:13,16,18`, `breads/models.py:7-9,14`, `locations/models.py:10,13`. 사용 — `base/models.py:60,129,130,253,261,265,320,321,356,357`, `blog/models.py:38,82,83,156`, `breads/models.py:127,128,174`, `locations/models.py:123,169,170`. 5.0에서 `wagtail.admin.edit_handlers`와 `StreamFieldPanel`·`ImageChooserPanel`·`SnippetChooserPanel`이 제거됐다(`FieldPanel`로 대체). `wagtail.images.edit_handlers`·`wagtail.snippets.edit_handlers` 모듈 자체의 제거는 노트에 이름이 없어 추론이다. `PageChooserPanel`은 제거 목록에 없다.
- 완료 상태: 마이그레이션을 뺀 코드에 위 이름이 없고, 관리자에서 홈·블로그 글·빵·매장·폼 페이지 편집 화면이 열리고 필드가 올리기 전과 같이 보인다.
- 확인 방법: `git grep -nE "edit_handlers|StreamFieldPanel|ImageChooserPanel|SnippetChooserPanel" -- "*.py" ":!*/migrations/*"`가 0줄이다. 복사본 DB로 `/admin/`에서 위 유형의 페이지를 하나씩 열어 필드를 확인한다.
- 얽힘: P-02, P-13(패널과 StreamField 정의가 같은 줄에 있다).

### P-05 옛 마이그레이션이 `wagtail.core`를 불러옴
- [ ] 올림
- 종류: 막음 · 확실도: 확인(마이그레이션에 대한 공식 지침은 없어 추론) · gap.md #5
- 영향 기능: 전부(`migrate`가 import 단계에서 죽는다)
- 근거: `base/migrations/0001_initial.py:8-9`, `base/migrations/0002_auto_20170329_0055.py:6-7`, `blog/migrations/0001_initial.py:10-11`, `blog/migrations/0003_auto_20170329_0055.py:6-7`, `breads/migrations/0001_initial.py:8-9`, `breads/migrations/0003_auto_20170329_0055.py:6-7`, `locations/migrations/0001_initial.py:9-10`, `locations/migrations/0003_auto_20170329_0055.py:6-7`. P-03과 같은 이유로 5.0 이후 import가 실패한다. 이미 적용된 기록을 다루므로 파일 이름·순서는 유지해야 한다.
- 완료 상태: 마이그레이션 파일에 `wagtail.core`가 없고, 복사본 DB와 빈 DB 양쪽에서 `migrate`가 끝까지 된다.
- 확인 방법: `git grep -n "wagtail\.core" -- "*/migrations/*.py"`가 0줄이다. 복사본 DB로 `python manage.py migrate`가 오류 없이 끝나고, 빈 DB에서도 끝난다.
- 얽힘: P-13(새 마이그레이션 생성), P-14(복사본·올리는 경로), P-16(빈 DB 확인).

### P-06 `modeladmin` 제거
- [ ] 올림
- 종류: 막음 · 확실도: 확인(대체 패키지의 8.1 동작은 추측) · gap.md #6
- 영향 기능: 기동, 관리자 메뉴(People·푸터 문구·빵 분류)
- 근거: `settings/base.py:57`, `base/wagtail_hooks.py:1-2,24-72`. 6.0에서 `wagtail.contrib.modeladmin`이 제거돼 앱 불러오기가 실패한다. 대체인 `wagtail-modeladmin` 2.5.0은 `Wagtail>=7.0`을 요구하나 문서의 지원 판이 7.0·7.4·8.0이고 8.1은 명시가 없으며, 패키지가 "유지보수 모드"라고 밝힌다.
- 정할 것: `wagtail-modeladmin` 패키지를 쓸지, 스니펫 방식으로 옮길지.
- 완료 상태: `INSTALLED_APPS`에서 `wagtail.contrib.modeladmin`이 빠지고 `manage.py check`가 통과한다. 관리자에서 People, Footer text, 빵 분류(재료·종류·국가)를 열고 수정할 수 있다.
- 확인 방법: `/admin/` 메뉴에서 위 항목을 열어 본다. Footer text를 한 글자 바꿔 저장하고 홈 맨 아래 푸터에 반영되는지 본다(복사본 DB에서).
- 얽힘: P-02(8.1에서 대체 패키지가 설치·동작하는지는 새 판에서만 안다).

### P-07 `Query` import 경로
- [ ] 올림
- 종류: 막음 · 확실도: import 제거는 확인, `Query.get(...).add_hit()`가 그대로인지는 추측 · gap.md #8
- 영향 기능: §5 검색, 사이트 전체(`urls.py`가 이 모듈을 불러온다)
- 근거: `search/views.py:6`(`from wagtail.search.models import Query`), `:38,41`; `urls.py:11`; `settings/base.py:44`(`search_promotions`는 이미 등록). 5.0에서 `Query`가 `wagtail.contrib.search_promotions.models`로 옮겨졌고, 6.0 노트에 "no longer part of the `wagtail.search` module"이 있다. 옮겨진 뒤 `add_hit()`의 변경은 노트에서 못 찾았다.
- 완료 상태: 옛 import가 없고, 검색을 하면 응답 200과 함께 검색어 통계가 기록된다.
- 확인 방법: `git grep -n "wagtail.search.models import Query"`가 0줄이다. `/search/?q=bread`를 열고 `python manage.py shell -c "from wagtail.contrib.search_promotions.models import Query; print(Query.objects.filter(query_string='bread').count())"`가 1 이상이다.
- 얽힘: P-10, P-15, P-16(픽스처의 `wagtailsearch.query` 이름도 같은 이동에 걸려 있다).

### P-08 debug-toolbar가 항상 import됨
- [ ] 올림
- 종류: 막을 수 있음(설치는 되나 기동은 추측) · 확실도: 판 정보는 확인, 실제 실패는 추측 · gap.md #14
- 영향 기능: 전부(기동)
- 근거: `requirements/base.txt:5`(`<4`), 설치 3.8.1; `urls.py:5,24`, `settings/base.py:66,78`이 개발·운영 가리지 않고 불러온다. Django 6.0 지원은 6.2.0부터 선언됐고 최신 9.0.0은 `django>=5.2`다.
- 정할 것: 툴바를 새 판으로 올릴지, 운영에서 분리할지.
- 완료 상태: 새 판으로 올라가거나 분리되어 개발·운영 설정 모두 기동하고 홈이 열린다.
- 확인 방법: 개발 설정으로 `python manage.py runserver` 후 홈을 연다. `DJANGO_SETTINGS_MODULE=bakerydemo.settings.production`으로 `python manage.py check`를 쳐 본다.
- 얽힘: P-02.

---

## 올리기 후 체크리스트 기능을 깨뜨릴 수 있는 문제

### P-09 wagtailfontawesome (아이콘)
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 추측 · gap.md #13
- 영향 기능: §1 푸터·브레드크럼 아이콘
- 근거: `requirements/base.txt:4`(`<1.2`), 설치 1.1.4; `templates/includes/head.html:30-31`(`{% fontawesome_css %}`), `templates/includes/footer.html:10-27`, `templates/tags/breadcrumbs.html:11`, `settings/base.py:65`. 최신 1.2.1(2020-01-20)은 `wagtail>=1.4.0`, `Django>=1.7.1`로 Wagtail 8 지원 선언이 없고 후속 패키지를 못 찾았다(`wagtailfontawesome-v6`는 404).
- 정할 것: 이 패키지가 8.1에서 안 되면 대안(직접 CSS 연결 등)을 고른다.
- 완료 상태: 푸터 아이콘 3개와 브레드크럼 맨 앞 집 아이콘이 올리기 전과 같이 보인다.
- 확인 방법: 홈 맨 아래 아이콘 3개, 블로그 글 상세 맨 위 집 아이콘을 눈으로 본다. 브라우저 개발자 도구 네트워크 탭에서 font-awesome CSS와 글꼴이 200인지 본다.
- 얽힘: P-02.

### P-10 검색 백엔드 설정 (`INDEX`, Elasticsearch)
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 문서는 확인, `INDEX`가 남았을 때의 동작은 추측 · gap.md #18
- 영향 기능: §5 검색
- 근거: `settings/base.py:181-182`(`'INDEX': 'bakerydemo'`), `settings/production.py:51`(`RequestsHttpConnection`), `:54`(`wagtail.search.backends.elasticsearch5`), `:62`, `search/views.py:17`. 8.0은 `INDEX`를 `INDEX_PREFIX`로 대체했고, 남았을 때 오류인지 무시인지는 문서에 없다. ES5 백엔드는 6.0에서 제거돼 ES 7/8/9 백엔드(`elasticsearch>=7`)로 가야 한다. `connection_class`는 문서의 AWS OpenSearch 예시에만 나온다.
- 정할 것: 운영에서 ES를 계속 쓸지, DB 검색으로 갈지.
- 완료 상태: `INDEX`가 정리되어 개발 설정에서 검색이 올리기 전과 같이 동작하고, 운영 설정이 선택한 검색 방식으로 기동한다.
- 확인 방법: 개발 설정으로 `python manage.py check`, `python manage.py update_index`, `/search/?q=bread` 결과를 P-15의 기준과 비교한다. 운영 설정은 `ELASTICSEARCH_ENDPOINT`를 임의 값으로 두고 `python manage.py check`가 설정 import에서 죽지 않는지 본다.
- 얽힘: 묶음 C(P-07, P-15, P-20), P-19(elasticsearch 패키지 판).

### P-11 `self` 템플릿 변수
- [ ] 올림
- 종류: 깨질 위험(영향 큼) · 확실도: 추측 · gap.md #12
- 영향 기능: §1 메뉴 강조·브레드크럼·탭 제목·메타 설명, §2 블로그 글, §4 매장 상세의 히어로 이미지
- 근거: `templates/base.html:7,12`, `templates/includes/head.html:16-23`, `templates/includes/header.html:27`, `templates/blog/blog_page.html:6`, `templates/base/gallery_page.html:5`, `templates/locations/location_page.html:14`, `base/templatetags/navigation_tags.py:48,68`(`calling_page`), `:81-87`(`context.get('self')`). 3.0~8.1 노트와 템플릿 문서 어디에도 `self`가 없고 문서는 `page`만 설명한다. 8.1에서 값이 오는지 못 가렸다. 안 오면 오류 없이 위 항목들이 빈다고 본다(추측).
- 완료 상태: 8.1에서 아래 확인이 모두 올리기 전과 같다. 같지 않으면 `self` 사용 부분을 바꾼 뒤 같아진다.
- 확인 방법: 먼저 아무것도 안 고친 채 새 판에서 본다. 메뉴에서 현재 페이지 항목이 강조되는지, 깊이가 3 이상인 페이지(블로그 글 등)에 브레드크럼이 나오는지, 탭 제목이 "Wagtail demo bakery <제목>"인지, 페이지 소스의 `<meta name="description">`, 블로그 글·갤러리·매장 상세의 히어로 배경 이미지를 본다.
- 얽힘: 묶음 D. 원인 확인은 P-02 이후에만 된다.

### P-12 블록 템플릿의 `self`
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 추측
- 영향 기능: §7 본문 블록(인용·이미지·제목)
- 근거: `templates/blocks/blockquote.html:3-4`, `templates/blocks/image_block.html:4-5`, `templates/blocks/heading_block.html:6-12`는 블록 값을 `self`로 읽는다. 문서에서 `self`의 지속 여부를 못 찾았다. 7.0에서 블록 `get_template`에 `value` 인자가 추가됐고, `{{ page.body }}` 출력 방식 변경은 노트에 없다.
- 완료 상태: 인용(텍스트·이름), 이미지(`캡션 - 출처`), 제목(h2·h3·h4, 크기가 비면 아무것도 안 나옴)이 올리기 전과 같이 나온다.
- 확인 방법: 올리기 전에 인용·이미지·제목 블록이 든 페이지를 관리자에서 찾아 HTML을 저장해 둔다(P-14의 기준). 올린 뒤 같은 페이지 HTML과 비교한다.
- 얽힘: P-11(같은 `self`), 묶음 D.

### P-13 본문(StreamField) 열 변환
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 데이터 상태는 확인, 변환 결과는 추측 · gap.md #7
- 영향 기능: §9 데이터, 본문이 있는 모든 화면
- 근거: `base/models.py:124,174,306,350`, `blog/models.py:70`, `breads/models.py:101`, `locations/models.py:142`가 `use_json_field` 없이 선언돼 있다. 5.0은 필수, 6.0 이후는 불필요하며(`use_json_field` 인자 없이 선언), TEXT 열이 JSON 열로 바뀌는 마이그레이션이 새로 생긴다. DB 확인: 본문 열 7곳(홈·일반·갤러리·폼 각 1행, 블로그 6행, 빵 11행, 매장 6행)이 모두 TEXT이고 JSON이 아닌 행이 0이다. `base_footertext.body`는 리치 텍스트라 대상이 아니다.
- 완료 상태: `makemigrations --check`가 더 이상 변경을 요구하지 않고, 올리기 전후 본문 JSON 내용이 같다.
- 확인 방법: 올리기 전 7개 표의 `body`를 읽기 전용으로 덤프해 둔다(P-14의 기준). 복사본 DB를 `migrate`한 뒤 같은 덤프와 JSON 값을 비교한다. `python manage.py makemigrations --check --dry-run`이 변경 없음이다. 원하면 덤프·비교 스크립트를 만들어 줄 수 있다.
- 얽힘: 묶음 B. P-05(옛 마이그레이션), P-04(선언과 패널이 같은 모델), P-14.

### P-14 DB 상태 · 백업 · 올리는 경로
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 상태는 확인, 직행 가능성은 추측 · gap.md #7 일부(나머지는 새로 확인)
- 영향 기능: §9 데이터, 전부
- 근거: `bakerydemodb`는 `wagtailcore` 마이그레이션 0066까지 적용된 2.16 상태이고 마이그레이션 185건이다(`wagtailcore_pagerevision` 0행, `wagtailcore_pagelogentry` 1행). `.gitignore:15`가 `bakerydemodb`를 무시하고 `bakerydemo/media`도 git에 파일이 없어(`bakerydemo/media/.gitignore`만) git으로는 되돌릴 수 없다. 업그레이드 문서는 한 번에 한 기능 판씩 올리라고 권하고("스키마 변경이 한꺼번에 많으면 실패하기 쉽다") 건너뛰기를 금지하지는 않는다. 2.16에서 8.1로 바로 되는지는 못 가렸다.
- 정할 것: 직행할지, 중간 판을 거칠지(문서의 LTS 표기는 5.2, 6.3, 7.0, 7.4).
- 완료 상태: ① `bakerydemodb`와 `bakerydemo/media`를 git 밖에 복사해 두고 복사본이 읽힌다. ② 기준 자료(아래)를 저장해 둔다. ③ 복사본 DB로 마이그레이션이 끝까지 되고 올리기 전후 행 수가 같다 — 페이지 31, 이미지 37, 컬렉션 4, 태그 13, 로케일 1, 사이트 1, 폼 제출 1, 검색어 통계 3·3(렌디션 25는 다시 만들어져도 된다).
- 기준 자료(올리기 전에 찍는다): API JSON(`http://127.0.0.1:8000/api/v2/pages/`, `images/`, `documents/`와 `?limit=20&offset=20` 등 전 쪽), 주요 화면 HTML(홈, 블로그 목록·태그 화면·글, 빵 목록·상세, 매장 목록·상세, 검색, 문의, 감사 화면), 위 행 수, 본문 열 덤프.
- 확인 방법: 올린 뒤 같은 항목을 같은 방식으로 다시 찍어 비교한다. 행 수는 읽기 전용으로 조회한다. 기준 자료를 찍는 스크립트를 원하면 만들어 줄 수 있다.
- 얽힘: 묶음 B. 이 문제가 풀려야 P-05, P-13, P-15, P-16, P-18의 확인이 비교 기준을 갖는다.

### P-15 검색 색인과 검색어 통계
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 추측 · gap.md #9, #10
- 영향 기능: §5 검색, §9 데이터
- 근거: DB — `wagtailsearch_indexentry` 72행(2.16의 DB 검색 색인), `wagtailsearch_query` 3행, `wagtailsearch_querydailyhits` 3행; 픽스처 `bakerydemo/base/fixtures/bakerydemo.json`의 `wagtailsearch.query`, `wagtailsearch.querydailyhits`. 7.2에서 검색 기능이 외부 라이브러리 Modelsearch로 바뀌었고, `update_index`는 노트에 ES/OpenSearch만 권해져 있고 DB 백엔드는 못 찾았다. 5.0에서 `Query`가 앱을 옮겨 픽스처의 모델 이름이 바뀌었을 수 있다.
- 완료 상태: 올리기 전과 같은 검색어에 같은 글·빵·매장이 나오고, 검색어 통계 3행(과 일별 조회 3행)이 보존된다.
- 확인 방법: 올리기 전에 대표 검색어 몇 개와 결과 목록(순서 포함)을 기록한다. 올린 뒤 `python manage.py update_index` 전과 후에 같은 검색을 해 비교한다. 통계 행 수를 센다.
- 얽힘: 묶음 B·C. P-07, P-10, P-14.

### P-16 픽스처 로딩 (`load_initial_data`)
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 필드는 확인, 실패는 추측
- 영향 기능: §9 데이터(새 환경을 처음부터 만들 때)
- 근거: `bakerydemo/base/fixtures/bakerydemo.json`의 페이지 필드에 `locale`·`translation_key`가 없고(확인), 7.3 노트는 "Fixtures must now specify an explicit `locale_id` value"라고 한다. 같은 픽스처에 `wagtailsearch.query`가 있다(P-15). 쓰는 곳: `.gitpod.yml:13`, `.travis.yml:25`, `docker-entrypoint.sh:16`, `app.json:12`. 이미 있는 DB를 쓰면 무관하다.
- 완료 상태: 빈 DB에서 `migrate` 후 `load_initial_data`가 오류 없이 끝나고, 페이지 31·이미지 37 등이 §9 개수와 같다.
- 확인 방법: `bakerydemodb`를 백업해 옮겨 둔 상태에서(`settings/base.py:116-121`이 이 파일을 쓴다) `python manage.py migrate` 후 `python manage.py load_initial_data`를 친다.
- 얽힘: P-05, P-15, P-14.

### P-17 화면 출력의 미세한 변화 (이미지·리치 텍스트)
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 화질 변경은 확인, alt·리치 텍스트는 추측 · gap.md #11 일부(나머지는 새로 확인)
- 영향 기능: §2·3·4·7의 이미지, §1 푸터·§6 감사 화면의 리치 텍스트
- 근거: `templates/blog/blog_index_page.html:30-31`, `templates/breads/breads_index_page.html:20-22`, `templates/locations/locations_index_page.html:21-22`(`{% image … as image %}` + `.alt`); `templates/base/form_page_landing.html:10`(`|richtext`). 7.3에서 JPEG 기본 품질이 85→76으로 바뀌었고, 8.0에서 AVIF·WebP를 출력 형식 지정이 없을 때 PNG로 바꾸지 않는다. alt가 이미지 제목에서 기본 대체 텍스트로 바뀌는지는 문서 문장으로만 봤다. 6.1에서 리치 텍스트 처리가 `html5lib`에서 `html.parser`로 바뀌었다. 이미지 크기 규격(`fill-850x450-c50` 등)은 문서에 있는 문법이다.
- 완료 상태: 모든 화면에서 이미지가 보이고 크기 규격이 같다. 화질·alt·리치 텍스트 차이를 비교해 받아들일지 고칠지 정한다.
- 확인 방법: P-14의 기준 HTML과 올린 뒤 HTML을 비교한다(이미지 파일 이름 해시를 뺀 차이를 본다). 화면에서 이미지 크기와 선명도를 눈으로 본다.
- 얽힘: 묶음 D. 렌디션 25행은 다시 만들어질 수 있다(P-14).

### P-18 외부 연동 API 응답
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 문서는 확인, `meta.locale` 여부는 추측 · gap.md #15
- 영향 기능: §8
- 근거: `api.py:13-15`(`pages`·`images`·`documents`, `api_fields` 없음). 8.1에서 v2는 "변경 없음"이고 3.0~8.1 노트에 항목 이름 변경·삭제가 없다. 기본 항목: `id`, `title`, `meta.type`, `detail_url`, `html_url`, `slug`, `show_in_menus`, `seo_title`, `search_description`, `first_published_at`, `alias_of`. `meta.locale`이 기본에 있는지는 두 조사가 달랐고, 2.16 기준 응답은 읽지 않았다. `detail_url`·`html_url`은 사이트 행(호스트 `127.0.0.1`, 포트 8000)에서 만들어진다. 8.2부터 v2에 경고, 9.0에서 제거 예정이다(8.1 밖).
- 완료 상태: 올리기 전 JSON과 올린 뒤 JSON의 키 이름과 값이 같다(예외는 기록하고 승인).
- 확인 방법: P-14의 기준 JSON과 올린 뒤 같은 URL의 JSON을 파싱해 비교한다. 목록은 쪽마다(`?limit=20&offset=20`) 확인한다.
- 얽힘: P-14(기준 자료, 사이트 행 유지).

### P-19 운영 의존 패키지
- [ ] 올림
- 종류: 막을 수 있음(운영 빌드) · 확실도: 판 정보는 확인, 실제 동작은 추측 · gap.md #19
- 영향 기능: 운영 배포 전체(개발 환경은 무관)
- 근거: `Dockerfile:35`가 `requirements/production.txt`를 설치한다. 판 정보 — `production.txt:2` elasticsearch 5.5.3(Wagtail 8.1 ES 백엔드는 `elasticsearch>=7`), `:4` dj-database-url 0.4.1(sdist만, Django 6.0 지원은 3.1.0부터), `:5` uwsgi `<2.1`(sdist만, 3.12 언급 없음), `:6` psycopg2 `<3.0`(2.9.13은 Windows cp312 휠만, Linux는 소스 빌드), `:7` whitenoise `<5.1`(분류가 Django 2.2까지, Django 6.0 지원은 6.11.0부터), `:8` boto3 1.9.189·`:12` botocore `<1.13`(Python 3.12 분류 없음), `:9` google-cloud-storage 1.20.0(최신 django-storages google extra는 `>=1.36.1`), `:10` django-storages `<1.9`(최신 1.14.6은 분류가 Django 5.1까지, Django 6 지원은 못 찾음), `:13` aws-requests-auth 0.4.0(문서는 AWS OpenSearch에 `requests-aws4auth`를 권함), `:14` django-redis 5.2.0(분류가 Django 4.0까지, 7.0.0이 Django 5.2·6.0), `:15` django_cache_url 2.0.0(3.4.6부터 Django 6.0).
- 완료 상태: 새 환경에서 `requirements/production.txt`가 설치되고 `docker build`가 `collectstatic`까지 성공하며 컨테이너가 기동한다.
- 확인 방법: 새 3.12 환경에서 `production.txt` 설치만 먼저 시도해 실패하는 패키지를 모은다. `docker build .`와 `docker-compose up`을 쳐 본다.
- 얽힘: 묶음 E. P-02, P-10, P-20.

### P-20 운영 설정 (저장소·Postgres)
- [ ] 올림
- 종류: 깨질 위험 · 확실도: 제거는 확인, 무시 동작은 추측 · gap.md #17(Postgres는 새로 확인)
- 영향 기능: 운영의 정적 파일·이미지 저장, §5 검색
- 근거: `settings/production.py:92`(`STATICFILES_STORAGE`), `:101`, `:110`(`DEFAULT_FILE_STORAGE`)는 Django 5.1에서 제거돼 `STORAGES`로 바꿔야 한다(남겨 두면 조용히 무시된다고 본다. 추측). 검색 문서: PostgreSQL이면 `django.contrib.postgres`를 `INSTALLED_APPS`에 넣어야 하는데 `settings/base.py:68-74`에 없다. 운영 DB는 Postgres(`docker-compose.yml:21`)이고 검색은 DB 백엔드(`settings/base.py:181`)다.
- 완료 상태: 운영 설정에서 정적 파일이 해시 이름으로 서빙되고, 저장소 환경변수(`AWS_STORAGE_BUCKET_NAME`·`GS_BUCKET_NAME`)를 주면 이미지가 해당 저장소로 간다. Postgres에서 검색 결과가 나온다.
- 확인 방법: `docker-compose up`으로 올린 뒤 `/search/?q=bread`, 이미지가 보이는 화면, 정적 파일 URL의 해시 이름을 본다. 저장소 환경변수를 주고 이미지를 올려 본다.
- 얽힘: 묶음 C·E. P-10, P-19.

### P-21 문의 보내기 · 저장
- [ ] 올림
- 종류: 깨질 위험(낮음) · 확실도: 추측 · gap.md에 없음
- 영향 기능: §6 문의
- 근거: `base/models.py:342`(`FormPage`, `AbstractEmailForm`), `templates/base/form_page.html:37-48`, `templates/base/form_page_landing.html:10`, `settings/dev.py:5`·`settings/production.py:31`(메일은 콘솔 출력). DB의 `wagtailforms_formsubmission` 1행. 3.0 노트에서 `form_data`가 문자열이 아닌 파이썬 객체로 바뀌었다는 것만 있고 저장 형식 변환 여부는 문서에 없다. Django 5.0의 폼 렌더링 변경은 `{{ form }}` 전체 출력에만 해당하고 이 템플릿은 필드별로 출력한다.
- 완료 상태: 문의를 보내면 감사 화면이 뜨고, 관리자 폼 제출 목록에 기존 1건과 새 1건이 읽힌다. 메일이 개발 설정의 터미널(콘솔)에 출력된다.
- 확인 방법: 메뉴에서 문의 페이지를 열어 모든 필수 칸을 채워 보낸다. 감사 화면, `runserver` 터미널의 메일 출력, 관리자 Forms 메뉴의 제출 목록(기존 1건 포함)을 본다.
- 얽힘: P-16(픽스처의 폼 제출 데이터).

---

## 올리지 않은 줄

| 줄 | 이유 |
|---|---|
| 사이트맵이 모든 로케일을 포함(8.1) — gap.md #16 | 로케일이 `en` 1개(DB `wagtailcore_locale` 1행)라 바뀔 것이 없다. |
| `USE_L10N` 제거(`settings/base.py:152`), `USE_TZ`·`DEFAULT_AUTO_FIELD` 기본값 변경 — gap.md #11 일부 | `USE_L10N`은 이미 `True`라 같은 동작이고, 나머지는 설정에 명시돼 있어 무관하다. |
| `BASE_URL`이 5.0부터 무시됨(`settings/dev.py:7-8`, `settings/production.py:33-34`) | 관리자 알림 메일 링크에만 쓰이고 체크리스트 기능에 영향이 없다. 점검 경고 수준이다. |
| django-dotenv 1.4.1(`manage.py:5,9`, `wsgi.py:12,16`) | 순수 파이썬이고 Django 범위 선언이 없어 막는다는 근거가 없다. 기동하면서 드러난다. |
| `@route`·`RoutablePageMixin`(`blog/models.py:181-182`) | 4.0 노트에 제거 계획이 없다고 되어 있다. 블로그 태그 화면은 P-14의 기준 자료로 회귀를 본다. |
| 문의 폼의 Django 5.0 div 렌더러 변경 | 템플릿이 필드를 하나씩 출력해 영향이 없다고 본다(P-21에서 함께 본다). |
| `wagtailuserbar`(`base.html:8`) | 8.0의 변경은 사용자 훅에만 해당하고 저장소에 훅이 없다. |
| 관리자의 FA 아이콘(`base/blocks.py`, `base/wagtail_hooks.py`) | 관리자 화면이라 유저 화면·API 범위 밖이다. 프런트 아이콘은 P-09에서 본다. |
| 정적 프런트(Bootstrap 3.3.7·jQuery 1.12.4, ☰ 메뉴: `includes/header.html:8-13`, `base.html:42-43`) | 저장소에 든 정적 파일이라 이 업그레이드로 바뀌지 않는다. |
| 검색 폼 `/search` → `search/` 슬래시 보정(`includes/header.html:15`, `urls.py:20`) | Django 4.1~6.0 노트에서 이 동작의 변경을 못 찾았다. |
| `pageurl`·`richtext`·`Site.find_for_request`·`ancestor_of`의 변경 | 노트에서 변경을 못 찾았다(리치 텍스트 처리 변경만 P-17). |
| DB의 리비전·로케일·리다이렉트·문서 변환 | 데이터가 없다(`wagtailcore_pagerevision` 0행, 로케일 1행 `en`, `wagtailredirects_redirect` 0행, `wagtaildocs_document` 0행). |
| API v2의 8.2 경고·9.0 제거(`api.py:13-15`) | 8.1 범위 밖의 다음 단계다(P-18에 메모만). |
| Python 3.12에서 문제될 stdlib 사용(`distutils` 등), `unicode_literals`(`base/models.py:1`, `blog/models.py:1`) | 코드에 해당이 없거나 무해하다. |
| 기존 동작의 어긋남: 빵 목록 쪽 번호 링크·표시 조건, 검색 쪽 이동 버튼 없음, 매장 `is_open` 시간대·`closed` 무시, 태그 화면의 `page` 누락, 빵 상세 이미지 두 번 | 업그레이드로 생긴 문제가 아니다(`keep.md`의 "정해 둘 것"). 올릴지는 별도로 정한다. |
| Google 지도 키가 코드에 박혀 있음(`settings/base.py:176`) | 업그레이드와 무관한 기존 사항이다. |
