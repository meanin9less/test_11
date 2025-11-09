# 프로젝트 요약: AI 기반 원룸 가상 인테리어

## 프로젝트 개요

**프로젝트명**: Google Nano-Banana - 자연어 기반 원룸 가상 인테리어
**목적**: AI를 활용한 자동 인테리어 디자인 생성 및 상품 추천 서비스
**레벨**: Product-Level Prototype

## 핵심 기능

### 1. 인테리어 합성 (Interior Synthesis)
- **기술**: Stable Diffusion v1.5 + ControlNet Canny
- **입력**: 원룸 사진 + 자연어 요구사항
- **출력**: 리디자인된 인테리어 이미지
- **특징**: 원본 공간 구조(창문, 조도, 벽면) 보존

### 2. 장면 분석 (Scene Analysis)
- **기술**: Google Gemini 1.5 Flash Vision
- **기능**: 생성 이미지에서 새로 추가된 가구/소품 탐지
- **출력**: Object 리스트 (이름, 설명, 카테고리, 가격대, 검색키워드)

### 3. 상품 검색 (Product Search)
- **기술**: AI Agent + Web Scraping + Gemini Ranking
- **기능**: 탐지된 object와 유사한 실제 구매 가능 상품 검색
- **플랫폼**: 네이버쇼핑, 쿠팡 (확장 가능)

## 기술 스택

### AI/ML
```
- Stable Diffusion v1.5 (Text-to-Image)
- ControlNet Canny (Structure Preservation)
- Google Gemini 1.5 Flash (Vision-Language)
- PyTorch, Transformers, Diffusers
```

### Backend
```
- FastAPI (REST API)
- Uvicorn (ASGI Server)
- Pydantic (Validation)
```

### Infrastructure
```
- Docker & Docker Compose
- Redis (Caching, 선택사항)
- Cloud Storage (S3/GCS, 프로덕션용)
```

## 프로젝트 구조

```
ai-interior-prototype/
├── src/
│   ├── models/
│   │   ├── interior_synthesis.py      # Stable Diffusion + ControlNet
│   │   └── scene_analyzer.py          # Gemini Vision 기반 object detection
│   │
│   ├── agents/
│   │   └── product_search_agent.py    # AI Agent 상품 검색
│   │
│   ├── api/
│   │   └── server.py                  # FastAPI 서버
│   │
│   └── utils/
│       └── image_utils.py             # 이미지 처리 유틸
│
├── config/
│   └── config.yaml                    # 설정 파일
│
├── examples/
│   └── quick_start.py                 # 전체 파이프라인 데모
│
├── tests/
│   └── test_api.py                    # API 통합 테스트
│
├── data/
│   ├── sample_images/                 # 샘플 이미지
│   └── cache/                         # 생성 이미지 캐시
│
├── requirements.txt                   # Python 의존성
├── .env.example                       # 환경변수 템플릿
├── Dockerfile                         # Docker 이미지
├── docker-compose.yml                 # 컨테이너 오케스트레이션
├── README.md                          # 사용 가이드
├── TECHNICAL_DETAILS.md               # 기술 상세 문서
└── PROJECT_SUMMARY.md                 # 이 파일
```

## API 엔드포인트

### 1. `POST /api/design/generate`
인테리어 디자인 생성

**Request:**
```bash
curl -X POST "http://localhost:8000/api/design/generate" \
  -F "image=@room.jpg" \
  -F "prompt=modern minimalist style"
```

**Response:**
```json
{
  "session_id": "uuid",
  "image_url": "/api/images/uuid_latest.png",
  "modifications_remaining": 2
}
```

### 2. `POST /api/products/search`
상품 검색 및 추천

**Request:**
```bash
curl -X POST "http://localhost:8000/api/products/search" \
  -F "session_id=your-session-id"
```

**Response:**
```json
{
  "detected_objects": [...],
  "products": {
    "Modern Coffee Table": [
      {
        "name": "...",
        "price": "129,000원",
        "url": "...",
        "similarity_score": 0.85
      }
    ]
  }
}
```

### 3. `GET /api/session/{session_id}`
세션 정보 조회

## 비즈니스 모델

### 크레딧 시스템
- **무료**: 첫 3번 인테리어 수정
- **유료**:
  - 4번째 이상 수정: 1 크레딧/회
  - 상품 추천 검색: 2 크레딧/회

### 수익 모델
1. **크레딧 판매**: 사용자가 크레딧 구매
2. **제휴 수수료**: 상품 구매 시 커미션
3. **프리미엄 구독**: 무제한 수정 + 고급 기능
4. **B2B 라이선스**: 부동산, 인테리어 업체 대상

## 성능 지표

### 처리 시간
- **인테리어 생성**: 15-30초 (GPU 기준)
- **장면 분석**: 2-5초
- **상품 검색**: 3-10초 (항목 수에 따라)

### 리소스 요구사항
- **최소**: CPU 4코어, RAM 8GB, 저장공간 10GB
- **권장**: GPU 6GB+ (RTX 3060 이상), RAM 16GB, 저장공간 20GB

## 설치 및 실행

### 빠른 시작

```bash
# 1. 클론
git clone <repository>
cd ai-interior-prototype

# 2. 환경 설정
cp .env.example .env
# .env 파일에서 GOOGLE_API_KEY 설정

# 3. 의존성 설치
pip install -r requirements.txt

# 4. 서버 실행
python src/api/server.py
```

### Docker 사용

```bash
# 빌드 및 실행
docker-compose up --build

# API 접속
# http://localhost:8000
```

## 테스트

```bash
# 단위 테스트
pytest tests/test_api.py -v

# 전체 파이프라인 데모
python examples/quick_start.py
```

## 주요 파일 설명

| 파일 | 역할 | 핵심 클래스/함수 |
|------|------|------------------|
| [interior_synthesis.py](src/models/interior_synthesis.py) | 인테리어 이미지 생성 | `InteriorSynthesizer` |
| [scene_analyzer.py](src/models/scene_analyzer.py) | Object 탐지 및 분석 | `SceneAnalyzer` |
| [product_search_agent.py](src/agents/product_search_agent.py) | 상품 검색 Agent | `ProductSearchAgent` |
| [server.py](src/api/server.py) | REST API 서버 | FastAPI app |
| [quick_start.py](examples/quick_start.py) | 전체 워크플로우 데모 | `main()` |

## 향후 개발 로드맵

### Phase 1: MVP (현재 단계)
- ✅ 핵심 AI 기능 구현
- ✅ REST API 구축
- ✅ 기본 크레딧 시스템

### Phase 2: Product Launch
- [ ] React/Next.js 프론트엔드
- [ ] 사용자 인증 및 세션 관리
- [ ] PostgreSQL 데이터베이스
- [ ] AWS/GCP 배포
- [ ] 실제 쇼핑몰 API 연동 (네이버, 쿠팡)

### Phase 3: Scale-up
- [ ] 한국 원룸 데이터셋으로 Fine-tuning
- [ ] Multi-room 지원 (거실, 침실, 주방)
- [ ] 실시간 미리보기
- [ ] 모바일 앱

### Phase 4: Advanced Features
- [ ] 3D 렌더링
- [ ] AR 미리보기
- [ ] AI 챗봇 상담
- [ ] 전문가 매칭 서비스

## 시장 분석

### 타겟 고객
1. **1차**: 2030 원룸 거주자
2. **2차**: 인테리어 입문자
3. **B2B**: 부동산 중개업체, 인테리어 업체

### 경쟁사 분석
- **오늘의집**: 커뮤니티 중심, AI 기능 제한적
- **집꾸미기**: 상품 판매 중심, 디자인 자동화 없음
- **해외**: RoomGPT, InteriorAI (벤치마크)

### 차별화 포인트
1. **원룸 특화**: 한국 주거 환경 최적화
2. **구조 보존**: ControlNet으로 현실적 디자인
3. **통합 플랫폼**: 디자인 → 상품 추천 → 구매 원스톱
4. **AI 기반**: 최신 Gemini + Stable Diffusion

## 제약사항 및 한계

### 현재 버전의 한계
1. **모델 크기**: Stable Diffusion v1.5 사용 (v2.0+ 업그레이드 필요)
2. **상품 검색**: 데모 수준 구현 (실제 API 연동 필요)
3. **프론트엔드**: 없음 (API만 제공)
4. **세션 관리**: 메모리 기반 (Redis/DB 필요)

### 기술적 개선 사항
1. **Fine-tuning**: 원룸 특화 데이터셋 학습
2. **모델 최적화**: Quantization, Pruning
3. **캐싱**: Redis 기반 결과 캐싱
4. **모니터링**: Prometheus, Grafana

## 라이센스 및 사용

- **코드**: MIT License
- **사전학습 모델**: 각 모델의 라이센스 준수 필요
  - Stable Diffusion: CreativeML Open RAIL-M
  - Gemini: Google AI Terms of Service

## 기여

```bash
# Fork & Clone
git checkout -b feature/your-feature
git commit -m "Add your feature"
git push origin feature/your-feature
# Create Pull Request
```

## 문의

- **이메일**: support@ai-interior.com
- **GitHub Issues**: [링크]
- **문서**: README.md, TECHNICAL_DETAILS.md

---

**프로젝트 상태**: ✅ Prototype Complete
**마지막 업데이트**: 2024-01-XX
**버전**: 1.0.0
