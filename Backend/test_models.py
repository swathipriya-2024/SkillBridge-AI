import google.generativeai as genai

genai.configure(api_key="AQ.Ab8RN6KRoYWrd6wHbNMJJsnetOB-rjhavN8FOeigg-74BtHIxQ")

for m in genai.list_models():
    if "generateContent" in m.supported_generation_methods:
        print(m.name)