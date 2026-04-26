import faiss
import numpy as np
import os
import json
from sentence_transformers import SentenceTransformer
from JobHunterAgent.config.settings import settings

class VectorStore:
    def __init__(self, index_path=settings.FAISS_INDEX_PATH, model_name=settings.EMBEDDING_MODEL):
        self.index_path = index_path
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
        
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            with open(f"{self.index_path}.metadata", "r") as f:
                self.metadata = json.load(f)
        else:
            self.index = faiss.IndexFlatL2(self.dimension)
            self.metadata = []

    def add_texts(self, texts, metadatas):
        """Generates embeddings for texts and adds them to the FAISS index."""
        if not texts:
            return
            
        embeddings = self.model.encode(texts)
        embeddings = np.array(embeddings).astype('float32')
        
        self.index.add(embeddings)
        self.metadata.extend(metadatas)
        self._save()

    def search(self, query, k=5):
        """Searches for the k most similar items to the query."""
        query_vector = self.model.encode([query]).astype('float32')
        distances, indices = self.index.search(query_vector, k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx < len(self.metadata):
                results.append({
                    "metadata": self.metadata[idx],
                    "distance": float(distances[0][i])
                })
        return results

    def _save(self):
        """Persists the FAISS index and metadata to disk."""
        faiss.write_index(self.index, self.index_path)
        with open(f"{self.index_path}.metadata", "w") as f:
            json.dump(self.metadata, f)

vector_store = VectorStore()
