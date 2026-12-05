from app.generation.answer_generator import answer_question

question = "What problem does the research paper address?"

result = answer_question(question)

print("\nANSWER:")
print(result["answer"])

print("\nSOURCES:")

for source in result["sources"]:
    print(
        f'{source["id"]}: '
        f'{source["filename"]}, '
        f'Page {source["page"]}'
    )