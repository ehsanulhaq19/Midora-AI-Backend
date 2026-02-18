"""
WebSocket Test Client
Test script to verify WebSocket functionality including connection, authentication, and broadcasting
"""

import asyncio
import json
import websockets
import requests
import time
from typing import Dict, Any


class WebSocketTestClient:
    """
    Test client for WebSocket functionality
    """

    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize the test client
        
        Args:
            base_url: Base URL of the API server
        """
        self.base_url = base_url
        self.ws_url = base_url.replace("http", "ws")
        self.access_token = None
        self.websocket = None

    def login(self, email: str, password: str) -> bool:
        """
        Login to get access token
        
        Args:
            email: User email
            password: User password
            
        Returns:
            bool: True if login successful, False otherwise
        """
        try:
            login_data = {
                "email": email,
                "password": password
            }
            
            response = requests.post(f"{self.base_url}/api/v1/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("access_token")
                print(f"✅ Login successful for {email}")
                return True
            else:
                print(f"❌ Login failed for {email}: {response.status_code}")
                print(f"Response: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Login error: {e}")
            return False

    async def connect_websocket(self) -> bool:
        """
        Connect to WebSocket endpoint
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            if not self.access_token:
                print("❌ No access token available. Please login first.")
                return False
            
            ws_uri = f"{self.ws_url}/api/v1/ws/general?token={self.access_token}"
            self.websocket = await websockets.connect(ws_uri)
            print("✅ WebSocket connected successfully")
            return True
        except Exception as e:
            print(f"❌ WebSocket connection failed: {e}")
            return False

    async def send_message(self, message: str) -> bool:
        """
        Send a message through WebSocket
        
        Args:
            message: Message to send
            
        Returns:
            bool: True if message sent successfully, False otherwise
        """
        try:
            if not self.websocket:
                print("❌ WebSocket not connected")
                return False
            
            message_data = {
                "message": message,
                "timestamp": time.time()
            }
            
            await self.websocket.send(json.dumps(message_data))
            print(f"✅ Message sent: {message}")
            return True
        except Exception as e:
            print(f"❌ Failed to send message: {e}")
            return False

    async def receive_messages(self, timeout: int = 10) -> None:
        """
        Receive and display messages from WebSocket
        
        Args:
            timeout: Timeout in seconds for receiving messages
        """
        try:
            if not self.websocket:
                print("❌ WebSocket not connected")
                return
            
            print(f"📡 Listening for messages (timeout: {timeout}s)...")
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                try:
                    message = await asyncio.wait_for(self.websocket.recv(), timeout=1.0)
                    data = json.loads(message)
                    
                    message_type = data.get("type", "unknown")
                    
                    if message_type == "connection_established":
                        print(f"🔗 {message_type}: {data.get('message')}")
                        print(f"   Connection ID: {data.get('connection_id')}")
                        print(f"   User Info: {data.get('user_info')}")
                    elif message_type == "connection_stats":
                        print(f"📊 {message_type}:")
                        print(f"   Total Connections: {data.get('total_connections')}")
                        print(f"   Authenticated Users: {data.get('authenticated_users')}")
                    elif message_type == "broadcast":
                        print(f"📢 {message_type}:")
                        print(f"   Message: {data.get('message')}")
                        print(f"   Sender: {data.get('sender')}")
                        print(f"   Timestamp: {data.get('timestamp')}")
                    elif message_type == "system_broadcast":
                        print(f"🔔 {message_type}:")
                        print(f"   Message: {data.get('message')}")
                        print(f"   Timestamp: {data.get('timestamp')}")
                    elif message_type == "message_sent":
                        print(f"✅ {message_type}: {data.get('message')}")
                        print(f"   Recipients: {data.get('recipients_count')}")
                    elif message_type == "error":
                        print(f"❌ {message_type}: {data.get('message')}")
                        print(f"   Error Code: {data.get('error_code')}")
                    else:
                        print(f"📨 Unknown message type: {data}")
                        
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    print(f"❌ Error receiving message: {e}")
                    break
                    
        except Exception as e:
            print(f"❌ Error in receive_messages: {e}")

    async def close_websocket(self) -> None:
        """Close WebSocket connection"""
        try:
            if self.websocket:
                await self.websocket.close()
                print("🔌 WebSocket connection closed")
        except Exception as e:
            print(f"❌ Error closing WebSocket: {e}")

    def get_websocket_stats(self) -> Dict[str, Any]:
        """
        Get WebSocket statistics
        
        Returns:
            Dict[str, Any]: WebSocket statistics
        """
        try:
            response = requests.get(f"{self.base_url}/api/v1/ws/stats")
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Failed to get stats: {response.status_code}")
                return {}
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {}

    def broadcast_message(self, message: str) -> bool:
        """
        Broadcast a message using the REST API
        
        Args:
            message: Message to broadcast
            
        Returns:
            bool: True if broadcast successful, False otherwise
        """
        try:
            if not self.access_token:
                print("❌ No access token available. Please login first.")
                return False
            
            headers = {"Authorization": f"Bearer {self.access_token}"}
            broadcast_data = {
                "message": message,
                "timestamp": time.time()
            }
            
            response = requests.post(
                f"{self.base_url}/api/v1/ws/broadcast",
                json=broadcast_data,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Broadcast successful: {data.get('data', {}).get('message')}")
                print(f"   Recipients: {data.get('data', {}).get('recipients_count')}")
                return True
            else:
                print(f"❌ Broadcast failed: {response.status_code}")
                print(f"Response: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Broadcast error: {e}")
            return False


async def test_websocket_functionality():
    """
    Test WebSocket functionality with multiple scenarios
    """
    print("🚀 Starting WebSocket functionality test...")
    print("=" * 50)
    
    # Initialize test client
    client = WebSocketTestClient()
    
    # Test 1: Login
    print("\n1️⃣ Testing Login...")
    if not client.login("test@example.com", "password123"):
        print("❌ Login failed. Please ensure you have a test user.")
        return
    
    # Test 2: Get initial stats
    print("\n2️⃣ Getting initial WebSocket stats...")
    initial_stats = client.get_websocket_stats()
    print(f"Initial stats: {json.dumps(initial_stats, indent=2)}")
    
    # Test 3: Connect to WebSocket
    print("\n3️⃣ Connecting to WebSocket...")
    if not await client.connect_websocket():
        print("❌ WebSocket connection failed.")
        return
    
    # Test 4: Receive initial messages
    print("\n4️⃣ Receiving initial messages...")
    await client.receive_messages(timeout=5)
    
    # Test 5: Send a message
    print("\n5️⃣ Sending a test message...")
    await client.send_message("Hello from WebSocket test client!")
    
    # Test 6: Receive broadcast confirmation
    print("\n6️⃣ Receiving message confirmation...")
    await client.receive_messages(timeout=5)
    
    # Test 7: Test REST API broadcast
    print("\n7️⃣ Testing REST API broadcast...")
    client.broadcast_message("This is a system broadcast message!")
    
    # Test 8: Receive broadcast message
    print("\n8️⃣ Receiving broadcast message...")
    await client.receive_messages(timeout=5)
    
    # Test 9: Get final stats
    print("\n9️⃣ Getting final WebSocket stats...")
    final_stats = client.get_websocket_stats()
    print(f"Final stats: {json.dumps(final_stats, indent=2)}")
    
    # Test 10: Close connection
    print("\n🔟 Closing WebSocket connection...")
    await client.close_websocket()
    
    print("\n✅ WebSocket functionality test completed!")


async def test_multiple_clients():
    """
    Test WebSocket functionality with multiple clients
    """
    print("\n🔄 Testing multiple WebSocket clients...")
    print("=" * 50)
    
    # Create multiple test clients
    clients = []
    for i in range(3):
        client = WebSocketTestClient()
        if client.login(f"user{i}@example.com", "password123"):
            clients.append(client)
            print(f"✅ Client {i+1} logged in")
        else:
            print(f"❌ Client {i+1} login failed")
    
    if not clients:
        print("❌ No clients could login. Skipping multiple client test.")
        return
    
    # Connect all clients
    print("\n🔗 Connecting all clients...")
    for i, client in enumerate(clients):
        if await client.connect_websocket():
            print(f"✅ Client {i+1} connected")
        else:
            print(f"❌ Client {i+1} connection failed")
    
    # Send message from first client
    print("\n📤 Sending message from client 1...")
    await clients[0].send_message("Hello from client 1!")
    
    # Receive messages on all clients
    print("\n📥 Receiving messages on all clients...")
    receive_tasks = []
    for i, client in enumerate(clients):
        task = asyncio.create_task(client.receive_messages(timeout=5))
        receive_tasks.append(task)
    
    await asyncio.gather(*receive_tasks)
    
    # Close all connections
    print("\n🔌 Closing all connections...")
    for i, client in enumerate(clients):
        await client.close_websocket()
        print(f"✅ Client {i+1} disconnected")
    
    print("✅ Multiple client test completed!")


if __name__ == "__main__":
    print("WebSocket Test Client")
    print("Make sure the server is running on http://localhost:8000")
    print("You may need to create test users first.")
    print()
    
    # Run tests
    asyncio.run(test_websocket_functionality())
    asyncio.run(test_multiple_clients())
