# Interview Lab Pipeline

The flow for generating dynamic interview questions.

```mermaid
flowchart TD
    A[Target Role] --> B{Interview Type?}
    B -->|Technical| C[Extract Missing Skills]
    B -->|Behavioral| D[Extract Resume Weaknesses]
    C --> E[Construct Scenario Prompt]
    D --> E
    E --> F[Gemini Generation]
    F --> G[Return 5 Targeted Questions]
    G --> H[User Submits Answer]
    H --> I[Gemini Evaluates Answer vs STAR Method]
    I --> J[Return Score & Feedback]
```
