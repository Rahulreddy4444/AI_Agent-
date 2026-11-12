import chromadb
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv() #by default it will look for a .env file in the current directory

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

EMBEDD_MODEL = os.getenv("EMBEDDING_MODEL")

def get_embedding(text):
    response = client.embeddings.create(
        model=EMBEDD_MODEL,
        input=text
    )
    return response.data[0].embedding 


chunks = {
    "c0": "Leave policy - meternity leave is 12 weeks, paternity leave is 2 weeks.",
    "c1": "medical policy - covers general health checkups, emergency care, and specialist consultations.",
    "c2": "Travel policy - employees are reimbursed for business travel expenses including flights, accommodation, and meals.",
    "c3": "tech docs - contains technical documentation for internal tools and systems, including API references, architecture diagrams, and coding standards."
}

ids = list(chunks.keys())
documents = list(chunks.values())

embeddings = []
for doc in documents:
    embedding = get_embedding(doc)
    embeddings.append(embedding)



chroma = chromadb.PersistentClient(path="./chromaDB_storage")  # specify the path to the database directory

abc_collection = chroma.get_or_create_collection(
    name="abc_collection",
    configuration={
        "hnsw":{
            "space": "cosine",
        }
    }
)

abc_collection.upsert(
    ids=ids,
    documents=documents,
    embeddings=embeddings
)   

query = "What is the leave policy?"
query_embedding = get_embedding(query) 


results = abc_collection.query(
    query_embeddings=[query_embedding],
    n_results=2
)

# print(results)
print("response: ", results['documents'][0][0])


