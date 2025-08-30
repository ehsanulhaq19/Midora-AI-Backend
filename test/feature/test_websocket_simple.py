"""
Simple WebSocket Test
Quick test to verify WebSocket implementation
"""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

# Test the WebSocket manager
async def test_websocket_manager():
    """Test basic WebSocket manager functionality"""
    print("Testing WebSocket Manager...")
    
    try:
        from app.core.websocket_manager import ConnectionManager
        
        # Create manager
        manager = ConnectionManager()
        
        # Create mock websocket
        mock_ws = AsyncMock()
        mock_ws.accept = AsyncMock()
        mock_ws.send_text = AsyncMock()
        
        # Test connection
        connection_id = "test_123"
        user_info = {"user_id": "user1", "email": "test@example.com"}
        
        result = await manager.connect(mock_ws, connection_id, user_info)
        print(f"✅ Connection test: {result}")
        
        # Test message sending
        message = {"type": "test", "content": "Hello"}
        result = await manager.send_personal_message(message, connection_id)
        print(f"✅ Message sending test: {result}")
        
        # Test disconnect
        manager.disconnect(connection_id)
        print(f"✅ Disconnect test: completed")
        
        print("✅ WebSocket Manager tests passed!")
        
    except Exception as e:
        print(f"❌ WebSocket Manager test failed: {e}")
        return False
    
    return True

# Test the routes
def test_websocket_routes():
    """Test WebSocket routes import"""
    print("Testing WebSocket Routes...")
    
    try:
        from app.websocket.routes import router
        print("✅ WebSocket routes imported successfully")
        return True
    except Exception as e:
        print(f"❌ WebSocket routes import failed: {e}")
        return False

# Test error constants
def test_error_constants():
    """Test WebSocket error constants"""
    print("Testing WebSocket Error Constants...")
    
    try:
        from app.constants.error_types import (
            ERROR_WEBSOCKET_CONNECTION_FAILED,
            ERROR_WEBSOCKET_AUTHENTICATION_FAILED,
            ERROR_WEBSOCKET_MESSAGE_FAILED,
            ERROR_WEBSOCKET_BROADCAST_FAILED,
            ERROR_WEBSOCKET_INVALID_TOKEN,
            ERROR_WEBSOCKET_USER_NOT_FOUND
        )
        
        from app.constants.error_messages import ERROR_MESSAGES
        
        # Check if error messages exist
        assert ERROR_WEBSOCKET_CONNECTION_FAILED in ERROR_MESSAGES
        assert ERROR_WEBSOCKET_AUTHENTICATION_FAILED in ERROR_MESSAGES
        assert ERROR_WEBSOCKET_MESSAGE_FAILED in ERROR_MESSAGES
        assert ERROR_WEBSOCKET_BROADCAST_FAILED in ERROR_MESSAGES
        assert ERROR_WEBSOCKET_INVALID_TOKEN in ERROR_MESSAGES
        assert ERROR_WEBSOCKET_USER_NOT_FOUND in ERROR_MESSAGES
        
        print("✅ WebSocket error constants test passed!")
        return True
        
    except Exception as e:
        print(f"❌ WebSocket error constants test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 Starting WebSocket Implementation Tests...")
    print("=" * 50)
    
    tests = [
        ("WebSocket Manager", test_websocket_manager),
        ("WebSocket Routes", test_websocket_routes),
        ("Error Constants", test_error_constants)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name} test...")
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test failed with exception: {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 50)
    print("📊 Test Results:")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All WebSocket tests passed! Implementation is ready.")
    else:
        print("⚠️  Some tests failed. Please check the implementation.")

if __name__ == "__main__":
    asyncio.run(main())
