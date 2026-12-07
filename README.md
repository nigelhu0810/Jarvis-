this personal project into building a personal JARVIS.
Currently, there is a frontend (React + TypeScript) connected to a backend (FASTAPI) which is connected to a Database (Postgre and implemented with Docker). To give it additional context, I also have it connected to Obsidian which contains .md files. 

Following the .env example and on three terminals: 
Create Virtual Environment and install dependencies listed:
For Backend 
1: cd Backend 
2. source .venv/bin/activate    
3. python -m uvicorn app.main:app --reload

For DataBase
1. Docker compose start PostGres

For Frontend 
1. npm run dev

Should start up a simple interactive front end chat

Right now, implemented the vector database, so the assistant can provide better contextualized responses.
