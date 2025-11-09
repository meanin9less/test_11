"""
FastAPI Server for AI Interior Design Service
Provides REST API endpoints for all AI functionalities
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import io
from PIL import Image
import asyncio
import os
import sys
from datetime import datetime
import uuid

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.interior_synthesis import InteriorSynthesizer
from models.scene_analyzer import SceneAnalyzer, DetectedObject
from agents.product_search_agent import ProductSearchAgent, ProductResult


# Pydantic models for request/response
class DesignRequest(BaseModel):
    prompt: str
    negative_prompt: Optional[str] = None
    num_inference_steps: int = 30
    guidance_scale: float = 7.5
    seed: Optional[int] = None


class DesignResponse(BaseModel):
    session_id: str
    image_url: str
    modifications_remaining: int
    message: str


class ProductSearchRequest(BaseModel):
    session_id: str


class DetectedObjectResponse(BaseModel):
    name: str
    description: str
    category: str
    estimated_price_range: Optional[str]
    search_keywords: List[str]


class ProductResultResponse(BaseModel):
    name: str
    price: Optional[str]
    url: str
    image_url: Optional[str]
    source: str
    similarity_score: float


class UserSession:
    """Tracks user session and credit usage"""
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.modifications_count = 0
        self.product_searches = 0
        self.original_image = None
        self.latest_image = None
        self.created_at = datetime.now()

    @property
    def modifications_remaining(self) -> int:
        FREE_MODIFICATIONS = int(os.getenv("FREE_MODIFICATIONS", 3))
        return max(0, FREE_MODIFICATIONS - self.modifications_count)

    def can_modify(self) -> bool:
        return self.modifications_remaining > 0

    def use_modification(self):
        self.modifications_count += 1

    def use_product_search(self):
        self.product_searches += 1


# Initialize FastAPI app
app = FastAPI(
    title="AI Interior Design API",
    description="Natural language-based room interior design with product recommendations",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances (lazy loading for performance)
synthesizer = None
analyzer = None
search_agent = None
sessions = {}  # In production, use Redis or database


def get_synthesizer():
    """Lazy load synthesizer"""
    global synthesizer
    if synthesizer is None:
        synthesizer = InteriorSynthesizer()
    return synthesizer


def get_analyzer():
    """Lazy load analyzer"""
    global analyzer
    if analyzer is None:
        analyzer = SceneAnalyzer()
    return analyzer


def get_search_agent():
    """Lazy load search agent"""
    global search_agent
    if search_agent is None:
        search_agent = ProductSearchAgent()
    return search_agent


def get_or_create_session(session_id: Optional[str] = None) -> UserSession:
    """Get existing session or create new one"""
    if session_id and session_id in sessions:
        return sessions[session_id]

    new_session_id = str(uuid.uuid4())
    session = UserSession(new_session_id)
    sessions[new_session_id] = session
    return session


@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "healthy",
        "service": "AI Interior Design API",
        "version": "1.0.0"
    }


@app.post("/api/design/generate", response_model=DesignResponse)
async def generate_design(
    image: UploadFile = File(...),
    prompt: str = Form(...),
    negative_prompt: Optional[str] = Form(None),
    num_inference_steps: int = Form(30),
    guidance_scale: float = Form(7.5),
    seed: Optional[int] = Form(None),
    session_id: Optional[str] = Form(None)
):
    """
    Generate interior design based on room image and text prompt

    - **image**: Original room image (JPEG/PNG)
    - **prompt**: Design requirements (e.g., "modern minimalist style")
    - **session_id**: Optional session ID (creates new session if not provided)
    """
    # Get or create session
    session = get_or_create_session(session_id)

    # Check if modifications remaining
    if not session.can_modify():
        raise HTTPException(
            status_code=403,
            detail=f"No free modifications remaining. Used: {session.modifications_count}"
        )

    try:
        # Load image
        image_data = await image.read()
        pil_image = Image.open(io.BytesIO(image_data)).convert("RGB")

        # Save original image if first modification
        if session.original_image is None:
            session.original_image = pil_image.copy()

        # Generate design
        synth = get_synthesizer()
        result_image = synth.generate_interior(
            image=pil_image,
            prompt=prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=num_inference_steps,
            guidance_scale=guidance_scale,
            seed=seed
        )

        # Save result
        session.latest_image = result_image
        session.use_modification()

        # Convert to bytes for response
        img_byte_arr = io.BytesIO()
        result_image.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)

        # In production, save to storage and return URL
        # For prototype, return base64 or save to temp folder
        output_path = f"../../data/cache/{session.session_id}_latest.png"
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        result_image.save(output_path)

        return DesignResponse(
            session_id=session.session_id,
            image_url=f"/api/images/{session.session_id}_latest.png",
            modifications_remaining=session.modifications_remaining,
            message="Design generated successfully!"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Design generation failed: {str(e)}")


@app.post("/api/products/search")
async def search_products(
    session_id: str = Form(...)
):
    """
    Analyze generated design and search for similar products

    - **session_id**: Session ID from design generation
    """
    # Get session
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = sessions[session_id]

    if session.latest_image is None:
        raise HTTPException(status_code=400, detail="No design generated yet")

    try:
        # Analyze scene to detect new objects
        scene_analyzer = get_analyzer()
        detected_objects = scene_analyzer.analyze_scene(
            image=session.latest_image,
            focus_on_new_items=True,
            original_image=session.original_image
        )

        if not detected_objects:
            return {
                "session_id": session_id,
                "detected_objects": [],
                "products": {},
                "message": "No new items detected in the design"
            }

        # Search for products
        agent = get_search_agent()
        search_items = [
            {
                "name": obj.name,
                "description": obj.description,
                "keywords": obj.search_keywords
            }
            for obj in detected_objects[:5]  # Limit to 5 items
        ]

        product_results = await agent.batch_search(search_items, max_results_per_item=5)

        # Use product search credit
        session.use_product_search()

        return {
            "session_id": session_id,
            "detected_objects": [
                DetectedObjectResponse(
                    name=obj.name,
                    description=obj.description,
                    category=obj.category,
                    estimated_price_range=obj.estimated_price_range,
                    search_keywords=obj.search_keywords
                )
                for obj in detected_objects
            ],
            "products": {
                name: [
                    ProductResultResponse(
                        name=prod.name,
                        price=prod.price,
                        url=prod.url,
                        image_url=prod.image_url,
                        source=prod.source,
                        similarity_score=prod.similarity_score
                    )
                    for prod in results
                ]
                for name, results in product_results.items()
            },
            "message": f"Found products for {len(detected_objects)} items"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Product search failed: {str(e)}")


@app.get("/api/session/{session_id}")
async def get_session_info(session_id: str):
    """Get session information and usage stats"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = sessions[session_id]
    return {
        "session_id": session.session_id,
        "modifications_count": session.modifications_count,
        "modifications_remaining": session.modifications_remaining,
        "product_searches": session.product_searches,
        "created_at": session.created_at.isoformat()
    }


@app.get("/api/images/{filename}")
async def get_image(filename: str):
    """Serve generated images"""
    image_path = f"../../data/cache/{filename}"

    if not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail="Image not found")

    with open(image_path, "rb") as f:
        image_data = f.read()

    return StreamingResponse(io.BytesIO(image_data), media_type="image/png")


if __name__ == "__main__":
    import uvicorn

    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()

    # Run server
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))

    print(f"\nStarting AI Interior Design API Server...")
    print(f"Server running at http://{host}:{port}")
    print(f"API docs available at http://{host}:{port}/docs")

    uvicorn.run(app, host=host, port=port)
