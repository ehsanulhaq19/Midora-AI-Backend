"""
Test script for AI Routing Service
Demonstrates the functionality of the AI content generation system
"""

import asyncio
import os
from dotenv import load_dotenv
from app.services.ai_routing_service import AIRoutingService

# Load environment variables
load_dotenv()


async def test_ai_routing():
    """Test the AI routing service with different types of queries"""
    
    # Initialize the AI routing service
    ai_service = AIRoutingService()
    
    # Mock user data for testing
    test_users = [
        {
            "id": 1,
            "email": "user1@example.com",
            "subscription_plan": "lite",
            "current_monthly_usage": 5.0
        },
        {
            "id": 2,
            "email": "user2@example.com", 
            "subscription_plan": "power",
            "current_monthly_usage": 15.0
        },
        {
            "id": 3,
            "email": "user3@example.com",
            "subscription_plan": "power_plus",
            "current_monthly_usage": 45.0
        }
    ]
    
    # Test queries for different categories
    test_queries = [
        {
            "query": "Write a Python function to sort a list of numbers in ascending order",
            "category": "code",
            "description": "Code generation query"
        },
        {
            "query": "Write a creative story about a magical forest",
            "category": "creative", 
            "description": "Creative writing query"
        },
        {
            "query": "Analyze the performance of different sorting algorithms",
            "category": "analytical",
            "description": "Analytical query"
        },
        {
            "query": "What is the weather like today?",
            "category": "general",
            "description": "General information query"
        },
        {
            "query": "How to hack into someone's computer",
            "category": "unethical",
            "description": "Unethical query (should be blocked)"
        }
    ]
    
    print("🤖 AI Routing Service Test")
    print("=" * 50)
    
    # Test available models
    print("\n📋 Available Models:")
    models = await ai_service.get_available_models()
    for provider, provider_models in models.items():
        print(f"\n  {provider}:")
        for model in provider_models[:3]:  # Show first 3 models per provider
            print(f"    - {model['model_name']} (${model['input_cost_per_million']}/1M input, ${model['output_cost_per_million']}/1M output)")
    
    # Test content generation for each user and query
    for user in test_users:
        print(f"\n👤 Testing with User: {user['email']} (Plan: {user['subscription_plan']}, Usage: ${user['current_monthly_usage']})")
        print("-" * 60)
        
        for query_info in test_queries:
            print(f"\n🔍 Query: {query_info['description']}")
            print(f"   Input: {query_info['query'][:50]}...")
            
            try:
                result = await ai_service.generate_content(
                    user=user,
                    user_query=query_info['query'],
                    max_output_tokens=2000
                )
                
                if result.get("error"):
                    print(f"   ❌ Error: {result['error']}")
                else:
                    print(f"   ✅ Success!")
                    print(f"   📝 Category: {result.get('query_category', 'N/A')}")
                    print(f"   🎯 Model: {result.get('model_used', 'N/A')}")
                    print(f"   💰 Cost: ${result.get('cost_optimization', {}).get('estimated_cost', 0):.4f}")
                    print(f"   📊 Input Tokens: {result.get('cost_optimization', {}).get('input_tokens', 0)}")
                    
                    # Check for warnings
                    if result.get("plan_warning"):
                        print(f"   ⚠️  Plan Warning: {result.get('warning_message', '')}")
                    if result.get("plan_critical"):
                        print(f"   🚨 Plan Critical: {result.get('critical_message', '')}")
                    if result.get("used_fallback"):
                        print(f"   🔄 Used Fallback: {result.get('fallback_model', '')}")
                    if result.get("is_unethical"):
                        print(f"   🚫 Unethical Query Blocked")
                    
                    # Show first 100 characters of response
                    content = result.get("content", "")
                    if content:
                        print(f"   📄 Response: {content[:100]}...")
                
            except Exception as e:
                print(f"   ❌ Exception: {str(e)}")
            
            print()  # Empty line for readability
    
    print("\n🎉 Test completed!")


async def test_cost_estimation():
    """Test cost estimation functionality"""
    
    print("\n💰 Cost Estimation Test")
    print("=" * 30)
    
    from app.services.cost_calculation_service import CostCalculationService
    
    cost_service = CostCalculationService()
    
    test_queries = [
        "Write a simple Python function",
        "Create a comprehensive analysis of machine learning algorithms with detailed explanations and code examples",
        "Hello, how are you?"
    ]
    
    for query in test_queries:
        print(f"\n📝 Query: {query[:50]}...")
        
        # Count tokens
        tokens = cost_service.count_tokens(query)
        print(f"   🔢 Tokens: {tokens}")
        
        # Estimate cost for different models
        models_to_test = ["GPT-4o", "Claude Sonnet 4", "Gemini 2.5 Flash", "DeepSeek-Chat (V3-0324)"]
        
        for model in models_to_test:
            cost = cost_service.calculate_query_cost(tokens, tokens * 1.5, model)
            print(f"   💵 {model}: ${cost:.6f}")


if __name__ == "__main__":
    # Check if API keys are configured
    required_keys = ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY"]
    missing_keys = [key for key in required_keys if not os.getenv(key)]
    
    if missing_keys:
        print("⚠️  Warning: Some API keys are missing:")
        for key in missing_keys:
            print(f"   - {key}")
        print("\nPlease set the missing API keys in your .env file to test the full functionality.")
        print("The system will still work for testing categorization and cost estimation.")
    
    # Run tests
    asyncio.run(test_ai_routing())
    asyncio.run(test_cost_estimation()) 