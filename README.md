A strong engineering system isn't one that scores 85%. It's one whose failures you can identify, explain and fix.

A company makes scientific instruments. Inside each instrument are circuit boards, and each board carries hundreds of small electronic parts (chips, resistors, capacitors).

Engineers often need to change a part: it is being discontinued, a cheaper one exists, or it has a flaw. Before they can make the change, someone has to work out what else it touches:

which boards use the part, and which bigger assemblies and products contain those boards,
which tests must be run again,
which documents (drawings, test procedures, manuals) must be updated.
Today people do this by hand with spreadsheets, and it takes weeks. The client wants an agent that does it in minutes. Because they work in a regulated industry, every item on the list must come with a reason and a link back to the record it came from. A missing item can cause a failed audit, and so can an item nobody can explain.


start the frontend: python -m http.server 5500 --directory frontend
--
start the backend : uvicorn src.api.main:app --host 127.0.0.1 --port 8001 --reload
--
localhost:5500
