# AI Frameworks, Tools & Capabilities (2026)

---

## 🤖 Agentic & Orchestration Frameworks

- **LangGraph** — Stateful, graph-based multi-agent orchestration with branching, looping, and human-in-the-loop controls
- **LangChain** — Modular framework for building LLM-powered applications with chains, prompts, and tool integrations
- **CrewAI** — Role-based multi-agent framework for rapid prototyping of team-oriented AI workflows
- **Microsoft Agent Framework** — Unified enterprise framework merging Semantic Kernel and AutoGen for .NET/Microsoft stack agents
- **Google ADK (Agent Development Kit)** — GCP-native framework for hierarchical agent workflows in Java, Go, and TypeScript
- **OpenAI Agents SDK** — Code-first framework for native OpenAI function-calling and model-driven agent routing
- **PydanticAI** — Type-safe, composable Python agent framework with strong validation and structured outputs
- **Claude Agent SDK** — Anthropic-native SDK optimized for coding and research agent development
- **Mastra** — Lightweight TypeScript-first agent framework focused on developer experience
- **AutoGen (AG2)** — Conversational multi-agent framework for autonomous agent dialogues and collaboration

---

## 🔗 Interoperability Protocols

- **MCP (Model Context Protocol)** — Standardized protocol for connecting AI apps to data sources, tools, and APIs ("USB-C for AI")
- **A2A (Agent-to-Agent Protocol)** — Open protocol enabling agents across different frameworks to discover, negotiate, and collaborate

---

## 📚 RAG & Retrieval Frameworks

- **LlamaIndex** — Data-centric framework for building RAG applications with advanced indexing and document connectors
- **Haystack** — Production-grade pipeline framework for building modular, audit-ready NLP and RAG systems
- **GraphRAG** — Microsoft's framework for graph-enhanced retrieval that synthesizes information across entire document corpora
- **LlamaIndex Workflows** — Event-driven agentic extension of LlamaIndex for RAG-grounded multi-step workflows

---

## 🧠 RAG Techniques & Patterns

- **Naive RAG** — Basic retrieve-then-generate pipeline using single-pass vector similarity search
- **Advanced RAG** — Enhanced retrieval with query rewriting, reranking, and multi-stage filtering before generation
- **Agentic RAG** — AI agent dynamically decides retrieval strategy (vector, graph, or prompt rewrite) per query
- **Hybrid Retrieval** — Combines vector search, graph traversal, and cross-encoder reranking for maximum accuracy
- **Hierarchical / Parent-Child Chunking** — Retrieves small chunks for precision, passes larger parent context to prevent hallucinations
- **Structure-Aware Chunking** — Splits documents along semantic boundaries (headers, sections) instead of fixed character counts
- **Context Engineering** — Strategically packaging metadata, graph connections, and history into the model's prompt window

---

## 🕸️ Knowledge & Context Graphs

- **Knowledge Graphs (KGs)** — Structured stores of entities and relationships enabling multi-hop reasoning and entity disambiguation
- **Context Graphs** — AI-native evolution of KGs that add decision history, temporal data, and governance/permissions layers
- **GraphRAG (Microsoft)** — Graph-based retrieval system for global corpus-level questions and thematic synthesis
- **Neo4j** — Leading native graph database for storing and querying complex relationship networks
- **Amazon Neptune** — Fully managed cloud graph database supporting property graphs and RDF models

---

## 🗄️ Vector Databases

- **Pinecone** — Fully managed serverless vector database with zero-ops deployment and pay-as-you-go scaling
- **Qdrant** — High-performance Rust-based vector database with advanced filtering and self-hosted flexibility
- **Weaviate** — Modular vector database with native hybrid search (BM25 + vector) and multi-tenant support
- **Milvus** — Distributed vector database built for billion-scale datasets with GPU-accelerated indexing
- **ChromaDB** — Simple, developer-friendly embedded vector database ideal for prototyping and MVPs
- **pgvector** — PostgreSQL extension that adds vector similarity search to existing SQL database stacks
- **FAISS** — Facebook's library for efficient similarity search and clustering of dense vectors in-memory

---

## 🧩 Embedding Models

- **OpenAI text-embedding-3-large** — Industry-standard proprietary embedding API balancing quality and cost
- **Voyage AI (voyage-3 / voyage-3.5)** — Specialized embedding models leading in domain-specific retrieval benchmarks
- **Cohere Embed v4** — Strong multilingual and cross-lingual embedding model for global enterprise search
- **BGE-M3** — Open-source model supporting dense, sparse, and multi-granularity hybrid retrieval
- **NVIDIA NV-Embed-v2** — High-performance embedding model frequently topping MTEB leaderboards
- **Qwen3-Embedding** — Multi-language embedding series supporting 100+ languages with flexible dimensions
- **Jina Embeddings v3 / v5** — Long-context document retrieval embeddings with cross-lingual capabilities

---

## ⚡ Inference & Model Serving Engines

- **vLLM** — Production-standard LLM serving engine using PagedAttention for high-throughput batch inference
- **TensorRT-LLM** — NVIDIA's high-performance inference engine delivering maximum throughput on GPU hardware
- **SGLang** — Inference engine specialized for structured output generation and complex agentic workflows
- **Ollama** — Developer-friendly local inference tool for easy model download, running, and cross-platform prototyping
- **llama.cpp** — Lightweight C++ inference engine enabling CPU-based and quantized model execution on edge/Mac devices
- **BentoML** — Model serving platform that wraps inference engines with load balancing and deployment orchestration
- **Triton Inference Server** — NVIDIA's multi-framework model serving platform for enterprise-scale deployments

---

## 🎛️ Fine-Tuning & Training Frameworks

- **Unsloth** — Fastest single-GPU fine-tuning with custom Triton/CUDA kernels reducing VRAM by 60–70%
- **Axolotl** — YAML-driven, reproducible multi-GPU training framework supporting FSDP and DeepSpeed
- **TRL (Transformer Reinforcement Learning)** — Hugging Face's reference library for SFT, DPO, and GRPO training loops
- **Hugging Face PEFT** — Library implementing parameter-efficient fine-tuning methods (LoRA, QLoRA, etc.)
- **DeepSpeed** — Microsoft's distributed training and inference optimization library for large-scale models
- **FSDP (Fully Sharded Data Parallel)** — PyTorch-native distributed training strategy that shards model state across GPUs

---

## 🧬 Fine-Tuning Techniques

- **LoRA** — Low-Rank Adaptation that trains small rank-decomposition matrices instead of full model weights
- **QLoRA** — Combines 4-bit quantization with LoRA to fine-tune large models on limited VRAM
- **DoRA** — Weight-Decomposed LoRA providing slight quality improvements over standard LoRA with minimal overhead
- **PiSSA** — Principal Singular values and Singular vectors Adaptation for improved initialization of LoRA
- **VeRA** — Vector-based Random matrix Adaptation reducing trainable parameters further than LoRA
- **GaLore** — Gradient Low-Rank Projection for memory-efficient full-parameter training approximation

---

## 🎯 Alignment & RLHF Methods

- **DPO (Direct Preference Optimization)** — Aligns models to human preferences without a separate reward model
- **GRPO (Group Relative Policy Optimization)** — Trains reasoning-capable models without requiring a reward model
- **RLHF (Reinforcement Learning from Human Feedback)** — Classic approach using human preference data and a reward model to align LLM outputs
- **SFT (Supervised Fine-Tuning)** — Standard technique of training models on curated instruction–response pairs

---

## 🖼️ Frontier & Multimodal LLMs

- **GPT-5.x (OpenAI)** — Leading proprietary model excelling in reasoning, multimodal understanding, and tool use
- **Gemini 3.x (Google)** — Natively multimodal model with massive context windows and deep reasoning capabilities
- **Claude Opus / Sonnet (Anthropic)** — Strong in coding, analysis, vision-grounded tasks, and extended thinking
- **Qwen3-VL (Alibaba)** — Open-source vision-language model rivaling proprietary performance benchmarks
- **GLM-4.5V (Zhipu)** — Chinese-origin multimodal model with competitive vision and language capabilities
- **LLaVA-OneVision** — Open-source unified vision-language model for image and video understanding
- **DeepSeek-R1** — Open-source reasoning model using chain-of-thought and reinforcement learning techniques
- **Llama 4 (Meta)** — Meta's open-weight frontier model family for general-purpose and multimodal tasks
- **Mistral Large** — European open-weight model balancing performance, efficiency, and multilingual support

---

## 👁️ Vision & Image Models

- **SigLIP 2** — Advanced vision encoder with improved localization and multilingual image-text understanding
- **CLIP** — Contrastive language-image pretraining model mapping images and text into a shared embedding space
- **SAM 2 (Segment Anything)** — Zero-shot image and video segmentation model for any object in any image
- **Stable Diffusion 3 / SDXL** — Open-source text-to-image diffusion models for high-quality image generation
- **DALL·E 3** — OpenAI's text-to-image model with strong prompt adherence and text rendering
- **Midjourney** — Commercial image generation service known for artistic quality and aesthetic refinement
- **Flux** — Fast, high-quality open-source image generation model with flexible architecture

---

## 🗣️ Speech-to-Text (ASR)

- **Whisper (OpenAI)** — Most widely used open-source multilingual speech recognition and transcription model
- **NVIDIA Canary-Qwen** — High-accuracy production ASR model optimized for enterprise transcription
- **IBM Granite Speech** — Enterprise-grade speech recognition with strong accuracy across domains
- **Deepgram Nova-3** — Real-time, low-latency speech-to-text API optimized for production voice applications
- **Inworld AI** — Specialized ultra-low-latency STT pipeline for interactive voice agent experiences
- **Retell AI** — Real-time conversational voice AI platform with integrated ASR for live agents

---

## 🔊 Text-to-Speech (TTS)

- **ElevenLabs (Eleven v3)** — Industry-leading voice synthesis API with natural expressiveness and voice cloning
- **Gemini Flash TTS** — Google's fast, lightweight text-to-speech model integrated with Gemini ecosystem
- **Cartesia Sonic 3.5** — Ultra-low-latency TTS engine designed for real-time conversational AI
- **Speechify AI (Simba 3.2)** — Natural-sounding TTS with multiple voice styles and language support
- **Kokoro** — Highly regarded open-source TTS model known for natural voice quality
- **Fish Audio S2 Pro** — Open-source multilingual voice synthesis with zero-shot voice cloning
- **VibeVoice** — Expressive, emotion-aware text-to-speech model for dynamic voice generation
- **MeloTTS** — Lightweight, multi-language open-source TTS optimized for edge deployment

---

## 📊 Observability, Evaluation & Monitoring

- **LangSmith** — LangChain's managed platform for tracing, debugging, testing, and monitoring LLM applications
- **Langfuse** — Open-source, self-hostable LLM observability platform with tracing and prompt management
- **Weights & Biases (Weave)** — Experiment tracking and LLM monitoring with versioning and reproducibility
- **MLflow** — Open-source platform for ML lifecycle management including tracking, registry, and deployment
- **Braintrust** — AI evaluation platform for testing, scoring, and comparing LLM outputs at scale
- **Confident AI (DeepEval)** — Open-source LLM evaluation framework with automated metrics and LLM-as-a-judge
- **Maxim AI** — AI quality assurance platform for evaluation, testing, and monitoring LLM applications
- **OpenTelemetry (for AI tracing)** — Vendor-neutral standard for distributed tracing extended to AI/LLM request flows

---

## 🛡️ AI Safety, Guardrails & Security

- **NVIDIA NeMo Guardrails** — Programmable safety middleware using Colang to control LLM input/output behavior
- **Guardrails AI** — Framework for validating and structuring LLM outputs with configurable safety rails
- **Lakera Guard** — Real-time API for detecting prompt injections, jailbreaks, and harmful content
- **Garak (Red Teaming)** — Open-source LLM vulnerability scanner for automated adversarial testing
- **PyRIT (Microsoft)** — Python Risk Identification Toolkit for red-teaming generative AI systems
- **Promptfoo** — Open-source tool for testing LLM prompts against jailbreaks and adversarial inputs
- **OWASP Top 10 for LLMs** — Industry-standard security risk taxonomy for large language model applications

---

## 📜 AI Governance & Compliance Frameworks

- **EU AI Act** — European regulation classifying AI systems by risk level with mandatory compliance requirements
- **NIST AI RMF (Risk Management Framework)** — US federal framework for identifying and managing AI risks across the lifecycle
- **ISO 42001** — International standard for establishing an AI management system within organizations
- **SOC 2 (AI Extensions)** — Service organization controls extended to cover AI-specific data handling and trust criteria
- **ISO 27001 (AI Extensions)** — Information security management standard adapted for AI system governance

---

## 🔧 Low-Code / No-Code AI Platforms

- **n8n** — Self-hostable workflow automation platform with 400+ connectors and AI agent nodes
- **Dify** — All-in-one LLM application platform for building chatbots, RAG apps, and agents with built-in prompt management
- **Langflow** — Visual graph-based builder for designing LangChain-style LLM pipelines and agentic flows
- **Flowise** — Node-based JavaScript builder for rapid prototyping of LLM chains and retrieval agents
- **Activepieces** — Open-source automation platform with MCP integration for AI-powered workflow orchestration

---

## 💻 AI Coding Assistants & IDEs

- **Cursor** — AI-native IDE (VS Code fork) with deep codebase indexing and multi-file autonomous editing
- **Windsurf (Cognition / Devin)** — AI-native IDE with autonomous "Cascade" agent powered by Devin technology
- **GitHub Copilot** — Enterprise-standard AI coding extension with broad IDE compatibility and governance controls
- **Claude Code** — Terminal-based CLI agent for complex refactoring with deep context and plan-first execution
- **Aider** — Open-source terminal coding agent with precise Git integration and surgical code edits
- **Cody (Sourcegraph)** — AI coding assistant with enterprise codebase search and cross-repository context
- **Gemini Code Assist** — Google's AI coding assistant integrated with GCP and multi-IDE support

---

## 📄 Document Parsing & Data Ingestion

- **LlamaParse** — Agentic document parser converting complex PDFs with tables and layouts into structured Markdown/JSON
- **Docling** — IBM's document conversion tool that extracts structured content from PDFs and office formats
- **Unstructured.io** — Platform for preprocessing and extracting data from unstructured documents at scale
- **Apache Tika** — Content detection and extraction toolkit supporting 1000+ file formats
- **Airbyte** — Open-source data integration platform for syncing data from 300+ sources into vector stores
- **dlt (data load tool)** — Lightweight Python library for building data pipelines with automatic schema management

---

## ⚙️ Workflow & Data Orchestration

- **Apache Airflow** — Industry-standard DAG-based workflow orchestrator for scheduling and monitoring data pipelines
- **Kestra** — Event-driven orchestration platform with declarative YAML workflows and real-time triggers
- **Temporal** — Durable execution engine for running reliable, long-running workflows with automatic retries
- **Prefect** — Modern workflow orchestration with dynamic task graphs and built-in observability
- **Dagster** — Data orchestration platform with software-defined assets and integrated data quality checks

---

## 🏗️ ML Platforms & Infrastructure

- **Hugging Face Hub** — Central repository for sharing models, datasets, and Spaces with community collaboration
- **Weights & Biases** — ML experiment tracking, dataset versioning, and model registry platform
- **MLflow** — Open-source end-to-end ML lifecycle platform for tracking, packaging, and deploying models
- **Ray** — Distributed computing framework for scaling ML workloads across clusters with minimal code changes
- **Modal** — Serverless cloud platform for running GPU workloads and ML inference with pay-per-use billing
- **Replicate** — Cloud API for running open-source ML models with one-line deployment
- **Together AI** — Cloud platform for training and serving open-source LLMs with optimized infrastructure
- **Anyscale** — Enterprise platform for scaling Ray-based AI applications and distributed training
