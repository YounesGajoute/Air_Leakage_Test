"""
WebSocket API routes for real-time telemetry
"""
import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set, List, Optional

router = APIRouter(prefix="/ws", tags=["websocket"])

# Set up logger for WebSocket operations
logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - [WEBSOCKET] - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: Dict[WebSocket, Set[str]] = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept a WebSocket connection"""
        await websocket.accept()
        self.active_connections[websocket] = set()
        client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
        logger.info(f"🔌 WebSocket CONNECTED - Client: {client_info}, Active connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
            subscribed_channels = self.active_connections[websocket]
            del self.active_connections[websocket]
            logger.info(f"🔌 WebSocket DISCONNECTED - Client: {client_info}, Subscribed channels: {subscribed_channels}, Active connections: {len(self.active_connections)}")
    
    def subscribe(self, websocket: WebSocket, channels: List[str]):
        """Subscribe websocket to channels"""
        if websocket in self.active_connections:
            self.active_connections[websocket].update(channels)
            client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
            logger.info(f"📥 WebSocket SUBSCRIBE - Client: {client_info}, Channels: {channels}, All subscriptions: {self.active_connections[websocket]}")
    
    def unsubscribe(self, websocket: WebSocket, channels: List[str]):
        """Unsubscribe websocket from channels"""
        if websocket in self.active_connections:
            self.active_connections[websocket] -= set(channels)
            client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
            logger.info(f"📤 WebSocket UNSUBSCRIBE - Client: {client_info}, Channels: {channels}, Remaining subscriptions: {self.active_connections[websocket]}")
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to a specific websocket"""
        try:
            message_json = json.dumps(message)
            await websocket.send_text(message_json)
            client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
            logger.info(f"📤 WebSocket OUTGOING (PERSONAL) - Client: {client_info}, Message: {message_json}")
        except Exception as e:
            logger.error(f"❌ Error sending personal message: {e}, Message: {json.dumps(message)}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: dict, channels: Optional[List[str]] = None):
        """Broadcast message to all websockets subscribed to specified channels"""
        if channels is None:
            channels = []
        
        message_json = json.dumps(message)
        message_type = message.get("type", "unknown")
        
        disconnected = []
        recipients_count = 0
        for websocket, subscribed_channels in self.active_connections.items():
            # If no channels specified, send to all
            # If channels specified, only send if websocket is subscribed to any of them
            if not channels or subscribed_channels.intersection(set(channels)):
                try:
                    await websocket.send_text(message_json)
                    recipients_count += 1
                except Exception as e:
                    logger.error(f"❌ Error broadcasting message to client: {e}")
                    disconnected.append(websocket)
        
        # Log broadcast details
        logger.info(f"📢 WebSocket BROADCAST - Type: {message_type}, Channels: {channels}, Recipients: {recipients_count}/{len(self.active_connections)}, Message: {message_json}")
        
        # Clean up disconnected websockets
        for ws in disconnected:
            self.disconnect(ws)


manager = ConnectionManager()


@router.websocket("/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    """
    WebSocket endpoint for real-time telemetry data
    Streams pressure readings, test status, counter status, and other real-time updates
    """
    await manager.connect(websocket)
    
    try:
        # Send welcome message
        await manager.send_personal_message({
            "type": "connected",
            "message": "WebSocket connected successfully"
        }, websocket)
        
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
            logger.info(f"📥 WebSocket INCOMING - Client: {client_info}, Raw data: {data}")
            
            try:
                message = json.loads(data)
                logger.info(f"📥 WebSocket INCOMING (PARSED) - Client: {client_info}, Message type: {message.get('type', 'unknown')}, Full message: {json.dumps(message)}")
                
                # Handle subscription requests
                if message.get("type") == "subscribe":
                    channels = message.get("channels", [])
                    manager.subscribe(websocket, channels)
                    await manager.send_personal_message({
                        "type": "subscribed",
                        "channels": channels
                    }, websocket)
                
                # Handle unsubscribe requests
                elif message.get("type") == "unsubscribe":
                    channels = message.get("channels", [])
                    manager.unsubscribe(websocket, channels)
                    await manager.send_personal_message({
                        "type": "unsubscribed",
                        "channels": channels
                    }, websocket)
                
                # Handle ping/pong for keepalive
                elif message.get("type") == "ping":
                    await manager.send_personal_message({
                        "type": "pong",
                        "timestamp": message.get("timestamp")
                    }, websocket)
                
                # Echo other messages for debugging
                else:
                    await manager.send_personal_message({
                        "type": "echo",
                        "data": message
                    }, websocket)
            
            except json.JSONDecodeError as e:
                logger.error(f"❌ WebSocket JSON DECODE ERROR - Client: {client_info}, Data: {data}, Error: {e}")
                await manager.send_personal_message({
                    "type": "error",
                    "message": "Invalid JSON format"
                }, websocket)
    
    except WebSocketDisconnect:
        client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
        logger.info(f"🔌 WebSocket DISCONNECT (Normal) - Client: {client_info}")
        manager.disconnect(websocket)
    except Exception as e:
        client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
        logger.error(f"❌ WebSocket ERROR - Client: {client_info}, Error: {e}", exc_info=True)
        manager.disconnect(websocket)

