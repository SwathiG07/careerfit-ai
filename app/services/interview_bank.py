INTERVIEW_BANK = {
    "AI Engineer": {
        "Beginner": [
            "What is the difference between supervised and unsupervised learning?",
            "Explain the concept of overfitting and how to prevent it.",
            "What are the common metrics used to evaluate a classification model?"
        ],
        "Intermediate": [
            "What is RAG (Retrieval-Augmented Generation) and how does it improve LLM outputs?",
            "Explain the difference between fine-tuning a model and using few-shot prompting.",
            "How do vector databases work, and why are they used in modern AI applications?"
        ],
        "Advanced": [
            "Design a scalable multi-agent system for processing customer support tickets.",
            "How would you optimize the retrieval latency and relevance in a production RAG system?",
            "Explain the concept of RLHF (Reinforcement Learning from Human Feedback) and its role in training models like GPT-4."
        ]
    },
    "Data Scientist": {
        "Beginner": [
            "What is the bias-variance tradeoff?",
            "How do you handle missing values in a dataset?",
            "What is the difference between a list and a tuple in Python?"
        ],
        "Intermediate": [
            "Explain feature engineering and give examples of techniques you use.",
            "How would you detect and handle outliers in a large dataset?",
            "Explain how a Random Forest algorithm works."
        ],
        "Advanced": [
            "How do you deploy and monitor a machine learning model in production?",
            "Design an A/B test for a new recommendation algorithm.",
            "Explain gradient descent and how learning rate affects it."
        ]
    },
    "Software Engineer": {
        "Beginner": [
            "What are the main principles of Object-Oriented Programming (OOP)?",
            "Explain the difference between a stack and a queue.",
            "What is a REST API?"
        ],
        "Intermediate": [
            "What is the time complexity of a binary search?",
            "Explain the differences between SQL and NoSQL databases.",
            "How do you handle concurrency in your preferred programming language?"
        ],
        "Advanced": [
            "Design a URL shortener service like bit.ly. What components are required?",
            "How do you ensure a distributed system is fault-tolerant?",
            "Explain CAP theorem and how it applies to choosing a database."
        ]
    },
    "DevOps Engineer": {
        "Beginner": [
            "What is CI/CD?",
            "What is Docker, and why is it used?",
            "Explain the concept of Infrastructure as Code (IaC)."
        ],
        "Intermediate": [
            "What is Kubernetes, and how does it orchestrate containers?",
            "Explain the difference between Terraform and Ansible.",
            "How do you securely manage secrets in a CI/CD pipeline?"
        ],
        "Advanced": [
            "Design a highly available and scalable cloud architecture for a web application.",
            "How would you implement zero-downtime deployments?",
            "Explain how you would monitor and debug a microservices architecture in production."
        ]
    }
}

def get_bank_questions(role: str, difficulty: str) -> list[str]:
    """Retrieve pre-defined questions from the bank if available."""
    # Try to find a fuzzy match for the role
    role_key = None
    role_lower = role.lower()
    for key in INTERVIEW_BANK.keys():
        if key.lower() in role_lower or role_lower in key.lower():
            role_key = key
            break
            
    if not role_key:
        return []
        
    diff_key = difficulty.capitalize()
    if diff_key not in ["Beginner", "Intermediate", "Advanced"]:
        diff_key = "Intermediate"
        
    return INTERVIEW_BANK[role_key].get(diff_key, [])
