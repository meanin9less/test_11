# Technical Details & Architecture

## 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                      User Interface                          │
│                   (Frontend / API Client)                    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ HTTP/REST
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    FastAPI Server                            │
│                   (api/server.py)                            │
│                                                              │
│  - Session Management (Credits, History)                    │
│  - Request Validation & Rate Limiting                       │
│  - Image Upload/Download Handling                           │
└─────────┬───────────────┬────────────────┬──────────────────┘
          │               │                │
          │               │                │
┌─────────▼────────┐  ┌──▼──────────┐  ┌──▼──────────────┐
│ Interior         │  │ Scene       │  │ Product Search  │
│ Synthesizer      │  │ Analyzer    │  │ Agent           │
│                  │  │             │  │                 │
│ - Stable         │  │ - Gemini    │  │ - Web Scraping  │
│   Diffusion v1.5 │  │   Vision    │  │ - Gemini        │
│ - ControlNet     │  │ - Object    │  │   Ranking       │
│ - Canny Edge     │  │   Detection │  │ - Multi-source  │
└──────────────────┘  └─────────────┘  └─────────────────┘
```

## 핵심 AI 기술 상세

### 1. Interior Synthesis (인테리어 합성)

#### 기술 스택
- **Base Model**: Stable Diffusion v1.5 (runwayml)
- **Control Model**: ControlNet Canny Edge
- **Framework**: Diffusers (Hugging Face)

#### 알고리즘 플로우

```python
Input: Original Room Image + Text Prompt
  │
  ├─► Step 1: Edge Detection
  │    └─► Canny(image, low_threshold=100, high_threshold=200)
  │        Result: Structural skeleton of room
  │
  ├─► Step 2: Prompt Engineering
  │    └─► Enhance user prompt with quality keywords
  │        "modern style" → "modern style interior design photography,
  │                          professional photo, high quality..."
  │
  ├─► Step 3: ControlNet + SD Pipeline
  │    └─► pipe(
  │          prompt=enhanced_prompt,
  │          image=edge_map,
  │          controlnet_conditioning_scale=0.8,  # Structure preservation
  │          guidance_scale=7.5,                 # Prompt adherence
  │          num_inference_steps=30              # Quality vs Speed
  │        )
  │
  └─► Output: Redesigned Interior Image
```

#### 파라미터 튜닝

| Parameter | 역할 | 권장값 | 효과 |
|-----------|------|--------|------|
| `controlnet_conditioning_scale` | 구조 보존 정도 | 0.7-0.9 | 높을수록 원본 구조 유지 |
| `guidance_scale` | 프롬프트 준수도 | 7-10 | 높을수록 텍스트 반영 강화 |
| `num_inference_steps` | 생성 품질 | 20-50 | 높을수록 품질↑, 시간↑ |
| `negative_prompt` | 회피할 요소 | "blurry, dark..." | 품질 저하 방지 |

#### 최적화 전략

```python
# Memory Optimization
pipe.enable_model_cpu_offload()      # VRAM 부족 시 CPU 활용
pipe.enable_attention_slicing()       # Attention 연산 분할

# Speed Optimization
pipe.scheduler = UniPCMultistepScheduler  # 빠른 샘플러
torch.backends.cudnn.benchmark = True      # cuDNN 최적화
```

### 2. Scene Analysis (장면 분석)

#### 기술 스택
- **Model**: Google Gemini 1.5 Flash
- **API**: google-generativeai Python SDK
- **Approach**: Few-shot prompting with structured output

#### Object Detection 전략

```
Prompt Structure:
├─► Task Definition
│    "Compare original and redesigned images"
│
├─► Output Schema (JSON)
│    {
│      "name": "...",
│      "description": "...",
│      "category": "...",
│      "estimated_price_range": "...",
│      "search_keywords": [...]
│    }
│
├─► Constraints
│    - Only NEW objects (not in original)
│    - Purchasable items only
│    - Detailed visual descriptions
│
└─► Format Enforcement
     "Return ONLY the JSON array, no additional text"
```

#### 탐지 카테고리

```python
CATEGORIES = {
    "furniture": ["sofa", "table", "chair", "bed", "desk"],
    "decoration": ["painting", "sculpture", "vase", "ornament"],
    "lighting": ["lamp", "chandelier", "pendant", "floor lamp"],
    "textile": ["rug", "curtain", "cushion", "throw"],
    "plant": ["potted plant", "tree", "succulent"],
    "storage": ["shelf", "cabinet", "drawer", "rack"]
}
```

#### 응답 파싱

```python
def _parse_response(response_text: str):
    # Remove markdown code blocks
    cleaned = response_text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]

    # Parse JSON
    items = json.loads(cleaned.strip())

    # Validate and convert
    return [DetectedObject(**item) for item in items]
```

### 3. Product Search Agent (상품 검색)

#### 아키텍처

```
Search Query
    │
    ├─► Multi-source Search (Parallel)
    │    ├─► Naver Shopping API
    │    ├─► Coupang Partners API
    │    └─► Other E-commerce APIs
    │
    ├─► Result Aggregation
    │    └─► Merge + Deduplicate
    │
    ├─► AI-Powered Ranking
    │    └─► Gemini similarity scoring
    │         Input: Target item description + Product list
    │         Output: Similarity scores (0.0-1.0)
    │
    └─► Top-K Selection
         └─► Return best matches
```

#### Similarity Ranking 프롬프트

```
Target Item:
  Name: "Modern Coffee Table"
  Description: "Round wooden table with oak finish and metal legs"

Products:
  [
    {"name": "Oak Round Table", "price": "129,000원", ...},
    {"name": "Square Glass Table", "price": "159,000원", ...}
  ]

Task: Rank by similarity considering:
  - Style match (modern, traditional, etc.)
  - Material match (wood, metal, fabric)
  - Color similarity
  - Design elements (round vs square, etc.)
  - Functionality

Output: [{"index": 0, "similarity_score": 0.92}, ...]
```

#### 병렬 처리

```python
async def batch_search(self, items: List[Dict]):
    # Create tasks for parallel execution
    tasks = [
        self.search_product(
            item_name=item["name"],
            item_description=item["description"],
            keywords=item["keywords"]
        )
        for item in items
    ]

    # Execute all searches concurrently
    results = await asyncio.gather(*tasks)
    return results
```

## 성능 벤치마크

### 처리 시간 (예상)

| 작업 | CPU | GPU (RTX 3060) | GPU (A100) |
|------|-----|----------------|------------|
| Interior Synthesis (30 steps) | ~120s | ~15s | ~5s |
| Scene Analysis | ~3s | ~3s | ~3s |
| Product Search (5 items) | ~5s | ~5s | ~5s |
| **Total Pipeline** | ~130s | ~25s | ~15s |

### 리소스 사용량

| 구성 요소 | VRAM | RAM | Storage |
|-----------|------|-----|---------|
| Stable Diffusion v1.5 | ~4GB | ~2GB | ~5GB |
| ControlNet Canny | ~1GB | ~0.5GB | ~1.5GB |
| Gemini API | 0 | 0 | 0 |
| **Total** | ~5GB | ~3GB | ~7GB |

## 스케일링 전략

### Horizontal Scaling

```python
# Multiple Worker Instances
uvicorn main:app --workers 4 --host 0.0.0.0 --port 8000

# Load Balancer
nginx → [Worker 1, Worker 2, Worker 3, Worker 4]
```

### Vertical Scaling

```python
# GPU Parallelism
torch.nn.DataParallel(model)  # Multi-GPU

# Batch Processing
synthesizer.batch_generate(
    images=[img1, img2, img3],
    prompts=[p1, p2, p3]
)
```

### Caching Strategy

```python
# Redis Caching
import redis

cache = redis.Redis(host='localhost', port=6379)

def get_or_generate(image_hash, prompt):
    # Check cache
    cached = cache.get(f"{image_hash}:{prompt}")
    if cached:
        return pickle.loads(cached)

    # Generate
    result = synthesizer.generate(image, prompt)

    # Store in cache (24h TTL)
    cache.setex(
        f"{image_hash}:{prompt}",
        86400,
        pickle.dumps(result)
    )

    return result
```

## 보안 고려사항

### Input Validation

```python
# Image validation
def validate_upload(file: UploadFile):
    # Check file size (max 10MB)
    if file.size > 10 * 1024 * 1024:
        raise HTTPException(400, "File too large")

    # Check file type
    allowed = ["image/jpeg", "image/png"]
    if file.content_type not in allowed:
        raise HTTPException(400, "Invalid file type")

    # Check image integrity
    try:
        img = Image.open(file.file)
        img.verify()
    except:
        raise HTTPException(400, "Corrupted image")
```

### Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/design/generate")
@limiter.limit("5/minute")  # Max 5 requests per minute
async def generate_design(...):
    ...
```

### API Key Protection

```python
# Never expose API keys in responses
# Use environment variables
# Rotate keys regularly
# Monitor usage
```

## 모니터링 & 로깅

```python
import logging
from prometheus_client import Counter, Histogram

# Metrics
generation_counter = Counter(
    'interior_generations_total',
    'Total interior generations'
)

generation_duration = Histogram(
    'interior_generation_duration_seconds',
    'Time spent generating interiors'
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
```

## 에러 처리

```python
class InteriorGenerationError(Exception):
    pass

class ProductSearchError(Exception):
    pass

@app.exception_handler(InteriorGenerationError)
async def handle_generation_error(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "error": "generation_failed",
            "message": str(exc),
            "suggestion": "Try reducing image size or simplifying prompt"
        }
    )
```

## 테스트 전략

```python
# Unit Tests
pytest tests/test_models.py

# Integration Tests
pytest tests/test_api.py

# Load Tests
locust -f tests/load_test.py --host http://localhost:8000

# Coverage
pytest --cov=src --cov-report=html
```

---

**참고 자료**
- Stable Diffusion: https://github.com/Stability-AI/stablediffusion
- ControlNet: https://github.com/lllyasviel/ControlNet
- Gemini API: https://ai.google.dev/docs
