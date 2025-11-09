"""
Quick Start Example
Complete workflow demonstration
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from PIL import Image
from models.interior_synthesis import InteriorSynthesizer
from models.scene_analyzer import SceneAnalyzer
from agents.product_search_agent import ProductSearchAgent
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def main():
    """
    Complete workflow:
    1. Generate interior design
    2. Analyze scene and detect objects
    3. Search for similar products
    """

    print("=" * 60)
    print("AI Interior Design - Quick Start Demo")
    print("=" * 60)

    # Sample image path (replace with your own)
    image_path = "../data/sample_images/room.jpg"

    if not os.path.exists(image_path):
        print(f"\nError: Image not found at {image_path}")
        print("Please add a room image to data/sample_images/room.jpg")
        return

    # Load original image
    print("\n[1/5] Loading original image...")
    original_image = Image.open(image_path).convert("RGB")
    print(f"    Image size: {original_image.size}")

    # Step 1: Generate Interior Design
    print("\n[2/5] Generating interior design...")
    print("    (This may take 1-2 minutes on first run)")

    synthesizer = InteriorSynthesizer()

    design_prompt = """
    modern minimalist style with:
    - natural wood furniture
    - neutral color palette
    - indoor plants
    - good natural lighting
    - clean and organized space
    """

    generated_image = synthesizer.generate_interior(
        image=original_image,
        prompt=design_prompt,
        num_inference_steps=30
    )

    # Save result
    output_dir = "../data/cache"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "demo_result.png")
    generated_image.save(output_path)
    print(f"    ✓ Design saved to: {output_path}")

    # Step 2: Analyze Scene
    print("\n[3/5] Analyzing scene and detecting objects...")

    analyzer = SceneAnalyzer()
    detected_objects = analyzer.analyze_scene(
        image=generated_image,
        focus_on_new_items=True,
        original_image=original_image
    )

    print(f"    ✓ Detected {len(detected_objects)} new items:")
    for i, obj in enumerate(detected_objects, 1):
        print(f"\n    {i}. {obj.name}")
        print(f"       Category: {obj.category}")
        print(f"       Description: {obj.description[:80]}...")
        print(f"       Price Range: {obj.estimated_price_range}")

    # Step 3: Search Products
    if detected_objects:
        print("\n[4/5] Searching for similar products...")

        agent = ProductSearchAgent()

        # Search for first 3 items
        for obj in detected_objects[:3]:
            print(f"\n    Searching for: {obj.name}")

            results = await agent.search_product(
                item_name=obj.name,
                item_description=obj.description,
                keywords=obj.search_keywords,
                max_results=3
            )

            if results:
                print(f"    Found {len(results)} products:")
                for i, product in enumerate(results, 1):
                    print(f"      {i}. {product.name}")
                    print(f"         Price: {product.price}")
                    print(f"         Source: {product.source}")
                    print(f"         Similarity: {product.similarity_score:.2f}")
            else:
                print("    No products found")

    # Step 4: Generate Shopping List
    print("\n[5/5] Generating shopping list...")

    shopping_list = analyzer.generate_shopping_list(detected_objects)

    print("\n    Shopping List by Category:")
    for category, items in shopping_list.items():
        print(f"\n    {category.upper()}:")
        for item in items:
            print(f"      - {item['name']}")
            print(f"        {item['price_range']}")

    print("\n" + "=" * 60)
    print("Demo completed successfully!")
    print("=" * 60)
    print(f"\nGenerated image saved to: {output_path}")
    print("\nNext steps:")
    print("1. Check the generated image")
    print("2. Try with your own room images")
    print("3. Experiment with different prompts")
    print("4. Run the API server: python src/api/server.py")


if __name__ == "__main__":
    asyncio.run(main())
