from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    corpus_dir: Path = Path("corpus")
    ingestion_artifact_dir: Path = Path("artifacts/ingestion")
    nebius_api_key: str | None = None
    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1/"
    nebius_chat_model: str | None = None
    nebius_metadata_model: str | None = None
    nebius_embedding_model: str = "Qwen/Qwen3-Embedding-8B"
    embedding_dimension: int = 1024
    embedding_batch_size: int = 16
    pinecone_api_key: str | None = None
    pinecone_project_name: str = "Program management app"
    pinecone_index_name: str = "commitlens"
    pinecone_namespace: str = "project-northstar"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    retrieval_top_k: int = 5
    retrieval_candidate_k: int = 12
    rrf_k: int = 60
    rerank_candidate_k: int = 12
    answer_max_tokens: int = 400
    max_context_chunks: int = 6
    adaptive_hybrid_search: bool = True
    lexical_fast_path_threshold: float = 3.0
    lexical_only_threshold: float = 6.0
    online_max_attempts: int = 2

    @property
    def metadata_model(self) -> str | None:
        return self.nebius_metadata_model or self.nebius_chat_model
