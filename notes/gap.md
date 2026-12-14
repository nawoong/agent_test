# 올리기 막는 것 · 깨질 수 있는 기능 (Wagtail 8.1 · Django 6 · Python 3.12)

경로는 `bakerydemo/bakerydemo/` 아래 기준이다(`requirements/`, `Dockerfile`, `runtime.txt`는 저장소 루트).

공식 문서로 확인한 사실:
- Wagtail 8.1은 Django 5.2·6.0·6.1과 Python 3.11~3.15를 지원한다. Django 6, Python 3.12 조합은 가능하다.
- Django 6은 Python 3.12 이상이 필요하다.
- Wagtail 5.0이 `wagtail.core`, `edit_handlers`, `*ChooserPanel`, `StreamFieldPanel`을 제거했다.
- Wagtail 6.0이 `modeladmin`과 Elasticsearch 5·6 백엔드를 제거했다.

## 올리기를 막는 것 (그대로는 설치나 기동이 안 됨)

| # | 항목 | 근거 | 왜 막히나 |
|---|---|---|---|
| 1 | 버전 상한 고정 | `requirements/base.txt:1`(Django<4.1), `:3`(wagtail<2.17), `:5`(debug-toolbar<4) | 목표 버전이 설치되지 않는다. |
| 2 | Python 3.9·3.10 고정 | `Dockerfile:1`, `Dockerfile:33`, `runtime.txt:1` | Django 6은 Python 3.12 이상이 필요하다. |
| 3 | `wagtail.core` import | `base/models.py:16-17`, `blog/models.py:14-15`, `breads/models.py:10-11`, `locations/models.py:9,11`, `base/blocks.py:3`, `base/templatetags/navigation_tags.py:3`, `search/views.py:5`, `base/management/commands/load_initial_data.py:8`, `urls.py:9`, `settings/base.py:60` | 5.0에서 모듈이 사라져 기동 시 ImportError가 난다. |
| 4 | `edit_handlers`와 전용 패널 | `base/models.py:8-19`(import), `:60,129,130,253,257,261,265,269,273,277,320,321,356,357`(사용), `blog/models.py:13,16,18,38,82,83,156`, `breads/models.py:7,14,127,128,174`, `locations/models.py:10,13,123,169,170` | `StreamFieldPanel`, `ImageChooserPanel`, `SnippetChooserPanel`이 5.0에서 제거됐다. `FieldPanel`로 바꿔야 한다. `PageChooserPanel`은 제거 목록에 없다. |
| 5 | 옛 마이그레이션이 `wagtail.core`를 import | `base/migrations/0001_initial.py:8-9`, `base/migrations/0002_auto_20170329_0055.py:6-7`, `blog/migrations/0001_initial.py:10-11`, `blog/migrations/0003_auto_20170329_0055.py:6-7`, `breads/migrations/0001_initial.py:8-9`, `breads/migrations/0003_auto_20170329_0055.py:6-7`, `locations/migrations/0001_initial.py:9-10`, `locations/migrations/0003_auto_20170329_0055.py:6-7` | 3번과 같은 이유로 `migrate`가 import 단계에서 죽는다. 이미 적용된 기록을 고치는 일이라 데이터 쪽 부담도 있다. |
| 6 | `modeladmin` | `settings/base.py:57`, `base/wagtail_hooks.py:1-2`, `base/wagtail_hooks.py:24-72` | 6.0에서 제거돼 INSTALLED_APPS 단계에서 기동이 실패한다. `wagtail-modeladmin` 패키지를 쓰거나 스니펫 방식으로 옮겨야 한다. |

## 올리면 깨질 수 있는 기능

| # | 영향받는 기능 | 근거 | 무엇이 어떻게 | 확실도 |
|---|---|---|---|---|
| 7 | 데이터: 본문(StreamField) 저장 형식 | `base/models.py:124,174,306,350`, `blog/models.py:70`, `breads/models.py:101`, `locations/models.py:142`(`use_json_field` 없음); DB는 `settings/base.py:116-121`의 `bakerydemodb` | 2.16 때의 텍스트 열이 JSON 열로 바뀐다. 문서에는 3.0 때의 "`use_json_field=True`를 넣고 makemigrations·migrate" 절차뿐이고, 별도 변환 도구는 없다. 문서는 한 단계씩 올리라고 권한다(금지는 아님). 실제 DB의 본문이 그대로인지는 올린 뒤 비교해야 안다. | 문서로 확인 |
| 8 | 검색, 그리고 `/search/` 전체 | `search/views.py:6`(`from wagtail.search.models import Query`), `search/views.py:38,41`; `urls.py:11` | 5.0에서 `Query`가 `search_promotions`로 옮겨졌다. 옛 import는 "당분간 경고와 함께 동작"한다고만 되어 있고, 8.x에서 아직 되는지는 확인하지 못했다. 안 되면 `urls.py`가 이 모듈을 불러오므로 사이트 전체가 안 뜬다. | 8.x 여부 미확인 |
| 9 | 검색어 통계 데이터 | `bakerydemo.json`의 `wagtailsearch.query` 3행, `wagtailsearch.querydailyhits` 3행; `settings/base.py:44` | `Query`가 `search_promotions`로 옮겨졌다. 픽스처의 모델 이름과 DB 테이블이 그대로인지 확인이 필요하다. | 미확인 |
| 10 | 검색 색인 | `settings/base.py:179-185`, `base/management/commands/load_initial_data.py:42` | 색인 테이블은 새로 만들어야 할 수 있다. 안 만들면 검색 결과가 비어 보인다. | 일반 지식 |
| 11 | 매장 영업 상태, 날짜 표시 | `locations/models.py:185-197`, `templates/blog/blog_index_page.html:39` | 시간대 처리를 건드릴 일은 없다. 다만 Django 6에서 `USE_L10N`이 사라져(`settings/base.py:152`) 날짜 표기가 바뀌었는지 확인이 필요하다. 지금은 `USE_L10N=True`라 같은 동작일 가능성이 높다. | 낮음 |
| 12 | 메뉴 강조, 브레드크럼, 제목 | `base/templatetags/navigation_tags.py:64`(`calling_page=self`), `:79-103`, `templates/base.html:7,12`, `templates/includes/head.html:16-23`, `templates/blog/blog_page.html:6`, `templates/base/gallery_page.html:5`, `templates/locations/location_page.html:14` | 템플릿 변수 `self`에 의존한다. 확인한 문서에 `self`의 제거 시점이 없어 8.1에서 되는지 알 수 없다. 안 되면 메뉴 강조, 브레드크럼, 탭 제목이 비고, 블로그 상세와 갤러리·매장 상세 페이지의 히어로 이미지도 안 나올 수 있다. | 미확인, 영향 큼 |
| 13 | 푸터·브레드크럼 아이콘 | `templates/includes/head.html:30-31`, `settings/base.py:65`, `requirements/base.txt:4` | `wagtailfontawesome`이 1.1.x로 묶여 있다. Wagtail 8에서 되는지 확인하지 못했다. 사이트의 "아이콘 로고" 자체가 이 패키지에 걸려 있다. | 미확인 |
| 14 | 디버그 툴바가 항상 켜짐 | `urls.py:5,24`, `settings/base.py:66,78`, `requirements/base.txt:5` | 3.x 툴바는 Django 6 지원이 불확실하다. 개발 전용이 아니라 import를 무조건 한다. 설치만 어긋나도 `urls.py`가 깨진다. | 일반 지식 |
| 15 | 외부 연동 API 응답 | `api.py:13-15` | 8.1의 v2 API는 "변경 없음"이라고 공식 문서에 있다. `meta.type`, `detail_url`, `html_url` 등의 이름 변경 기록도 못 찾았다. 8.2부터 경고가 뜨고 9.0에서 제거 예정이다. 지금은 안전해 보여도 올리기 전후 응답을 비교해야 한다. | 문서로 확인 |
| 16 | 사이트맵 | `urls.py:22`, `settings/base.py:189` | 8.1부터 i18n이 켜져 있으면 모든 로케일의 페이지가 사이트맵에 들어간다. 로케일이 en 하나뿐이면 변화가 없다. | 문서로 확인 |

## 운영(production) 쪽에서 깨질 수 있는 것
개발 환경에서는 안 드러난다.

| # | 항목 | 근거 | 영향 |
|---|---|---|---|
| 17 | 파일 저장소 설정이 무시됨 | `settings/production.py:92`(`STATICFILES_STORAGE`), `:101`, `:110`(`DEFAULT_FILE_STORAGE`) | Django 5.1에서 이 설정들이 제거돼 `STORAGES`로 바꿔야 한다. 그대로 두면 오류 없이 무시되어 S3·GCS 대신 로컬 디스크를 쓰게 되고, 정적 파일 해시 이름도 풀린다. |
| 18 | Elasticsearch 5 | `settings/production.py:47,52-53`, `requirements/production.txt:2` | 6.0에서 백엔드가 제거됐다. ES 7·8로 올리거나 DB 검색으로 가야 한다. `search/views.py:23` 분기도 같이 본다. |
| 19 | 낡은 고정 의존성 | `requirements/production.txt:4,6,7,8,9,10,12,13` | `dj-database-url 0.4`, `psycopg2`, `whitenoise 5.0`, `boto3 1.9.189`, `google-cloud-storage 1.20`, `django-storages 1.8`, `botocore 1.12`, `aws-requests-auth 0.4`가 Python 3.12·Django 6에서 설치되거나 동작하는지 확인하지 못했다. 낡은 핀이라 대부분 올려야 할 것으로 보인다. |

## 문제가 되지 않는 것으로 확인된 것
- Python 3.12에서 문제가 될 `distutils`, `unicode_literals` 폐기 등은 코드에 없다. `from __future__ import unicode_literals`는 `base/models.py:1`, `blog/models.py:1`에 있지만 무해하다.
- 폼 빌더 `clean_name` 선행 조건: 3.0은 2.10~2.16에서 먼저 마이그레이션하라고 한다. 저장소에 `base/migrations/0005_formfield_clean_name.py`가 있어 충족한다.
- `RoutablePageMixin`, `AbstractEmailForm`, `search_promotions` 앱, 사이트맵 뷰는 8.x에도 있다.
- `DEFAULT_AUTO_FIELD`는 `settings/base.py:91`에서 명시되어 있어 Django 6의 기본값 변경과 무관하다.

## 확인하지 못한 것 (올리기 전에 실제로 돌려 봐야 함)
- `self` 템플릿 변수(12번), `Query` 옛 import(8번), `wagtailfontawesome`(13번), 낡은 운영 의존성(19번)은 문서로 못 가렸다.
- 실제 `bakerydemodb`를 열어 보지는 않았다. 리다이렉트·로케일 행과 본문 JSON 변환 결과는 올린 뒤 비교해야 한다.
- 올리기 전에 `bakerydemodb`와 `bakerydemo/media`를 백업하고 `/api/v2/` 응답과 주요 화면을 저장해 둔다.

## 출처
- https://docs.wagtail.org/en/latest/releases/8.1.html
- https://docs.wagtail.org/en/latest/releases/8.0.html
- https://docs.wagtail.org/en/latest/releases/6.0.html
- https://docs.wagtail.org/en/latest/releases/5.0.html
- https://docs.wagtail.org/en/latest/releases/3.0.html
- https://docs.wagtail.org/en/latest/releases/upgrading.html
