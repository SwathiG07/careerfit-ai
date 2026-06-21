# Executive Report Generation Pipeline

How the final PDF is compiled and styled.

```mermaid
sequenceDiagram
    participant UI as Streamlit
    participant API as Report Router
    participant Eng as ExecutiveReportEngine
    participant FPDF as PDFReportService
    
    UI->>API: POST /report/download (JSON Data)
    API->>Eng: Validate payload
    Eng->>FPDF: generate_executive_pdf(data_dict)
    FPDF->>FPDF: Setup FPDF2 Instance
    FPDF->>FPDF: set_auto_page_break(auto=True)
    FPDF->>FPDF: render_career_summary()
    FPDF->>FPDF: render_gap_analysis()
    Note over FPDF: Uses hanging indents & multi_cell for wrapping
    FPDF->>FPDF: render_roadmap()
    FPDF->>API: Return PDF Bytes
    API->>UI: 200 OK (application/pdf)
```
