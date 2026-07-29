import os
import json
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI
from azure.cosmos import CosmosClient, PartitionKey, exceptions

load_dotenv()

cosmos_endpoint = os.getenv("COSMOS_ENDPOINT")
account_name = os.getenv("ACCOUNT_NAME")
database_name = os.getenv("DATABASE_NAME")
container_name = os.getenv("CONTAINER_NAME")
openai_base_url = os.getenv("OPENAI_BASE_URL")
default_endpoint = "https://ai.azure.com/.default"
embedding_model_name = "text-embedding-3-small"
model_name = "gpt-5.4-nano"

print("Environment variables loaded.")

credential = DefaultAzureCredential()
print("Azure credential configured.")

token_provider = get_bearer_token_provider(credential, default_endpoint)
print("Azure AI token provider created.")

openai_client = OpenAI(base_url=openai_base_url, api_key=token_provider)
print("OpenAI client created successfully.")

# create cosmosdb client

cosmos_client = CosmosClient(cosmos_endpoint, credential=credential)
print("Cosmos DB client created successfully.")
database_client = cosmos_client.get_database_client(database_name)
print(f"Database client created: {database_name}")
container_client = database_client.get_container_client(container_name)
print(f"Container client created: {container_name}")

while True:
    input_text = input("Product description: ")
    if input_text.lower() == "quit":
        print("Assisstant: Goodbye!")
        break

    response = openai_client.embeddings.create(
        model=embedding_model_name, input=input_text
    )
    query_embedding = response.data[0].embedding

    print(f"Search embedding generated with: {len(query_embedding)} dimensions.")

    query = """
        SELECT TOP 5 c.id, c.title, c.content, c.category, c.productId, VectorDistance(c.embedding, @embedding) AS distance
        FROM c
        ORDER BY VectorDistance(c.embedding, @embedding)
    """
    parameters = [{"name": "@embedding", "value": query_embedding}]
    results = container_client.query_items(
        query=query, parameters=parameters, enable_cross_partition_query=True
    )
    results = list(results)

    if not results:
        print("No products found.")
        continue

    print("Most similar products")
    for index, product in enumerate(results, start=1):
        print("-" * 40)
        print(f"{index}. {product['title']}")
        print(f"\tCategory: {product['category']}")
        print(f"\tProduct Id: {product['productId']}")
        print(f"\tDistance: {product['distance']}")
        print(f"\tDescription: {product['content']}")
