#  NotiCatch - 놓치는 학교 공지가 없도록

> 흩어진 학교 공지를 한곳에 모으고, 내가 구독한 키워드가 들어간 공지만 골라 알려주는 오픈소스 서비스

| 항목 | 내용 |
|---|---|
| 과목 | OSS기반SW프로그래밍 |
| 작성자 | 김지호 (2243577) · [@03jiho](https://github.com/03jiho) |
| 라이선스 | MIT |
| 상태 | 설계·협업 체계 구축 중 (6주차 기준, 기능 구현 전) |

---

## 1. 문제 정의

### 누가, 언제, 무엇 때문에 불편한가

- **누가:** 재학생, 특히 장학금·수강신청·교환학생·채용 정보를 챙겨야 하는 학생
- **언제:** 마감이 있는 공지가 올라왔는데, 그 공지를 며칠 뒤에야(또는 마감 후에) 알게 될 때
- **왜:** 공지가 **학교 홈페이지, 단과대·학과 게시판, LMS, 학생지원 사이트** 등 여러 곳에 흩어져 있어서, 매일 모든 사이트를 직접 확인하지 않으면 놓치기 쉽다.

### 기존 방법의 한계

| 기존 방법 | 한계 |
|---|---|
| 각 사이트 직접 방문 | 매일 여러 곳을 확인해야 하고, 대부분은 나와 상관없는 공지 |
| 학교 앱 / 카톡 채널 | 전체 공지를 다 보내거나, 일부 게시판만 다룸 → 알림 피로 |
| 친구·단톡방 전달 | 운에 의존, 늦게 전달됨 |

### 사용자 검증 계획

- 2~3주차에 재학생 **5명 이상 인터뷰**와 간단한 설문(Google Form)을 진행한다.
  - 질문 예: "최근 한 학기 동안 마감을 놓친 공지가 있었나?", "공지를 주로 어디서 확인하나?", "어떤 키워드를 받고 싶나?"
- 결과를 `docs/user-research.md`에 정리하고, 기능 우선순위에 반영한다.

---

## 2. 핵심 기능 (3개)

### ① 통합 공지 수집 (플러그인형 크롤러)
- 여러 게시판의 공지를 주기적으로 수집해서 **한 화면 타임라인**으로 보여준다.
- 게시판마다 크롤러를 **플러그인 파일 하나**로 분리한다.
  → 다른 학과·학교 학생도 `crawlers/` 폴더에 파일 하나만 추가하면 기여할 수 있다. *(OSS 기여 구조)*

### ② 키워드 구독 & 알림
- 사용자가 `장학`, `근로`, `교환학생`, `인턴` 같은 키워드와 관심 게시판을 등록한다.
- 키워드에 맞는 새 공지가 올라오면 **이메일 / 웹 푸시**로 바로 알린다.
- 제외 키워드(예: `대학원`)를 지원해서 알림 피로를 줄인다.

### ③ 마감일 추출 & 캘린더 연동
- 공지 본문에서 신청 기간과 마감일을 자동으로 추출한다(정규식 → 추후 개선).
- 구독한 공지의 마감일을 **.ics 캘린더 구독 링크**로 제공한다 → Google·Apple 캘린더에 자동 반영된다.
- 마감 D-3, D-1 리마인드 알림을 보낸다.

---

## 3. 기술 스택

| 영역 | 기술 | 선택 이유 |
|---|---|---|
| 크롤러 | Python, requests, BeautifulSoup | 게시판 HTML 파싱에 가볍고 익숙함 |
| 백엔드 API | FastAPI | 빠른 개발, 자동 API 문서(Swagger) |
| DB | SQLite → PostgreSQL | 개발은 간단하게, 배포 시 확장 |
| 스케줄링 | GitHub Actions (cron) / APScheduler | 서버 없이 주기 크롤링 가능 |
| 프론트엔드 | Next.js (TypeScript) | 기존 개발 경험 활용, Vercel 배포 |
| 알림 | 이메일(SMTP), Web Push | 별도 앱 설치 없이 알림 |
| 협업·품질 | GitHub Issues/Projects, PR 리뷰, pytest, GitHub Actions CI | OSS 개발 프로세스 실습 |

---

## 4. 시스템 구조 (초안)

```
[학교 홈페이지] [학과 게시판] [LMS] ...
        │  (crawlers/ 플러그인)
        ▼
  수집기 (GitHub Actions cron, 30분 간격)
        │
        ▼
  DB (공지 · 사용자 · 구독 키워드)
        │
  ┌─────┴──────────┐
  ▼                ▼
FastAPI          알림 매처 ──▶ 이메일 / 웹 푸시
  │                └────────▶ .ics 캘린더 피드
  ▼
Next.js 웹 (타임라인 · 구독 설정)
```

---

## 5. 16주 마일스톤 (초안)

| 주차 | 단계 | 목표 / 산출물 |
|---|---|---|
| 1 | 환경 설정 | Git/GitHub·SSH 설정, 저장소 생성, 프로젝트 제안서(본 문서) |
| 2 | 사용자 조사 | 인터뷰·설문 진행, 대상 게시판 목록과 크롤링 가능 여부(robots.txt) 확인 |
| 3 | 요구사항 | 사용자 스토리, GitHub Issues·Projects 보드 구성, 라이선스·CONTRIBUTING.md |
| 4 | 설계 | DB 스키마, API 명세, 크롤러 플러그인 인터페이스 정의 |
| 5 | 크롤러 v1 | 게시판 2곳 크롤러 + 중복 제거 + 단위 테스트 |
| 6 | 백엔드 v1 | FastAPI 공지 조회 API, GitHub Actions 주기 수집 |
| 7 | 프론트 v1 | Next.js 통합 공지 타임라인, 검색 |
| 8 | **중간 점검** | MVP 데모(기능 ①), 중간 발표 |
| 9 | 구독 | 회원(이메일) 등록, 키워드·제외 키워드·게시판 구독 |
| 10 | 알림 | 키워드 매칭 → 이메일 알림, 알림 로그 |
| 11 | 웹 푸시 | Web Push 알림, 알림 설정 화면 |
| 12 | 마감일 | 마감일 추출, .ics 캘린더 피드, D-1·D-3 리마인드 |
| 13 | 확장·기여 | 크롤러 5곳 이상으로 확장, 외부 기여 가이드·이슈 템플릿 |
| 14 | 사용자 테스트 | 재학생 베타 테스트(5명 이상), 피드백 반영 |
| 15 | 안정화 | 버그 수정, 테스트 커버리지, 문서화, 배포 |
| 16 | **최종 발표** | 최종 데모, 회고, v1.0 릴리스 태그 |

> 2학기로 이어서 진행한다면: 다른 학교 플러그인 지원, 공지 요약(LLM), 모바일 PWA를 추가할 계획이다.

---

## 6. 오픈소스 운영 계획

- **라이선스:** MIT
- **기여 방법:** `CONTRIBUTING.md`에 크롤러 플러그인 추가 방법을 단계별로 안내하고, `good first issue` 라벨을 운영한다.
- **브랜치 전략:** `main`(배포) / `feat/*` → PR → 리뷰 후 병합
- **윤리·법적 고려:** robots.txt와 이용약관을 준수하고, 요청 간격을 제한하며, 공지는 원문 링크 중심으로 제공한다(본문 전체 재배포 X).

---

## 7. 1주차 개발 환경 설정 기록

- [x] GitHub 계정 확인 (`03jiho`)
- [x] 저장소 생성 (MIT 라이선스) 및 제안서 첫 커밋
- [x] Git 설치 및 사용자 정보 설정 (`git config --global user.name / user.email`)
- [x] SSH 키 생성(ed25519) 및 GitHub 등록, `ssh -T git@github.com` 인증 확인
- [x] SSH로 clone → 로컬 커밋 & 푸시

---

## 8. 2주차: DORA 메트릭 자동 수집

GitHub Actions로 DORA 4대 지표를 자동으로 모으고, 대시보드와 주간 보고서로 보여준다.

- **대시보드:** https://03jiho.github.io/noticatch/ (샘플 시안: [`?demo=1`](https://03jiho.github.io/noticatch/?demo=1))
- **최신 주간 보고서:** [`reports/LATEST.md`](reports/LATEST.md) · **원본 JSON:** [`metrics/dora-latest.json`](metrics/dora-latest.json)

### 구성

| 파일 | 역할 |
|---|---|
| [`.github/workflows/deploy-pages.yml`](.github/workflows/deploy-pages.yml) | `main`에 push되면 대시보드를 GitHub Pages로 배포. DORA에서 말하는 "배포"의 기준 |
| [`.github/workflows/dora-metrics.yml`](.github/workflows/dora-metrics.yml) | 매주 월요일 09:00(KST), 배포 직후, incident 이슈 종료 시 지표 수집 → JSON 아티팩트 업로드 → 보고서·README 자동 커밋 |
| [`scripts/dora_metrics.py`](scripts/dora_metrics.py) | GitHub REST API로 배포 기록·커밋·이슈를 읽어 지표 계산 (표준 라이브러리만 사용) |
| [`dashboard/index.html`](dashboard/index.html) | Chart.js 대시보드. 최신 JSON을 읽어서 그림 |

### 지표 정의

| 지표 | 이 저장소에서의 계산 방법 |
|---|---|
| Deployment Frequency | 최근 30일 동안 `Deploy` 워크플로우가 `main`에서 성공한 횟수 (주당 환산) |
| Lead Time for Changes | 배포에 새로 포함된 각 커밋의 커밋 시각 → 배포 완료 시각, 중앙값 |
| Change Failure Rate | 실패한 배포 / 전체 배포 (취소된 실행 제외) |
| MTTR | ① 실패한 배포 → 다음 성공 배포, ② `incident` 라벨 이슈 open → close, 둘을 합친 중앙값 |

등급(Elite/High/Medium/Low)은 DORA 보고서의 구간을 단순화한 참고용이다. 자동 갱신 커밋(`[skip ci]`)은 리드타임 계산에서 뺀다.

### 현재 지표 (자동 갱신)

<!-- DORA:START -->
_마지막 자동 갱신: 2026-12-08 15:18 KST · [주간 보고서](reports/weekly/2026-W50.md) · [JSON](metrics/dora-latest.json)_

| 지표 | 최근 30일 | 등급(참고) |
|---|---|---|
| Deployment Frequency | 26회 (주 6.07회) | High |
| Lead Time for Changes | 4분 (중앙값, n=58) | Elite |
| Change Failure Rate | 10% (3/29) | Elite |
| MTTR | 21분 (중앙값, n=2) | Elite |
<!-- DORA:END -->

### 대시보드

샘플 시안 (가상의 배포 기록으로 수집 스크립트를 돌린 결과. 실제 데이터가 쌓이기 전 화면 구성을 보여주기 위한 용도):

![DORA 대시보드 샘플 시안](docs/images/dashboard-sample.png)

실제 데이터 (2026-10-04 첫 배포 직후, 배포 1회라 지표는 아직 의미 있는 수준이 아님):

![DORA 대시보드 실제 데이터](docs/images/dashboard-live.jpg)

---

## 9. 3주차: GitHub Projects 계획·추적 체계

- **칸반 보드:** [NotiCatch Roadmap (GitHub Project)](https://github.com/users/03jiho/projects/1) · 컬럼 `Backlog → To Do → In Progress → Review → Done`
- **이슈:** [백로그 17개](https://github.com/03jiho/noticatch/issues) · **마일스톤:** [Sprint 1, Sprint 2](https://github.com/03jiho/noticatch/milestones) · **라벨:** [라벨 체계](https://github.com/03jiho/noticatch/labels)

### 구성

| 항목 | 내용 | 파일 |
|---|---|---|
| 이슈 템플릿 | Bug / Feature (Issue Forms, 라벨 자동 지정) | [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE) |
| PR 템플릿 | 관련 이슈, 변경 내용, 체크리스트 | [`.github/pull_request_template.md`](.github/pull_request_template.md) |
| 라벨 체계 | `type:` 6종 / `area:` 5종 / `priority:` P0~P2 / `size:` 1·2·3·5·8 (스토리 포인트) | [`project/labels.yml`](project/labels.yml) |
| 마일스톤 | Sprint 1 · 요구사항·설계 (10/04~10/17), Sprint 2 · 크롤러·API v1 (10/18~10/31) | [`project/backlog.yml`](project/backlog.yml) |
| 백로그 | 이슈 17개 (Sprint 1: 9, Sprint 2: 6, 미정: 2), 모두 완료 조건 포함 | [`project/backlog.yml`](project/backlog.yml) |
| 자동 생성 | 위 YAML을 읽어 라벨·마일스톤·이슈를 만드는 워크플로우 (재실행해도 중복 없음) | [`bootstrap-backlog.yml`](.github/workflows/bootstrap-backlog.yml) |

라벨·백로그를 코드(YAML)로 관리해서, 다른 학과나 학교에서 포크해도 같은 체계를 한 번에 만들 수 있게 했다.

### 스프린트 운영 규칙

1. 스프린트는 2주, 마일스톤 하나가 스프린트 하나다.
2. 스프린트 계획 때 이슈를 `Backlog` → `To Do`로 옮기고 마일스톤을 지정한다.
3. 작업을 시작하면 본인을 Assignee로 지정하고 `In Progress`로 옮긴다. (Cycle Time 시작 시점)
4. PR을 올리면 `Review`, 이슈가 닫히면 `Done`으로 자동 이동한다.
5. 스토리 포인트는 `size:` 라벨로 붙인다. 8은 너무 크니 쪼갠다.

### 스프린트 분석 (선택 과제)

[`sprint-metrics.yml`](.github/workflows/sprint-metrics.yml) 이 이슈가 닫히거나 라벨·마일스톤이 바뀔 때, 그리고 매일 00:00(KST)에 [`scripts/sprint_metrics.py`](scripts/sprint_metrics.py) 를 실행해 아래 표와 차트를 갱신한다. 결과 JSON은 아티팩트로도 올라간다.

- **Velocity**: 스프린트 안에서 닫힌 이슈의 스토리 포인트 합 (계획 대비 완료)
- **Burndown**: 스프린트 시작일부터 날짜별 남은 포인트와 이상적인 감소선
- **Cycle Time**: 담당자 지정(작업 시작) → 이슈 종료

<!-- SPRINT:START -->
_마지막 자동 갱신: 2026-12-08 12:54 KST · [분석 보고서](reports/sprint/LATEST.md) · [JSON](metrics/sprint-latest.json)_

| 스프린트 | 기간 | 상태 | 이슈 (완료/전체) | 포인트 (완료/계획) | Cycle Time 중앙값 |
|---|---|---|---|---|---|
| Sprint 1 · 요구사항·설계 | 2026-10-04 ~ 2026-10-17 | 종료 | 1/9 | 1/19 | 0.1시간 |
| Sprint 2 · 크롤러·API v1 | 2026-10-18 ~ 2026-10-31 | 종료 | 1/6 | 2/19 | 35.8일 |
| Sprint 6 · 실험 운영 (13주차) | 2026-11-26 ~ 2026-12-09 | 진행 중 | 1/5 | 2/16 | 0.0시간 |

Velocity **1.5 pts** (완료된 스프린트 평균) · Cycle Time 중앙값 **0.1시간** (n=3)

![Burndown](docs/images/burndown.png)

![Velocity](docs/images/velocity.png)
<!-- SPRINT:END -->


### 정보 검증

- SSH 연결은 `ssh -T git@github.com` 실행 결과(`Hi 03jiho! You've successfully authenticated`)로 확인했다.
- 푸시 결과는 GitHub 커밋 기록에서 확인했다.
- 제안서에 들어간 기술 스택과 일정은 AI가 만든 초안이므로, 실제 구현 가능성과 학교 게시판의 크롤링 허용 여부(robots.txt·이용약관)는 2주차 사용자 조사 단계에서 직접 확인할 예정이다.
- 문제정의에 실제 사용자 수치는 넣지 않았다. 근거 데이터는 인터뷰·설문 결과로 채울 예정이다.

---

## 10. 6주차: 오픈소스 기본 구조

공개 저장소에 외부 기여자가 필요로 하는 기본 문서를 갖췄다.

| 파일 | 역할 |
|---|---|
| [`LICENSE`](LICENSE) | MIT 라이선스. 사용·수정·재배포가 자유롭고 저작권 고지만 유지하면 된다 |
| [`README.md`](README.md) | 문제 정의, 핵심 기능, 구조, 마일스톤, 주차별 기록 (이 문서) |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | 기여 방법: 개발 환경, 브랜치·커밋·PR 규칙, 리뷰 태그(`[MUST]`/`[SHOULD]`), 크롤러 기여 규칙 |
| [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) | 행동강령 (Contributor Covenant 2.0 기반, 신고 창구 포함) |

함께 쓰는 협업 도구:

- [Issue 템플릿](.github/ISSUE_TEMPLATE) · [PR 템플릿](.github/pull_request_template.md) · [`good first issue` 라벨](https://github.com/03jiho/noticatch/labels/good%20first%20issue)
- [Wiki](https://github.com/03jiho/noticatch/wiki): 시작하기, 개발 가이드, 문제 해결
- [Discussions](https://github.com/03jiho/noticatch/discussions): 질문(Q&A), 설계 제안(RFC)

### 라이선스를 MIT로 정한 이유

- 학생·교내 프로젝트이고 다른 학과·학교가 쉽게 가져다 쓰는 것이 목표라서, 조건이 가장 단순한 허용형 라이선스를 골랐다.
- 특허 조항이 필요한 규모가 아니고, 파생물에 같은 라이선스를 강제할 이유도 없다.
- 8개 라이선스를 비교하고 의존성 호환성까지 점검한 과정은 [라이선스 비교 분석](docs/open-source/license-comparison.md)에 정리했다.

### 선택 과제

| 문서 | 내용 |
|---|---|
| [라이선스 비교 분석과 선택 기준](docs/open-source/license-comparison.md) | MIT, BSD, Apache, MPL, LGPL, GPL, AGPL, Unlicense 비교, NotiCatch 의존성 호환성, MIT 선택 근거와 재검토 조건 |
| [Inner Source 도입 로드맵](docs/open-source/inner-source-roadmap.md) | 4단계 로드맵, 역할, 성공 지표, 위험과 대응, NotiCatch 파일럿에서 갖춘 요소와 한계 |

---

## 11. 7주차: GitHub Actions CI/CD

워크플로우 파일: [`.github/workflows/ci.yml`](.github/workflows/ci.yml) · 실행 내역: [Actions → CI](https://github.com/03jiho/noticatch/actions/workflows/ci.yml)

```
lint ──▶ test (3 OS × 3 Python = 9개 조합) ──▶ build ──▶ deploy
                   │                             │          ▲
                   └ 테스트 결과 아티팩트 업로드    └ dist 아티팩트 업로드 ─┘ 다운로드
```

| 단계 | 하는 일 | 실행 시점 |
|---|---|---|
| `lint` | `ruff check` (규칙은 [`pyproject.toml`](pyproject.toml)) | PR, main, 태그 |
| `test` | `pytest`를 **Ubuntu·Windows·macOS × Python 3.11·3.12·3.13** 조합으로 실행. 조합마다 JUnit 결과를 아티팩트로 올린다. 한 조합이 실패해도 나머지를 끝까지 본다(`fail-fast: false`) | PR, main, 태그 |
| `build` | [`scripts/build_dist.py`](scripts/build_dist.py)로 배포 번들(zip)과 해시 목록(`manifest.json`)을 만들어 `dist` 아티팩트로 업로드 | PR, main, 태그 |
| `deploy` | `dist` 아티팩트를 **내려받아** 해시로 무결성을 검증하고, 풀어서 스모크 테스트. `v*` 태그면 GitHub Release를 만들고 번들을 첨부 | main push, 태그 (PR에서는 건너뜀) |

의존성은 `needs:`로 연결했다(`lint → test → build → deploy`). 앞 단계가 실패하면 뒤 단계는 실행되지 않는다.

### Secrets

| 시크릿 | 용도 | 비고 |
|---|---|---|
| `GITHUB_TOKEN` | 태그 배포 때 릴리스 생성 | Actions가 자동 발급. 릴리스를 만드는 단계에만 `env`로 전달하고, `deploy` 작업에만 `contents: write`를 준다 |
| `NOTIFY_WEBHOOK_URL` | (선택) 배포 알림 웹훅 | 저장소 Settings → Secrets에 등록해야 동작한다. 없으면 알림만 건너뛰고 배포는 성공한다 |

값은 코드에 쓰지 않고 `${{ secrets.* }}`로만 읽는다. 로그에는 `***`로 가려진다. 다른 작업의 기본 권한은 `contents: read`다.

### 로컬에서 같은 검사 실행

```bash
python3 -m pip install -r requirements-dev.txt
ruff check .
python3 -m pytest
```

테스트는 네트워크 없이 GitHub API 호출을 가짜로 바꿔 지표 계산, 백로그 동기화, 번들 생성·검증, 저장소 구조(백로그 데이터, 필수 문서, 워크플로우 권한)를 검사한다.

---

## 12. 8주차: 워크플로우 실행 최적화

7주차 파이프라인을 **재사용 · 캐싱 · 조건부 실행**으로 최적화하고 전후를 실제 실행 기록으로 측정했다.
**전후 비교 리포트: [`docs/ci/optimization-report.md`](docs/ci/optimization-report.md)**

| 요구 | 구현 | 측정 결과 |
|---|---|---|
| Matrix 확장 + 중복 제거 | PR은 5개 조합, main·태그는 전체 9개 + 참고용 3.14. matrix 정의는 Reusable Workflow([`python-tests.yml`](.github/workflows/python-tests.yml)), 설치·캐시는 Composite Action([`setup-python-env`](.github/actions/setup-python-env/action.yml))으로 모음 | `setup-python` 직접 사용 7곳 → 2곳 (Composite 1곳 + 측정용 1곳) |
| 캐싱 전후 수치 | pip 캐시와 가상환경 캐시를 [`cache-benchmark.yml`](.github/workflows/cache-benchmark.yml)로 측정해 더 빠른 쪽을 기본값으로 채택 | pip 캐시는 효과 없음(±노이즈), **가상환경 캐시는 설치 시간 -50~81%** (Windows 16초 → 3초). 같은 커밋 재실행은 실행 구간 **-25.0%**, 작업 시간 합 **-26.8%** |
| 조건부·선택적 배포 | [`changed_paths.py`](scripts/changed_paths.py)가 변경 파일을 보고 lint·test·build 여부를 결정. PR은 deploy 없음, main·`v*` 태그만 deploy | 문서만 바꾼 PR: 실행 작업 **11개 → 1개**, 작업 시간 합 **170초 → 5초 (-97.1%)** |

솔직한 한계도 리포트에 적었다. 코드 변경 PR의 *첫 실행*은 변경 감지 작업과 캐시 저장 비용 때문에 실행 구간이 오히려 16.4% 늘었고(55초 → 64초), 캐시가 채워진 뒤에는 48초로 줄었다. 시간은 1초 단위로만 측정된다.

측정 도구는 [`scripts/ci_timing.py`](scripts/ci_timing.py)이고, 리포트의 숫자는 실행 번호만 있으면 누구나 다시 계산할 수 있다.

## 13. 9주차: GitHub Packages 및 의존성 보안 자동화

패키지 배포, 컨테이너 이미지, 의존성 업데이트, 보안 스캔을 모두 Actions 로 자동화했다.
**정리 문서: [`docs/ci/package-security-report.md`](docs/ci/package-security-report.md)**

| 요구 | 구현 | 확인 방법 |
|---|---|---|
| npm 패키지를 GitHub Packages 에 배포, 버전 업데이트 | [`@03jiho/noticatch-keywords`](packages/noticatch-keywords) 를 [`publish-package.yml`](.github/workflows/publish-package.yml) 이 배포한다. 아직 배포되지 않은 버전만 올리고, 배포 뒤 빈 폴더에서 레지스트리로 다시 설치해 실행한다 | [Packages 페이지](https://github.com/03jiho/noticatch/packages) 에서 1.0.0 → 1.0.1 |
| Docker 이미지 자동 빌드/푸시, 로컬 실행 검증 | [`Dockerfile`](Dockerfile) + [`docker.yml`](.github/workflows/docker.yml) 이 빌드 → 실행 검증 → `ghcr.io` 푸시 → 푸시한 이미지를 다시 받아 실행 검증을 한다. 같은 검사를 [`scripts/docker_smoke.sh`](scripts/docker_smoke.sh) 로 내 컴퓨터에서도 할 수 있다 | `docker run --rm -p 8080:8080 ghcr.io/03jiho/noticatch-dashboard:latest` |
| Dependabot 정책 | [`dependabot.yml`](.github/dependabot.yml): 주 1회(월 09:00 KST), 마이너·패치는 그룹으로, 메이저는 따로. 자동 머지는 [`dependabot_automerge.py`](scripts/dependabot_automerge.py) 가 조건(패치 / 개발용·Actions 마이너, 메이저 제외, 검사 전부 통과)을 보고 결정한다 | 테스트 15개 |
| 보안 스캔을 이슈·리포트로 자동화 | [`security-audit.yml`](.github/workflows/security-audit.yml): npm audit (+ `SNYK_TOKEN` 이 있으면 Snyk) → 보고서 아티팩트·Job Summary → 취약점이 있으면 `security` 이슈를 열고 없어지면 닫는다 | 테스트 10개 |

## 14. 10주차: 멀티 플랫폼 배포 자동화

프런트엔드(GitHub Pages), 컨테이너(Docker), 클라우드(Google Cloud Run) 세 가지 배포를 자동화하고, 헬스체크와 모니터링을 붙였다.

제출용 정리: [`docs/deploy/week10-report.md`](docs/deploy/week10-report.md)

| 요구 | 구현 |
|---|---|
| 프런트엔드 자동 배포 + PR 프리뷰 | main 은 [`deploy-pages.yml`](.github/workflows/deploy-pages.yml), PR 은 [`pages-preview.yml`](.github/workflows/pages-preview.yml)(검사) → [`pages-preview-deploy.yml`](.github/workflows/pages-preview-deploy.yml)(배포, PR 에 주소 댓글). 프리뷰 주소: `https://03jiho.github.io/noticatch/pr-preview/pr-<번호>/` |
| Docker 기반 배포 파이프라인 전략 | [`docs/deploy/docker-pipeline-strategy.md`](docs/deploy/docker-pipeline-strategy.md): 한 번 빌드·같은 digest 승격, 태그, 환경, 롤백, 보안 |
| 클라우드 1개 플랫폼 배포 자동화 | Google Cloud Run: [`deploy-cloudrun.yml`](.github/workflows/deploy-cloudrun.yml) (digest 승격 → 트래픽 0% 후보 → 헬스체크 → 전환 → 실패 시 롤백). 설정은 [`docs/deploy/cloud-run-setup.md`](docs/deploy/cloud-run-setup.md) |
| 헬스체크 / 모니터링 | 이미지의 `/healthz`, `/version.json` + [`healthcheck.py`](scripts/healthcheck.py), 30분마다 도는 [`uptime-monitor.yml`](.github/workflows/uptime-monitor.yml)(실패 시 `incident` 이슈, 복구 시 닫음), Cloud Monitoring 설정([`infra/gcp`](infra/gcp)) |

## 15. 11주차: Feature Flags 및 점진적 배포

Feature Flag 4개(환경·대상 사용자·점진 공개·킬 스위치), A/B 테스트(2 variant, 일관 할당, 이벤트 추적), 카나리 롤아웃(1-10-50-100%, 헬스체크 기반 자동 롤백)을 구현했다.

- 라이브 데모: https://03jiho.github.io/noticatch/flags.html
- 정리: [`docs/rollout/week11-report.md`](docs/rollout/week11-report.md) · 실험 로그: [`docs/experiments/ab-log.md`](docs/experiments/ab-log.md) · 롤아웃 로그: [`docs/rollout/canary-log.md`](docs/rollout/canary-log.md)

## 16. 12주차: Shift-Left 테스트 자동화

TDD(Red-Green-Refactor)로 핵심 기능 6개(마감일 추출, 중복 제거, 키워드 매칭, `.ics` 피드, D-day, 리마인드)를 만들고, 커버리지 80% 게이트를 CI 에 걸었다(현재 86.8%). Playwright E2E 는 실패 시 스크린샷을 아티팩트로 저장한다.

- 정리: [`docs/testing/week12-report.md`](docs/testing/week12-report.md)

## 17. 13주차: Lean Startup 실험 운영

LLM 페르소나 10명의 시나리오를 테스트 코드로 평가하고(결함 1건 발견·수정), `cta-style` A/B 실험을 2주 동안 매일 자동 수집·주간 리포트·최종 결정 문서로 운영한다. 사용자와 데이터는 모두 가상(합성)이다.

- 정리: [`docs/lean/week13-report.md`](docs/lean/week13-report.md) · 결정: [`docs/lean/decision.md`](docs/lean/decision.md)

## 18. 기타 과제: BML 기반 Lean PRD Skill (과제 5)

학교 공지 알림(NotiCatch) 아이디어를 BML 순서로 검증 가능한 PRD 12개로 만드는 Agent Skill과, 그 결과물이다.

| 제출물 | 위치 |
|---|---|
| 스킬 | [`.claude/skills/lean-prd/`](.claude/skills/lean-prd) (`SKILL.md`, `references/`, `assets/prd-templates/`, `scripts/validate_prd.py`) |
| PRD 12종 + 검증 결과 | [`docs/prd/`](docs/prd) (`VALIDATION.txt` 포함) |
| BML 사이클 1회 증빙 | [`experiments/cycle-1/`](experiments/cycle-1), [`docs/prd/11-bml-log.md`](docs/prd/11-bml-log.md) |
| 회고 | [`RETROSPECTIVE.md`](RETROSPECTIVE.md) |
| 스킬 호출 기록 | [`docs/skill-session.md`](docs/skill-session.md) |

검증: `python3 .claude/skills/lean-prd/scripts/validate_prd.py docs/prd`

한계: 사용자 반응 데이터가 없고(공개 공지로 추출 정확도만 측정), 호출은 클라우드 세션에서 했음

## 19. 체험판 (데모)

링크 하나로 써 볼 수 있는 체험 화면: https://03jiho.github.io/noticatch/demo.html

- 키워드(포함/제외)로 샘플 공지를 거르고, 마감일 **후보**와 원문 줄을 함께 보고, 캘린더 파일(`.ics`)을 받을 수 있다.
- **샘플 데이터다.** 공개 학교 게시판 공지에서 마감일 줄만 발췌한 19건이며 실시간 수집이 아니다. 마감일은 추출기가 읽은 후보라 틀릴 수 있다(공지 19건 중 3건이 틀렸다: `docs/prd/11-bml-log.md` Cycle 1).
- 데이터 갱신: `python3 scripts/build_demo_data.py` (테스트가 최신 여부를 검사한다)

