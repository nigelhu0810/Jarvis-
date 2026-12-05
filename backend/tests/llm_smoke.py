import asyncio

from app.agent.llm import generate_response

async def main():

    while True:
        message = input("You: ")

        if message.lower() in ["exit", "quit"]:
            break

        response = await generate_response(message)
        
        print(f"JARVIS: {response}")

if __name__ == "__main__":
    asyncio.run(main())