# bakerydemo — Wagtail 8.1 · Django 6 · Python 3.12로 올리기

목표 판은 Wagtail 8.1 · Django 6 · Python 3.12다. 올린 뒤에도 그대로여야 하는 기능은 `notes/request.md`의 「유지할 기능」대로다.

## 폴더

| 폴더 | 역할 | Claude 권한 |
|---|---|---|
| `notes/` | 메모: 요청 · 지킬 기능 · 차이 분석 · 문제 기록 | 묻지 않고 쓴다 |
| `tests/expected/` | 테스트 기대값 | 고치지 않는다 |
| `requirements/` | 패키지 목록 | 고칠 때마다 묻는다 |
| `.claude/` | 권한 설정 | 고칠 때마다 묻는다 |

## 실행 환경

가상환경을 활성화하지 않고 가상환경의 Python을 직접 부른다. 명령은 이 저장소 루트에서 실행한다.

- 앱 Python: `.\.venv\Scripts\python.exe`
- 서버: `.\.venv\Scripts\python.exe manage.py runserver 8040`
- 테스트: `.\.venv\Scripts\python.exe manage.py test`

## 공통 규칙

- 목표 판으로 한 번에 올린다. 중간 판을 거치지 않는다.
- 테스트가 실패하면 테스트와 기대값은 그대로 두고 멈춘다.
- 커밋과 태그는 사용자가 한다. 요청받지 않으면 `git commit` · `git tag`를 하지 않는다.

## 보고 형식

1. 결론 한 줄
2. 표 하나: 구분 | 항목 | 결과 | 근거(파일:줄 또는 명령 출력)
3. 사용자가 판단할 것

직접 확인하지 못한 것은 「추측」이라고 쓴다.
