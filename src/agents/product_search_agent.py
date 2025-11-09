"""
Product Search Agent
AI-powered agent system for searching and recommending similar products
Uses web scraping and Gemini for intelligent product matching
"""

import asyncio
import httpx
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import json
import google.generativeai as genai
from dataclasses import dataclass
import os
from urllib.parse import quote_plus


@dataclass
class ProductResult:
    """Represents a product search result"""
    name: str
    price: Optional[str]
    url: str
    image_url: Optional[str]
    source: str  # shopping mall name
    similarity_score: float  # 0-1, how similar to the target item
    description: Optional[str] = None


class ProductSearchAgent:
    """
    Intelligent agent for searching similar products online
    Combines web scraping with AI-powered similarity matching
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize product search agent

        Args:
            api_key: Google API key for Gemini (if None, reads from env)
        """
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            print("Warning: No Google API key found. AI-powered ranking disabled.")
            self.model = None

        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    async def search_product(
        self,
        item_name: str,
        item_description: str,
        keywords: List[str],
        max_results: int = 10
    ) -> List[ProductResult]:
        """
        Search for similar products across multiple sources

        Args:
            item_name: Name of the item to search
            item_description: Detailed description
            keywords: Search keywords
            max_results: Maximum number of results to return

        Returns:
            List of product results sorted by similarity
        """
        print(f"\nSearching for: {item_name}")
        print(f"Keywords: {', '.join(keywords)}")

        # Search across multiple platforms
        all_results = []

        # Search on different platforms (demo implementation)
        for keyword in keywords[:2]:  # Limit to avoid rate limiting
            results = await self._search_naver_shopping(keyword, max_results=5)
            all_results.extend(results)

        # Rank results by similarity using AI
        if self.model and all_results:
            ranked_results = await self._rank_by_similarity(
                item_name,
                item_description,
                all_results
            )
        else:
            ranked_results = all_results

        return ranked_results[:max_results]

    async def _search_naver_shopping(
        self,
        query: str,
        max_results: int = 10
    ) -> List[ProductResult]:
        """
        Search Naver Shopping (demo implementation)
        In production, use official Naver Shopping API
        """
        results = []

        # For prototype: simulate search results
        # In production, implement actual API calls or scraping
        print(f"  Searching Naver Shopping for: {query}")

        # Demo data structure
        demo_results = [
            ProductResult(
                name=f"{query} - Style A",
                price="129,000원",
                url=f"https://shopping.naver.com/search?query={quote_plus(query)}",
                image_url=None,
                source="Naver Shopping",
                similarity_score=0.0
            ),
            ProductResult(
                name=f"{query} - Style B",
                price="89,000원",
                url=f"https://shopping.naver.com/search?query={quote_plus(query)}",
                image_url=None,
                source="Naver Shopping",
                similarity_score=0.0
            )
        ]

        return demo_results[:max_results]

    async def _search_coupang(
        self,
        query: str,
        max_results: int = 10
    ) -> List[ProductResult]:
        """
        Search Coupang (demo implementation)
        Requires Coupang Partners API for production
        """
        results = []
        print(f"  Searching Coupang for: {query}")

        # Demo implementation
        demo_results = [
            ProductResult(
                name=f"{query} - Coupang's Choice",
                price="99,000원",
                url=f"https://www.coupang.com/np/search?q={quote_plus(query)}",
                image_url=None,
                source="Coupang",
                similarity_score=0.0
            )
        ]

        return demo_results[:max_results]

    async def _rank_by_similarity(
        self,
        target_name: str,
        target_description: str,
        products: List[ProductResult]
    ) -> List[ProductResult]:
        """
        Use Gemini to rank products by similarity to target item
        """
        if not self.model or not products:
            return products

        print(f"  Ranking {len(products)} products by similarity...")

        # Prepare product list for AI
        product_list = []
        for i, product in enumerate(products):
            product_list.append({
                "index": i,
                "name": product.name,
                "price": product.price,
                "description": product.description or "No description"
            })

        prompt = f"""
        Target Item:
        - Name: {target_name}
        - Description: {target_description}

        Available Products:
        {json.dumps(product_list, indent=2, ensure_ascii=False)}

        Task: Rank these products by similarity to the target item.
        Consider: style, material, color, design, functionality

        Return a JSON array with similarity scores (0.0 to 1.0):
        [
          {{"index": 0, "similarity_score": 0.85}},
          {{"index": 1, "similarity_score": 0.72}}
        ]

        Return ONLY the JSON array, no additional text.
        """

        try:
            response = self.model.generate_content(prompt)
            scores = self._parse_similarity_scores(response.text)

            # Update similarity scores
            for score_data in scores:
                idx = score_data["index"]
                if 0 <= idx < len(products):
                    products[idx].similarity_score = score_data["similarity_score"]

            # Sort by similarity score
            products.sort(key=lambda x: x.similarity_score, reverse=True)

        except Exception as e:
            print(f"  Error in AI ranking: {e}")

        return products

    def _parse_similarity_scores(self, response_text: str) -> List[Dict]:
        """Parse similarity scores from Gemini response"""
        try:
            cleaned = response_text.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            scores = json.loads(cleaned)
            return scores
        except json.JSONDecodeError:
            return []

    async def batch_search(
        self,
        items: List[Dict],
        max_results_per_item: int = 5
    ) -> Dict[str, List[ProductResult]]:
        """
        Search for multiple items in parallel

        Args:
            items: List of dicts with 'name', 'description', 'keywords'
            max_results_per_item: Max results per item

        Returns:
            Dictionary mapping item names to their search results
        """
        tasks = []
        for item in items:
            task = self.search_product(
                item_name=item["name"],
                item_description=item["description"],
                keywords=item["keywords"],
                max_results=max_results_per_item
            )
            tasks.append((item["name"], task))

        results = {}
        for name, task in tasks:
            results[name] = await task

        return results


# Example usage
if __name__ == "__main__":
    async def test_agent():
        agent = ProductSearchAgent()

        # Test search
        results = await agent.search_product(
            item_name="Modern Coffee Table",
            item_description="Round wooden coffee table with light oak finish and slim metal legs",
            keywords=["round wooden coffee table", "oak coffee table", "scandinavian table"],
            max_results=5
        )

        print(f"\n\nFound {len(results)} products:")
        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result.name}")
            print(f"   Price: {result.price}")
            print(f"   Source: {result.source}")
            print(f"   Similarity: {result.similarity_score:.2f}")
            print(f"   URL: {result.url}")

    # Run test
    asyncio.run(test_agent())
