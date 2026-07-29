import os
import json
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI
from azure.cosmos import CosmosClient, PartitionKey, exceptions

# def create_container(database_client, container_name: str):
#     vector_embedding_policy = {
#         "vectorEmbeddings": [
#             {
#                 "path": "/embedding",
#                 "dataType": "float32",
#                 "dimensions": 1536,
#                 "distanceFunction": "cosine",
#             }
#         ]
#     }

#     indexing_policy = {
#         "indexingMode": "consistent",
#         "automatic": True,
#         "includedPaths": [
#             {
#                 "path": "/*",
#             }
#         ],
#         "excludedPaths": [
#             {
#                 "path": '/"_etag"/?',
#             },
#             {
#                 "path": "/embedding/*",
#             },
#         ],
#         "vectorIndexes": [
#             {
#                 "path": "/embedding",
#                 "type": "diskANN",
#             }
#         ],
#     }

#     container_client = database_client.create_container_if_not_exists(
#         id=container_name,
#         partition_key=PartitionKey(path="/category"),
#         indexing_policy=indexing_policy,
#         vector_embedding_policy=vector_embedding_policy,
#     )
#     print(f"Container available: {container_name}")
#     return container_client


load_dotenv()

cosmos_endpoint = os.getenv("COSMOS_ENDPOINT")
account_name = os.getenv("ACCOUNT_NAME")
database_name = os.getenv("DATABASE_NAME")
container_name = os.getenv("CONTAINER_NAME")
openai_base_url = os.getenv("OPENAI_BASE_URL")
default_endpoint = "https://ai.azure.com/.default"
embedding_model_name = "text-embedding-3-small"
model_name = "gpt-5.4-nano"
filename = "products.json"
# create openai client
credential = DefaultAzureCredential()
token_provider = get_bearer_token_provider(credential, default_endpoint)
openai_client = OpenAI(base_url=openai_base_url, api_key=token_provider)

# create cosmosdb client

cosmos_client = CosmosClient(cosmos_endpoint, credential=credential)
print("Cosmos DB client created successfully.")
database_client = cosmos_client.get_database_client(database_name)
print(f"Database client created: {database_name}")
container_client = database_client.get_container_client(container_name)
print(f"Container client created: {container_name}")

with open(filename, "r", encoding="utf-8") as file:
    documents = json.load(file)

print(f"Documentos cargados: {len(documents)}")
for document in documents:
    print(document["id"], document["title"])

for document in documents:
    response = openai_client.embeddings.create(
        model=embedding_model_name, input=document["content"]
    )

    embedding = response.data[0].embedding
    print(
        f"Embedding generated for document {document['id']} "
        f"with {len(embedding)} dimensions."
    )
    doc = {
        "id": document["id"],
        "title": document["title"],
        "content": document["content"],
        "category": document["category"],
        "productId": document["productId"],
        "createdDate": document["createdDate"],
        "embedding": embedding,
    }
    container_client.upsert_item(doc)
    print(f"Document stored successfully: {document['id']}")

print("Successfully connected to Cosmos DB.")
