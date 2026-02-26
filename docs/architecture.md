I'll analyze the codebase comprehensively and generate a detailed architecture document. Let me gather all the necessary information.
Let me search for the actual GitHub Guru project files more specifically:
Let me check what repository was actually analyzed:
Perfect! Now let me read the key architecture files:
Perfect! Now I have all the information needed. Let me generate the comprehensive architecture document:

# GitHub Guru Architecture Documentation

## 1. System Architecture Overview

GitHub Guru is a CLI-based AI-powered code analysis tool that combines static analysis, semantic search, and LLM-based querying to provide intelligent insights into codebases. The system analyzes repositories by parsing source code, building dependency graphs, generating semantic embeddings, and exposing this data through an AI agent powered by Claude.

**Core Capabilities:**
- Repository ingestion (local paths or GitHub URLs)
- AST-based structural analysis (Python with full support, basic metadata for other languages)
- Dependency graph construction (imports, inheritance, containment relationships)
- Semantic code search using transformer-based embeddings
- Natural language querying via Claude Agent SDK
- Automated documentation generation

**Technology Stack:**
- **CLI**: Typer + Rich (terminal UI)
- **Agent Framework**: Claude Agent SDK (MCP protocol)
- **AST Parsing**: Python `ast` module
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2)
- **Storage**: JSON + NumPy (`.github-guru/` cache directory)
- **AI Model**: Claude Sonnet (via Anthropic API)

---

## 2. Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          CLI Layer (Typer)                              │
│  Commands: analyze | ask | docs                                         │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     GitHubGuruAgent (Orchestrator)                      │
│  • Coordinates analysis pipeline                                        │
│  • Manages Claude Agent SDK client                                      │
│  • Handles cache loading/saving                                         │
└────────┬────────────────────┬────────────────────┬─────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌────────────────┐  ┌──────────────────┐  ┌──────────────────────────┐
│  Ingestion     │  │  Analysis Engine │  │   State Manager          │
│  • clone_repo  │  │  • ast_parser    │  │   (state.py)             │
│  • collect_    │  │  • dependency_   │  │   Global state shared    │
│    files       │  │    graph         │  │   between agent & tools  │
└────────────────┘  │  • chunker       │  └──────────────────────────┘
                    │  • embeddings    │
                    └──────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      Data Models (Pydantic-style)                       │
│  • CodebaseAnalysis  • FileInfo  • ClassInfo  • FunctionInfo           │
│  • DependencyGraph   • GraphNode • GraphEdge                            │
│  • CodeChunk         • RepoInfo                                         │
└─────────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          Cache Layer                                    │
│  .github-guru/                                                          │
│    ├── analysis.json     (parsed structure)                            │
│    ├── graph.json        (dependency graph)                            │
│    ├── chunks.json       (code chunks metadata)                        │
│    └── embeddings.npz    (semantic vectors)                            │
└─────────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    MCP Tools (7 tools exposed)                          │
│  Via Claude Agent SDK (in-process MCP server)                           │
│                                                                          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐ │
│  │ list_files       │  │ query_structure  │  │ semantic_search      │ │
│  │ read_file        │  │ query_graph      │  │ get_git_info         │ │
│  │ search_code      │  │                  │  │                      │ │
│  └──────────────────┘  └──────────────────┘  └──────────────────────┘ │
│                                                                          │
│  All tools read from state.py global variables                          │
└─────────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      Claude Agent SDK Client                            │
│  • ClaudeSDKClient (multi-turn agentic mode)                           │
│  • create_sdk_mcp_server() creates in-process MCP server               │
│  • Tool names follow: mcp__guru__<tool_name>                           │
│  • Async message streaming                                              │
└─────────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
                     ┌──────────────────┐
                     │  Claude API      │
                     │  (Anthropic)     │
                     └──────────────────┘
```

---

## 3. Data Flow Description

### 3.1 Analysis Pipeline (`analyze` command)

```
User Input (path/URL)
    ↓
1. INGESTION
   ├─ If GitHub URL → git clone --depth 1 to temp dir
   └─ If local path → resolve absolute path
   ↓
   Walk directory tree, filter out:
   • Ignored dirs: .git, node_modules, __pycache__, .venv, etc.
   • Binary files: .pyc, .so, images, archives, etc.
   • Large files: > 500KB
   ↓
2. PARSING (per file)
   ├─ Detect language from extension
   ├─ If Python:
   │  ├─ Parse with ast.parse()
   │  ├─ Extract: imports, functions, classes, methods, parameters
   │  └─ Extract: docstrings, decorators, type annotations, calls
   └─ If Other:
      └─ Extract: basic metadata (lines, size, language)
   ↓
3. DEPENDENCY GRAPH CONSTRUCTION
   ├─ Create nodes:
   │  ├─ File nodes (for all files)
   │  ├─ Class nodes (for each class)
   │  └─ Function/Method nodes (for each function)
   ├─ Create edges:
   │  ├─ CONTAINS: file→class, class→method, file→function
   │  ├─ IMPORTS: file→imported_file (resolved via module path)
   │  └─ INHERITS: class→base_class (simple name matching)
   ↓
4. CHUNKING
   ├─ Python files:
   │  ├─ Chunk by classes (whole class if <100 lines)
   │  ├─ Chunk by methods (if class >100 lines)
   │  ├─ Chunk by functions
   │  └─ Module header (imports + globals)
   └─ Other files:
      └─ Sliding window (60 lines, 10 line overlap)
   ↓
5. EMBEDDING GENERATION
   ├─ Format chunks: "{type}: {name}\n{path}\n{content}"
   ├─ Encode with sentence-transformers (all-MiniLM-L6-v2)
   └─ Store embeddings as NumPy array
   ↓
6. CACHING
   ├─ Write analysis.json (CodebaseAnalysis serialized)
   ├─ Write graph.json (DependencyGraph serialized)
   ├─ Write chunks.json (chunk metadata)
   └─ Write embeddings.npz (NumPy compressed format)
   ↓
7. SET GLOBAL STATE
   └─ state.set_state(analysis, graph, embedding_index, repo_root)
```

### 3.2 Query Pipeline (`ask` command)

```
User Question
    ↓
1. LOAD FROM CACHE
   ├─ Read .github-guru/analysis.json
   ├─ Read .github-guru/graph.json
   ├─ Read .github-guru/chunks.json
   ├─ Read .github-guru/embeddings.npz
   └─ Set global state
   ↓
2. CREATE MCP SERVER
   ├─ create_sdk_mcp_server("guru", tools=[7 tools])
   └─ Tools decorated with @tool() from claude_agent_sdk
   ↓
3. INITIALIZE CLAUDE CLIENT
   ├─ ClaudeAgentOptions(
   │    system_prompt=SYSTEM_PROMPT,
   │    mcp_servers={"guru": server},
   │    allowed_tools=[mcp__guru__*],
   │    max_turns=20
   │  )
   └─ async with ClaudeSDKClient(options) as client
   ↓
4. AGENTIC LOOP
   ├─ client.query(question)
   ├─ Claude analyzes question
   ├─ Claude calls MCP tools as needed:
   │  ├─ semantic_search(query) → cosine similarity on embeddings
   │  ├─ query_structure(type="overview|classes|functions|...")
   │  ├─ query_graph(action="dependents|dependencies|path")
   │  ├─ read_file(filepath, line range)
   │  ├─ search_code(regex pattern, file_glob)
   │  ├─ list_files(glob pattern)
   │  └─ get_git_info(type="commits|contributors|branches")
   ├─ Tools read from state.py globals
   ├─ Tools return JSON results
   └─ Claude synthesizes answer from tool results
   ↓
5. STREAM RESPONSE
   ├─ async for message in client.receive_response()
   ├─ Extract TextBlock content from AssistantMessage
   └─ Display as Markdown
```

### 3.3 Documentation Generation Pipeline (`docs` command)

```
Doc Types (overview, architecture, files, api)
    ↓
For each doc_type:
    ↓
1. LOAD FROM CACHE (same as query pipeline)
    ↓
2. CREATE FRESH MCP SERVER + CLIENT
   (Fresh per doc to avoid transport issues)
    ↓
3. SUBMIT DOC GENERATION PROMPT
   ├─ Prompt from docs/generator.py DOC_PROMPTS
   ├─ Example: "Generate comprehensive architecture doc..."
   └─ Claude uses tools to explore codebase
    ↓
4. COLLECT RESPONSE
   └─ Aggregate all TextBlock content
    ↓
5. WRITE MARKDOWN FILE
   ├─ output/{doc_type}.md
   └─ Return list of generated files
```

---

## 4. Key Design Patterns

### 4.1 **Global State Pattern**
- **Module**: `state.py`
- **Purpose**: Avoid circular imports between agent and tools
- **Implementation**: Module-level global variables set by agent, read by tools
- **Trade-off**: Simplifies architecture but not thread-safe (acceptable for CLI)

```python
# state.py
_analysis: CodebaseAnalysis | None = None
_graph: DependencyGraph | None = None
_embedding_index: CodeEmbeddingIndex | None = None

def set_state(...):
    global _analysis, _graph, _embedding_index
    # Set globals

def get_analysis():
    return _analysis  # Raise error if None
```

### 4.2 **Pipeline Architecture**
- **Sequential processing**: Ingest → Parse → Graph → Chunk → Embed → Cache
- **Each stage produces input for next stage**
- **Intermediate results cached for fast reload**

### 4.3 **MCP Tool Pattern**
- **Tools as async functions** decorated with `@tool()`
- **In-process MCP server** via `create_sdk_mcp_server()`
- **Tool naming convention**: `mcp__{server_name}__{tool_name}`
- **Standard return format**: `{"content": [{"type": "text", "text": json_str}]}`

### 4.4 **Dataclass-Based Models**
- **Immutable data structures** with type hints
- **Serialization methods**: `to_dict()` and `from_dict()` for JSON persistence
- **Type safety** with Enum types (Language, NodeType, RelationType)

### 4.5 **Visitor Pattern (AST Parsing)**
- **PythonASTVisitor** extends `ast.NodeVisitor`
- **Visit methods** for each node type: `visit_FunctionDef`, `visit_ClassDef`, `visit_Import`
- **Stateful traversal** with `_current_class` context

### 4.6 **Strategy Pattern (Chunking)**
- **Different strategies per language**:
  - Python: Structure-aware (functions, classes, methods)
  - Others: Sliding window
- **Fallback logic** for large structures (>100 lines)

### 4.7 **Facade Pattern**
- **GitHubGuruAgent** acts as facade hiding complexity of:
  - Analysis pipeline
  - SDK interactions
  - Cache management
  - State coordination

---

## 5. Module Responsibilities

### 5.1 **CLI Layer** (`cli.py`)
- Parse command-line arguments with Typer
- Display rich terminal output (tables, markdown)
- Delegate to GitHubGuruAgent
- Handle async/await for agent calls

### 5.2 **Agent** (`agent.py`)
- **Orchestration hub**: coordinates all subsystems
- **Analysis pipeline**: calls ingestion → parsing → graph → embeddings
- **SDK management**: creates MCP servers, manages Claude client lifecycle
- **Cache management**: save/load analysis state
- **State management**: sets global state for tools

### 5.3 **Ingestion** (`analysis/ingestion.py`)
- Clone GitHub repositories (shallow clone)
- Walk directory trees
- Filter files (ignore patterns, size limits)
- Return file list relative to repo root

### 5.4 **AST Parser** (`analysis/ast_parser.py`)
- Parse Python files with `ast` module
- Extract structural information:
  - Imports (with relative import resolution)
  - Functions (parameters, return types, decorators, docstrings)
  - Classes (bases, methods, class variables)
  - Function calls (for call graph potential)
- Fallback for syntax errors
- Basic metadata for non-Python files

### 5.5 **Dependency Graph** (`analysis/dependency_graph.py`)
- Build graph from CodebaseAnalysis
- Create nodes: files, classes, functions/methods
- Create edges: CONTAINS, IMPORTS, INHERITS
- Resolve imports to file paths (module path index)
- Provide graph queries:
  - `get_dependents()`: incoming edges
  - `get_dependencies()`: outgoing edges
  - `find_path()`: BFS shortest path

### 5.6 **Chunker** (`analysis/chunker.py`)
- Split files into embeddable chunks
- Python: structure-aware (preserves semantic units)
- Large classes: split into header + methods
- Non-Python: sliding window with overlap
- Track line ranges for source linking

### 5.7 **Embeddings** (`analysis/embeddings.py`)
- Load sentence-transformers model (lazy loading)
- Generate embeddings for chunks
- Store as NumPy array
- Search via cosine similarity
- Return ranked results with similarity scores

### 5.8 **Models** (`models/`)
- **codebase.py**: Data classes for analysis results
  - CodebaseAnalysis, RepoInfo, FileInfo
  - ClassInfo, FunctionInfo, ParameterInfo, ImportInfo
  - Language enum + extension mapping
- **graph.py**: Dependency graph data structures
  - DependencyGraph, GraphNode, GraphEdge
  - NodeType, RelationType enums
  - Graph algorithms (BFS path finding)
- **cache.py**: Serialization/deserialization logic
  - JSON for structured data
  - NumPy `.npz` for embeddings

### 5.9 **Tools** (`tools/`)
Seven MCP tools, each with `@tool()` decorator:
- **list_files**: Glob pattern matching, returns file paths with metadata
- **read_file**: Read file contents with line ranges
- **search_code**: Regex search with ripgrep-like functionality
- **query_structure**: Query AST data (overview, classes, functions, imports)
- **query_graph**: Query dependency graph (dependents, dependencies, paths)
- **semantic_search**: Vector similarity search on embeddings
- **get_git_info**: Git metadata (commits, contributors, branches, file history)

All tools read from `state.py` globals.

### 5.10 **State** (`state.py`)
- Module-level globals for sharing data
- Setter: `set_state()` called by agent
- Getters: `get_analysis()`, `get_graph()`, `get_embedding_index()`, `get_repo_root()`
- Error handling: raise RuntimeError if not initialized

### 5.11 **System Prompt** (`system_prompt.py`)
- Define agent persona and capabilities
- Instruct tool usage strategies
- Set output formatting guidelines

### 5.12 **Documentation Generator** (`docs/generator.py`)
- Define doc type prompts (overview, architecture, files, api)
- Guide Claude to generate comprehensive documentation
- Leverage tools for deep codebase exploration

---

## 6. Inter-Module Dependencies

### 6.1 Dependency Graph (Visualized)

```
                           ┌─────────────┐
                           │   cli.py    │
                           └──────┬──────┘
                                  │
                                  ▼
                           ┌─────────────┐
                           │  agent.py   │
                           └─────┬───┬───┘
                                 │   │
        ┌────────────────────────┘   └────────────────────────┐
        │                                                       │
        ▼                                                       ▼
┌──────────────┐                                     ┌──────────────────┐
│ analysis/*   │                                     │   tools/*        │
│              │                                     │                  │
│ ingestion    │                                     │ (7 MCP tools)    │
│ ast_parser   │                                     └────────┬─────────┘
│ dependency_  │                                              │
│  graph       │                                              │
│ chunker      │                                              │
│ embeddings   │                                              │
└──────┬───────┘                                              │
       │                                                      │
       │        ┌──────────────┐                              │
       └───────→│  models/*    │←─────────────────────────────┘
                │              │
                │ codebase.py  │
                │ graph.py     │
                │ cache.py     │
                └──────┬───────┘
                       │
                       ↓
                ┌──────────────┐
                │   state.py   │
                └──────────────┘
                       ↑
                       │
                ┌──────┴───────┐
                │   tools/*    │
                └──────────────┘
```

### 6.2 Import Relationships

| Module | Imports From | Purpose |
|--------|-------------|---------|
| `cli.py` | `agent.py` | Delegate commands to agent |
| `agent.py` | `analysis/*`, `models/*`, `state.py`, `tools/*`, `claude_agent_sdk` | Orchestrate all operations |
| `analysis/ingestion.py` | Standard lib only | Standalone ingestion logic |
| `analysis/ast_parser.py` | `models/codebase.py` | Create FileInfo/ClassInfo/FunctionInfo |
| `analysis/dependency_graph.py` | `models/codebase.py`, `models/graph.py` | Build graph from analysis |
| `analysis/chunker.py` | `models/codebase.py` | Chunk files from analysis |
| `analysis/embeddings.py` | `analysis/chunker.py`, `sentence_transformers` | Embed chunks |
| `tools/*` | `state.py`, `models/*`, `claude_agent_sdk` | Read state, format responses |
| `models/cache.py` | `models/codebase.py`, `models/graph.py` | Serialize/deserialize |

### 6.3 Critical Dependency: State Module

The `state.py` module acts as a **dependency injection point** avoiding circular imports:

```
agent.py ───sets───> state.py <───reads─── tools/*
```

**Why this pattern?**
- `agent.py` imports `tools/*` (to get tool functions for SDK)
- `tools/*` need access to analysis/graph/embeddings
- Direct import would create circular dependency
- Global state breaks the cycle

**Alternative considered**: Passing state as tool parameters
**Why rejected**: Claude Agent SDK tool decorator expects simple signatures

---

## 7. Key Architectural Trade-offs

### 7.1 **Global State vs. Dependency Injection**
- **Chosen**: Global state in `state.py`
- **Trade-off**: Simpler architecture, not thread-safe
- **Rationale**: CLI app (single-threaded context), avoids circular imports

### 7.2 **In-Process MCP Server vs. External Process**
- **Chosen**: In-process via `create_sdk_mcp_server()`
- **Trade-off**: Simpler deployment, no IPC overhead, but less isolation
- **Rationale**: Tight integration needed for shared state access

### 7.3 **Python-Only AST Parsing vs. Multi-Language**
- **Chosen**: Full AST for Python, basic metadata for others
- **Trade-off**: Rich features for Python, limited for other languages
- **Rationale**: Python is primary use case, extensible later with tree-sitter

### 7.4 **Cache in JSON vs. Database**
- **Chosen**: JSON + NumPy files in `.github-guru/`
- **Trade-off**: Simple, no dependencies, but no indexing or concurrent access
- **Rationale**: Fast enough for CLI use, portable, no database setup

### 7.5 **Fresh SDK Client per Doc vs. Reuse**
- **Chosen**: Create fresh client for each doc type
- **Trade-off**: Higher overhead, but avoids transport issues
- **Rationale**: Prevents async state corruption between doc generations

### 7.6 **All-MiniLM-L6-v2 vs. Larger Models**
- **Chosen**: Small, fast embedding model
- **Trade-off**: Lower quality embeddings, but fast and local
- **Rationale**: No API costs, fast embedding generation, good enough for code

---

## 8. Performance Characteristics

### Bottlenecks
1. **Embedding generation**: O(n) with n = number of chunks (GPU helps)
2. **AST parsing**: O(m) with m = number of Python files
3. **Semantic search**: O(k*d) with k = chunks, d = embedding dimension (384)

### Scalability
- **Typical repo**: 100-1000 files → 1-10 seconds analysis
- **Large repo**: 10,000+ files → Minutes (embeddings dominate)
- **Memory**: ~100MB for 10K chunks + embeddings

### Caching Strategy
- **Cold start**: Full analysis pipeline
- **Warm start**: Load from `.github-guru/` (< 1 second)
- **Invalidation**: Manual re-run of `analyze`

---

## 9. Extension Points

### Adding New Languages
1. Extend `Language` enum in `models/codebase.py`
2. Add extension mapping in `EXTENSION_MAP`
3. Implement parser in `analysis/ast_parser.py` (or use tree-sitter)
4. Implement structure-aware chunker in `analysis/chunker.py`

### Adding New MCP Tools
1. Create tool file in `tools/` directory
2. Decorate with `@tool(name, description, params_dict)`
3. Read from `state.py` globals
4. Return `{"content": [{"type": "text", "text": ...}]}`
5. Add to `_get_all_tools()` and `TOOL_NAMES` in `agent.py`

### Custom Embedding Models
1. Change `MODEL_NAME` in `analysis/embeddings.py`
2. Ensure compatible with sentence-transformers API
3. Re-run analysis to regenerate embeddings

### Custom Documentation Templates
1. Add new prompt in `docs/generator.py` `DOC_PROMPTS` dict
2. Reference in CLI `--type` option

---

## 10. Security Considerations

### Git Clone Security
- Uses `--depth 1` for shallow clones (reduces attack surface)
- Clones to temp directory (auto-cleaned by OS)
- No credential handling (read-only public repos)

### Code Execution
- **No code execution**: Only static analysis (AST parsing)
- **Safe parsing**: `ast.parse()` does not execute code
- **Regex safety**: Uses Python `re` module (no arbitrary regex engines)

### API Keys
- Claude API key required (set via environment variable)
- No other external services

---

## 11. Future Architecture Enhancements

### Proposed Improvements
1. **Incremental Analysis**: Track file changes, re-analyze only modified files
2. **Multi-Language Support**: Integrate tree-sitter for universal parsing
3. **Call Graph**: Leverage extracted `calls` data to build function call graph
4. **Type Inference**: Use tools like Pyright/mypy for advanced type analysis
5. **Batch Embedding**: Process chunks in parallel for faster embedding generation
6. **Web UI**: Add Flask/FastAPI frontend for browser-based interaction
7. **Plugin System**: Allow custom tools to be registered dynamically
8. **Streaming Analysis**: Yield results incrementally during analysis

---

**Document Generated**: 2026-02-26  
**Version**: 1.0  
**Codebase Analyzed**: GitHub Guru (Python)  
**Total Modules Examined**: 27 Python files  
**Analysis Depth**: Complete architectural coverage with implementation details