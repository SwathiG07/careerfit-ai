# Resume Processing Pipeline

The exact pipeline used when a user uploads a PDF.

```mermaid
flowchart TD
    Start([Upload PDF]) --> Val[Validate File Size & Type]
    Val --> Store[Save to /uploads]
    Store --> Read[Read bytes using PyMuPDF/pdfplumber]
    Read --> Clean[Clean special characters & whitespace]
    Clean --> Prompt[Construct Gemini Extraction Prompt]
    Prompt --> Gemini[Call gemini-2.0-flash]
    Gemini --> Parse[Parse JSON Output]
    Parse --> DB[Save Resume Entity to DB]
    DB --> End([Return Parsed Schema to UI])
```
