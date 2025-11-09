"""
API Integration Tests
Test all endpoints with sample data
"""

import pytest
from fastapi.testclient import TestClient
from PIL import Image
import io
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from api.server import app

client = TestClient(app)


def create_test_image():
    """Create a simple test image"""
    img = Image.new('RGB', (512, 512), color='white')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return img_bytes


def test_root():
    """Test health check endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_generate_design():
    """Test interior design generation"""
    # Create test image
    test_image = create_test_image()

    # Make request
    response = client.post(
        "/api/design/generate",
        files={"image": ("test.png", test_image, "image/png")},
        data={
            "prompt": "modern minimalist style",
            "num_inference_steps": 5  # Low steps for fast testing
        }
    )

    assert response.status_code == 200
    data = response.json()

    assert "session_id" in data
    assert "image_url" in data
    assert "modifications_remaining" in data
    assert data["modifications_remaining"] == 2  # Used 1 of 3 free modifications

    return data["session_id"]


def test_session_info():
    """Test session info endpoint"""
    # First create a session
    session_id = test_generate_design()

    # Get session info
    response = client.get(f"/api/session/{session_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["session_id"] == session_id
    assert data["modifications_count"] == 1
    assert data["modifications_remaining"] == 2


def test_product_search():
    """Test product search endpoint"""
    # First create a design
    session_id = test_generate_design()

    # Search for products
    response = client.post(
        "/api/products/search",
        data={"session_id": session_id}
    )

    assert response.status_code == 200
    data = response.json()

    assert "detected_objects" in data
    assert "products" in data
    assert "session_id" in data


def test_free_modifications_limit():
    """Test that free modifications are limited"""
    test_image = create_test_image()
    session_id = None

    # Use all 3 free modifications
    for i in range(3):
        response = client.post(
            "/api/design/generate",
            files={"image": ("test.png", create_test_image(), "image/png")},
            data={
                "prompt": f"test design {i}",
                "num_inference_steps": 5,
                "session_id": session_id
            }
        )
        assert response.status_code == 200
        session_id = response.json()["session_id"]

    # 4th modification should fail
    response = client.post(
        "/api/design/generate",
        files={"image": ("test.png", create_test_image(), "image/png")},
        data={
            "prompt": "test design 4",
            "num_inference_steps": 5,
            "session_id": session_id
        }
    )

    assert response.status_code == 403  # Forbidden


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
