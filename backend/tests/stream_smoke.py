import asyncio

from app.agent.llm import stream_response

async def main():

    message = "Explain how a computer processor works."

    print(f"You: {message}")
    print("JARVIS: ", end="", flush=True)

    async for delta in stream_response(message):
        print(delta, end="", flush=True)

    print()

if __name__ == "__main__":
    asyncio.run(main())