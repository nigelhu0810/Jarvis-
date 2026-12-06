from app.agent.llm import generate_response

class EmptyModelResponse(Exception):
    pass

async def handle_message(message: str) -> str:
    reply = await generate_response(message)

    if not reply or not reply.strip():
        raise EmptyModelResponse("The model returned an empty response.")

    return reply