# Phase 2 Implementation Architecture

```mermaid
flowchart TD
    A[Input message] --> B[Message preprocessing]
    B --> C[Safety signal detection]
    C --> D[Person and attribution analysis]
    D --> E[Semantic context analysis]
    E --> F[Contextual safety priority resolution]
    F --> G{Normal verification permitted?}
    G -->|No| H[Contextual routing outcome]
    G -->|Yes| I[Legacy V4.15 verifier]
    I --> J{Legacy safety interception?}
    J -->|Yes| K[Legacy safety route]
    J -->|No| L[Evidence retrieval]
    L --> M[NLI verification]
    M --> N[Supported / Not verified / Abstain]
    F -->|Routing failure| O[Supportive clarification]
```

The contextual gate is evaluated before the legacy verifier.

The original legacy safety gate is preserved.

This architecture is a research prototype. Routing decisions
are not clinical diagnoses or validated clinical assessments.
