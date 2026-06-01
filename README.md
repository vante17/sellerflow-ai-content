# AliExpress Auto Shorts Creator

AliExpress 상품 URL 또는 상품 ID 1개를 입력하면 실제 AliExpress Affiliate API 상품 조회, 제휴 링크 생성, 이미지 준비, AI 분석, 대본 생성, TTS, 자막, FFmpeg 영상, 썸네일, 업로드 메타데이터까지 생성하는 MVP 프로젝트입니다.

기본값은 실제 API 모드입니다. API 키가 없으면 명확한 오류를 출력합니다. 로컬 MVP 테스트만 할 때는 `.env`에서 `ALIEXPRESS_USE_MOCK=true`를 설정합니다.

## 1. 프로젝트 구조

```txt
.
  Dockerfile
  docker-compose.yml
  workflow.json
  requirements.txt
  README.md
  .env.example
  app/
    api/
      aliexpress_client.py
      aliexpress_fallback.py
    main.py
    pipeline.py
    config.py
    models.py
    services/
    utils/
  data/
    urls.txt
  output/
    sample_upload_metadata.json
  tests/
    test_pipeline.py
```

## 2. API 키 설정 방법

```bash
cp .env.example .env
```

`.env`에 필요한 값을 입력합니다.

```env
OPENAI_API_KEY=
ALIEXPRESS_APP_KEY=
ALIEXPRESS_APP_SECRET=
ALIEXPRESS_TRACKING_ID=
ALIEXPRESS_API_BASE_URL=https://api-sg.aliexpress.com/sync
ALIEXPRESS_TARGET_LANGUAGE=EN
ALIEXPRESS_TARGET_CURRENCY=USD
ALIEXPRESS_SHIP_TO_COUNTRY=US
ALIEXPRESS_USE_MOCK=false
ALIEXPRESS_PREFER_LIBRARY=true
ALIEXPRESS_MOCK_FALLBACK=false
```

## 3. OpenAI API 설정 방법

OpenAI를 사용하려면 `.env`에 다음 값을 넣습니다.

```env
OPENAI_API_KEY=sk-your-key
OPENAI_MODEL=gpt-4o-mini
OPENAI_TTS_MODEL=gpt-4o-mini-tts
OPENAI_TTS_VOICE=alloy
```

키가 비어 있으면 MVP는 로컬 fallback 분석 문구와 무음 MP3를 생성합니다.

## 4. AliExpress API 설정 방법

실제 상품 조회와 제휴 링크 생성을 위해 AliExpress Affiliate 계정과 Open Platform 앱이 필요합니다.

발급 위치:

1. AliExpress Portals/Affiliate에 가입합니다.
2. Portals에서 Tracking ID를 생성합니다.
3. AliExpress Open Platform 또는 Affiliate API 앱 관리 화면에서 App Key와 App Secret을 발급합니다.
4. `.env`에 아래 값을 입력합니다.

```env
ALIEXPRESS_USE_MOCK=false
ALIEXPRESS_APP_KEY=your-app-key
ALIEXPRESS_APP_SECRET=your-app-secret
ALIEXPRESS_TRACKING_ID=your-tracking-id
ALIEXPRESS_API_BASE_URL=https://api-sg.aliexpress.com/sync
ALIEXPRESS_TARGET_LANGUAGE=EN
ALIEXPRESS_TARGET_CURRENCY=USD
ALIEXPRESS_SHIP_TO_COUNTRY=US
ALIEXPRESS_PREFER_LIBRARY=true
ALIEXPRESS_MOCK_FALLBACK=false
```

정확한 AliExpress 환경변수:

```txt
ALIEXPRESS_USE_MOCK
  true면 AliExpress API를 호출하지 않고 로컬 mock 상품을 사용합니다.
  false면 실제 AliExpress Affiliate API를 사용합니다.

ALIEXPRESS_APP_KEY
  AliExpress Open Platform 앱의 App Key입니다. real API 모드에서 필수입니다.

ALIEXPRESS_APP_SECRET
  AliExpress Open Platform 앱의 App Secret입니다. real API 모드에서 필수입니다.

ALIEXPRESS_TRACKING_ID
  AliExpress Portals/Affiliate에서 생성한 Tracking ID입니다. 상품 상세 조회와 제휴 링크 생성에 사용합니다.

ALIEXPRESS_API_BASE_URL
  직접 requests 호출에 사용하는 API endpoint입니다. 기본값은 https://api-sg.aliexpress.com/sync 입니다.

ALIEXPRESS_TARGET_LANGUAGE
  상품 데이터 언어입니다. 예: EN, KO.

ALIEXPRESS_TARGET_CURRENCY
  가격 통화입니다. 예: USD, KRW.

ALIEXPRESS_SHIP_TO_COUNTRY
  배송/가격 기준 국가 코드입니다. 예: US, KR.

ALIEXPRESS_PREFER_LIBRARY
  true면 python-aliexpress-api 라이브러리를 먼저 사용하고, 실패 시 requests 직접 호출로 fallback합니다.
  false면 처음부터 requests 직접 호출만 사용합니다.

ALIEXPRESS_MOCK_FALLBACK
  real API 실패 시에도 영상 파이프라인을 계속 돌리기 위한 비상 옵션입니다. 운영에서는 false를 권장합니다.
```

구현 위치:

```txt
app/api/aliexpress_client.py
```

구현된 API:

```txt
aliexpress.affiliate.productdetail.get
aliexpress.affiliate.link.generate
```

실행 구조:

```txt
ALIEXPRESS_USE_MOCK=true
  mock product 반환

ALIEXPRESS_USE_MOCK=false, ALIEXPRESS_PREFER_LIBRARY=true
  python-aliexpress-api 호출
  실패 시 requests 직접 호출

ALIEXPRESS_USE_MOCK=false, ALIEXPRESS_PREFER_LIBRARY=false
  requests 직접 호출
```

서명 방식:

```txt
sign_method=sha256
파라미터를 key 기준으로 정렬
key + value 문자열을 이어붙임
APP_SECRET으로 HMAC-SHA256 생성
대문자 hex digest를 sign으로 전송
```

API 키 없이 실행하면 다음 형태의 오류가 출력됩니다.

```txt
Missing AliExpress Affiliate API credentials: ALIEXPRESS_APP_KEY, ALIEXPRESS_APP_SECRET.
Set them in .env or set ALIEXPRESS_USE_MOCK=true for local mock mode.
```

## 5. Docker 실행 방법

```bash
docker compose build
docker compose up app
```

단일 상품 실행:

```bash
docker compose run --rm app python /app/main.py --product-id 1005000000000000
```

URL 파일 실행:

```bash
docker compose run --rm app python /app/main.py --urls /data/urls.txt
```

## 6. n8n Import 방법

```bash
docker compose up -d n8n
```

브라우저에서 `http://localhost:5678`로 접속한 뒤 Workflows 메뉴에서 Import를 선택합니다.

## 7. workflow.json Import 방법

1. n8n에서 새 Workflow를 엽니다.
2. Import from File을 선택합니다.
3. `workflow.json`을 선택합니다.
4. Workflow 이름이 `AliExpress Auto Shorts Creator`인지 확인합니다.
5. Manual Trigger로 실행합니다.

워크플로우 명령은 다음 두 방식을 모두 지원합니다.

```bash
python /app/main.py --urls /data/urls.txt
python /app/main.py --product-id {{$json.product_id}}
```

주의: n8n의 Execute Command는 n8n 컨테이너 내부에서 실행됩니다. 실제 운영에서는 n8n 컨테이너에도 Python/FFmpeg와 `/app/main.py` 접근이 필요합니다. 운영 구조에서는 `app` 컨테이너에 Webhook/FastAPI를 추가하거나, n8n 전용 커스텀 이미지를 만드는 방식을 권장합니다.

## 8. 테스트 방법

로컬:

```bash
pip install -r requirements.txt
pytest
python -m app.main --product-id 1005000000000000
```

Docker:

```bash
docker compose run --rm app pytest /workspace/tests
```

테스트 범위:

```txt
상품 ID 입력
AliExpress API 응답 확인
이미지 다운로드 또는 placeholder 생성 확인
AI 분석 확인
대본 생성 확인
TTS 생성 확인
자막 생성 확인
영상 생성 확인
```

## 9. 오류 해결 방법

`FFmpeg is required but was not found on PATH`

Docker로 실행하거나 로컬에 FFmpeg를 설치합니다.

`Missing AliExpress Affiliate API credentials`

`.env`에 `ALIEXPRESS_APP_KEY`, `ALIEXPRESS_APP_SECRET`, `ALIEXPRESS_TRACKING_ID`를 입력합니다. 로컬 영상 파이프라인만 확인하려면 `ALIEXPRESS_USE_MOCK=true`로 바꿉니다.

`AliExpress Affiliate API request failed`

App Key, App Secret, Tracking ID, 앱 권한, 국가/통화 설정, 상품의 affiliate 지원 여부를 확인합니다.

`OpenAI API error`

키, 모델명, 결제 상태를 확인합니다. 키가 없으면 fallback 로직으로 계속 실행됩니다.

`URL file not found`

`data/urls.txt`가 있는지 확인하거나 `--product-id` 옵션을 사용합니다.

## 확장 예정 구조

다음 기능을 추가하기 쉽도록 파이프라인과 서비스 계층을 분리했습니다.

```txt
1. 여러 상품 일괄 처리
2. FastAPI 서버
3. Webhook 실행
4. YouTube 자동 업로드
5. TikTok 자동 업로드
6. Instagram Reels 자동 업로드
7. 네이버 클립 업로드
8. 쿠팡 파트너스 연동
9. 상품 자동 추천 기능
10. 스케줄 자동 실행
```
