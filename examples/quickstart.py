from uuid import uuid4
from clerqe_adk import Client

with Client() as client:
    agent = client.create_agent("SDK example", "Be helpful.")
    print(client.invoke_agent(agent["id"], "Hello", str(uuid4())))
