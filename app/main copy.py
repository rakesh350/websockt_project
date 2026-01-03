from fastapi import (FastAPI, WebSocket, Cookie, Query, Depends, status, WebSocketException)
from fastapi.responses import HTMLResponse
from starlette.websockets import WebSocketDisconnect
from typing import Annotated

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <label>Item ID: <input type="text" id="itemId" autocomplete="off" value="foo"/></label>
            <label>Token: <input type="text" id="token" autocomplete="off" value="bar"/></label>
            <button onclick="connect(event)">Connect</button>
            <hr/>
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
            var ws = null;
           
            function connect(e){
                var item_id = document.getElementById('itemId')
                var token = document.getElementById('token')

                ws = new WebSocket("ws://localhost:8000/item/"+item_id.value+"/ws?token="+token.value)
                ws.onmessage = function(event) {
                    var messages = document.getElementById('messages')
                    var message = document.createElement('li')
                    var content = document.createTextNode(event.data)
                    message.appendChild(content)
                    messages.appendChild(message)
                };
                e.preventDefault()
            }

            function sendMessage(event) {
                event.preventDefault()
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                
            }
        </script>
    </body>
</html>
"""

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    async def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast_message(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()


# websocket backend code
@app.get("/")
async def get():
    return HTMLResponse(html)

# depend function
async def get_cookie_or_token(
        websocket: WebSocket,
        session: Annotated[str | None, Cookie()] = None,
        token: Annotated[str | None, Query()] = None
):
    if session is None and token is None:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)
    return session or token


# item id websocket check
@app.websocket('/item/{item_id}/ws')
async def item_websocket_endpoint(*, websocket: WebSocket, item_id: str, q: int | None = None, cookie_or_token: Annotated[str, Depends(get_cookie_or_token)]):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Session or token received : {cookie_or_token}")

        if q is not None:
            await websocket.send_text(
                f"Query Parameter is : {q}"
            )
        await websocket.send_text(f"Message text for item : {item_id} was {data}")


# @app.websocket('/ws')
# async def websocket_endpoint(websocket: WebSocket):
#     await websocket.accept()
#     try:
#         while True:
#             data = await websocket.receive_text()
#             await websocket.send_text(f"Message text was: {data}")
#     except WebSocketDisconnect:
#         print("Client disconnected")
#     except Exception as e:
#         print(f"Error: {e}")
#     finally:
#         print("Websocket connection closed!")