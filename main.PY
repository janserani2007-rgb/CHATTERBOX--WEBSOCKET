from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI()

connections = {}
usernames = {}
rooms = {}

html = """
<!DOCTYPE html>
<html>
<head>
<title>Chatterbox Milestone 3</title>

<style>
body {font-family:Arial;margin:20px;}
#chat {border:1px solid #ccc;height:300px;overflow:auto;padding:10px;margin-bottom:10px;}
.system {color:gray;font-style:italic;}
#typing {color:green;font-size:14px;}
</style>

</head>

<body>

<h2>Chatterbox – Rooms + Typing</h2>

<label>Select Room:</label>
<select id="room">
<option value="general">General</option>
<option value="tech">Tech</option>
<option value="fun">Fun</option>
</select>

<div id="chat"></div>
<div id="typing"></div>

<input id="msg" placeholder="Type message">
<button onclick="send()">Send</button>

<script>

const chat = document.getElementById("chat");
const typing = document.getElementById("typing");
const roomSelect = document.getElementById("room");

const username = prompt("Enter your name:");

const ws = new WebSocket("ws://localhost:8000/ws");

ws.onopen = () => {

    ws.send(JSON.stringify({
        type:"join",
        username:username,
        room:roomSelect.value
    }));

};

ws.onmessage = (event) => {

    const data = JSON.parse(event.data);
    const div = document.createElement("div");

    if(data.type==="chat"){
        div.innerHTML = "<b>"+data.user+":</b> "+data.message;
        chat.appendChild(div);
    }

    if(data.type==="system"){
        div.classList.add("system");
        div.innerText = data.message;
        chat.appendChild(div);
    }

    if(data.type==="typing"){
        typing.innerText = data.user + " is typing...";
    }

    if(data.type==="stop_typing"){
        typing.innerText = "";
    }

    chat.scrollTop = chat.scrollHeight;
};

function send(){

    const msg = document.getElementById("msg").value;

    ws.send(JSON.stringify({
        type:"chat",
        message:msg
    }));

    ws.send(JSON.stringify({type:"stop_typing"}));

    document.getElementById("msg").value="";
}

document.getElementById("msg").addEventListener("input", ()=>{
    ws.send(JSON.stringify({type:"typing"}));
});

</script>

</body>
</html>
"""

@app.get("/")
async def home():
    return HTMLResponse(html)


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):

    await ws.accept()

    try:

        data = await ws.receive_json()

        username = data.get("username","Anonymous")
        room = data.get("room","general")

        connections[ws] = ws
        usernames[ws] = username
        rooms[ws] = room

        await broadcast(room,{
            "type":"system",
            "message":f"{username} joined {room} "
        })

        while True:

            data = await ws.receive_json()

            if data["type"]=="chat":

                await broadcast(room,{
                    "type":"chat",
                    "user":username,
                    "message":data["message"]
                })

            if data["type"]=="typing":

                await broadcast(room,{
                    "type":"typing",
                    "user":username
                })

            if data["type"]=="stop_typing":

                await broadcast(room,{
                    "type":"stop_typing"
                })

    except WebSocketDisconnect:

        left_user = usernames.get(ws,"Someone")
        room = rooms.get(ws)

        connections.pop(ws,None)
        usernames.pop(ws,None)
        rooms.pop(ws,None)

        await broadcast(room,{
            "type":"system",
            "message":f"{left_user} left {room} "
        })


async def broadcast(room,data):

    for connection in connections:
        if rooms.get(connection)==room:
            await connection.send_json(data)


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)