# AI Interior Design Prototype

**자연어 기반 원룸 가상 인테리어 시스템 (Google Gemini + Stable Diffusion)**

사용자가 원룸 사진과 텍스트 요구사항을 제출하면, AI가 인테리어 디자인을 생성하고 유사한 상품을 추천하는 프로토타입 시스템입니다.

## 주요 기능

### 1. 인테리어 합성 (Interior Synthesis)
- **기술**: Stable Diffusion + ControlNet
- **기능**: 원본 원룸 구조(창문, 조도, 벽면 등)를 보존하면서 새로운 인테리어 디자인 생성
- **특징**:
  - Canny Edge Detection으로 공간 구조 추출
  - Text-to-Image generation으로 자연어 기반 디자인
  - 최대 3번 무료 수정 제공

### 2. 장면 분석 (Scene Analysis)
- **기술**: Google Gemini Vision API
- **기능**: 생성된 인테리어 이미지에서 새로 추가된 가구/소품 탐지
- **특징**:
  - 원본 이미지와 비교하여 신규 object 식별
  - 각 object의 상세 설명, 카테고리, 가격대 추정
  - 상품 검색용 키워드 자동 생성

### 3. 상품 검색 Agent (Product Search)
- **기술**: AI Agent + Web Scraping
- **기능**: 탐지된 object와 유사한 실제 구매 가능한 상품 검색
- **특징**:
  - 네이버쇼핑, 쿠팡 등 멀티 플랫폼 검색
  - Gemini를 활용한 유사도 기반 ranking
  - 크레딧 기반 사용

## 프로젝트 구조

```
ai-interior-prototype/
├── src/
│   ├── models/
│   │   ├── interior_synthesis.py    # Stable Diffusion + ControlNet
│   │   └── scene_analyzer.py         # Gemini Vision for object detection
│   ├── agents/
│   │   └── product_search_agent.py   # AI-powered product search
│   ├── api/
│   │   └── server.py                 # FastAPI REST API
│   └── utils/
│       └── image_utils.py            # Image processing utilities
├── config/
│   └── config.yaml                   # Configuration
├── data/
│   ├── sample_images/                # Test images
│   └── cache/                        # Generated images cache
├── tests/                            # Unit tests
├── requirements.txt                  # Python dependencies
├── .env.example                      # Environment variables template
└── README.md                         # This file
```

## 설치 및 실행

### 1. 환경 설정

```bash
# 가상환경 생성
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt
```

### 2. API Key 설정

`.env.example`을 `.env`로 복사하고 API 키를 설정합니다:

```bash
cp .env.example .env
```

`.env` 파일 내용:
```
GOOGLE_API_KEY=your_google_api_key_here
HUGGINGFACE_TOKEN=your_token_here  # Optional
DEVICE=cuda  # or cpu
```

**Google API Key 발급**: https://makersuite.google.com/app/apikey

### 3. 서버 실행

```bash
cd src/api
python server.py
```

서버가 실행되면:
- API: http://localhost:8000
- API 문서: http://localhost:8000/docs

## API 사용법

### 1. 인테리어 디자인 생성

```bash
curl -X POST "http://localhost:8000/api/design/generate" \
  -F "image=@room.jpg" \
  -F "prompt=modern minimalist style with natural wood furniture" \
  -F "num_inference_steps=30"
```

**Response:**
```json
{
  "session_id": "uuid-here",
  "image_url": "/api/images/uuid_latest.png",
  "modifications_remaining": 2,
  "message": "Design generated successfully!"
}
```

### 2. 상품 검색

```bash
curl -X POST "http://localhost:8000/api/products/search" \
  -F "session_id=your-session-id"
```

**Response:**
```json
{
  "session_id": "uuid-here",
  "detected_objects": [
    {
      "name": "Modern Coffee Table",
      "description": "Round wooden coffee table with oak finish",
      "category": "furniture",
      "estimated_price_range": "mid-range",
      "search_keywords": ["round coffee table", "oak table"]
    }
  ],
  "products": {
    "Modern Coffee Table": [
      {
        "name": "Oak Round Table",
        "price": "129,000원",
        "url": "https://...",
        "source": "Naver Shopping",
        "similarity_score": 0.85
      }
    ]
  }
}
```

### 3. 세션 정보 조회

```bash
curl "http://localhost:8000/api/session/{session_id}"
```

## 모듈별 독립 실행

### 인테리어 합성 테스트

```python
from src.models.interior_synthesis import InteriorSynthesizer
from PIL import Image

synthesizer = InteriorSynthesizer()
image = Image.open("room.jpg")

result = synthesizer.generate_interior(
    image=image,
    prompt="modern minimalist style",
    num_inference_steps=30
)

result.save("result.jpg")
```

### 장면 분석 테스트

```python
from src.models.scene_analyzer import SceneAnalyzer
from PIL import Image

analyzer = SceneAnalyzer()
image = Image.open("interior.jpg")

objects = analyzer.analyze_scene(image)

for obj in objects:
    print(f"{obj.name}: {obj.description}")
```

### 상품 검색 테스트

```python
import asyncio
from src.agents.product_search_agent import ProductSearchAgent

agent = ProductSearchAgent()

async def search():
    results = await agent.search_product(
        item_name="Modern Sofa",
        item_description="Gray L-shaped sectional sofa",
        keywords=["gray sofa", "L-shaped couch"]
    )
    return results

results = asyncio.run(search())
```

## 기술 스택

### AI/ML
- **Stable Diffusion v1.5**: Text-to-Image generation
- **ControlNet**: Structure-preserving image synthesis
- **Google Gemini 1.5 Flash**: Vision-Language understanding
- **PyTorch**: Deep learning framework
- **Transformers & Diffusers**: Hugging Face libraries

### Backend
- **FastAPI**: Modern Python web framework
- **Uvicorn**: ASGI server
- **Pydantic**: Data validation

### Utilities
- **Pillow**: Image processing
- **OpenCV**: Computer vision
- **HTTPX**: Async HTTP client
- **BeautifulSoup4**: Web scraping

## 비즈니스 모델

### 무료 기능
- 첫 3번의 인테리어 수정 무료

### 유료 기능 (크레딧 차감)
- 4번째 이상 수정: 1 크레딧/회
- 상품 추천 검색: 2 크레딧/회

## 성능 최적화

### 추론 속도
- **GPU 사용**: CUDA 활성화로 3-5배 빠른 생성
- **Model CPU Offload**: 메모리 효율성
- **Attention Slicing**: VRAM 사용량 감소

### API 응답
- **Lazy Loading**: 모델을 필요시에만 로드
- **Async Processing**: 비동기 처리로 동시 요청 처리
- **Image Caching**: 생성된 이미지 캐싱

## 향후 개발 방향

### 단기 (Product Level)
1. **Frontend 개발**: React/Next.js 기반 사용자 인터페이스
2. **Database 연동**: PostgreSQL + Redis 세션 관리
3. **Cloud Storage**: S3/GCS 이미지 저장
4. **결제 시스템**: 크레딧 구매 기능
5. **실제 쇼핑몰 API 연동**: 네이버, 쿠팡 공식 API

### 중기 (Scale-up)
1. **Fine-tuning**: 한국 원룸 데이터셋으로 모델 fine-tuning
2. **Multi-room Support**: 거실, 침실, 주방 등 확장
3. **3D Rendering**: 3D 공간 시각화
4. **AR Preview**: 증강현실 미리보기
5. **사용자 맞춤형**: 이전 선호도 학습

### 장기 (Business)
1. **B2B 서비스**: 인테리어 업체, 부동산 중개업체 타겟
2. **제휴 마케팅**: 쇼핑몰과 제휴 수익 모델
3. **전문가 매칭**: AI 디자인 후 전문가 연결
4. **가구 렌탈**: 구독 기반 가구 대여 서비스

## 라이센스

MIT License

## 문의

- GitHub Issues: [링크]
- Email: support@ai-interior.com

---

**Made with Google Gemini & Stable Diffusion**
