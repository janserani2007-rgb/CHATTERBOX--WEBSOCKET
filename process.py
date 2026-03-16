from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn
from datetime import datetime

app = FastAPI()

active_connections = []
usernames = {}
rooms = {}

html = """
<!DOCTYPE html>
<html>
<head>
<title>Advanced Chatterbox</title>

<style>

body{
font-family:Arial;
background:#e5ddd5;
display:flex;
justify-content:center;
align-items:center;
height:100vh;
margin:0;
}

#container{
width:430px;
height:650px;
background:white;
display:flex;
flex-direction:column;
border-radius:10px;
overflow:hidden;
}

#header{
background:#075e54;
color:white;
padding:10px;
display:flex;
justify-content:space-between;
}

#chat{
flex:1;
overflow-y:auto;
padding:10px;
background:#ece5dd;
display:flex;
flex-direction:column;
}

.message{
max-width:70%;
padding:8px;
margin:5px;
border-radius:8px;
font-size:14px;
}

.left{
background:white;
align-self:flex-start;
}

.right{
background:#dcf8c6;
align-self:flex-end;
}

.time{
font-size:10px;
color:gray;
}

.system{
text-align:center;
color:gray;
font-style:italic;
}

#typing{
font-size:12px;
color:green;
padding-left:10px;
}

#inputArea{
display:flex;
padding:10px;
background:#f0f0f0;
gap:5px;
}

#msg{
flex:1;
padding:8px;
border-radius:20px;
border:1px solid #ccc;
}

button{
cursor:pointer;
}

#emojiPicker{
display:none;
position:absolute;
bottom:90px;
background:white;
border:1px solid #ccc;
padding:5px;
}

</style>
</head>

<body>

<div id="container">

<div id="header">

<span>Chatterbox</span>

<select id="room">
<option value="general">General</option>
<option value="tech">Tech</option>
<option value="fun">Fun</option>
</select>

</div>

<div id="chat"></div>

<div id="typing"></div>

<div id="emojiPicker">
😀 😍 😂 👍 ❤️ 😎 🎉
</div>

<div id="inputArea">

<input type="file" id="file">

<button id="emojiBtn">😀</button>

<input id="msg" placeholder="Type message">

<button id="send">Send</button>

</div>

</div>

<script>

let username = prompt("Enter your name")

const chat = document.getElementById("chat")
const msg = document.getElementById("msg")
const send = document.getElementById("send")
const typing = document.getElementById("typing")
const room = document.getElementById("room")
const emojiBtn = document.getElementById("emojiBtn")
const emojiPicker = document.getElementById("emojiPicker")
const fileInput = document.getElementById("file")

const socket = new WebSocket("ws://localhost:8000/ws")

/* CONNECT */

socket.addEventListener("open",()=>{

socket.send(JSON.stringify({
type:"join",
username:username,
room:room.value
}))

})

/* RECEIVE */

socket.addEventListener("message",(event)=>{

const data = JSON.parse(event.data)

const div = document.createElement("div")

if(data.type==="chat"){

div.classList.add("message")

if(data.username===username){
div.classList.add("right")
}else{
div.classList.add("left")
}

div.innerHTML =
"<b>"+data.username+"</b><br>"+
data.message+
"<div class='time'>"+data.time+"</div>"+
"<button class='react'>👍</button>"+
"<button class='react'>❤️</button>"+
"<button class='react'>😂</button>"+
"<button class='edit'>Edit</button>"+
"<button class='delete'>Delete</button>"

}

if(data.type==="file"){

div.classList.add("message")

div.innerHTML =
"<b>"+data.username+"</b><br>"+
"<a href='"+data.file+"' download>Download File</a>"+
"<div class='time'>"+data.time+"</div>"

}

if(data.type==="system"){

div.classList.add("system")
div.innerText=data.message

}

if(data.type==="typing"){
typing.innerText=data.username+" typing..."
}

if(data.type==="stop_typing"){
typing.innerText=""
}

chat.appendChild(div)
chat.scrollTop=chat.scrollHeight

})

/* SEND MESSAGE */

function sendMessage(){

if(msg.value==="") return

socket.send(JSON.stringify({
type:"chat",
message:msg.value
}))

socket.send(JSON.stringify({type:"stop_typing"}))

msg.value=""

}

/* SEND BUTTON */

send.addEventListener("click",sendMessage)

/* ENTER KEY SEND */

msg.addEventListener("keypress",(e)=>{

if(e.key==="Enter"){
sendMessage()
}

})

/* TYPING */

msg.addEventListener("input",()=>{
socket.send(JSON.stringify({type:"typing"}))
})

/* ROOM CHANGE */

room.addEventListener("change",()=>{

socket.send(JSON.stringify({
type:"join",
username:username,
room:room.value
}))

chat.innerHTML=""

})

/* EMOJI PICKER */

emojiBtn.addEventListener("click",()=>{

emojiPicker.style.display =
emojiPicker.style.display==="none" ? "block":"none"

})

emojiPicker.addEventListener("click",(e)=>{

msg.value += e.target.innerText

})

/* FILE SEND */

fileInput.addEventListener("change",()=>{

const file=fileInput.files[0]

if(!file) return

const reader=new FileReader()

reader.onload=()=>{

socket.send(JSON.stringify({
type:"file",
file:reader.result
}))

}

reader.readAsDataURL(file)

})

/* CHAT ACTIONS */

chat.addEventListener("click",(e)=>{

if(e.target.className==="react"){

let span=document.createElement("span")
span.innerText=" "+e.target.innerText
e.target.parentElement.appendChild(span)

}

if(e.target.className==="delete"){
e.target.parentElement.remove()
}

if(e.target.className==="edit"){

let newMsg=prompt("Edit message")

if(newMsg){
e.target.parentElement.childNodes[1].nodeValue=newMsg
}

}

})

</script>

</body>
</html>
"""

@app.get("/")
async def home():
    return HTMLResponse(html)

async def broadcast(room,data):
    for conn in active_connections:
        if rooms.get(conn)==room:
            await conn.send_json(data)

@app.websocket("/ws")
async def websocket_endpoint(ws:WebSocket):

    await ws.accept()
    active_connections.append(ws)

    try:

        while True:

            data=await ws.receive_json()

            if data["type"]=="join":

                username=data["username"]
                room=data["room"]

                usernames[ws]=username
                rooms[ws]=room

                await broadcast(room,{
                "type":"system",
                "message":f"{username} joined {room}"
                })

            if data["type"]=="chat":

                username=usernames.get(ws)
                room=rooms.get(ws)

                time=datetime.now().strftime("%H:%M")

                await broadcast(room,{
                "type":"chat",
                "username":username,
                "message":data["message"],
                "time":time
                })

            if data["type"]=="file":

                username=usernames.get(ws)
                room=rooms.get(ws)

                time=datetime.now().strftime("%H:%M")

                await broadcast(room,{
                "type":"file",
                "username":username,
                "file":data["file"],
                "time":time
                })

            if data["type"]=="typing":

                username=usernames.get(ws)
                room=rooms.get(ws)

                await broadcast(room,{
                "type":"typing",
                "username":username
                })

            if data["type"]=="stop_typing":

                room=rooms.get(ws)

                await broadcast(room,{
                "type":"stop_typing"
                })

    except WebSocketDisconnect:

        user=usernames.get(ws,"Someone")
        room=rooms.get(ws)

        active_connections.remove(ws)
        usernames.pop(ws,None)
        rooms.pop(ws,None)

        await broadcast(room,{
        "type":"system",
        "message":f"{user} left {room}"
        })

if __name__=="__main__":
    uvicorn.run("process:app",host="localhost",port=8000,reload=True)