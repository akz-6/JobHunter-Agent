from JobHunterAgent.memory.vector_store import vector_store

class RAGManager:
    def __init__(self):
        self.vector_store = vector_store

    def add_job(self, job_data: dict):
        """Indexes job title and description for retrieval."""
        text_to_index = f"Title: {job_data.get('title')}\nDescription: {job_data.get('description')}"
        metadata = {
            "job_id": job_data.get("job_id"),
            "title": job_data.get("title"),
            "company": job_data.get("company"),
            "score": job_data.get("score")
        }
        self.vector_store.add_texts([text_to_index], [metadata])

    def search_similar(self, query: str, k=3):
        """Returns similar jobs based on the query."""
        return self.vector_store.search(query, k=k)

    def get_context_for_scoring(self, job_data: dict):
        """Retrieves similar high-scoring jobs to provide context for scoring a new job."""
        query = f"{job_data.get('title')} {job_data.get('description')}"
        similar_jobs = self.search_similar(query, k=3)
        
        context = "Reference jobs for scoring:\n"
        for item in similar_jobs:
            meta = item['metadata']
            context += f"- {meta['title']} at {meta['company']} (Previous Score: {meta['score']})\n"
            
        return context

rag_manager = RAGManager()
