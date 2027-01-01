from pathlib import Path
import pandas as pd
import chromadb
from groq import Groq
from dotenv import load_dotenv
import os
from chromadb.utils import embedding_functions
import streamlit as st

load_dotenv()

file_path = Path(__file__).parent/"icici_bank_faqs.csv"
print(file_path)

faq_name="faqs_collection"

client = Groq(
    api_key=st.secrets["GROQ_API_KEY"]
)

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
     model_name="sentence-transformers/all-MiniLM-L6-v2"
)

def faq_data_ingestion():
    if faq_name not in [c.name for c in chromadb.Client().list_collections()]:
        print("FAQ data ingestion in process")
        df = pd.read_csv(file_path, encoding="utf-8-sig")

        questions = df['question'].to_list()
        answers = [{"answer": ans} for ans in df['answer'].to_list()]
        ids= [f"id_{i}" for i in range(len(questions))]

        client = chromadb.Client()
        collection = client.get_or_create_collection(
            name=faq_name,
            embedding_function=ef
        )

        collection.add(
            documents=questions,
            metadatas=answers,
            ids=ids
        )
        print("FAQ data ingestion in complete")
    else:
        print("FAQ Collection already exists")

def retrieve_data(query):
    print("Retrieve Data in process")
    client = chromadb.Client()
    collection = client.get_collection(name=faq_name)
    response = collection.query(
        query_texts=[query],
        n_results=2

    )
    print("Retrieve Data in complete")
    return response

def faq_chain(query):
    print("Chaining response in process")
    response =retrieve_data(query)
    context = " ".join(ans.get('answer') for ans in response["metadatas"][0])
    answer  = get_answers(context, query)
    print("Chaining response in completed")
    return answer

def get_answers(context, query):
    print("Generating the response in process")
    prompt = f''' 
      Given the question and context below, generate the answer based on the context only.
      if you don't find the answer in the context then say "I don't know'.
      Do not make things up.
    
    Question: {query}
    Context: {context}
    
    '''

    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "system",
                "content": prompt,
            }
        ],
        # Llama 3.3 70B is great for reasoning over context; use llama-3.1-8b-instant for speed
        model=st.secrets["GROQ_MODEL"],
        temperature=0.0,  # Set to 0 to keep answers strictly factual to the context
    )
    print("Generating the response in complete")
    return chat_completion.choices[0].message.content


if __name__ == "__main__":
    faq_data_ingestion()
    response = faq_chain("What is iMobile?")
    print(response)

