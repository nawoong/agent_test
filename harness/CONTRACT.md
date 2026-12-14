# 검증 기준 — bakerydemo를 Wagtail 8.1 · Django 6 · Python 3.12로 올린다

- 검증 기준 = 올리기 전후에 바뀌면 안 되는 기능과, 「됐다」고 볼 조건의 목록이다.
- 요청: `notes/request.md` · 지킬 기능: `notes/keep.md` · 문제: `notes/problems.md` · 규칙: `CLAUDE.md`
- 기대값은 업무 규칙으로 계산한 값이 아니라 **2022년 원본이 실제로 낸 출력**이다(원본 커밋 `e6ce35a`, bakerydemo `64a1021`, 2022-04-11). 원본의 어긋남(`notes/keep.md` 「정해 둘 것」)도 그대로 정답이다. 올린 코드의 지금 출력을 기대값으로 삼지 않는다.
- 기대값 파일은 `tests/expected/`에 둔다(아직 없다). 이 폴더는 Claude가 고치지 않는다(`CLAUDE.md` 「폴더」).
- 표의 번호(K1 · E1 …)는 「기능 한 줄 → 기대값 → 테스트 → 확인 한 줄」을 잇는 고리다. K의 숫자는 `notes/keep.md`의 절 번호와 같다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 목표 · 유지할 기능 · 완료 기준 · 변경 범위 | 올리기 전(이 초안) | Claude가 쓰고 내가 읽고 승인 |
| 유지할 기능 표의 「기대값」 · 「테스트」 칸 | 기능 중심 테스트 단계(`feature-tests`) | Claude(기대값 파일은 내가 둔다) |
| 변경 범위의 고칠 파일 확정 | 문제마다 원인 분석(`analyze-cause`) | Claude(내가 읽고 판단) |

## 목표

| 항목 | 지금(원본) | 목표 | 근거 |
|---|---|---|---|
| Python | 3.10 | 3.12 | `.venv/pyvenv.cfg`, `notes/request.md` |
| Django | 4.0.10 | 6.x(6.0 또는 6.1 — 내가 정한다) | `pip list`, Wagtail 8.1은 6.0 · 6.1을 지원 |
| Wagtail | 2.16.3 | 8.1.x | `pip list`, `notes/request.md` |
| 올리는 방식 | — | 목표 판으로 한 번에(중간 판을 거치지 않는다) | `CLAUDE.md` 「공통 규칙」 |

- 유지할 기능은 올린 뒤에도 그대로여야 한다(`notes/request.md`).
- 원본 가상환경(`.venv`)과 실제 DB(`bakerydemodb`)는 올리는 동안 바뀌지 않는다. 올린 환경과 DB는 따로 둔다(「완료 기준」 E6 · E7).

## 유지할 기능

기능마다 「기대값」과 「테스트」 칸은 기능 중심 테스트 단계에 채운다. 기대값이 없는 기능은 테스트를 만들지 않고 이유를 적는다.

| 번호 | 유지할 기능 (사람이 읽는 이름) | keep.md 절 | 기대값(`tests/expected/`) | 테스트 | 걸린 문제(`notes/problems.md`) |
|---|---|---|---|---|---|
| K1 | 홈과 위 메뉴로 모든 화면에 간다. 좁은 화면에서 ☰ 단추로 메뉴가 열린다 | §1 | 아직 없음 | 아직 없음 | P-09 · P-11 |
| K2 | 블로그 글 목록의 순서가 그대로이고, 태그를 누르면 그 태그의 글만 남는다 | §2 | 아직 없음 | 아직 없음 | P-11 · P-17 |
| K3 | 빵마다 원산지와 종류가 보인다 | §3 | 아직 없음 | 아직 없음 | P-17 |
| K4 | 매장의 영업시간과 영업 상태 문구가 보인다 | §4 | 아직 없음 | 아직 없음 | P-11 · P-17 |
| K5 | 검색하면 맞는 글 · 빵 · 매장이 나온다 | §5 | 아직 없음 | 아직 없음 | P-07 · P-10 · P-15 · P-20 |
| K6 | 문의를 보내면 감사 화면이 뜬다(저장 · 메일 포함) | §6 | 아직 없음 | 아직 없음 | P-21 · P-16 |
| K7 | 그 외 화면(홈 구성 · 일반 · 갤러리 · 본문 블록 · 이미지 크기 · 사이트맵) — 요청에는 없고 체크리스트에만 있다 | §7 | 아직 없음 | 아직 없음 | P-12 · P-17 |
| K8 | `/api/v2/pages/` 응답의 항목 이름과 값이 그대로다(`images` · `documents` 포함) | §8 | 아직 없음 | 아직 없음 | P-18 |
| K9 | DB의 페이지와 이미지가 그대로다 | §9 | 아직 없음 | 아직 없음 | P-13 · P-14 · P-15 · P-16 |

- 세부 항목(블로그 목록 정렬, 빵 쪽 나누기, 매장 `is_open`, 검색 라벨 등)은 `notes/keep.md`의 해당 절이다.
- `notes/keep.md` 「정해 둘 것」의 어긋남(태그 화면의 `page` 누락, 빵 쪽 번호 링크, 검색 쪽 이동 버튼 없음, `is_open`의 시간대 무시 등)은 원본 그대로 유지하는 것이 기본이다. 고칠지는 내가 따로 정한다.

## 완료 기준 — 「됐다」

「됐다」는 아래가 모두 맞을 때만이다. 한 줄이라도 못 하면 「됐다」고 말하지 않는다. 확인하지 못한 것은 「추측」이라고 쓴다.

| 번호 | 확인 | 방법 | 통과 조건 |
|---|---|---|---|
| E1 | 목표 판이 설치됐다 | 목표 환경에서 `py -3.12 ..\setup\kituv.py pip list -p <목표 환경>`과 `pip check`(`kituv.py`는 묻고 실행) | python 3.12.x, django 6.x, wagtail 8.1.x이고 `pip check`가 호환이라고 한다 |
| E2 | 이 확인에 쓴 Python이 목표 환경의 것이다 | E3 · E4 · E5를 돌린 인터프리터 경로를 보고에 적는다 | 원본 `.venv`(Python 3.10, Django 4.0.10)로 돌린 결과는 「됐다」의 근거가 아니다 |
| E3 | 앱이 뜬다 | `manage.py check` | `System check identified no issues` |
| E4 | 마이그레이션이 더 필요하지 않다 | `manage.py makemigrations --check --dry-run` | `No changes detected`(문제 P-13을 올렸다면 그 마이그레이션만 남기고 내가 승인) |
| E5 | 테스트가 통과하고, 테스트가 실제로 있다 | `manage.py test` | 실패 0이고 `Ran N tests`의 N이 1 이상이며 유지할 기능 K1~K9 중 기대값이 있는 기능마다 1개 이상이다. 지금 N은 0이다(`Found 0 test(s)`, `OK`, 종료 코드 0). 0개로 `OK`가 나오는 것은 통과가 아니다 |
| E6 | 기대값 파일이 그대로다 | `git diff --stat <기대값을 처음 커밋한 커밋> -- tests/expected`가 비어 있고, 파일별 SHA-256이 기록과 같다 | 변경 0. 기대값을 고쳐서 통과시킨 것은 실패다 |
| E7 | 원본 DB와 원본 `.venv`가 그대로다 | `bakerydemodb`의 SHA-256과 크기를 「원본 기준 값」과 비교한다. 원본 `.venv`의 `pip list`를 「원본 기준 값」과 비교한다 | 둘 다 같다. 다르면 누가 언제 바꿨는지 찾기 전에는 「됐다」가 아니다 |
| E8 | 올린 DB가 원본과 같은 내용이다 | 복사본 DB로 마이그레이션 뒤 `notes/problems.md` P-14의 행 수를 비교한다 | 페이지 31 · 이미지 37 · 컬렉션 4 · 태그 13 · 로케일 1 · 사이트 1 · 폼 제출 1 · 검색어 통계 3 · 3(렌디션은 다시 만들어져도 된다) |
| E9 | 사람이 화면 · API로 해 본다 | `notes/problems.md`의 문제별 「확인 방법」과 P-14의 기준 자료(API JSON · 화면 HTML)를 올린 뒤와 비교 | K1~K9가 기준 자료와 같다. 내가 하기 전에 Claude는 「추측」이라고 쓴다 |
| E10 | 올린 문제마다 완료 상태가 맞다 | 문제의 「완료 상태」를 하나씩 대어 본다(`fix-issue` · `review-diff`) | 올리기로 한 문제가 모두 충족 |
| E11 | 커밋에 셋업 파일이 끼지 않는다 | 커밋 전에 내가 `git status --short`와 `git diff --cached --name-only`를 본다 | 모든 경로가 「변경 범위」의 고칠 파일 · 메모 · 문서 안에 있고 「고치지 않을 파일」과 아래 금지 경로가 없다 |

- E11의 금지 경로: `.venv*/`, `bakerydemodb`와 그 복사본, `bakerydemo/media/` 아래 파일, `bakerydemo/collect_static/`, `bakerydemo/settings/local.py`, `.env`, `.claude/settings.local.json`, `__pycache__/`, 저장소 밖 셋업(`..\setup`, `..\.tools`), `NVIDIA Corporation/`.
- 테스트가 실패하면 테스트와 기대값은 그대로 두고 멈춘다(`CLAUDE.md`). 커밋과 태그는 내가 한다.

## 변경 범위

「고칠 파일」은 올리기로 정한 문제마다 원인 분석(`notes/analysis-<문제 ID>.md`)이 확정한다. 아래는 지금 근거(`notes/problems.md`)가 가리키는 후보다. `requirements/`와 `.claude/`는 고칠 때마다 묻는다(`CLAUDE.md`).

### 고칠 파일 (후보 — 문제를 올릴 때 확정)

| 경로 | 문제 | 근거 |
|---|---|---|
| `requirements/base.txt` · `requirements/production.txt` | P-02 · P-08 · P-09 · P-19 | `requirements/base.txt:1,3,5`, `requirements/production.txt:2-15` |
| `Dockerfile` · `runtime.txt` | P-01 · P-19 | `Dockerfile:1,33`, `runtime.txt:1` |
| `bakerydemo/base/models.py` · `bakerydemo/blog/models.py` · `bakerydemo/breads/models.py` · `bakerydemo/locations/models.py` · `bakerydemo/base/blocks.py` | P-03 · P-04 · P-13 | `base/models.py:8-19`, `blog/models.py:13-18`, `breads/models.py:7-14`, `locations/models.py:9-13`, `base/blocks.py:3` |
| `bakerydemo/*/migrations/*.py` | P-05 · P-13 | `notes/problems.md` P-05의 목록 |
| `bakerydemo/base/wagtail_hooks.py` | P-06 | `wagtail_hooks.py:1-2,24-72` |
| `bakerydemo/search/views.py` · `bakerydemo/urls.py` | P-03 · P-07 · P-08 | `search/views.py:5,6`, `urls.py:5,9,24` |
| `bakerydemo/settings/base.py` · `bakerydemo/settings/production.py` | P-10 · P-20 · P-03 | `base.py:57,60,66,78,181-182`, `production.py:51,54,92,101,110` |
| `bakerydemo/base/templatetags/navigation_tags.py` · `bakerydemo/base/management/commands/load_initial_data.py` | P-03 · P-11 | `navigation_tags.py:3,48,68,81-87`, `load_initial_data.py:8` |
| `bakerydemo/templates/**` | P-11 · P-12 · P-17 · P-09 — `self` · 이미지 · 아이콘이 실제로 깨질 때만 | `notes/problems.md` P-11 · P-12의 근거 줄 |
| `.travis.yml` · `.gitpod.yml` · `Procfile` · `docker-entrypoint.sh` | 빌드 · 배포 — 올리기로 한 문제가 요구할 때만 | `.travis.yml:22-25`, `.gitpod.yml:11` |

### 고치지 않을 파일

| 경로 | 이유 | 근거 |
|---|---|---|
| `tests/expected/**` | 원본이 낸 출력이 기대값이다 | `CLAUDE.md` 「폴더」, `.claude/settings.json` deny |
| `harness/CONTRACT.md` | 기대값과 같이 베이스라인이다. 내가 승인한 뒤에는 내가 고친다 | 이 문서 |
| 원본 `.venv/` | 원본이 실제로 돌았던 환경이다(E7) | `.venv/pyvenv.cfg`, 「완료 기준」 E7 |
| `bakerydemodb` | 실제 DB다(E7). 작업은 복사본에서 한다 | `settings/base.py:116-121` |
| `bakerydemo/media/**` | 실제 이미지 파일이다 | `bakerydemo/media/.gitignore` |
| `bakerydemo/base/fixtures/**` | 원본 데이터다. P-16을 올릴 때만 내가 정한다 | `bakerydemo/base/fixtures/bakerydemo.json` |
| `bakerydemo/static/**` | ☰ 메뉴(Bootstrap 3 · jQuery)와 CSS · 글꼴이 패키지 밖에 있다. 업그레이드로 바뀌지 않는다 | `templates/base.html:42-43` |
| `.claude/` · `CLAUDE.md` · `.gitignore` · `.gitattributes` | 설정과 규칙이다. 바꿀 때마다 내가 정한다 | `CLAUDE.md` 「폴더」 |
| `notes/**` | 메모다. 묻지 않고 쓴다(고치지 않는 것이 아니라 코드가 아님) | `CLAUDE.md` 「폴더」 |
| 저장소 밖(`..\setup`, `..\.tools`) | 셋업이다. 이 저장소의 일이 아니다 | `git rev-parse --show-toplevel` = `bakerydemo` |

## 하지 말 것

- 기대값(`tests/expected/`)과 이 문서를 베이스라인 뒤에 고치지 않는다. 테스트가 실패하면 테스트와 기대값을 두고 멈춘다.
- 원본 `.venv`와 실제 DB `bakerydemodb`를 바꾸지 않는다.
- `git commit` · `git tag` · `git push`를 하지 않는다. 커밋과 태그는 내가 한다.

## 원본 기준 값 (이 문서를 쓴 시점, 2026-12-14)

- 원본 커밋: `e6ce35a`(레거시 시작, bakerydemo `64a1021`, 2022-04-11)
- `bakerydemodb`: SHA-256 `e1f49c2c3f5dcd683d41c68c6d488fcea39f113b7d7feab3ada5f05563e8c1cc`, 1,232,896바이트(파일 수정 시각이 저장소 파일보다 늦어 원본 체크아웃 그대로는 아니다. 이 해시가 「원본」의 기준이다)
- 원본 `.venv`: Python 3.10(`.venv/pyvenv.cfg`), `pip list` 38줄

```text
anyascii 0.3.3
asgiref 3.12.1
beautifulsoup4 4.9.3
certifi 2026.11.20
charset-normalizer 3.5.3
django 4.0.10
django-debug-toolbar 3.8.1
django-dotenv 1.4.1
django-filter 21.1
django-modelcluster 5.3
django-taggit 2.1.0
django-treebeard 4.7.1
djangorestframework 3.15.1
draftjs-exporter 2.1.7
et-xmlfile 2.0.0
html5lib 1.1
idna 3.21
l18n 2021.3
openpyxl 3.1.5
pillow 9.5.0
pytz 2026.6
requests 2.34.2
setuptools 81.0.0
six 1.17.0
soupsieve 2.10
sqlparse 0.6.1
tablib 3.10.0
telepath 0.3.1
typing-extensions 4.16.0
tzdata 2026.6
urllib3 2.8.0
wagtail 2.16.3
wagtailfontawesome 1.1.4
webencodings 0.6.1
willow 1.4.1
xlrd 2.0.2
xlsxwriter 3.3.5
xlwt 1.3.0
```
