# CommitLens Modular Architecture

## End-to-end application diagram

```mermaid
flowchart LR
    classDef source fill:#E8F1FF,stroke:#2563EB,color:#111827
    classDef ingest fill:#ECFDF5,stroke:#059669,color:#111827
    classDef storage fill:#FFF7ED,stroke:#EA580C,color:#111827
    classDef retrieval fill:#F5F3FF,stroke:#7C3AED,color:#111827
    classDef intelligence fill:#FDF2F8,stroke:#DB2777,color:#111827
    classDef ui fill:#F0FDFA,stroke:#0F766E,color:#111827
    classDef quality fill:#FEFCE8,stroke:#CA8A04,color:#111827
    classDef external fill:#F3F4F6,stroke:#4B5563,color:#111827

    subgraph SOURCES["1. Knowledge Sources"]
        CORPUS["Synthetic Markdown Corpus<br/>planning · transcripts · minutes · status"]:::source
        GOLD["Gold Evaluation Dataset<br/>kept outside searchable corpus"]:::quality
    end

    subgraph INGESTION["2. Ingestion and Indexing"]
        LOADER["Markdown Loader<br/>body + YAML front matter"]:::ingest
        VALIDATOR["Metadata Validator<br/>schema · IDs · required fields"]:::ingest
        NORMALIZER["Metadata Normalizer<br/>dates · aliases · authority"]:::ingest
        CHUNKER["Structure-aware Chunker<br/>turns · sections · table rows"]:::ingest
        HASHER["Freshness Manager<br/>content hashes · add/update/delete"]:::ingest
        EMBEDDER["Embedding Adapter<br/>provider/model configurable"]:::ingest
        BM25BUILD["BM25 Index Builder"]:::ingest

        LOADER --> VALIDATOR --> NORMALIZER --> CHUNKER --> HASHER
        HASHER --> EMBEDDER
        HASHER --> BM25BUILD
    end

    subgraph STORES["3. Search Stores"]
        PINECONE["Pinecone Vector Index<br/>vectors + filterable metadata"]:::storage
        BM25["Local BM25 Index<br/>exact names · IDs · dates · phrases"]:::storage
        MANIFEST["Ingestion Manifest<br/>document and chunk hashes"]:::storage
    end

    subgraph QUERY["4. Query Understanding"]
        INPUT["User Question"]:::ui
        CLASSIFIER["Query Classifier<br/>lookup · history · conflict · list"]:::retrieval
        ENTITY["Entity and Constraint Parser<br/>people · dates · status · action"]:::retrieval
        ALIAS["Alias Normalizer<br/>Ravi → Ravinder Singh<br/>Pulse → Pulse Insights"]:::retrieval

        INPUT --> CLASSIFIER --> ENTITY --> ALIAS
    end

    subgraph RETRIEVAL["5. Hybrid Retrieval"]
        VSEARCH["Semantic Retriever<br/>Pinecone top-k"]:::retrieval
        KSEARCH["Keyword Retriever<br/>BM25 top-k"]:::retrieval
        FILTER["Metadata Filters<br/>date · person · document type"]:::retrieval
        FUSION["Rank Fusion and Deduplication"]:::retrieval
        RERANK["Evidence Reranker"]:::retrieval
        EXPAND["Context Expansion<br/>adjacent chunks · later updates"]:::retrieval

        VSEARCH --> FUSION
        KSEARCH --> FUSION
        FILTER --> VSEARCH
        FUSION --> RERANK --> EXPAND
    end

    subgraph REASONING["6. Commitment Intelligence"]
        EXTRACTOR["Evidence Event Extractor<br/>action · owner · due date · status"]:::intelligence
        TIMELINE["Timeline Builder<br/>original and subsequent events"]:::intelligence
        RESOLVER["Commitment Resolver<br/>authority · recency · explicit changes"]:::intelligence
        GUARDRAILS["Evidence Guardrails<br/>no deadline-based completion inference"]:::intelligence

        EXTRACTOR --> TIMELINE --> RESOLVER --> GUARDRAILS
    end

    subgraph GENERATION["7. Grounded Generation"]
        PROMPT["Prompt and Context Builder"]:::intelligence
        NEBIUS["Nebius LLM Routing<br/>structured grounded response"]:::external
        CITATIONS["Citation Validator<br/>claim-to-source verification"]:::intelligence
        RESPONSE["Response Model<br/>commitment · owner · deadline<br/>status · history · caveat"]:::intelligence

        PROMPT --> NEBIUS --> RESPONSE --> CITATIONS
    end

    subgraph EXPERIENCE["8. Application Experience"]
        STREAMLIT["Streamlit Web App"]:::ui
        ANSWER["Structured Answer Card"]:::ui
        HISTORY["Commitment Timeline"]:::ui
        EVIDENCE["Expandable Evidence and Sources"]:::ui
        FACETS["Owner · Status · Date Filters"]:::ui
        DIAGNOSTICS["Optional Retrieval Diagnostics"]:::ui

        STREAMLIT --> INPUT
        CITATIONS --> ANSWER
        CITATIONS --> HISTORY
        CITATIONS --> EVIDENCE
        FACETS --> STREAMLIT
        DIAGNOSTICS --> STREAMLIT
    end

    subgraph QUALITY["9. Evaluation and Observability"]
        EVALRUNNER["Evaluation Runner"]:::quality
        RETMETRICS["Retrieval Metrics<br/>Recall@k · MRR · evidence coverage"]:::quality
        ANSMETRICS["Answer Metrics<br/>faithfulness · status · citations"]:::quality
        TESTS["Automated Tests<br/>unit · integration · regression"]:::quality
        TRACING["Tracing and Telemetry<br/>latency · tokens · retrieved chunks"]:::quality

        GOLD --> EVALRUNNER
        EVALRUNNER --> RETMETRICS
        EVALRUNNER --> ANSMETRICS
        TESTS --> EVALRUNNER
    end

    subgraph CONFIG["10. Shared Infrastructure"]
        SETTINGS["Typed Configuration"]:::external
        SECRETS["Environment Secrets<br/>Nebius · Pinecone keys"]:::external
        MODELS["Shared Data Models<br/>document · chunk · event · response"]:::external
        LOGGING["Structured Logging"]:::external
    end

    CORPUS --> LOADER
    EMBEDDER --> PINECONE
    BM25BUILD --> BM25
    HASHER --> MANIFEST

    ALIAS --> FILTER
    ALIAS --> KSEARCH
    PINECONE --> VSEARCH
    BM25 --> KSEARCH
    EXPAND --> EXTRACTOR
    GUARDRAILS --> PROMPT

    EVALRUNNER -. evaluation queries .-> CLASSIFIER
    CITATIONS -. evaluation outputs .-> EVALRUNNER
    RETRIEVAL -. traces .-> TRACING
    NEBIUS -. usage and latency .-> TRACING

    SETTINGS -.-> INGESTION
    SETTINGS -.-> RETRIEVAL
    SETTINGS -.-> GENERATION
    SECRETS -.-> PINECONE
    SECRETS -.-> NEBIUS
    MODELS -.-> INGESTION
    MODELS -.-> REASONING
    MODELS -.-> GENERATION
    LOGGING -.-> TRACING
```

## Runtime query path

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant QU as Query Understanding
    participant HR as Hybrid Retriever
    participant PC as Pinecone
    participant BM as BM25
    participant CR as Commitment Resolver
    participant LLM as Nebius-routed LLM
    participant CV as Citation Validator

    User->>UI: Ask a commitment question
    UI->>QU: Question and selected filters
    QU->>QU: Classify and normalize aliases
    par Semantic retrieval
        QU->>HR: Normalized semantic query
        HR->>PC: Vector search with metadata filters
        PC-->>HR: Candidate chunks
    and Keyword retrieval
        HR->>BM: Exact-term search
        BM-->>HR: Candidate chunks
    end
    HR->>HR: Fuse, deduplicate, rerank, expand context
    HR->>CR: Best evidence chunks
    CR->>CR: Extract events and resolve timeline
    CR->>LLM: Structured evidence and answer contract
    LLM-->>CV: Draft structured answer with citations
    CV->>CV: Verify citations map to supplied evidence
    CV-->>UI: Validated answer, history, and sources
    UI-->>User: Evidence-grounded response
```

## Offline indexing path

```mermaid
flowchart LR
    A["Run ingestion command"] --> B["Discover source documents"]
    B --> C["Parse and validate metadata"]
    C --> D["Compare content hashes"]
    D -->|New or changed| E["Create structure-aware chunks"]
    D -->|Unchanged| F["Skip embedding"]
    D -->|Deleted| G["Delete obsolete vectors and BM25 entries"]
    E --> H["Generate embeddings"]
    H --> I["Upsert Pinecone records"]
    E --> J["Update BM25 index"]
    I --> K["Write ingestion manifest"]
    J --> K
    G --> K
```

## Module boundaries

| Module | Responsibility | Must not own |
|---|---|---|
| Ingestion | Loading, validation, chunking, freshness | Answer generation |
| Embedding adapter | Convert chunk text into vectors | Pinecone query policy |
| Pinecone repository | Vector upsert, deletion, filtering, search | Prompt construction |
| BM25 repository | Lexical indexing and retrieval | Commitment resolution |
| Query understanding | Intent, aliases, entities, filters | Final factual answer |
| Hybrid retrieval | Candidate collection, fusion, reranking | Inventing commitment state |
| Commitment resolver | Build evidence-backed event history | Unsupported conflict resolution |
| Generation | Express resolved evidence as an answer | Treating model memory as evidence |
| Citation validator | Ensure cited claims map to context | Retrieval itself |
| Streamlit UI | Input, presentation, filters, source display | Provider-specific business logic |
| Evaluation | Measure retrieval and answer quality | Searchable production knowledge |

## Important design rules

1. The gold evaluation dataset is never indexed with the corpus.
2. Pinecone index dimensions must match the selected embedding model.
3. Nebius-specific configuration stays inside the LLM adapter.
4. Completion requires explicit evidence; passing a deadline is insufficient.
5. Approved changes can supersede earlier baselines, but both remain visible in history.
6. The citation validator may reject or downgrade an answer that lacks supporting evidence.
7. Provider clients are initialized through configuration factories, keeping the core modules testable.

