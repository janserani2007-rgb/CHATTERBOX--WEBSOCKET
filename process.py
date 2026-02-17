from fastapi import FastAPI, WebSocket
import uvicorn

app = FastAPI()


@app.get("/")
async def check():
    return {"message": "WebSocket Server is running"}


@app.websocket("/ws")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    print("Client connected")

    count = 0

    try:
        while True:
            msg = await websocket.receive_text()
            count += 1

            print(f"Message {count}: {msg}")

            await websocket.send_text(
                f"Server received message {count}: {msg}"
            )

    except Exception:
        print("Client disconnected")


if __name__ == "__main__":
    uvicorn.run("process:app", host="localhost", port=8000, reload=True)
