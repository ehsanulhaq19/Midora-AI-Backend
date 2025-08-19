"""
Query Category Service
Handles categorization of user queries using DeepSeek AI
"""

from openai import AsyncOpenAI
from typing import Dict, Any, Optional
from app.core.config import settings
from app.constants.model_constants import QUERY_CATEGORIES
from app.constants.error_types import ERROR_QUERY_CATEGORIZATION_FAILED
from app.constants.error_messages import ERROR_MESSAGES


class QueryCategoryService:
    """
    Service for categorizing user queries using DeepSeek AI
    """
    
    def __init__(self):
        """Initialize the service with DeepSeek API configuration"""
        self.client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url="https://api.deepseek.com"
        )
        self.model = "deepseek-chat"
        
    async def _make_api_request(self, prompt: str) -> Optional[str]:
        """
        Make API request to DeepSeek for query categorization
        
        Args:
            prompt: The prompt to send to DeepSeek
            
        Returns:
            Response content or None if error
        """
        if not settings.deepseek_api_key:
            return None
            
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a query categorization expert. Analyze the user query and respond with exactly one of these categories: code, creative, analytical, general, unethical. Only respond with the category name, nothing else."
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                max_tokens=10,
                temperature=0.1
            )
            
            return response.choices[0].message.content.strip().lower()
                    
        except Exception:
            return None
    
    def _validate_category(self, category: str) -> str:
        """
        Validate and normalize the returned category
        
        Args:
            category: The category returned from DeepSeek
            
        Returns:
            Validated category or 'general' as default
        """
        valid_categories = list(QUERY_CATEGORIES.values())
        
        category = category.strip().lower()
        
        if category in valid_categories:
            return category
            
        category_mapping = {
            "coding": QUERY_CATEGORIES["CODE"],
            "programming": QUERY_CATEGORIES["CODE"],
            "development": QUERY_CATEGORIES["CODE"],
            "artistic": QUERY_CATEGORIES["CREATIVE"],
            "creative writing": QUERY_CATEGORIES["CREATIVE"],
            "analysis": QUERY_CATEGORIES["ANALYTICAL"],
            "analytical": QUERY_CATEGORIES["ANALYTICAL"],
            "inappropriate": QUERY_CATEGORIES["UNETHICAL"],
            "harmful": QUERY_CATEGORIES["UNETHICAL"]
        }
        
        if category in category_mapping:
            return category_mapping[category]
            
        return QUERY_CATEGORIES["GENERAL"]
    
    async def categorize_query(self, user_query: str) -> Dict[str, Any]:
        """
        Categorize a user query using DeepSeek AI
        
        Args:
            user_query: The user's query to categorize
            
        Returns:
            Dictionary containing category and metadata
        """
        if not user_query or not user_query.strip():
            return {
                "category": QUERY_CATEGORIES["GENERAL"],
                "confidence": 0.0,
                "error": "Empty query provided"
            }
        
        prompt = f"""
        Please categorize the following user query into exactly one of these categories:
        - code: Programming, software development, technical implementation
        - creative: Creative writing, artistic content, storytelling, design
        - analytical: Data analysis, research, problem-solving, logical reasoning
        - general: General questions, information requests, casual conversation
        - unethical: Harmful, inappropriate, or unethical content
        
        User query: {user_query}
        
        Respond with only the category name.
        """
        
        raw_category = await self._make_api_request(prompt)
        
        if not raw_category:
            return {
                "category": QUERY_CATEGORIES["GENERAL"],
                "confidence": 0.5,
                "error": ERROR_MESSAGES[ERROR_QUERY_CATEGORIZATION_FAILED]
            }
        
        validated_category = self._validate_category(raw_category)
        
        confidence = self._calculate_confidence(raw_category, validated_category)
        
        return {
            "category": validated_category,
            "confidence": confidence,
            "raw_response": raw_category,
            "error": None
        }
    
    def _calculate_confidence(self, raw_category: str, validated_category: str) -> float:
        """
        Calculate confidence score for the categorization
        
        Args:
            raw_category: Original response from API
            validated_category: Validated category
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if raw_category == validated_category:
            return 0.9
            
        if raw_category in ["coding", "programming", "creative writing", "analysis"]:
            return 0.7
            
        return 0.5
    
    async def batch_categorize_queries(self, queries: list) -> list:
        """
        Categorize multiple queries in batch
        
        Args:
            queries: List of user queries
            
        Returns:
            List of categorization results
        """
        results = []
        
        for query in queries:
            result = await self.categorize_query(query)
            results.append(result)
            
        return results 