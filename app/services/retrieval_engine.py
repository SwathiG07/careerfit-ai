import os
import pandas as pd
import chromadb
from chromadb.utils import embedding_functions
from chromadb.config import Settings
import logging

logger = logging.getLogger(__name__)

class RoleRetrievalEngine:
    def __init__(self, db_path: str = "data/chroma_db", csv_path: str = "data/processed/final_roles_kb.csv"):
        self.db_path = db_path
        self.csv_path = csv_path
        self.collection_name = "job_roles"
        
        # Ensure db dir exists
        os.makedirs(self.db_path, exist_ok=True)
        
        # Initialize persistent client
        self.client = chromadb.PersistentClient(path=self.db_path)
        
        # Use sentence-transformers default (all-MiniLM-L6-v2)
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.ef,
            metadata={"hnsw:space": "cosine"} # cosine similarity is standard for semantic text matching
        )

    def build_index(self):
        """Loads final_roles_kb.csv, constructs rich documents, and indexes them."""
        logger.info(f"Building index from {self.csv_path}...")
        
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Knowledge base not found at {self.csv_path}")
            
        df = pd.read_csv(self.csv_path, encoding='utf-8', encoding_errors='replace')
        df = df.fillna('')

        documents = []
        metadatas = []
        ids = []

        for idx, row in df.iterrows():
            role_name = str(row.get('role_name', '')).strip()
            if not role_name:
                continue
                
            job_desc = str(row.get('job_description', '')).strip()
            skills = str(row.get('skills', '')).strip()
            certs = str(row.get('certifications', '')).strip()
            source = str(row.get('source', '')).strip()

            # Construct the rich retrieval document
            doc = f"Role: {role_name}\n\nDescription:\n{job_desc}\n\nSkills: {skills}\n\nCertifications: {certs}"
            
            meta = {
                "role_name": role_name,
                "skills": skills,
                "certifications": certs,
                "source": source
            }
            
            # Using clean_role_name logic from previous script for stable IDs
            doc_id = role_name.lower().strip()
            
            documents.append(doc)
            metadatas.append(meta)
            ids.append(doc_id)
            
        # Upsert in batches to avoid size limits
        batch_size = 100
        for i in range(0, len(ids), batch_size):
            self.collection.upsert(
                ids=ids[i:i+batch_size],
                documents=documents[i:i+batch_size],
                metadatas=metadatas[i:i+batch_size]
            )
            
        logger.info(f"Successfully indexed {len(ids)} roles into ChromaDB collection '{self.collection_name}'.")
        return len(ids)

    def _execute_search(self, query: str, top_k: int = 5):
        """Core semantic search executing the query with Hybrid Exact Boosting."""
        # Fetch extra results to ensure we have exact match candidates
        fetch_k = max(top_k * 2, 10)
        results = self.collection.query(
            query_texts=[query],
            n_results=fetch_k
        )
        
        # Parse output
        formatted_results = []
        if not results['ids'] or not results['ids'][0]:
            return formatted_results
            
        query_lower = query.lower().strip()
            
        for i in range(len(results['ids'][0])):
            meta = results['metadatas'][0][i]
            dist = results['distances'][0][i] if 'distances' in results and results['distances'] else 0.0
            
            similarity_score = 1.0 - dist
            role_name = meta.get("role_name", "")
            
            # Hybrid Boosting: If exact role name is within query
            if role_name and role_name.lower() in query_lower:
                similarity_score += 1.0
            
            formatted_results.append({
                "role_name": role_name,
                "similarity_score": similarity_score,
                "skills": meta.get("skills", ""),
                "certifications": meta.get("certifications", ""),
                "source": meta.get("source", "")
            })
            
        # Sort by similarity score descending
        formatted_results.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        # Cap at top_k and round
        final_results = []
        for r in formatted_results[:top_k]:
            r["similarity_score"] = round(min(r["similarity_score"], 0.9999), 4)
            final_results.append(r)
            
        return final_results

    def search_career_goal(self, goal_query: str, top_k: int = 5):
        """
        Mode A: Career Goal Mode.
        Expects a short intent query (e.g., 'I want a high paying AI job').
        """
        logger.info(f"Searching career goal: '{goal_query}'")
        return self._execute_search(goal_query, top_k)

    def search_job_description(self, jd_text: str, top_k: int = 5):
        """
        Mode B: Job Description Mode.
        Expects a full long-form job description.
        """
        # Truncate if ridiculously long to avoid token limits, though sentence-transformers handles truncation.
        # usually 512 tokens max.
        logger.info("Searching job description...")
        return self._execute_search(jd_text, top_k)
